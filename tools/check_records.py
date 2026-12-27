"""Test negative cases without modifying production files."""
import copy,json,subprocess
from records import ROOT,validate
from release_summary import compare,removal_error
from new_records import check,PATH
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
# Additions are accepted; the migrated records stay required.
extra=copy.deepcopy(rows[0]);extra['id']='TEST-ADDED';validate(rows+[extra],base);print('PASS accept added record')
# A removal needs the owner's approval of exactly the removed IDs.
entry=lambda ids:{'records':{i:{'content_sha256':i} for i in ids}}
removed=compare(entry('A'),entry('ABC'))['removed']
for approved,stops in [('',True),('B',True),('B C D',True),('B C',False),('C,B',False)]:
 if bool(removal_error(removed,approved))!=stops:raise AssertionError('removal approval '+repr(approved))
if removal_error([],'') or not removal_error([],'B'):raise AssertionError('removal approval without removal')
print('PASS removal approval must match exactly')
# New-record data: the file itself, then malformed examples.
for r in json.loads(PATH.read_text(encoding='utf-8')):check(r)
good=dict(id='K-GOG-200-01',place='annual',region='gog',year=200,date='A',title='t',source='s',url='https://example.org/',original='o',translation='j',type='x');check(good)
for label,change in [('missing translation',{'translation':''}),('year out of range',{'year':281}),('ID/region mismatch',{'region':'silla'}),('ID/year mismatch',{'year':201}),('unknown field',{'memo':'x'}),('non-https URL',{'url':'http://example.org/'}),('undated without span',{'id':'U900','place':'undated'})]:
 try:check({**good,**change})
 except ValueError:print('PASS reject new record:',label);continue
 raise AssertionError('did not reject new record: '+label)
