"""Write, check and preview added or corrected records. See docs/記事の追加と修正.md."""
import argparse,functools,http.server,json,os,re,subprocess,sys,unicodedata
from pathlib import Path
from urllib.request import Request,urlopen
from records import ROOT
sys.path.insert(0,str(ROOT))
import new_records,record_edits
from release_summary import compare
SITE='https://ushisuke.github.io/east-asia-history/'
PLACES={'annual':'年表','undated':'年代不詳・別掲','korean-supp':'三国史記の補遺','supp-other':'その他の朝鮮史料'}
REGIONS=new_records.REGIONS
ADD=[('id','ID'),('place','掲載場所'),('region','地域'),('year','年'),('date','年代の確度'),('span','年代の説明'),('title','見出し'),('source','出典'),('url','出典URL'),('type','史料の種類'),('original','漢文原文'),('translation','内容訳'),('note','注記')]
EDIT=[('id','ID'),('field','修正する欄'),('before','直す前'),('after','直した後'),('reason','理由と根拠')]
LABELS={k:v[0] for k,v in record_edits.FIELDS.items()}
def as_row(r):return dict(title=r['title'],source=r['source'],source_url=r['url'],description=r['translation'],original_text='原文：'+r['original'],note=r.get('note',''),date_text=r.get('span',''),added=True)
def existing():
 """Current text of every record: migrated values, corrections, then added records."""
 rows={r['id']:dict(r) for r in json.loads((ROOT/'baseline/records-preview.json').read_text(encoding='utf-8'))}
 for e in record_edits.load():
  c=record_edits.FIELDS[e['field']][1];rows[e['id']][c]=rows[e['id']][c].replace(e['before'],e['after'])
 for r in new_rows():rows[r['id']]=as_row(r)
 return rows
def new_rows():return json.loads(new_records.PATH.read_text(encoding='utf-8'))
def next_id(place,region,year,taken=()):
 """The next unused number. Every ID written anywhere in the sources counts as used."""
 prefix,width={'annual':{'china':('C',3),'peoples':('P',3)}.get(region,(f'K-{region.upper()}-{year}-',2)),'undated':('U',3),'korean-supp':('K-U',2),'supp-other':('S',3)}[place]
 text='\n'.join(p.read_text(encoding='utf-8') for p in [ROOT/'source.html',*ROOT.glob('*.py'),*ROOT.glob('*.json'),ROOT/'baseline/records.json'])+'\n'+'\n'.join(taken)
 used=[int(n) for n in re.findall(rf'(?<![A-Za-z0-9-]){re.escape(prefix)}(\d{{{width},}})(?![0-9])',text)]
 return f'{prefix}{max(used,default=0)+1:0{width}d}'
def join(lines):
 """Lines wrapped in a draft become one paragraph; a space is kept only between Latin words."""
 out=''
 for l in (x.strip() for x in lines):
  if l:out+=(' ' if out and out[-1].isascii() and l[0].isascii() else '')+l
 return out
def parse(path):
 """Read a draft: 【欄】 followed by its text. Lines starting with ＃ are guidance and are ignored."""
 items=[];key=None
 for n,line in enumerate(Path(path).read_text(encoding='utf-8-sig').splitlines(),1):
  if line.startswith(('＃','#')):continue
  m=re.match(r'【([^】]+)】(.*)$',line)
  known={'作業',*(v for _,v in ADD+EDIT)}
  if m and m[1] in known:
   key=m[1]
   if key=='作業':items.append({'作業':[]})
   if not items:raise SystemExit(f'{n}行目: 最初に【作業】が必要')
   if key!='作業' and key in items[-1]:raise SystemExit(f'{n}行目: 【{key}】が2回ある')
   items[-1][key]=[m[2]]
  elif key:items[-1][key].append(line)
  elif line.strip():raise SystemExit(f'{n}行目: 【作業】より前に文字がある')
 if not items:raise SystemExit('【作業】が見つからない')
 return [{k:join(v) for k,v in i.items()} for i in items]
