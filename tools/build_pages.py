"""Build the preserved site, then adapt URLs for any GitHub Pages project path."""
from pathlib import Path
from urllib.parse import urlsplit,urljoin,unquote
from lxml import html,etree
import argparse, base64, hashlib,json,os,re,shutil,subprocess,sys
from records import ROOT,extract,validate
from record_edits import expected_values
DIST=ROOT/'dist'
POLICY="default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self' {goatcounter}; object-src 'none'; base-uri 'none'; form-action 'self'; font-src 'self'"
# GoatCounter access counting. Only this one endpoint is opened in the CSP; the script itself is self-hosted.
GOATCOUNTER_CODE='ushisuke'
COUNT_JS_SHA384='atnOLvQb9t+jTSipvd75X2yginT4PjVbqDdlJAmxMm+wYElFmeR6EmLP5bYeoRVQ' # official count.v5.js, unmodified
def goatcounter_url():
 if not re.fullmatch(r'[a-z0-9][a-z0-9-]*',GOATCOUNTER_CODE):raise ValueError('Set GOATCOUNTER_CODE to the site code registered at goatcounter.com')
 if base64.b64encode(hashlib.sha384((ROOT/'assets/count.js').read_bytes()).digest()).decode()!=COUNT_JS_SHA384:raise ValueError('assets/count.js differs from the official count.v5.js')
 return f'https://{GOATCOUNTER_CODE}.goatcounter.com/count'
def site_url(s):
 u=urlsplit(s)
 if u.scheme!='https' or not re.fullmatch(r'[A-Za-z0-9-]+\.github\.io',u.netloc) or u.query or u.fragment or not re.fullmatch(r'/(?:[A-Za-z0-9_.-]+/)?',u.path or '/') or '..' in u.path:raise ValueError('Use https://OWNER.github.io/REPOSITORY/ (no custom domain/query/fragment)')
 return 'https://'+u.netloc+(u.path or '/')
