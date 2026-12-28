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
# Corrections: the recorded data, then behaviour on a small article.
from lxml import html
import record_edits
from record import convert,inspect,next_id
for e in record_edits.load():
 if record_edits.problems(e):raise ValueError(f"record_edits.json {e.get('id')}: {record_edits.problems(e)}")
page='<main><article id="T1"><h4>高句麗｜巻16 試験</h4><p class="translation">甲を討ち、乙を討った。<a href="/x">丙</a></p><p class="note">注</p><div class="original">原文：甲乙</div></article></main>'
edit=dict(id='T1',field='translation',before='甲を討ち',after='甲を攻め',reason='試験')
doc=html.fromstring(page);record_edits.apply_edits(doc,[edit])
if doc.xpath('string(//p[@class="translation"])')!='甲を攻め、乙を討った。丙':raise AssertionError('correction not applied')
if record_edits.expected_values('T1','description','甲を討ち、乙',[edit])!={'甲を攻め、乙'} or record_edits.expected_values('T2','description','甲を討ち',[edit])!={'甲を討ち'}:raise AssertionError('expected value')
for label,change in [('ambiguous wording',{'before':'討'}),('absent wording',{'before':'丁'}),('wording across a link',{'before':'。丙'}),('original text',{'field':'original','before':'甲乙','after':'甲丁'}),('unknown record',{'id':'T9'}),('no reason',{'reason':''}),('heading that is also the source',{'field':'title','before':'麗｜巻'})]:
 try:record_edits.apply_edits(html.fromstring(page),[{**edit,**change}])
 except ValueError:print('PASS reject correction:',label);continue
 raise AssertionError('did not reject correction: '+label)
if convert({'作業':'追加','ID':'C900','年':'２４６年','地域':'倭'})[1]['year']!=246:raise AssertionError('draft year')
ids=set(base)|{r['id'] for r in json.loads(PATH.read_text(encoding='utf-8'))}
for where in [('annual','china',246),('annual','peoples',170),('annual','gog',246),('undated','china',None),('korean-supp','silla',None),('supp-other','gog',None)]:
 if next_id(*where) in ids:raise AssertionError('used ID suggested')
print('PASS drafts, unused IDs')
# Update history: the file itself, then malformed examples.
import history
history.render();ok='## 2026-12-28｜題\n- 甲[乙](/map.html)丙 & 丁\n'
if history.render(ok)!='<h1>更新履歴</h1><section class="panel"><h2>2026年12月28日｜題</h2><ul><li>甲<a href="/map.html">乙</a>丙 &amp; 丁</li></ul></section>':raise AssertionError('history rendering')
for label,text in [('later date below',ok+'## 2026-12-29｜題二\n- 甲\n'),('impossible date',ok.replace('12-28','13-28')),('duplicate entry',ok+ok),('no text','## 2026-12-28｜題\n'),('HTML',ok+'- <b>甲</b>\n'),('unsafe link',ok.replace('/map.html','javascript:x')),('broken link syntax',ok+'- [甲](/a b)\n'),('no heading','- 甲\n')]:
 try:history.render(text)
 except ValueError:print('PASS reject history:',label);continue
 raise AssertionError('did not reject history: '+label)
