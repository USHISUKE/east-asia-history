"""List record differences before a release. A removal stops the release unless the owner approved exactly those IDs."""
import argparse,json,re
from pathlib import Path
def compare(new,old):
 a=old['records'];b=new['records']
 # review_sha256 ignores event numbers on person pages, which shift when another record is added. Older releases lack it.
 def differs(x,y):
  key='review_sha256' if 'review_sha256' in x and 'review_sha256' in y else 'content_sha256'
  return x[key]!=y[key]
 return dict(added=sorted(b.keys()-a.keys()),changed=sorted(i for i in a.keys()&b.keys() if differs(a[i],b[i])),removed=sorted(a.keys()-b.keys()))
def removal_error(removed,approved):
 """Return why the release must stop, or None. The approval must match exactly, so it cannot cover another removal."""
 approved=[i for i in re.split(r'[\s,、，]+',approved) if i]
 if sorted(set(approved))==removed:return None
 if not approved:return '削除を検出したため停止した。'
 return f'削除された記事と、認めた記事IDが一致しないため停止した。認めたID: {"、".join(sorted(set(approved)))}'
def main():
 p=argparse.ArgumentParser();p.add_argument('new');p.add_argument('old',nargs='?');p.add_argument('--approve-removals',default='');a=p.parse_args()
 new=json.loads(Path(a.new).read_text(encoding='utf-8'))
 old=json.loads(Path(a.old).read_text(encoding='utf-8')) if a.old else {'records':{}}
 d=compare(new,old)
 print('## 公開前の差分（直近配信成功版との比較）')
 print(f'総数: {new["record_count"]}／追加 {len(d["added"])}／変更 {len(d["changed"])}／削除 {len(d["removed"])}')
 for title,key in [('追加','added'),('変更','changed'),('削除','removed')]:
  print(f'- {title}: '+('、'.join(d[key]) if d[key] else 'なし'))
 error=removal_error(d['removed'],a.approve_removals)
 if error:
  print('\n### 公開を停止した\n'+error)
  if d['removed']:print(f'\n意図した削除であれば、所有者がActionsの「Publish Pages」で「Run workflow」を開き、「削除を認める記事ID」に次を入力して実行する。意図しない削除であれば実行しない。\n\n`{" ".join(d["removed"])}`')
  raise SystemExit(1)
 if d['removed']:print('\n所有者が入力した記事IDと、削除された記事が一致した。')
if __name__=='__main__':main()
