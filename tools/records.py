"""Readonly export from the complete generated site; not an editing source yet."""
from pathlib import Path
from collections import Counter
import csv, json, hashlib, re, sys
from lxml import html
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from indexes import source,jp,group_id
FIELDS=['id','collection','year','date_text','certainty','region','title','description','source','source_url','original_text','note','people','related_urls','fixed_path','last_updated','original_sha256']
def digest(s):return hashlib.sha256(s.encode('utf-8')).hexdigest()
def text(e):return e.text_content()
def extract(base):
 rows=[]
 for p in sorted(Path(base).rglob('*.html')):
  d=html.parse(str(p),html.HTMLParser(encoding='utf-8'))
  for a in d.xpath('//article[@id][.//*[@class="original"]]'):
   i=a.get('id'); rel=p.relative_to(base).as_posix()
   y=re.fullmatch(r'year/(\d+)\.html',rel)
   coll='annual' if y else ('undated' if rel.startswith('undated-') else 'supplement')
   title=' '.join((a.xpath('./h4|./h3') or a.xpath('./p[1]'))[0].text_content().split())
   title=title.split(i+' ·')[0].strip()
   date=' '.join(x.text_content() for x in a.xpath('./p[@class="span"]'))
   srclink=a.xpath('./p[@class="source"]/a[starts-with(@href,"http")]/@href')
   if not srclink:srclink=a.xpath('./h4//a[starts-with(@href,"http")]/@href')
   if not srclink:srclink=a.xpath('.//a[starts-with(@href,"http")]/@href')
   # Source title and full unchanged raw body come from existing site, including source-specific notes.
   orig=a.xpath('.//*[@class="original"]')[0].text_content()
   people=[x.text_content() for x in a.xpath('.//*[contains(concat(" ",normalize-space(@class)," ")," person-related ")]//a')]
   notes='\n'.join(x.text_content() for x in a.xpath('./p[@class="note"]|./details[contains(@class,"date-detail")]'))
   links=a.xpath('.//a[starts-with(@href,"/") and not(ancestor::*[contains(concat(" ",normalize-space(@class)," ")," geo-related ") or contains(concat(" ",normalize-space(@class)," ")," article-map-row ")])]/@href')
   rows.append(dict(id=i,collection=coll,year=y[1] if y else '',date_text=date,certainty=a.get('data-date',''),region=group_id(a),title=title,description=jp(a),source=source(a),source_url=srclink[0] if srclink else '',original_text=orig,note=notes,people=json.dumps(people,ensure_ascii=False),related_urls=json.dumps(links,ensure_ascii=False),fixed_path='/'+rel+'#'+i,last_updated='',original_sha256=digest(orig)))
 return sorted(rows,key=lambda r:(r['collection'],r['year'],r['id']))
def validate(rows,required_ids=(),previous_originals=None):
 ids=[r['id'] for r in rows]
 if len(ids)!=len(set(ids)):raise ValueError('ID重複')
 if set(required_ids)-set(ids):raise ValueError('既存ID削除: '+str(sorted(set(required_ids)-set(ids))))
 for r in rows:
  i=r['id']
  for f in ('id','collection','certainty','region','title','description','source','original_text','fixed_path'):
   if not r[f].strip():raise ValueError(f'{i}: 必須欄 {f}')
  if r['certainty'] not in 'ABCDE' or len(r['certainty'])!=1:raise ValueError(f'{i}: certainty')
  if r['region'] not in ('china','gog','silla','baekje','peoples'):raise ValueError(f'{i}: region')
  if r['collection'] not in ('annual','undated','supplement'):raise ValueError(f'{i}: collection')
  if r['collection']=='annual' and (not re.fullmatch(r'\d{3}',r['year']) or not 168<=int(r['year'])<=280):raise ValueError(f'{i}: year')
  if r['collection']!='annual' and r['year']:raise ValueError(f'{i}: nonannual year')
  if r['original_sha256']!=digest(r['original_text']):raise ValueError(f'{i}: raw digest')
  for f in ('title','description','original_text','note','source'):
   if '\ufffd' in r[f] or re.search(r'<\s*/?\s*(?:script|iframe|img|svg|object|style|a|div|p|html|body)\b',r[f],re.I):raise ValueError(f'{i}: invalid text {f}')
  if previous_originals and i in previous_originals and previous_originals[i]!=r['original_sha256']:raise ValueError(f'{i}: original differs from migration baseline (review required)')
 return Counter(r['collection'] for r in rows)
def export(rows,path):
 with open(path,'w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,fieldnames=FIELDS);w.writeheader();w.writerows(rows)
if __name__=='__main__':
 rows=extract(Path(sys.argv[1])); print(dict(validate(rows)))
 export(rows,Path(sys.argv[2]))