def convert(item):
 """Return (kind, data, problems) for one entry of a draft."""
 kind=item['作業'];fields={'追加':ADD,'修正':EDIT}.get(kind)
 if not fields:return kind,{},['【作業】は「追加」か「修正」']
 found=[f'【{k}】は「{kind}」では使わない' for k in item if k!='作業' and k not in dict((v,1) for _,v in fields)]
 d={k:item[v] for k,v in fields if item.get(v)}
 if kind=='修正':
  field={v:k for k,v in LABELS.items()}
  if d.get('field')=='漢文原文':d['field']='original'
  d['field']=field.get(d.get('field'),d.get('field',''))
  return kind,{k:d.get(k,'') for k,_ in EDIT},found
 for k,label in ADD:
  if k in new_records.REQUIRED and k not in d:found.append(f'【{label}】が空')
 for k,names,label in (('place',PLACES,'掲載場所'),('region',REGIONS,'地域')):
  back={v:x for x,v in names.items()}
  if k in d:
   if d[k] in back:d[k]=back[d[k]]
   else:found.append(f'【{label}】は {"・".join(back)} のどれか')
 if 'year' in d:
  y=unicodedata.normalize('NFKC',d['year']).removesuffix('年')
  if y.isdigit():d['year']=int(y)
  else:found.append('【年】は数字で書く')
 if 'date' in d:d['date']=unicodedata.normalize('NFKC',d['date'])[:1].upper()
 return kind,d,found
def japanese(message):
 """Problems of new_records.py name the JSON fields; a draft uses the Japanese labels."""
 for k,label in [('date（年代の確度）','年代の確度'),*sorted(ADD,key=lambda x:-len(x[0]))]:
  if k!='id':message=re.sub(rf'(?<![A-Za-z]){re.escape(k)}(?![A-Za-z])',f'【{label}】',message)
 return message
plain=lambda s:re.sub(r'[\W_]+','',s)
def inspect(path):
 """Check every entry of a draft against the current records. Returns (entries, errors, warnings)."""
 rows=existing();entries=[];errors=[];warnings=[]
 for n,item in enumerate(parse(path),1):
  kind,d,found=convert(item);name=f"{n}件目（{kind} {d.get('id') or 'IDなし'}）";notes=[]
  text=[str(v) for v in d.values()]
  if any('\ufffd' in t for t in text):found.append('文字化けした文字（�）がある')
  if any(re.search(r'</?[a-zA-Z][^>]*>',t) for t in text):found.append('HTMLのタグは使えない')
  if kind=='追加' and not found:
   found+=[japanese(x) for x in new_records.problems(d)]
   if d['id'] in rows:found.append('そのIDはすでに使われている')
   same=[i for i,r in rows.items() if plain(d['original'])==plain(re.sub(r'^\s*原文\s*[：:]','',r['original_text']))]
   if same:notes.append('同じ漢文原文の記事がすでにある: '+'、'.join(same))
   if re.search(r'[ぁ-んァ-ヶ]',d['original']):notes.append('漢文原文にかなが入っている')
   if not re.search(r'[ぁ-んァ-ヶ]',d['translation']):notes.append('内容訳にかながない。漢文原文と入れ違っていないか')
   if d['original'].startswith('原文'):found.append('漢文原文の頭の「原文：」は自動で付くので書かない')
   if not found:rows[d['id']]=as_row(d)
  elif kind=='修正' and not found:
   row=rows.get(d['id'])
   if row is None:found.append('そのIDの記事がない')
   elif d['field']=='original' and not row.get('added'):found.append('移行した記事の漢文原文は修正できない。誤りを見つけた場合は所有者と扱いを決める')
   elif d['field']!='original' and record_edits.problems(d):found+=record_edits.problems(d)
   elif not all(d[k] for k in ('before','after','reason')):found.append('直す前・直した後・理由と根拠をすべて書く')
   else:
    column='original_text' if d['field']=='original' else record_edits.FIELDS[d['field']][1]
    count=row[column].count(d['before'])
    if count!=1:found.append(f'直す前の文言が、今の{LABELS.get(d["field"],"漢文原文")}の中に{count}か所ある。1か所だけに一致するように書く')
    else:row[column]=row[column].replace(d['before'],d['after'])
  entries.append((kind,d));errors+=[f'{name}: {x}' for x in found];warnings+=[f'{name}: {x}' for x in notes]
 return entries,errors,warnings
