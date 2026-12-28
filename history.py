"""Update history shown to readers. The text is history.md; see docs/記事の追加と修正.md for how to write it."""
import re
from datetime import date
from html import escape
from pathlib import Path
PATH=Path(__file__).resolve().parent/'history.md'
def inline(text):
 """Escape the text and turn [label](/page.html) into a link. Broken page links are rejected by tools/build_pages.py."""
 out='';at=0
 for m in re.finditer(r'\[([^\[\]]+)\]\(([^()\s]+)\)',text):
  if not re.match(r'/(?!/)|https://',m[2]):raise ValueError('history.md: リンクは / か https:// で始める: '+m[2])
  out+=escape(text[at:m.start()],quote=False)+f'<a href="{escape(m[2])}">{escape(m[1],quote=False)}</a>';at=m.end()
 rest=text[at:]
 if '](' in out+rest:raise ValueError('history.md: リンクの書き方が正しくない: '+text[:60])
 return out+escape(rest,quote=False)
def parse(text):
 """Entries from the newest: (date, title, [(kind, text)])."""
 entries=[]
 for n,line in enumerate(text.splitlines(),1):
  def stop(message):raise ValueError(f'history.md {n}行目: {message}')
  line=line.strip()
  if not line:continue
  if line.startswith('#'):
   m=re.fullmatch(r'## (\d{4})-(\d{2})-(\d{2})｜(\S.*)',line)
   if not m:stop('見出しは「## 2026-12-28｜題」の形で書く')
   try:day=date(int(m[1]),int(m[2]),int(m[3]))
   except ValueError:stop('日付が正しくない')
   if entries and day>entries[-1][0]:stop('新しい日付を上に書く')
   if any((day,m[4])==e[:2] for e in entries):stop('同じ日付と題の項目がある')
   if entries and not entries[-1][2]:stop('前の項目に本文がない')
   entries.append((day,m[4],[]))
  elif not entries:stop('最初に見出しを書く')
  elif re.search(r'</?[a-zA-Z]|\ufffd',line):stop('HTMLのタグや文字化けした文字は使えない')
  elif line.startswith('-'):
   if not line.startswith('- ') or not line[2:].strip():stop('箇条書きは「- 」の後に文を書く')
   entries[-1][2].append(('li',line[2:].strip()))
  else:entries[-1][2].append(('p',line))
 if not entries or not entries[-1][2]:raise ValueError('history.md: 本文のない項目がある')
 return entries
def render(text=None):
 out='<h1>更新履歴</h1>'
 for day,title,body in parse(PATH.read_text(encoding='utf-8') if text is None else text):
  out+=f'<section class="panel"><h2>{day.year}年{day.month}月{day.day}日｜{escape(title,quote=False)}</h2>'
  for i,(kind,line) in enumerate(body):
   first=kind=='li' and (i==0 or body[i-1][0]!='li');last=kind=='li' and (i==len(body)-1 or body[i+1][0]!='li')
   out+=('<ul>' if first else '')+f'<{kind}>{inline(line)}</{kind}>'+('</ul>' if last else '')
  out+='</section>'
 return out
