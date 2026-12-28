"""Maintainable place inventory; never change the quoted records or baseline."""
import re,json,hashlib
from pathlib import Path
from collections import defaultdict,Counter
from html import escape
from lxml import html
ROOT=Path(__file__).resolve().parent
GEO=ROOT/'geography'
def rows(name):
 return [l.split('\t') for l in (GEO/name).read_text(encoding='utf8').splitlines() if l and not l.startswith('#')]
def stable(name):return 'geo-'+hashlib.sha256(name.encode()).hexdigest()[:12]
def make(name,reading,aliases,kind):
 return dict(id=stable(name),name=name,reading=reading,aliases='・'.join(dict.fromkeys(aliases)),type=kind,certainty='E',modern='比定根拠未確認',overview='収録史料・記事主題に関係する名称。',note='位置の典拠を確定できていないため未プロット。日本語読みは索引用の暫定表記。',sources=[],coord=None,radius=None,related=None)
def create_data(records):
 # Preserve the test version IDs, coordinates and provenance, but do not enlarge
 # ambiguous equivalences from the test set into global automatic aliases.
 places={}
 for p in json.loads((GEO/'poc-locations.json').read_text(encoding='utf8')):
  places[p['name']]=p
 # Prefer independent exact labels for competing identifications.
 places['梁貊谷']=places.pop('梁貊の谷');places['梁貊谷']['name']='梁貊谷'
 places['馬頭柵']['aliases']='馬頭柵・马头栅'
 places['沸流水']['aliases']='沸流水・沸流'
 places['梁貊谷']['aliases']='梁貊谷・梁貊の谷・梁貊之谷'
 places['買溝']['aliases']='買溝・買溝婁・卖沟'
 places['東沃沮']['aliases']='東沃沮'
 places['鴨淥原']['aliases']='鴨淥原・鴨緑原・鴨綠原'
 places['新羅の都']['aliases']='金城・慶州・徐羅伐・경주'
 places['玄菟郡']['note']+=' 郡治は移動したため対象期間の郡域を表さない。'
 places['北沃沮']['aliases']='北沃沮・置溝婁・置構婁・置溝楼'
 places['不耐城']['aliases']='不耐城'
 for name,reading,aliases,kind in rows('catalog.tsv'):
  if name not in places:places[name]=make(name,reading,aliases.split('|'),kind)
 # U027/U029 explicitly enumerate small states; never infer missing names from counts.
 special=defaultdict(list)
 for r in records:
  if r['id'] not in ('U027','U029'):continue
  text=r['original_text']
  part=text.split('有爰襄國、',1)[-1].split('，凡五十餘國',1)[0] if r['id']=='U027' else text.split('有已柢國、',1)[-1].split('。弁、辰韓合',1)[0]
  part=('爰襄國、' if r['id']=='U027' else '已柢國、')+part
  for word in part.split('、'):
   m=re.match(r'([^〈（]+國)(?:[〈（]([^〉）]+國)[〉）])?$',word)
   if not m:raise ValueError(('small-state parsing',word))
   raw,alias=m.groups(); name=raw.replace('國','国').replace('濟','済').replace('盧','盧').replace('彌','弥').replace('內','内')
   # Do not merge the contradictory 馬延國 glosses.
   aliases=[raw,name]+([alias] if alias else [])
   if name=='月支国':aliases+=['目支國','目支国']
   if name not in places:places[name]=make(name,'',aliases,'三韓の小国')
   places[name]['note']+=' 原典の列挙名称。'+('同じ表記が2回列挙されるが、同一国かは未確定。' if raw=='莫盧國' else '')+('括弧の異名は原典表記で、他の小国と同一とは断定しない。' if alias else '')
   special[r['id']].append((name,raw))
 # Known readings for small states; maintain separately; empty is intentional when not established.
 for name,reading in rows('readings.tsv'):
  if name in places:places[name]['reading']=reading
 # The Han county-seat variant is created before location overrides, but only
 # attached to the explicit U024 context below.
 places['不耐城（漢郡県）']=make('不耐城（漢郡県）','ふたいじょう',['不耐城'],'城')
 for name,cls,lat,lon,rad,modern,source,url,note in rows('locations.tsv'):
  if name not in places:continue
  p=places[name]
  if p['type']=='三韓の小国' and '原典の列挙名称。' in p['note'] and (source.startswith('韓国学中央研究院') or name=='不斯国'):
   note+=' 原典の列挙名称。'+p['note'].split('原典の列挙名称。',1)[1]
  p.update(certainty=cls,coord=[float(lat),float(lon)] if lat else None,radius=int(rad) if rad else None,modern=modern,sources=[[source,url]],note=note+' 日本語読みは索引用の暫定表記。')
 # Context-sensitive matches; admin names in U043 are separately recorded below.
 restricted={
 '魏','呉','後漢','西晋','韓','倭','濊','秦','燕','斉','趙','殷','宋','梁','唐','薊','汶','小水','大水','西安','嘉平','北地郡','王儉（平壌の別称）','古朝鮮','朝鮮県','高句麗県','帯方県','南新（帯方郡）','昌黎県','蘇塗','骨都','廉県','国岡上','沙道（新羅）','新羅の都','遼西安平','不耐城（漢郡県）'}
 standard={}
 for name,p in places.items():
  if name in restricted:continue
  for a in p['aliases'].split('・')+[name]:
   if len(a)>=2 and not any(ord(c)<127 for c in a):standard.setdefault(a,name)
 # Explicit full labels and record context. Match long terms first and prevent a
 # substring in a longer place from attaching that place's unrelated names.
 extra={
 '玄菟郡':['玄菟郡','玄莬郡','玄菟','玄莬','玄兔'],
 '楽浪郡':['樂浪郡','楽浪郡','樂浪','楽浪','乐浪'],
 '帯方郡':['帶方郡','帯方郡','帶方','帯方','带方'],
 '国内城':['國內城','国内城','國内城','国內城'],
 '高句麗':['高句麗','高句驪','句麗','句驪','高麗'],
 '遼西安平':['遼西安平'],
 '新羅の都':['金城','徐羅伐'],
 '平壌城（247年）':['平壤城','平壌城','平壤','平壌'],
 '不耐城':['不耐城'],
 '遼東':['遼東郡','遼東國','遼東国','遼東屬國','遼東属国','遼東'],
 }
 for n,aa in extra.items():
  for a in aa:standard[a]=n
 pattern=re.compile('|'.join(re.escape(t) for t in sorted(standard,key=lambda x:(-len(x),x))))
 admin={'昌黎県':'昌黎','賓徒':'賓徒','襄平':'襄平','汶':'汶','居就':'居就','楽就':'樂就','安市':'安市','西安平':'西安平','新昌':'新昌','力城':'力城','朝鮮県':'朝鮮','屯有':'屯有','渾彌':'渾彌','遂城':'遂城','鏤方':'鏤方','駟望':'駟望','高句麗県':'高句麗','望平':'望平','高顕':'高顯','帯方県':'帶方','列口':'列口','南新（帯方郡）':'南新','長岑':'長岑','提奚':'提奚','含資':'含資','海冥':'海冥'}
 special['U043'].extend(admin.items())
 special['C014'] += [('西安','西安'),('嘉平','嘉平')]
 special['C015'].append(('遼西安平','遼西安平'))
 special['U050'].append(('遼西安平','遼西安平'))
 special['C045'].append(('丸都城','紀功碑に関わる遺跡の参考（残存碑文に丸都城の明記なし）'))
 special['K-SILLA-246-01'].append(('新羅の都','京都（都の位置の参考）'))
 special['U020'].append(('骨都','骨都'))
 special['U062'] += [('北地郡','北地'),('廉県','廉人')]
 # Specific restrictions by context; prevent former/current capitals and ambiguous
 # locations from being silently joined merely by phonetic similarity.
 by_id={}
 for r in records:
  rid=r['id']; desc=r['description'];raw=r['original_text'];title=r['title'] if r['collection']!='annual' or not rid.startswith('K-') else ''
  evidence=defaultdict(set)
  for src,s in [('内容訳',desc),('漢文原文',raw),('記事主題',title)]:
   for m in pattern.finditer(s):
    n=standard[m.group()]
    if n in ('沙道城（百済）',) and rid.startswith('K-SILLA'):continue
    if n=='北地郡' and rid.startswith('K-'):continue
    if n=='高句麗' and rid=='U043' and m.group()=='高句麗':continue
    if n=='新羅の都' and not (rid.startswith('K-SILLA') or '新羅' in title):continue
    if n=='不耐城' and rid=='U024':
     # the Han county seat is evidenced separately, not equal to the campaign site
     n='不耐城（漢郡県）'
     if n not in places:places[n]=make(n,'ふたいじょう',['不耐城'],'城')
    if n in ('小水','大水') and rid!='U023':continue
    if n=='大海':continue
    if n=='東夷' and '(国名不明)' not in title and '（国名不明）' not in title and src=='記事主題':continue
    evidence[n].add(src+'：'+m.group())
  for n,term in special[rid]:evidence[n].add(('関連参照：' if rid in ('C045','K-SILLA-246-01') else '漢文原文：')+term)
  for n,pat in {
   '後漢':r'後漢|漢(?:の|王朝|軍|帝|玄菟|玄莬|遼東|以|初|武帝|光武|遣|屬|置|末|時|大守|太守|兵|朝|將|将|使)',
   '魏':r'(?:曹魏|魏(?:の|軍|王|帝|朝|将|將|明帝|使|正始|置|遣|兵|志|率善|以|末|時)|(?<![蔣裴])魏(?=[、・。／\s，。]))',
   '呉':r'(?:呉|吳)(?:の|軍|王|帝|主|使|朝|將|将|遣|兵|平|與|與|船|国|國)|(?:呉|吳)(?=[、・。／，])',
   '西晋':r'西[晋晉]|[晋晉](?:の|朝|武帝|遣|軍|書|平呉)|晋(?=[、・。／，])',
   '韓':r'(?<![馬辰弁三秦])韓(?:國|国|人|諸国|諸國|在|傳|傳|濊|倭|地|界|を|と|の)|(?<![馬辰弁三秦])韓(?=[、・。／，])',
   '倭':r'倭(?:人|國|国|軍|兵|王|女王|使|賊|船|寇|寇|と|を|の|に|接|來|来)|倭(?=[、・。／，])',
   '濊':r'(?<![耐])(?:濊|穢|獩)(?:人|民|侯|國|国|に|と|の|を|傳|伝)|(?<![耐])濊(?=[、・。／，])',
   '古朝鮮':r'(?:古朝鮮|王朝鮮|朝鮮王|伐朝鮮|朝鮮之|朝鮮侯|朝鮮国|朝鮮國|朝鮮[、・，濊])',
   '秦':r'秦(?:役|人|立|築|始皇|から)|秦(?=[、，])',
   '燕':r'燕(?:人|亡人|王|國|国|代)|燕(?=[、，])',
   '斉':r'齊之|齊(?=[、，])',
   '薊':r'(?:至|還|治|走|屯|徙|軍|於|于|守|到|據|攻)薊|薊(?:城|県|縣|へ|に|を)',
   '沙道（新羅）':r'沙道(?!城)',
   '王儉（平壌の別称）':r'王[儉倹]',
   '北地郡':r'北地郡|攻北地',
   '国岡上':r'國岡上|国岡上|國𦊆上',
   '廉県':r'廉縣|廉県|廉人',
  }.items():
   if n=='王儉（平壌の別称）' and rid!='K-GOG-247-01':continue
   if n=='沙道（新羅）' and not rid.startswith('K-SILLA'):continue
   if n=='国岡上' and rid!='S002':continue
   for src,s in [('内容訳',desc),('漢文原文',raw),('記事主題',title)]:
    for m in re.finditer(pat,s):
     # Avoid geographical matches confined to source-title bibliographic labels.
     if m.group() in ('魏志','晋書','晋志','濊傳','濊伝'):continue
     evidence[n].add(src+'：'+m.group())
  # Exact editorial country/region tokens (not personal names).
  for token in re.split(r'[｜・／、（）\s]',title):
   n={'魏':'魏','呉':'呉','吳':'呉','晋':'西晋','晉':'西晋','西晋':'西晋','後漢':'後漢','韓':'韓','倭':'倭','濊':'濊'}.get(token)
   if n:evidence[n].add('記事主題：'+token)
  # Generic 漢 in pre-Han/recollection contexts is not assigned to the Later Han.
  if '後漢' in evidence and '後漢' not in desc+title+raw and (not r['year'] or int(r['year'])>=220):
   if '漢（王朝）' not in places:places['漢（王朝）']=make('漢（王朝）','かん',['漢'],'王朝（時期要確認）')
   evidence['漢（王朝）'].update(evidence.pop('後漢'))
  if rid.startswith('K-') and r['region'] in ('gog','silla','baekje'):
   n={'gog':'高句麗','silla':'新羅','baekje':'百済'}[r['region']]
   evidence[n].add('記事の所属：'+n+'（事件の具体的地点とは限らない）')
  by_id[rid]={n:sorted(t) for n,t in evidence.items()}
 # Add explicitly checked updates from the private review ledger.
 if (GEO/'review.tsv').exists():
  for rid,action,name,term in rows('review.tsv'):
   assert rid in by_id and name in places,(rid,name)
   if action=='remove':by_id[rid].pop(name,None)
   else:by_id[rid].setdefault(name,[]).append('確認：'+term)
 used=defaultdict(list);recmap={r['id']:r for r in records}
 for rid,evidence in by_id.items():
  for n in evidence:used[n].append(rid)
 out=[];confirmed=json.loads((GEO/'reading_review.json').read_text(encoding='utf8'))['places']
 for n,ids in used.items():
  p=places[n]; p['articleIds']=ids
  # A reading is confirmed only while it equals the one the owner reviewed.
  p['readingConfirmed']=confirmed.get(p['id'])==[p['name'],p['reading']]
  if p['readingConfirmed']:p['note']=re.sub(r' ?日本語読みは索引用の暫定表記。','',p['note']).strip()
  p['evidence']={i:by_id[i][n] for i in ids}
  if not p['reading']:p['reading']=''
  # This does not imply the primary source identifies a modern location.
  if not p['sources']:p['overview']='収録記事に関係する名称（位置の追加調査対象）。'
  out.append(p)
 out.sort(key=lambda p:(not bool(p['reading']),p['reading'],p['name'],p['id']))
 # Retain source citations, not duplicate the full Chinese text.
 articles=[dict(id=r['id'],year=int(r['year']) if r['year'] else None,collection=r['collection'],group=r['region'],title=r['title'],summary=r['description'],source=r['source'],sourceUrl=r['source_url'],url=r['fixed_path'],date=r['date_text']) for r in records]
 return {'places':out,'articles':articles},by_id

