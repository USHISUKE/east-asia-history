"""Back up the repository history and the published site outside GitHub, and prove a backup can be restored.

create: python tools/backup.py create --out FOLDER [--private FOLDER]
check:  python tools/backup.py check FOLDER/YYYYMMDD-HHMMSS
"""
import argparse,hashlib,json,re,shutil,subprocess,sys,tempfile,zipfile
from datetime import datetime
from pathlib import Path
from urllib.request import Request,urlopen
ROOT=Path(__file__).resolve().parents[1]
SITE='https://ushisuke.github.io/east-asia-history/'
# Never copied, even into the private archive: credentials belong in a password manager.
SECRET=re.compile(r'recovery|\.env(\..*)?$|\.(pem|key|pfx|p12)$|^id_(rsa|ed25519)|credential|secret|token',re.I)
def run(*args,cwd=None):
 r=subprocess.run([str(a) for a in args],cwd=cwd,capture_output=True,encoding='utf-8',errors='replace')
 if r.returncode:raise SystemExit(f'失敗: {" ".join(str(a) for a in args[:4])}\n{r.stdout[-800:]}{r.stderr[-800:]}')
 return r.stdout.strip()
def sha(path):
 h=hashlib.sha256()
 with open(path,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''):h.update(b)
 return h.hexdigest()
def build(source,commit,site,work):
 """Rebuild one released version from a repository or bundle; return its dist folder."""
 run('git','clone','-q','--no-checkout',source,work)
 run('git','checkout','-q','--detach',commit,cwd=work)
 run(sys.executable,'-X','utf8','tools/build_pages.py','--site-url',site,'--release-sha',commit,cwd=work)
 return Path(work)/'dist'
def archive(files,base,target):
 with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as z:
  for p in sorted(files):z.write(p,p.relative_to(base).as_posix())
def private_files(base,skip):
 kept,left=[],[]
 for p in sorted(base.rglob('*')):
  if p.is_symlink() or not p.is_file() or any(p.is_relative_to(s) for s in skip):continue
  (left if any(SECRET.search(x) for x in p.relative_to(base).parts) else kept).append(p)
 return kept,left
def create(out,private,site):
 out=out.resolve()
 if out.is_relative_to(ROOT):raise SystemExit('保存先はリポジトリの外を指定してください')
 run('git','fetch','-q','origin',cwd=ROOT)
 with urlopen(Request(site+'integrity.json',headers={'Cache-Control':'no-cache','User-Agent':'EAsia-Backup'}),timeout=30) as r:live=r.read()
 commit=json.loads(live)['commit_sha']
 if not re.fullmatch('[0-9a-f]{40}',commit):raise SystemExit('公開中の版の番号が不正です')
 run('git','merge-base','--is-ancestor',commit,'origin/main',cwd=ROOT)
 stamp=datetime.now().strftime('%Y%m%d-%H%M%S');folder=out/stamp;folder.mkdir(parents=True)
 with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
  # GitHub branches keep their names; branches that exist only on this computer go under local/.
  bare=Path(t)/'all.git';run('git','init','-q','--bare',bare)
  run('git','fetch','-q',ROOT,'refs/remotes/origin/*:refs/heads/*','^refs/remotes/origin/HEAD','refs/tags/*:refs/tags/*',cwd=bare)
  run('git','fetch','-q',ROOT,'refs/heads/*:refs/heads/local/*',cwd=bare)
  run('git','symbolic-ref','HEAD','refs/heads/main',cwd=bare)
  run('git','bundle','create',folder/'repository.bundle','--all','HEAD',cwd=bare)
  dist=build(ROOT,commit,site,Path(t)/'site')
  if (dist/'integrity.json').read_bytes()!=live:raise SystemExit('再生成した版が公開中のintegrity.jsonと一致しません')
  print(run(sys.executable,'-X','utf8',ROOT/'tools/verify_release.py','--manifest',dist/'integrity.json'))
  archive([p for p in dist.rglob('*') if p.is_file()],dist,folder/'published-site.zip');shutil.copy(dist/'integrity.json',folder)
 (folder/'backup.json').write_text(json.dumps({'created':stamp,'site_url':site,'published_commit':commit,'main_commit':run('git','rev-parse','origin/main',cwd=ROOT)},indent=1)+'\n',encoding='utf-8')
 if private:
  base=private.resolve();kept,left=private_files(base,{ROOT,out,base/'.claude'})
  archive(kept,base,folder/'private-files.zip');print(f'非公開資料: {len(kept)}ファイル。含めなかったもの: {", ".join(p.name for p in left) or "なし"}')
 files=[p for p in sorted(folder.iterdir())]
 (folder/'SHA256SUMS.txt').write_text(''.join(f'{sha(p)}  {p.name}\n' for p in files),encoding='utf-8')
 print(f'保存しました: {folder}');return folder
def check(folder):
 """Use only the files in the backup: hashes, archives, then a full rebuild from the bundle."""
 folder=folder.resolve();sums=dict(reversed(l.split('  ',1)) for l in (folder/'SHA256SUMS.txt').read_text(encoding='utf-8').splitlines())
 if not {'repository.bundle','published-site.zip','integrity.json','backup.json'}<=set(sums):raise SystemExit('バックアップのファイルが足りません')
 for name,expected in sums.items():
  if not (folder/name).is_file() or sha(folder/name)!=expected:raise SystemExit(f'壊れているか、書き換えられています: {name}')
 info=json.loads((folder/'backup.json').read_text(encoding='utf-8'));saved=(folder/'integrity.json').read_bytes();m=json.loads(saved)
 with zipfile.ZipFile(folder/'published-site.zip') as z:
  names=set(z.namelist())
  if names!=set(m['files'])|{'integrity.json'}:raise SystemExit('公開ファイルのZIPに過不足があります')
  if any(hashlib.sha256(z.read(n)).hexdigest()!=h for n,h in m['files'].items()):raise SystemExit('公開ファイルのZIPの中身が一致しません')
 if (folder/'private-files.zip').exists():
  with zipfile.ZipFile(folder/'private-files.zip') as z:
   if z.testzip():raise SystemExit('非公開資料のZIPが壊れています')
 with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
  dist=build(folder/'repository.bundle',info['published_commit'],info['site_url'],Path(t)/'restored')
  if (dist/'integrity.json').read_bytes()!=saved:raise SystemExit('履歴から再生成した版が、保存した公開版と一致しません')
  head=run('git','rev-parse','origin/main',cwd=dist.parent)
 if head!=info['main_commit']:raise SystemExit('履歴のmainが記録と一致しません')
 print(f'復元できます: 公開版 {info["published_commit"][:7]}、記事 {m["record_count"]}件、公開ファイル {len(names)}件')
if __name__=='__main__':
 for s in (sys.stdout,sys.stderr):s.reconfigure(encoding='utf-8',errors='replace')
 a=argparse.ArgumentParser();q=a.add_subparsers(dest='command',required=True)
 c=q.add_parser('create');c.add_argument('--out',type=Path,required=True);c.add_argument('--private',type=Path);c.add_argument('--site-url',default=SITE)
 c=q.add_parser('check');c.add_argument('folder',type=Path);x=a.parse_args()
 if x.command=='create':check(create(x.out,x.private,x.site_url))
 else:check(x.folder)
