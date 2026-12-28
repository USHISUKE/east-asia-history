"""Post-build checks for place data, reverse links, no public CSV, and UI contract."""
import json,re,sys
from pathlib import Path
from collections import Counter,defaultdict
from urllib.parse import urlsplit,parse_qs
from lxml import html
ROOT=Path(__file__).resolve().parents[1]
DIST=ROOT/'dist'
d=json.loads((DIST/'geography-data.json').read_text(encoding='utf8'))
assert len(d['places'])==len({p['id'] for p in d['places']})
assert len(d['articles'])==len({r['id'] for r in d['articles']})
records={r['id']:r for r in d['articles']}
ps={p['id']:p for p in d['places']}
assert len(records)>=405
manifest=json.loads((DIST/'integrity.json').read_text(encoding='utf8'))
assert set(records)==set(manifest['records'])
prefix=urlsplit(manifest['site_url']).path
by_record=defaultdict(set)
for p in ps.values():
 assert not (p['readingConfirmed'] and '暫定表記' in p['note']),p['name']
 assert p['name'] and p['reading'] and p['aliases'] and p['certainty'] in 'ABCDE'
 assert bool(p['coord'])==(p['certainty'] in 'ABD'),p['name']
 assert p['sources'] or not p['coord'],p['name']
 if p['coord']:
  lat,lon=p['coord'];assert -90<=lat<=90 and -180<=lon<=180
  if p['certainty'] in 'BD':assert p['radius'] and p['radius']>0
 assert len(set(p['articleIds']))==len(p['articleIds'])
 assert p['articleIds'] and set(p['articleIds'])==set(p['evidence'])
 for rid in p['articleIds']:
  assert rid in records and p['evidence'][rid]
  by_record[rid].add(p['id'])
 if p['related']:assert p['related'] in ps,(p['id'],p['related'])
docs={}
for rid,r in records.items():
 u=urlsplit(r['url']);assert u.path.startswith(prefix)
 path=DIST/u.path[len(prefix):]
 if path not in docs:docs[path]=html.parse(str(path))
 art=docs[path].xpath('//article[@id=$id]',id=rid)[0]
 assert u.fragment==rid
 map_btn=art.xpath('./div[@class="article-map-row"]/a')
 geo=art.xpath('./div[@class="geo-related"]')
 want=by_record[rid]
 assert len(map_btn)==len(geo)==bool(want),rid
 if not want:continue
 for link in map_btn+geo[0].xpath('.//a'):
  a=urlsplit(link.get('href'));q=parse_qs(a.query)
  assert a.path==prefix+'map.html' and q['article']==[rid]
  if r['year']:assert q['year']==[str(r['year'])]
  else:assert q['mode']==['undated']
 actual={parse_qs(urlsplit(a.get('href')).query)['place'][0] for a in geo[0].xpath('.//a')}
 assert actual==want,(rid,actual^want)
 assert bool(geo[0].xpath('./details'))==(len(want)>=5),rid
 assert not geo[0].xpath('./details[@open]'),rid
 if art.xpath('./div[@class="person-related"]'):assert geo[0].getprevious().get('class')=='person-related'
 assert not art.xpath('./p[@class="translation"]//a[contains(@href,"map.html")]')
# checks on all shared navs and scoped external tile permission.
htmls=list(DIST.rglob('*.html'))
for p in htmls:
 doc=docs.get(p) or html.parse(str(p));nav=doc.xpath('//div[@class="tab-scroll-shell"]')[0]
 assert nav.xpath('.//a[normalize-space()="地図・地名索引"]')
 assert nav.xpath('./span[@aria-hidden="true" and normalize-space()="〈"]')
 assert nav.xpath('./span[@aria-hidden="true" and normalize-space()="〉"]')
 csp=doc.xpath('//meta[@http-equiv="Content-Security-Policy"]/@content')[0]
 assert ('https://tile.openstreetmap.org' in csp)==(p.name=='map.html')
 assert not doc.xpath('//a[contains(@href,"google.com/maps")]')
 assert not doc.xpath('//a[contains(@href,".csv")]')
assert not list(DIST.rglob('*.csv'))
assert (DIST/'vendor/leaflet/LICENSE.txt').exists()
assert 'PAGE_SIZE=20' in (DIST/'geography.js').read_text(encoding='utf8')
assert re.search(r'\.tab-scroll-shell \.nav\{[^}]*flex-wrap:nowrap',(DIST/'style.css').read_text(encoding='utf8'))
assert not re.search(r'試作|timeline-demo|demoMode|Googleマップ', (DIST/'geography.js').read_text(encoding='utf8'))
mapdoc=html.parse(str(DIST/'map.html'))
assert mapdoc.xpath('//*[@id="mode"]/option[@value="all"]')
assert mapdoc.xpath('//*[@id="mode"]/option[@value="range"]')
assert mapdoc.xpath('//*[@id="mode"]/option[@value="single"]')
assert mapdoc.xpath('//*[@id="mode"]/option[@value="undated"]')
assert mapdoc.xpath('//details[summary[contains(.,"収録方針")]][not(@open)]')
assert mapdoc.xpath('//details//p[contains(.,"近接地点は自動的に集合表示")]')
# Disputed readings/identifications kept separately; enumerations not fabricated.
by_name={p['name']:p for p in ps.values()}
for a,b in [('買溝','北沃沮'),('買溝','味仇婁鴨盧'),('西安平','遼西安平'),('百済','伯済国'),('骨伐国','骨火小国'),('沙道（新羅）','沙道城（百済）'),('高句麗','高句麗県'),('帯方郡','帯方県')]:
 assert by_name[a]['id']!=by_name[b]['id'],(a,b)
assert len([p for p in ps.values() if 'U027' in p['articleIds'] and p['type']=='三韓の小国'])>=54
assert len([p for p in ps.values() if 'U029' in p['articleIds'] and p['type']=='三韓の小国'])>=23
metrics={'articles':len(records),'places':len(ps),'certainty':dict(Counter(p['certainty'] for p in ps.values())),'mapped':sum(bool(p['coord']) for p in ps.values()),'references':sum(len(p['articleIds']) for p in ps.values()),'article_years':len({r['year'] for r in records.values() if r['year']}),'mapped_years':len({r['year'] for r in records.values() if r['year'] and any(ps[p]['coord'] for p in by_record[r['id']])}),'html_pages':len(htmls),'mapped_articles':sum(any(ps[p]['coord'] for p in ids) for ids in by_record.values()),'linked_articles':len([i for i in records if by_record[i]])}
print(json.dumps(metrics,ensure_ascii=False,indent=2))
# Every place can be found from the site search and opens its own entry.
found={}
for row in json.loads((DIST/'search-index.json').read_text(encoding='utf8')):
 if row['kind']=='地名索引':
  q=parse_qs(urlsplit(row['url']).query);p=ps[q['place'][0]];found[p['id']]=row
  assert urlsplit(row['url']).path==prefix+'map.html' and row['title']==p['name']+'｜地名索引' and p['name'] in row['text']
  assert q['mode']==['all' if any(records[i]['year'] for i in p['articleIds']) else 'undated'],p['name']
assert set(found)==set(ps)
print('PASS geography links, IDs, source, coordinates, thresholds, tabs, CSP and CSV prohibition.')
