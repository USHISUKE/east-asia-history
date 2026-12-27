"""Test negative cases without modifying production files."""
import copy,json,subprocess
from records import ROOT,validate
rows=json.loads((ROOT/'baseline/records-preview.json').read_text(encoding='utf-8'))
# CSV authoring files must stay out of the public Git repository, not just dist.
if (ROOT/'.git').exists():
 tracked=subprocess.check_output(['git','ls-files','-z'],cwd=ROOT).decode().split('\x00')
 if any(name.lower().endswith('.csv') for name in tracked):raise ValueError('Tracked CSV files must not be in the public repository')
base=json.loads((ROOT/'baseline/records.json').read_text(encoding='utf-8'))
def reject(label,edit):
 data=copy.deepcopy(rows);edit(data)
 try:validate(data,base)
 except ValueError as e:print('PASS reject',label,str(e)[:100]);return
 raise AssertionError('did not reject '+label)
print('PASS baseline',dict(validate(rows,base)))
reject('duplicate ID',lambda x:x.append(copy.deepcopy(x[0])))
reject('missing source',lambda x:x[0].update(source=''))
reject('tag injection',lambda x:x[0].update(description='<script>alert(1)</script>'))
reject('removed record',lambda x:x.pop())
reject('out-of-range year',lambda x:next(r for r in x if r['collection']=='annual').update(year='281'))
reject('invalid certainty',lambda x:x[0].update(certainty='X'))
reject('invalid region',lambda x:x[0].update(region='other'))
reject('encoding replacement',lambda x:x[0].update(description='\ufffd'))
reject('raw mutation',lambda x:x[0].update(original_text='changed'))