def search_entries(data):
 from indexes import index_terms
 level={'A':'遺跡位置','B':'概略・有力説','C':'異説・候補','D':'地域の目安','E':'未確定'}
 dated={r['id'] for r in data['articles'] if r['year']}
 return [dict(url='/map.html?mode='+('all' if dated.intersection(p['articleIds']) else 'undated')+'&place='+p['id'],title=p['name']+'｜地名索引',
  text=' '.join([p['name'],p['reading'],p['aliases'],p['type'],level[p['certainty']],p['modern'],p['note']]),kind='地名索引',terms=index_terms(p['name'],p['reading'],p['aliases'])) for p in data['places']]
def attach(doc,where,data):
 idmap={r['id']:r for r in data['articles']};lookup=defaultdict(list)
 for p in data['places']:
  for rid in p['articleIds']:lookup[rid].append(p)
 for a in doc.xpath('//article[@id]'):
  rid=a.get('id');ps=lookup.get(rid)
  if not ps:continue
  r=idmap[rid];assert where[rid]==r['url'],(rid,where[rid],r['url'])
  base='/map.html?'+('year='+str(r['year']) if r['year'] else 'mode=undated')+'&article='+rid
  a.insert(0,html.fragment_fromstring('<div class="article-map-row"><a class="article-map-button" href="'+escape(base,quote=True)+'">地図</a></div>'))
  links=' ／ '.join('<a href="'+escape(base+'&place='+p['id'],quote=True)+'">'+escape(p['name'])+'</a>' for p in ps)
  content=(f'<details><summary>関連地名（{len(ps)}件）</summary><div>{links}</div></details>' if len(ps)>=5 else '<span>関連地名</span> '+links)
  e=html.fragment_fromstring('<div class="geo-related">'+content+'</div>')
  people=a.xpath('./*[contains(concat(" ",normalize-space(@class)," ")," person-related ")]')
  if people:people[-1].addnext(e)
  else:a.append(e)

def records_from_doc(doc,where):
 from indexes import source,jp,group_id
 records=[]
 for a in doc.xpath('//article[@id][.//*[@class="original"]]'):
  rid=a.get('id')
  if rid not in where:continue
  path=where[rid];m=re.match(r'/year/(\d+)\.html',path)
  coll='annual' if m else ('undated' if path.startswith('/undated-') else 'supplement')
  heading=(a.xpath('./h4|./h3') or a.xpath('./p[1]'))[0]
  title=' '.join(heading.text_content().split()).split(rid+' ·')[0].strip()
  srclinks=a.xpath('./p[@class="source"]/a[starts-with(@href,"http")]/@href') or a.xpath('./h4//a[starts-with(@href,"http")]/@href') or a.xpath('.//a[starts-with(@href,"http")]/@href')
  records.append(dict(id=rid,collection=coll,year=m[1] if m else '',date_text=' '.join(x.text_content() for x in a.xpath('./p[@class="span"]')),region=group_id(a),title=title,description=jp(a),source=source(a),source_url=srclinks[0] if srclinks else '',original_text=a.xpath('.//*[@class="original"]')[0].text_content(),fixed_path=path))
 return sorted(records,key=lambda r:(r['collection'],r['year'],r['id']))
