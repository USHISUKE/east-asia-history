"""Corrections to records after the migration (record_edits.json).
Each correction names the exact wording to replace. The original Chinese text cannot be edited here."""
import json
from pathlib import Path
from urllib.parse import unquote
PATH=Path(__file__).resolve().parent/'record_edits.json'
KEYS={'id','field','before','after','reason'}
# field -> (label, column of baseline/records-preview.json)
FIELDS={
 'title':('見出し','title'),
 'source':('出典','source'),
 'url':('出典URL','source_url'),
 'translation':('内容訳','description'),
 'note':('注記','note'),
 'span':('年代の説明','date_text')}
def places(a,field):
 """Elements of an article that hold a field, chosen as in tools/records.py and indexes.source."""
 heading=(a.xpath('./h4|./h3') or a.xpath('./p[1]'))[:1]
 if field=='title':return heading
 if field=='source':return [p for p in a.xpath('./p[@class="source"]') if not p.text_content().strip().startswith(('関連史料','校勘','照合：'))][:1] or heading
 if field=='url':return (a.xpath('./p[@class="source"]/a[starts-with(@href,"http")]') or a.xpath('./h4//a[starts-with(@href,"http")]') or a.xpath('.//a[starts-with(@href,"http")]'))[:1]
 return a.xpath({'translation':'./p[contains(concat(" ",normalize-space(@class)," ")," translation ")]','note':'./p[@class="note"]|./details[contains(@class,"date-detail")]','span':'./p[@class="span"]'}[field])
def load():return json.loads(PATH.read_text(encoding='utf-8'))
def problems(e):
 if set(e)!=KEYS:return ['欄は id・field・before・after・reason の5つ']
 if not all(isinstance(v,str) for v in e.values()):return ['すべて文字列で書く']
 found=[]
 if e['field'] not in FIELDS:found.append('修正できる欄は '+'・'.join(v[0] for v in FIELDS.values())+'（漢文原文は修正できない）')
 if not e['before'].strip():found.append('直す前の文言がない')
 if not e['after'].strip():found.append('直した後の文言がない')
 if e['before']==e['after']:found.append('直す前と直した後が同じ')
 if not e['reason'].strip():found.append('理由と根拠がない')
 if e['field']=='url' and not e['after'].startswith('https://'):found.append('出典URLはhttps://で始める')
 return found
def apply_edits(doc,edits=None):
 edits=load() if edits is None else edits
 for e in edits:
  def stop(message):raise ValueError(f"record_edits.json {e.get('id','(IDなし)')}: {message}")
  found=problems(e)
  if found:stop('／'.join(found))
  article=doc.xpath('//article[@id=$i][.//*[@class="original"]]',i=e['id'])
  if len(article)!=1:stop('記事が見つからない')
  article=article[0];raw=[x.text_content() for x in article.xpath('.//*[@class="original"]')]
  if e['field']=='title' and '｜' in e['before'] and places(article,'source')==places(article,'title'):stop('見出しが出典を兼ねる記事なので、「｜」の前と後を分けて書く')
  spots=[]
  if e['field']=='url':
   spots=[(a,'href') for a in places(article,'url') if unquote(a.get('href'))==unquote(e['before'])]
  else:
   for top in places(article,e['field']):
    for node in top.iter():
     if not isinstance(node.tag,str):continue
     spots+=[(node,k) for k in ('text','tail') if not (k=='tail' and node is top) for _ in range((getattr(node,k) or '').count(e['before']))]
  if len(spots)!=1:stop(f'直す前の文言が{len(spots)}か所で見つかった。1か所だけに一致し、リンクや太字の境目をまたがない文言で書く')
  node,k=spots[0]
  if k=='href':node.set('href',e['after'])
  else:setattr(node,k,getattr(node,k).replace(e['before'],e['after']))
  if [x.text_content() for x in article.xpath('.//*[@class="original"]')]!=raw:stop('漢文原文が変わる')
 return len(edits)
def expected_values(record_id,column,value,edits=None):
 """The migrated value with the recorded corrections applied: anything else is an unintended change.
 A corrected heading changes the source only where the source is written in the heading, so both are accepted."""
 values={value}
 for e in load() if edits is None else edits:
  if e['id']!=record_id:continue
  changed={v.replace(e['before'],e['after']) for v in values}
  if FIELDS[e['field']][1]==column:values=changed
  elif column=='source' and e['field']=='title':values|=changed
 return values