def report(path):
 entries,errors,warnings=inspect(path)
 for w in warnings:print('注意 ',w)
 for e in errors:print('直す ',e)
 if errors:raise SystemExit(f'{len(errors)}か所を直してから、もう一度実行する。データは変えていない。')
 print(f'検査に合格: {len(entries)}件'+(f'（注意 {len(warnings)}件）' if warnings else ''))
 return entries
def save(path,data):path.write_text(json.dumps(data,ensure_ascii=False,indent=1)+'\n',encoding='utf-8',newline='\n')
def generate():
 def run(*command):
  p=subprocess.run(command,cwd=ROOT,capture_output=True,text=True,encoding='utf-8',env={**os.environ,'PYTHONUTF8':'1'})
  if p.returncode:raise SystemExit('生成または検査に合格しなかった。\n'+'\n'.join([l for l in (p.stderr or p.stdout).splitlines() if re.match(r'\w*Error\b',l)][:1] or (p.stderr or p.stdout).strip().splitlines()[-2:]))
 run(sys.executable,'tools/check_records.py');run(sys.executable,'tools/build_pages.py','--site-url',SITE,'--strict-baseline');run(sys.executable,'tools/check_geography.py')
def apply(path):
 entries=report(path);added=new_rows();edits=record_edits.load();mine={r['id']:r for r in added}
 key={'translation':'translation','original':'original','title':'title','source':'source','url':'url','note':'note','span':'span'}
 for kind,d in entries:
  if kind=='追加':added.append(d);mine[d['id']]=d
  elif d['id'] in mine:r=mine[d['id']];k=key[d['field']];r[k]=r[k].replace(d['before'],d['after'])
  else:edits.append(d)
 before={p:p.read_bytes() for p in (new_records.PATH,record_edits.PATH)}
 save(new_records.PATH,added);save(record_edits.PATH,edits)
 # The site itself is the final check. Restore the data if it cannot be built.
 try:generate()
 except BaseException:
  for p,b in before.items():p.write_bytes(b)
  print('データは書き込む前に戻した。');raise
 print('データに書き込んだ:','、'.join(f"{k} {d['id']}" for k,d in entries));print('次は preview で仕上がりを見る。')
def template(fields,values,help):
 return '\n'.join((f'＃ {help[k]}\n' if k in help else '')+f'【{label}】{values.get(k,"")}' for k,label in fields)+'\n'
def write(out,text):
 out=Path(out)
 if out.exists():raise SystemExit(f'同じ名前のファイルがあるので作らない: {out}')
 if out.resolve().is_relative_to(ROOT):raise SystemExit('下書きは公開リポジトリの外に置く')
 out.parent.mkdir(parents=True,exist_ok=True);out.write_text(text,encoding='utf-8-sig',newline='\r\n');print('下書きを作った:',out)
def new(a):
 if (a.place=='annual')!=(a.year is not None):raise SystemExit('--year は年表の記事だけに、必ず付ける')
 if a.place=='korean-supp' and a.region not in ('gog','silla','baekje'):raise SystemExit('三国史記の補遺の地域は gog・silla・baekje')
 v=dict(id=next_id(a.place,a.region,a.year),place=PLACES[a.place],region=REGIONS[a.region],year=a.year or '',date='A' if a.place=='annual' else '')
 h=dict(date='A 年明記／B 時期・在位などによる年代幅／C 研究による年代比定／D 地誌・制度・風俗／E 時期不明',span='年表以外の記事では必須',url='https:// で始める',type='例：正史本文、三国史記・本紀',original='「原文：」は自動で付くので書かない。途中で改行してもよい',translation='「日本語：」は書かない',note='なければ空のまま')
 fields=[f for f in ADD if f[0]!='year' or a.place=='annual']
 write(a.out,'＃ 記事の追加。＃で始まる行は読み飛ばされる\n【作業】追加\n'+template(fields,v,h))
