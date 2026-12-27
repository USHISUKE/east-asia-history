"""Verify served files against a locally rebuilt, trusted manifest. Never trust the served manifest."""
import argparse, hashlib, json, re, time
from pathlib import Path
from urllib.parse import urlsplit, quote
from urllib.request import Request,urlopen,HTTPRedirectHandler,build_opener
from concurrent.futures import ThreadPoolExecutor
class NoRedirect(HTTPRedirectHandler):
 def redirect_request(self,*args,**kwargs):return None

def verify(manifest_path,url=None,retries=3):
 raw=Path(manifest_path).read_bytes(); m=json.loads(raw)
 base=(url or m['site_url']).rstrip('/')+'/'
 if urlsplit(base).scheme not in ('http','https'):raise ValueError('invalid verify URL')
 hashes=dict(m['files']);hashes['integrity.json']=hashlib.sha256(raw).hexdigest()
 def item(pair):
  path,expected=pair
  if not re.fullmatch(r'[A-Za-z0-9._/-]+',path) or '..' in path.split('/') or path.startswith('/'):return path,'unsafe name'
  if not re.fullmatch('[0-9a-f]{64}',expected):return path,'invalid hash'
  address=base+quote('' if path=='index.html' else path,safe='/')+'?integrity='+expected[:16]
  err=''
  for n in range(retries):
   try:
    req=Request(address,headers={'Cache-Control':'no-cache','Accept-Encoding':'identity','User-Agent':'EAsia-Integrity-Check'})
    with build_opener(NoRedirect).open(req,timeout=20) as r:actual=hashlib.sha256(r.read()).hexdigest()
    if actual==expected:return path,None
    err='SHA256 mismatch'
   except Exception as e:err=str(e)
   if n+1<retries:time.sleep(2*(n+1))
  return path,err
 with ThreadPoolExecutor(max_workers=8) as ex:
  failures=[(path,e) for path,e in ex.map(item,hashes.items()) if e]
 for path,e in failures:print(f'FAIL {path}: {e}')
 print(f'{len(hashes)-len(failures)}/{len(hashes)} matched; commit {m["commit_sha"]}')
 if failures:raise SystemExit(1)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--manifest',required=True);p.add_argument('--url');p.add_argument('--retries',type=int,default=3);a=p.parse_args();verify(a.manifest,a.url,a.retries)
