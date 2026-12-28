"""Records added after the 405-record migration (new_records.json).
Applied after the fixed editorial audits, whose counts describe the records examined at that time."""
import json,re
from pathlib import Path
from additions import entry
PATH=Path(__file__).resolve().parent/'new_records.json'
REGIONS={'china':'中国','gog':'高句麗','silla':'新羅','baekje':'百済','peoples':'周辺諸族・諸国'}
REQUIRED={'id','place','region','date','title','source','url','original','translation','type'}
OPTIONAL={'year','span','note'}
def expected_id(r):
 """ID pattern for a record; existing naming is kept so that the ID shows where a record belongs."""
 if r['place']=='annual':return {'china':r'C\d{3,}','peoples':r'P\d{3,}'}.get(r['region'],rf"K-{r['region'].upper()}-{r['year']}-\d{{2}}")
 return {'undated':r'U\d{3,}','korean-supp':r'K-U\d{2,}','supp-other':r'S\d{3,}'}[r['place']]
def problems(r):
 """Return every problem in one record, so that a draft can be corrected in one pass."""
 found=[]
 def need(ok,message):
  if not ok:found.append(message)
  return ok
 need(REQUIRED<=set(r),'必須欄がない '+str(sorted(REQUIRED-set(r))))
 need(set(r)<=REQUIRED|OPTIONAL,'不明な欄 '+str(sorted(set(r)-REQUIRED-OPTIONAL)))
 need(all(isinstance(r[k],str) and r[k].strip() for k in REQUIRED&set(r)),'必須欄が空、または文字列でない')
 need(all(isinstance(r.get(k,''),str) for k in ('span','note')),'span・noteは文字列')
 if found:return found
 need(r['place'] in ('annual','undated','korean-supp','supp-other'),'placeが不正')
 need(r['region'] in REGIONS,'regionが不正')
 if found:return found
 need(r['date'] in tuple('ABCDE'),'date（年代の確度）はA～E')
 need(r['url'].startswith('https://'),'urlはhttps://で始める')
 if r['place']=='annual':need(type(r.get('year')) is int and 168<=r['year']<=280,'yearは168～280の数値')
 else:
  need('year' not in r,'年表以外の記事にyearは付けない')
  need(r.get('span','').strip(),'年表以外の記事にはspan（年代の説明）が必要')
 if r['place']=='korean-supp':need(r['region'] in ('gog','silla','baekje'),'三国史記の補遺のregionはgog・silla・baekje')
 if not found:need(re.fullmatch(expected_id(r),r['id']),'IDの形式が掲載場所と合わない')
 return found
def check(r):
 found=problems(r)
 if found:raise ValueError(f"new_records.json {r.get('id','(IDなし)')}: "+'／'.join(found))
def apply_new_records(doc,records=None):
 records=json.loads(PATH.read_text(encoding='utf-8')) if records is None else records
 def get(i):return doc.xpath('//*[@id=$i]',i=i)[0]
 for r in records:
  check(r)
  if doc.xpath('//*[@id=$i]',i=r['id']):raise ValueError(f"new_records.json {r['id']}: IDが既にある")
  a=entry(r['id'],r['title'],r['source'],r['url'],r['original'],r['translation'],r.get('note',''),r['date'],r.get('span'),r['type'])
  a.set('data-region',r['region'])
  if r['place']=='annual':
   cell=get(f"y{r['year']}").xpath('./td[@class=$c]',c=r['region'])[0]
   for e in cell.xpath('./p[@class="empty"]'):cell.remove(e)
   after=cell.xpath('./div[@class="related" or @class="peer-links"]|./aside')
   if after:after[0].addprevious(a)
   else:cell.append(a)
  elif r['place']=='korean-supp':
   section=get('korean-supp');name=REGIONS[r['region']]
   heading=next(h for h in section.xpath('./h3') if h.text_content().startswith(name+'（'))
   group=[]
   for e in heading.itersiblings():
    if e.tag=='h3':break
    if e.tag=='article':group.append(e)
   group[-1].addnext(a);heading.text=f'{name}（{len(group)+1}件）'
  else:
   section=get(r['place']);section.append(a)
   if r['place']=='supp-other':section.xpath('./h2')[0].text=f'朝鮮側：三国史記以外の補助史料（{len(section.xpath("./article"))}件）'
 return len(records)