def edit(a):
 row=existing().get(a.id)
 if row is None:raise SystemExit('そのIDの記事がない: '+a.id)
 now='\n'.join(f'＃ 今の{label}：{" ".join(row[record_edits.FIELDS[k][1]].split()) or "（なし）"}' for k,label in LABELS.items())
 h=dict(field='／'.join(LABELS.values())+' のどれか',before='今の文言から、1か所だけに一致する部分を写す',reason='公開リポジトリに残るので、個人情報や未公開のメモは書かない')
 write(a.out,'＃ 記事の修正。＃で始まる行は読み飛ばされる\n'+now+'\n【作業】修正\n'+template(EDIT,{'id':a.id},h))
class Preview(http.server.SimpleHTTPRequestHandler):
 def translate_path(self,path):return super().translate_path(path.removeprefix('/east-asia-history') if path.startswith('/east-asia-history/') else '/not-found')
 def log_message(self,*args):pass
def preview(a):
 generate()
 now=json.loads((ROOT/'dist/integrity.json').read_text(encoding='utf-8'))
 try:
  with urlopen(Request(SITE+'integrity.json',headers={'Cache-Control':'no-cache','User-Agent':'EAsia-Preview'}),timeout=20) as r:old=json.load(r)
 except OSError as e:raise SystemExit(f'生成と検査は合格。公開中の版を読めないため、差分は出せない: {e}')
 d=compare(now,old);print('生成と検査に合格した。公開中の版との違い:')
 print(f"総数: {now['record_count']}／追加 {len(d['added'])}／変更 {len(d['changed'])}／削除 {len(d['removed'])}")
 base=f'http://127.0.0.1:{a.port}/east-asia-history/'
 where={r['id']:r['url'] for r in json.loads((ROOT/'dist/geography-data.json').read_text(encoding='utf-8'))['articles']}
 for label,k in (('追加','added'),('変更','changed'),('削除','removed')):
  for i in d[k]:print(f' {label} {i}',base+where[i].lstrip('/').removeprefix('east-asia-history/') if i in where else '')
 if now['files']!=old['files'] and now['files']['history.html']==old['files']['history.html']:print('注意: 公開される内容が変わるが、更新履歴（history.md）は公開中の版と同じ')
 if a.no_serve:return
 print(f'このPCのブラウザで見られる: {base}\n終わるときは Ctrl+C を押す。',flush=True)
 with http.server.ThreadingHTTPServer(('127.0.0.1',a.port),functools.partial(Preview,directory=str(ROOT/'dist'))) as s:
  try:s.serve_forever()
  except KeyboardInterrupt:pass
def main():
 for s in (sys.stdout,sys.stderr):s.reconfigure(encoding='utf-8')
 p=argparse.ArgumentParser(description='記事の追加と修正');q=p.add_subparsers(dest='command',required=True)
 c=q.add_parser('new',help='追加の下書きを作る');c.add_argument('--place',choices=PLACES,required=True);c.add_argument('--region',choices=REGIONS,required=True);c.add_argument('--year',type=int,choices=range(168,281),metavar='168-280');c.add_argument('--out',required=True)
 c=q.add_parser('edit',help='修正の下書きを作る');c.add_argument('id');c.add_argument('--out',required=True)
 for name,text in (('check','下書きを検査する（データは変えない）'),('apply','検査に合格した下書きをデータに書き込む')):q.add_parser(name,help=text).add_argument('draft')
 c=q.add_parser('preview',help='生成・検査し、このPCで仕上がりを見る');c.add_argument('--port',type=int,default=8130);c.add_argument('--no-serve',action='store_true')
 a=p.parse_args()
 if a.command=='check':report(a.draft)
 elif a.command=='apply':apply(a.draft)
 else:{'new':new,'edit':edit,'preview':preview}[a.command](a)
if __name__=='__main__':main()
