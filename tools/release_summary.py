import json,sys
from pathlib import Path
new=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
old=json.loads(Path(sys.argv[2]).read_text(encoding='utf-8')) if len(sys.argv)>2 else {'records':{}}
a=old['records'];b=new['records']
added=sorted(b.keys()-a.keys());removed=sorted(a.keys()-b.keys())
changed=sorted(i for i in a.keys()&b.keys() if a[i]['content_sha256']!=b[i]['content_sha256'])
print('## 公開前の差分（直近配信成功版との比較）')
print(f'総数: {new["record_count"]}／追加 {len(added)}／変更 {len(changed)}／削除 {len(removed)}')
for title,items in [('追加',added),('変更',changed),('削除',removed)]:
 print(f'- {title}: '+('、'.join(items) if items else 'なし'))
if removed:raise SystemExit('削除が検出されたため停止。削除理由・ID移行方針・所有者承認を確認すること。')