def hash_file(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ensure_safe(doc,map_page=False):
 for x in doc.xpath('//*'):
  tag=x.tag.lower() if isinstance(x.tag,str) else ''
  if tag in ('iframe','object','embed','base','svg','math'):raise ValueError('Unexpected active element '+tag)
  if tag=='script' and (x.get('src') not in ({'/app.js','/geography.js','/vendor/leaflet/leaflet.js'} if map_page else {'/app.js'}) or (x.text or '').strip()):raise ValueError('Unexpected script')
  for k,v in x.attrib.items():
   if k.lower().startswith('on') or k.lower() in ('srcdoc','style'):raise ValueError('Unexpected active attribute '+k)
   if k.lower() in ('href','src','action','formaction') and re.match(r'\s*(javascript|vbscript|data):',v,re.I):raise ValueError('Unexpected URI scheme '+v)
def root_href(s,prefix):
 if s.startswith('//'):raise ValueError('Protocol-relative URL: '+s)
 return prefix+s.lstrip('/') if s.startswith('/') else s
def record_hash(r):return hashlib.sha256(json.dumps(r,ensure_ascii=False,sort_keys=True).encode()).hexdigest()
def canonical_path(rel):
 return '' if rel=='index.html' else rel
def build(url,sha,strict):
 url=site_url(url);prefix=urlsplit(url).path;counter=goatcounter_url()
 # dist is generated; avoid stale asset/HTML retention.
 if DIST.exists():shutil.rmtree(DIST)
 DIST.mkdir()
 for p in (ROOT/'assets').iterdir():
  if p.is_file():shutil.copyfile(p,DIST/p.name)
  elif p.name=='vendor':shutil.copytree(p,DIST/p.name)
 subprocess.run([sys.executable,'build.py'],cwd=ROOT,check=True,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','PYTHONUTF8':'1'})
 rows=extract(DIST);baseline=json.loads((ROOT/'baseline/records.json').read_text(encoding='utf-8'))
 counts=validate(rows,baseline,{k:v['original_sha256'] for k,v in baseline.items()})
 if strict:
  # Missing IDs were already rejected by validate(); later additions are allowed, but no existing record may change.
  for r in rows:
   b=baseline.get(r['id'])
   if b is None:print('added since migration:',r['id']);continue
   for k in ('fixed_path','description','source'):
    if r[k] not in expected_values(r['id'],k,b[k]):raise ValueError(f'migration: {r["id"]} {k} differs')
 print('validated records:',dict(counts),len(rows))
 if any(p.is_file() and p.suffix.lower()=='.csv' for p in DIST.rglob('*')):raise ValueError('CSV files must not be published')
 # Adapt only local navigational references/metadata; do not rewrite quoted content.
 htmlfiles=sorted(DIST.rglob('*.html'))
 for p in htmlfiles:
  doc=html.parse(str(p),html.HTMLParser(encoding='utf-8')).getroot()
  rel=p.relative_to(DIST).as_posix()
  ensure_safe(doc,rel=='map.html')
  head=doc.xpath('./head')[0]
  if head.xpath('./link[@rel="icon"]/@href')!=['/favicon.ico','/favicon-32.png'] or head.xpath('./link[@rel="apple-touch-icon"]/@href')!=['/apple-touch-icon.png'] or doc.xpath('//a[@class="brand"]/img[@class="emblem"]/@src')!=['/icon-192.png']:
   raise ValueError('Missing shared header/favicon assets: '+rel)
  policy=POLICY.format(goatcounter=counter)
  if rel=='map.html':policy=policy.replace("img-src 'self' data:;","img-src 'self' data: https://tile.openstreetmap.org;")
  head.insert(1,html.Element('meta',{'http-equiv':'Content-Security-Policy','content':policy}))
  head.append(html.Element('script',{'src':'/count.js','data-goatcounter':counter,'async':'async'}))
  for node in doc.xpath('//*[@href or @src or @action]'):
   for attr in ('href','src','action'):
    val=node.get(attr)
    if val:node.set(attr,root_href(val,prefix))
  head.append(html.Element('link',rel='canonical',href=url+canonical_path(rel)))
  desc=head.xpath('./meta[@name="description"]')
  heading=doc.xpath('//main//h1')
  if desc and heading:
   desc[0].set('content',' '.join(heading[0].text_content().split())+'｜中国・朝鮮史料対照年表（168～280年）')
  footer=doc.xpath('//footer')
  if footer:
   p0=html.Element('p',{'class':'canonical-site'});a=html.Element('a',href=url);a.text='正規URL：'+url;p0.append(a);footer[0].append(p0)
  p.write_text('<!doctype html>\n'+html.tostring(doc,encoding='unicode',method='html')+'\n',encoding='utf-8',newline='\n')
 index=DIST/'search-index.json'
 data=json.loads(index.read_text(encoding='utf-8'))
 for row in data:
  if not row['url'].startswith('/') or row['url'].startswith('//'):raise ValueError('Unexpected search URL')
  row['url']=root_href(row['url'],prefix)
 index.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8',newline='\n')
 ns='http://www.sitemaps.org/schemas/sitemap/0.9'
 sitemap=etree.Element('{'+ns+'}urlset',nsmap={None:ns})
 for p in htmlfiles:
  z=etree.SubElement(sitemap,'{'+ns+'}url');etree.SubElement(z,'{'+ns+'}loc').text=url+canonical_path(p.relative_to(DIST).as_posix())
 etree.ElementTree(sitemap).write(str(DIST/'sitemap.xml'),encoding='utf-8',xml_declaration=True,pretty_print=True)
 # Validate all internal resource and fragment references, including the client-side index.
 ids={}
 for p in htmlfiles:
  root=html.parse(str(p),html.HTMLParser(encoding='utf-8'))
  ids[p.relative_to(DIST).as_posix()]=set(root.xpath('//*[@id]/@id'))
 def check(h,current):
  if urlsplit(h).path.lower().endswith('.csv'):raise ValueError('CSV links must not be published: '+h)
  if h.startswith(('http:','https:','mailto:','tel:')):return
  u=urlsplit(h)
  if u.scheme or u.netloc:raise ValueError('unknown URI '+h)
  if u.path:
   if not u.path.startswith(prefix):raise ValueError('base path escape: '+h)
   rel=unquote(u.path[len(prefix):]) or 'index.html'
  else:rel=current
  if not (DIST/rel).is_file():raise ValueError('broken target '+h)
  if u.fragment and unquote(u.fragment) not in ids.get(rel,set()):raise ValueError('broken fragment '+h)
 for p in htmlfiles:
  current=p.relative_to(DIST).as_posix();root=html.parse(str(p))
  for h in root.xpath('//@href|//@src|//@action'):
   if h:check(h,current)
 for row in data:check(row['url'],'search.html')
 geo=json.loads((DIST/'geography-data.json').read_text(encoding='utf8'))
 if {r['id'] for r in geo['articles']}!={r['id'] for r in rows}:raise ValueError('geography article IDs differ')
 for row in geo['articles']:
  row['url']=root_href(row['url'],prefix);check(row['url'],'map.html')
 (DIST/'geography-data.json').write_text(json.dumps(geo,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf8',newline='\n')
 # All files except the manifest itself; compare its bytes separately during deployment checks.
 files={p.relative_to(DIST).as_posix():hash_file(p) for p in sorted(DIST.rglob('*')) if p.is_file()}
 manifest={'schema':1,'commit_sha':sha,'site_url':url,'files':files,'record_count':len(rows),'counts':dict(counts),'records':{r['id']:{'original_sha256':r['original_sha256'],'content_sha256':record_hash(r),'review_sha256':record_hash({**r,'related_urls':re.sub(r'(/person/[^"#]+)#event-\d+',r'\1',r['related_urls'])})} for r in rows}}
 (DIST/'integrity.json').write_text(json.dumps(manifest,ensure_ascii=False,sort_keys=True,indent=2)+'\n',encoding='utf-8',newline='\n')
 print(f'{len(htmlfiles)} HTML pages; {len(data)} search entries; {len(files)} file digests; all local links valid.')
if __name__=='__main__':
 arg=argparse.ArgumentParser();arg.add_argument('--site-url',required=True);arg.add_argument('--release-sha',default='local-preview');arg.add_argument('--strict-baseline',action='store_true');a=arg.parse_args()
 build(a.site_url,a.release_sha,a.strict_baseline)
