from pathlib import Path
from collections import Counter
from lxml import html, etree
from copy import deepcopy
from html import escape
import json, re, shutil
from urllib.parse import urlsplit
from collections import defaultdict
from additions import augment, P, U, K, C
from chronology import calendar_panel, calendar_rows, decorate_articles, CALENDAR_PAGE
from photo_audit import apply_photo_audit, PHOTO_HISTORY
from biography_audit import apply_biography_audit, HISTORY as BIO_HISTORY
from shirai_audit import apply_shirai
from goguryeo_stele import apply_stele
from new_records import apply_new_records
from record_edits import apply_edits
from indexes import add_person_links, build_indexes
from people_full import catalog
from geography import create_data, attach, records_from_doc, search_entries
ROOT=Path(__file__).resolve().parent
DIST=ROOT/'dist'; DIST.mkdir(exist_ok=True)
# Remove stale generated HTML; preserve assets.
for f in DIST.rglob('*.html'):f.unlink()
# Preserve the full saved v2 source as the canonical project input.
src=ROOT/'source.html'
doc=html.parse(str(src),html.HTMLParser(encoding='utf-8'))
main=doc.xpath('//main')[0]
original_counter=lambda d:Counter(x.text_content() for x in d.xpath('//*[contains(concat(" ",normalize-space(@class)," ")," original ")]'))
historical_originals=original_counter(doc)
assert sum(historical_originals.values())==313
augment(doc)
photo_results=apply_photo_audit(doc)
print(json.dumps(photo_results,ensure_ascii=False))
print(json.dumps(apply_biography_audit(doc),ensure_ascii=False))
shirai_results=apply_shirai(doc)
print(json.dumps(shirai_results,ensure_ascii=False))
apply_stele(doc)
apply_new_records(doc)
TITLE='中国・朝鮮史料対照年表 後漢から西晋の統一まで（168～280年）'
# Retain original historic record text exactly; neutral wording only in editorial prose.
repls={
'今回の確認範囲':'確認範囲','前版の確認範囲':'確認範囲','今回確認した範囲':'確認した範囲','今回追加':'',
'前回の朝鮮側史料集':'朝鮮側史料集','前版の三国史記収録件数':'180～280年の基礎調査収録件数',
'前版で収録した対象年':'180～280年の基礎調査対象年','前版で当該国':'当該国','前版の収録範囲':'原史料の収録範囲',
'今回の180～280年':'180～280年','今回の紀年':'本年表の紀年','今回の原文':'本年表の原文',
'旧版の234～235年候補':'234～235年候補','改訂注：':'注記：','改訂版の検証結果・追加調査範囲':'検証結果・追加調査範囲',
'改訂範囲・調査監査':'調査範囲・調査監査',
'日本語は内容訳であり、逐語訳ではない。':'各記事の日本語本文は内容訳であり、逐語訳ではない。「漢文原文を読む」から採録した漢文原文を確認できる。',
'旧版の検証記録：前版の三国史記年次記事188単位・補遺9単位、中国側91単位を全て保持。本文の内容・訳・出典は変更せず、国別の配置と照合メモのみ追加した。前版の史料調査範囲・異文等の未検証事項は引き継ぐ。':'180～280年の基礎調査では三国史記年次記事188単位・補遺9単位、中国側91単位を収録。原文・訳・出典は維持。異文等の未検証事項は調査監査を参照。',
'旧版の漢文原文（中国91、三国史記197の収録単位）を全件保持。今回追加は中国側年次17、別掲7、新羅関連補助1。旧記事の訳は内容訳のまま。新規記事は関連箇所を選択採録し、対象外の前後記事を除外。':'180～280年の基礎調査は中国91、三国史記197の原文収録単位からなる。追加調査は更新履歴を参照。訳は内容訳。関連箇所を選択採録し、対象外の前後記事を除く。',
'西暦180～280年の101年をすべて表示する。西暦の右側は「中国側史料 → 高句麗 → 新羅 → 百済」の順。':'西暦168～280年の113年をすべて表示する。西暦の右側は「中国 → 高句麗 → 新羅 → 百済 → 周辺諸族・諸国」の順。',
'この年に配置できる中国側記事は確認範囲では未確認。':'この年の中国欄に配置できる記事は確認範囲では未確認。',
'四列対照年表':'五列対照年表','主な対照ポイント':'主な対照ポイント',
}
for el in doc.xpath('//body//*[not(ancestor-or-self::*[contains(concat(" ",normalize-space(@class)," ")," original ")]) and not(ancestor-or-self::script) and not(ancestor-or-self::style)]'):
    for attr in ['text','tail']:
        st=getattr(el,attr,None)
        if st:
            for a,b in repls.items():st=st.replace(a,b)
            st=st.replace('旧版の漢文原文（中国91、三国史記197の収録単位）を全件保持。は中国側年次17、別掲7、新羅関連補助1。旧記事の訳は内容訳のまま。新規記事は関連箇所を選択採録し、対象外の前後記事を除外。','180～280年の基礎史料（中国91、三国史記197の収録単位）を保持。内容訳を掲載し、関連箇所を選択採録する。追加調査の記録は更新履歴を参照。')
            setattr(el,attr,st)
for e in doc.xpath('//span[@class="kind" and not(normalize-space())]'):
    e.getparent().remove(e)
# Additional methodological guidance, separate from quoted source text.
doc.xpath('//*[@id="audit"]')[0].append(html.fragment_fromstring('<section class="panel"><h2>168～179年と周辺諸族・諸国の調査範囲</h2><p>三国史記巻2・16・23の阿達羅尼師今・新大王・肖古王の年次本文、巻29年表上を照合。故国川王即位条は補遺K-U01に全文を収録し179年から参照。巻32祭祀の異同も参照。</p><p>中国側追加は後漢書巻8孝霊帝紀・85東夷列伝・90烏桓鮮卑列伝、三国志巻1・19・30（烏丸・鮮卑・東夷）、晋書巻3・97・108の関連箇所。第五列は主題別索引であり、列名は史料の成立地を表さない。既収録の原文は単一箇所に維持し、第五列に索引・内容訳を置く。関連する地誌・年代幅は別掲。</p><p>全正史の全巻・全異本、魏書序紀や他の後世史料、金石文・考古資料の網羅的再探索は未了。周辺諸族・諸国の年次記事は確認できた関連箇所の選択採録であり、特に鮮卑の西方諸部・魏晋期の個別伝は追加調査余地がある。年表上の空欄は記事が存在しないという断定ではない。</p></section>'))
doc.xpath('//*[@id="sources"]')[0].append(html.fragment_fromstring('<section class="panel"><h2>周辺諸族・諸国の分類と検索</h2><p>烏丸（烏桓）、鮮卑、夫餘（扶余）、東沃沮、挹婁（肅慎との関係は史料の記述による）、濊、韓（馬韓・辰韓・弁韓）、倭人を主対象とする。高句麗は独立した列。韓を新羅・百済と一括で同一視せず、伯済国等との関係は注記する。中国側の記録に基づく周辺動向であり、当事者側史料と断定しない。</p><p>原典は各記事の書名・巻・紀伝・URLに明記。漢文原文は検索のために改変しない。表記揺れ検索はUnicode Unihan 15.1.0の繁簡字対応および日本の主要な新旧字体を用いる。意味の異なる文字が簡化で同形になる例や、未登録異体字による検索漏れがあり得る。字形を厳密に見たい場合は字形を区別する検索を選択する。</p><p><a href="https://www.unicode.org/reports/tr38/">Unicode Unihan Database (UAX #38)</a></p></section>'))

# Attribution and terms of the electronic texts and data used by the site.
doc.xpath('//*[@id="sources"]')[0].append(html.fragment_fromstring('<section class="panel" id="text-licenses"><h2>電子テキスト・データの利用条件</h2><ul><li><b>維基文庫（中国語版ウィキソース）</b>：漢文原文の多くは同サイトの本文を参照した。同サイトの文章は<a href="https://creativecommons.org/licenses/by-sa/4.0/deed.ja">CC BY-SA 4.0（表示・継承）</a>で提供されている。各記事に参照ページへのリンクを掲げ、関連箇所の抜粋、〔中略〕の表示、改行の整理を行った。</li><li><b>韓国国史編纂委員会（국사편찬위원회）韓国史データベース</b>：<a href="https://db.history.go.kr/">https://db.history.go.kr/</a>。金石文の判読文などを参照し、各記事に該当ページへのリンクを掲げた。利用条件は同委員会の<a href="https://www.history.go.kr/contents/contentsPage.do?groupId=000000000571&amp;menuId=000000000572&amp;pageId=000000000213">著作権方針</a>による。</li><li><b>Unicode Unihan Database</b>：検索用の異体字対応表は、同データベースの繁簡字対応に日本の新旧字体などを加えて改変したもの。Copyright © 1991-2026 Unicode, Inc. <a href="https://www.unicode.org/license.txt">Unicode License V3</a>による。</li><li><b>東洋文庫版『三国史記』</b>：金富軾撰、井上秀雄訳注『三国史記』1・2（東洋文庫372・425、平凡社）。翻訳の全文転載はせず、照合の結果を注記した。詳細は<a href="#photo-audit">照合結果</a>を参照。</li></ul><p>上記の資料に由来する部分を再利用するときは、それぞれの利用条件を確認してください。</p></section>'))
doc.xpath('//*[@id="sources"]')[0].append(html.fragment_fromstring('<section class="panel" id="analytics"><h2>アクセス計測について</h2><p>本サイトは、どのページが読まれているかを知るため、<a href="https://www.goatcounter.com/">GoatCounter</a>でアクセスを計測している。</p><ul><li><b>記録する情報</b>：閲覧したページ、閲覧日時、参照元のページ、ブラウザーとOSの種類、画面の大きさ、国・地域。</li><li><b>記録しない情報</b>：Cookieは使用しない。IPアドレスは国・地域の判定と重複の除外に一時的に使われ、保存されない。サイト内の検索欄に入力した言葉は送信しない。</li><li><b>計測を止める方法</b>：トップページのURLの末尾に<code>#toggle-goatcounter</code>を付けて開くと、そのブラウザーからの計測が止まる。同じURLをもう一度開くと再開する。</li></ul><p class="note">詳細は<a href="https://www.goatcounter.com/help/privacy">GoatCounterのプライバシーポリシー（英語）</a>を参照。</p></section>'))

# The Japanese body is already distinct from the collapsible original; omit repeated visual labels.
translation_prefix=re.compile(r'^\s*日本語(?:（内容訳）)?\s*[：:]\s*')
for para in doc.xpath('//article[@id]/p'):
    label=translation_prefix.match(para.text_content())
    if not label:continue
    before=para.text_content()
    # Existing sources place the label either in the text node or in a leading <b>.
    if translation_prefix.match(para.text or ''):
        para.text=translation_prefix.sub('',para.text,count=1)
    else:
        assert len(para) and para[0].tag=='b' and translation_prefix.fullmatch(para[0].text_content()),before
        para[0].drop_tree()
        para.text=(para.text or '').lstrip()
    assert para.text_content()==before[label.end():],before
    para.set('class',(para.get('class','')+' translation').strip())
# Every record with an original has exactly one Japanese translation, and no other article has one.
for a in doc.xpath('//article[@id]'):
    has_original=bool(a.xpath('.//*[@class="original"]'))
    assert len(a.xpath('./p[contains(concat(" ",normalize-space(@class)," ")," translation ")]'))==int(has_original),a.get('id')

apply_edits(doc)
def get(i):return doc.xpath('//*[@id=$i]',i=i)[0]
def outer(e):return html.tostring(e,encoding='unicode',method='html',with_tail=False)
def inner(e):return (escape(e.text or '')+''.join(html.tostring(c,encoding='unicode',method='html') for c in e))
def ctext(e):return ' '.join(e.text_content().split())
def htmlfrag(s):return html.fragment_fromstring(s)
rows=doc.xpath('//table[@class="compare"]/tbody/tr')
assert [x.get('id') for x in rows]==['y'+str(y) for y in range(168,281)]
sections=['korean-supp','supp-other','issues','genealogy','research','audit','sources']
people=catalog(doc)
print(json.dumps({"person_backlinks":add_person_links(doc,people),"person_count":len(people)},ensure_ascii=False))
# Map every year-origin reference to an exact return position.
backrefs=defaultdict(list)
for r in rows:
    y=int(r.get('id')[1:])
    for n,a in enumerate(r.xpath('.//a[starts-with(@href,"#")]'),1):
        t=a.get('href')[1:]
        anchor=f'back-y{y}-{n:03}'
        a.set('id',anchor)
        a.set('data-year-origin',str(y))
        backrefs[t].append((y,anchor))
# Map every anchor to the page containing it.
where={'top':'/','year-table':'/','dating':'/#dating','undated':'/undated.html'}
for r in rows:
 path='/year/'+r.get('id')[1:]+'.html'
 for x in [r,*r.xpath('.//*[@id]')]:where[x.get('id')]=path+'#'+x.get('id')
und=get('undated'); units=und.xpath('./article')
cats={c:[a for a in units if a.get('data-date')==c] for c in 'ABCDE'}
for c,items in cats.items():
 for i,a in enumerate(items):
  path='/undated-'+c.lower()+'-'+str(i//8+1)+'.html'
  for x in [a,*a.xpath('.//*[@id]')]:where[x.get('id')]=path+'#'+x.get('id')
for i in sections:
 for x in [get(i),*get(i).xpath('.//*[@id]')]:where[x.get('id')]='/'+i+'.html#'+x.get('id')
geo_data, geo_audit=create_data(records_from_doc(doc,where))
attach(doc,where,geo_data)
(DIST/'geography-data.json').write_text(json.dumps(geo_data,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf8')
def process(el):
 el=deepcopy(el)
 for a in el.xpath('.//a[starts-with(@href,"#")]'):
  target=a.get('href')[1:]
  assert target in where,(target,el.get('id'))
  dest=where[target]
  if a.get('data-year-origin') and not dest.startswith('/year/'+a.get('data-year-origin')+'.html'):
   path,sep,frag=dest.partition('#')
   dest=f'{path}?from={a.get("data-year-origin")}&anchor={a.get("id")}'+(sep+frag if sep else '')
  a.set('href',dest)
 for a in el.xpath('.//a[starts-with(@href,"http")]'):
  a.set('target','_blank');a.set('rel','noopener noreferrer')
 # Collapsible originals on mobile. Keep identical text and contents.
 for a in el.xpath('.//*[contains(concat(" ",normalize-space(@class)," ")," original ")]'):
  p=a.getparent(); idx=p.index(a); wrapper=htmlfrag('<details class="original-wrap"><summary>漢文原文を読む</summary></details>')
  tail=a.tail;a.tail=None;p.remove(a);wrapper.append(a);wrapper.tail=tail;p.insert(idx,wrapper)
 # Reverse links on referenced target (only original year references). Display context link on the actual target,
 # and condensed fallback links by year for direct entry / no JS.
 for target in [el,*el.xpath('.//*[@id]')]:
  ident=target.get('id')
  if not ident or ident not in backrefs or target.tag not in ('article','aside','section','div','tr','h3','h4'):continue
  yrs={}
  for y,anchor in backrefs[ident]:
   if not where[ident].startswith(f"/year/{y}.html"):yrs.setdefault(y,anchor)
  if not yrs:continue
  links=''.join(f'<a href="/year/{y}.html#{anchor}">{y}年</a>' for y,anchor in sorted(yrs.items()))
  panel=htmlfrag(f'<div class="return-panel"><a class="context-return" hidden>参照元の年表に戻る</a><details><summary>関連年表（{len(yrs)}年）</summary><div class="yearlinks">{links}</div></details></div>')
  if target.tag in ('h3','h4'):target.addnext(panel)
  elif target.tag!='tr':
   h=target.xpath('./h3|./h4|./h2');h[0].addnext(panel) if h else target.insert(0,panel)
 return el
navitems=[('/','年表'),('/undated.html','年代不詳'),('/korean-supp.html','補遺'),('/issues.html','異説・研究'),('/source-index.html','史料索引'),('/people.html','人物索引'),('/map.html','地図・地名索引'),('/search.html','検索'),('/history.html','更新履歴')]
def nav(active):
 return '<div class="tab-scroll-shell"><span class="tab-scroll-hint tab-scroll-hint-left" aria-hidden="true">〈</span><nav class="nav" aria-label="主ナビゲーション">'+''.join(f'<a class="{"active" if active==url else ""}" href="{url}"'+(' aria-current="page"' if active==url else '')+f'>{label}</a>' for url,label in navitems)+'</nav><span class="tab-scroll-hint tab-scroll-hint-right" aria-hidden="true">〉</span></div>'
def page(title,body,active='/',desc='中国・朝鮮双方の史料を高句麗を軸に対照。'):
 geo_head='<meta name="referrer" content="strict-origin-when-cross-origin"><link rel="stylesheet" href="/vendor/leaflet/leaflet.css"><link rel="stylesheet" href="/geography.css"><script src="/vendor/leaflet/leaflet.js" defer></script><script src="/geography.js" defer></script>' if active=='/map.html' else ''
 return f'''<!doctype html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="description" content="{escape(desc)}"><title>{escape(title)} | {escape(TITLE)}</title><link rel="icon" href="/favicon.ico" sizes="any"><link rel="icon" type="image/png" sizes="32x32" href="/favicon-32.png"><link rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon.png"><link rel="stylesheet" href="/style.css"><script src="/app.js" defer></script>{geo_head}</head><body><header class="mast"><div class="mast-inner"><a href="/" class="brand"><img class="emblem" src="/icon-192.png" width="42" height="42" alt=""><span>中国・朝鮮史料対照年表<span class="brand-sub">後漢から西晋の統一まで（168～280年）</span></span></a>{nav(active)}</div></header><main id="top">{body}</main><footer><span>中国・朝鮮史料対照年表｜<a href="/history.html">更新履歴</a></span><nav><a href="/sources.html">出典・収録方針</a><a href="/calendar.html">紀年・暦法</a><a href="/audit.html">調査監査</a><a href="#top">先頭へ</a></nav><p class="site-copyright"><a href="https://x.com/USHISUKE" target="_blank" rel="noopener noreferrer">©USHISUKE</a></p></footer></body></html>'''
def save(path,title,body,active='/'):
 p=DIST/path.lstrip('/');p.parent.mkdir(parents=True,exist_ok=True);p.write_text(page(title,body,active),encoding='utf8',newline='\n')
def jump(y=168):
 return f'<form class="yearpicker" data-year-form><label for="year-select">西暦</label><select id="year-select" name="year">'+''.join(f'<option value="{i}"{" selected" if i==y else ""}>{i}年</option>' for i in range(168,281))+'</select><button type="submit">表示</button></form>'
def yearnav(y):
 prev=f'<a class="button secondary" href="/year/{y-1}.html">‹ {y-1}年</a>' if y>168 else '<span class="button secondary disabled">前の年</span>'
 nxt=f'<a class="button secondary" href="/year/{y+1}.html">{y+1}年 ›</a>' if y<280 else '<span class="button secondary disabled">次の年</span>'
 return f'<div class="year-nav">{prev}<a href="/">年一覧</a>{nxt}</div>'
country=[('china','中国','正史・関連史料'),('gog','高句麗','三国史記・主要照合軸'),('silla','新羅','三国史記'),('baekje','百済','三国史記'),('peoples','周辺諸族・諸国','烏丸・鮮卑・夫餘・東沃沮・挹婁・濊・韓・倭')]
search=[]
for r in rows:
 y=int(r.get('id')[1:]); cells=r.xpath('./td');assert len(cells)==5
 cards=[]
 for (cl,name,sub),cell in zip(country,cells):
  c=decorate_articles(process(cell))
  # Preserve article-level anchors and source text.
  cards.append(f'<section class="country {cl}" id="col-{cl}"><h2>{name}<span>{sub}</span></h2><div class="countrybody">{inner(c)}</div></section>')
  for a in cell.xpath('./article'):
   ident=a.get('id')
   if ident:search.append({'url':where[ident],'title':f'{y}年｜{name}｜'+ctext(a.xpath('.//h4')[0]) if a.xpath('.//h4') else f'{y}年｜{name}','text':ctext(a),'kind':name})
  # also search the yearbook and connection notes by year.
 search.append({'url':f'/year/{y}.html','title':f'{y}年 五列対照','text':ctext(r)+' '+' '.join(state+' '+value for state,value in calendar_rows(y)),'kind':'年表'})
 top=f'<div class="year-head"><div><p class="eyebrow">年代順対照</p><h1 id="y{y}">{escape(r.xpath("./th")[0].text_content())}</h1></div>{jump(y)}</div>{yearnav(y)}'
 tools='<div class="controls"><button type="button" class="secondary" data-layout aria-pressed="false">五列表示</button><button type="button" class="secondary" data-originals aria-pressed="false">原文をすべて開く</button></div>'
 quick='<nav class="column-jump" aria-label="列へ移動">'+''.join(f'<a href="#col-{cl}">{name}</a>' for cl,name,sub in country)+'</nav>'
 body=top+calendar_panel(y)+tools+quick+'<div class="comparison" data-compare>'+''.join(cards)+'</div>'+yearnav(y)
 save(f'year/{y}.html',str(y)+'年',body)
# create index: individual years, key event links, classification key.
points=[(168,'霊帝即位・耿臨討伐の紀年差'),(169,'耿臨・公孫度'),(174,'夫餘の遣使'),(177,'檀石槐と漢の遠征'),(179,'高句麗の王位継承'),(197,'公孫氏と高句麗'),(204,'公孫康の継承'),(207,'烏丸と遼東'),(233,'呉と高句麗の外交'),(235,'軻比能死去'),(238,'公孫淵の滅亡'),(242,'西安平'),(244,'魏の遠征'),(245,'毌丘儉紀功碑・追撃'),(246,'高句麗討伐の紀年差'),(254,'許允の楽浪流刑'),(274,'平州設置'),(280,'西晋・三韓')]
years=''
for start in [168,*range(170,281,10)]:
 end=169 if start==168 else min(start+9,280)
 years+=f'<section class="decade"><h3>{start}{"–"+str(end) if end>start else ""}年</h3><div class="year-grid">'+''.join(f'<a href="/year/{y}.html"'+(' class="key-year"' if y in dict(points) else '')+f'>{y}</a>' for y in range(start,end+1))+'</div></section>'
legend=outer(process(get('dating')))
total_originals=sum(original_counter(doc).values())
intro=f'''<section class="intro"><h1>中国・朝鮮史料対照年表<span class="title-sub">後漢から西晋の統一まで（168～280年）</span></h1><p class="lead">後漢霊帝即位から西晋の統一まで、高句麗を軸に中国・新羅・百済と周辺諸族・諸国の動向を対照します。</p><div class="facts"><div><strong>113</strong><span>対象年数</span></div><div><strong>{total_originals}</strong><span>漢文原文収録単位</span></div><div><strong>5</strong><span>対照列</span></div></div><div class="primary-actions">{jump()}<a class="button" href="/year/168.html">168年から読む</a></div></section>'''

body=intro+'<section class="panel"><h2>主要な年</h2><div class="keylist">'+''.join(f'<a href="/year/{y}.html"><b>{y}年</b><span>{escape(t)}</span></a>' for y,t in points)+'</div></section><section class="panel"><h2>年一覧</h2>'+years+'</section><section class="panel"><h2>関連史料・研究</h2><div class="linklist">'+''.join(f'<a href="{p}"><b>{t}</b><span>{s}</span></a>' for p,t,s in [('/undated.html','中国・周辺の年代不詳記事',f'{len(units)}件・年代分類別'),('/source-index.html','史料索引','五分野・書名と巻・主題別'),('/people.html','人物索引',f'{len(people)}人・読み順'),('/korean-supp.html','三国史記の補遺',f'国別{len(get("korean-supp").xpath("./article"))}件'),('/supp-other.html','その他の朝鮮史料',f'{len(get("supp-other").xpath("./article"))}件'),('/issues.html','主要論点・異説','13件'),('/research.html','先行研究','関連研究・照合'),('/genealogy.html','史料系統','成立・出典の関係'),('/calendar.html','紀年・暦法','年次・暦日換算の定義と典拠'),('/sources.html','出典・収録方針','原典へのリンク'),('/audit.html','調査監査','東洋文庫版・列伝の照合と確認範囲'),('/history.html','更新履歴','改訂記録')])+'</div></section>'+legend
save('index.html','年一覧',body)
# Date category overview and pagination.
cat_names={'A':'年明記','B':'年代幅・在位期間等','C':'先行研究による比定','D':'地誌・制度・風俗','E':'年代不明・範囲不確実'}
navcat='<div class="catlist">'+''.join(f'<a href="/undated-{c.lower()}-1.html"><span class="date-tag date-{c}">{c}</span><span><b>{cat_names[c]}</b><small>{len(a)}件</small></span></a>' for c,a in cats.items() if a)+'</div>'
p=get('undated').xpath('./p')[0]
save('undated.html','中国・周辺の年代不詳記事',f'<h1>中国・周辺諸族・諸国：年代幅・年未詳等</h1><p class="lead">{escape(ctext(p))}</p><p>{len(units)}件の史料を年代分類ごとに分けて表示します。</p>{navcat}{legend}', '/undated.html')
for c,items in cats.items():
 if not items:continue
 np=(len(items)+7)//8
 for page_num in range(1,np+1):
  part=items[(page_num-1)*8:page_num*8]
  paginator='<div class="pagination"><a href="/undated.html">分類一覧</a>'+''.join(f'<a href="/undated-{c.lower()}-{n}.html" class="{"active" if n==page_num else ""}">{n}</a>' for n in range(1,np+1))+'</div>'
  body=f'<p class="eyebrow">中国史料・別掲</p><h1>{c}｜{cat_names[c]}</h1><p class="lead">{len(items)}件中 {(page_num-1)*8+1}～{(page_num-1)*8+len(part)}件</p>{paginator}<div class="controls"><button class="secondary" type="button" data-originals aria-pressed="false">原文をすべて開く</button></div>'+''.join(outer(process(a)) for a in part)+paginator
  save(f'undated-{c.lower()}-{page_num}.html',f'{c}｜{cat_names[c]}',body,'/undated.html')
  for a in part:
   search.append({'url':where[a.get('id')],'title':a.get('id')+'｜'+ctext(a.xpath('.//h4')[0]),'text':ctext(a),'kind':'年代不詳 '+c})
# Other content pages. Preserve the previous focus table in the issues page.
for id in sections:
 el=process(get(id))
 heading=el.xpath('./h2')[0]
 heading.tag='h1'; title=ctext(heading)
 if id=='issues':
  focus=process(main.xpath('./table[@class="focus"]')[0])
  addition=htmlfrag('<details class="panel"><summary>主な対照ポイント</summary></details>');addition.append(focus);el.append(addition)
 if id=='korean-supp':
  controls=htmlfrag('<div class="controls"><button class="secondary" type="button" data-originals aria-pressed="false">原文をすべて開く</button><a href="/supp-other.html">その他の朝鮮史料</a></div>');heading.addnext(controls)
 if id=='supp-other':heading.addnext(htmlfrag('<div class="controls"><a href="/korean-supp.html">三国史記の補遺</a></div>'))
 if id in ('issues','research','genealogy','audit','sources'):
  heading.addnext(htmlfrag('<div class="subnav"><a href="/issues.html">主要論点</a><a href="/research.html">先行研究</a><a href="/genealogy.html">史料系統</a><a href="/audit.html">調査監査</a><a href="/sources.html">出典</a></div>'))
 if id=='sources':
  # Give both regional source sections the same native, initially collapsed control.
  chinese_heading=el.xpath('./h3[normalize-space()="中国側原典参照先"]')[0]
  chinese_list=chinese_heading.getnext()
  korean_details=chinese_list.getnext()
  assert chinese_list.tag=='ul' and korean_details.tag=='details'
  chinese_details=htmlfrag('<details><summary>中国側史料：原典参照先</summary></details>')
  chinese_heading.addnext(chinese_details)
  chinese_details.append(chinese_list)
  el.remove(chinese_heading)
  korean_details.xpath('./summary')[0].text='朝鮮側史料：収録方針・情報源・異同（原文維持）'
  korean_details.attrib.pop('open',None)
 active='/korean-supp.html' if id in ['korean-supp','supp-other'] else '/issues.html'
 save(id+'.html',title,outer(el),active)
 for a in get(id).xpath('.//article[@id]'):
  search.append({'url':where[a.get('id')],'title':a.get('id')+'｜'+ctext(a.xpath('.//h3|.//h4')[0]) if a.xpath('.//h3|.//h4') else a.get('id'),'text':ctext(a),'kind':title})
# Source and person indexes. The canonical articles remain at their original URLs.
print(json.dumps(build_indexes(doc,where,save,search,people),ensure_ascii=False))
search.extend(search_entries(geo_data))
print(json.dumps({"reading_status":dict(Counter(p["reading_status"] for p in people))},ensure_ascii=False))
save('map.html','地図・地名索引',(ROOT/'geography/map-page.html').read_text(encoding='utf8'),'/map.html')
save('calendar.html','紀年・暦法の定義・典拠',CALENDAR_PAGE,'/issues.html')
save('history.html','更新履歴',f'''<h1>更新履歴</h1><section class="panel"><h2>2026年12月28日｜地図・地名索引とナビゲーション</h2><ul><li>史料の地名を索引化し、位置の典拠が確認できた地点を現代地図に表示。記事と地図を相互参照。</li><li>スマートフォンのタブに左右の移動を示す控えめな記号を追加。関連人物・関連地名の開閉規則を統一。</li><li>サイト内検索で地名索引も探せるように変更。名前や読みが一致する人物・地名を検索結果の先頭に表示。</li><li>地名の読み・同定・比定は継続調査対象。歴史地図・学術事典・史料注釈等による位置典拠と異説を補強。原文・内容訳・記事ID・紀年は維持。</li></ul></section><section class="panel"><h2>2026年12月28日｜アクセス計測の開始</h2><ul><li>Cookieを使わないGoatCounterによるアクセス計測を開始。記録する情報と計測を止める方法を<a href="/sources.html#analytics">出典・収録方針</a>に掲載。史料・人物データの変更なし。</li></ul></section><section class="panel"><h2>2026年12月27日｜人物の読み確認・サイトアイコン</h2><ul><li>暫定だった11人物項目の索引用日本語読みを確認（読み・表示名の変更なし）。全321人物項目が確認済み。</li><li>人物名・読み確認CSVの公開配信を終了。サイト共通ヘッダーとブックマークに東アジアの地図アイコンを設定。</li></ul></section><section class="panel"><h2>2026年12月27日｜広開土王碑の関連史料追加</h2><ul><li>碑文から7単位を三国史記以外の補助史料に収録。対象期間外の記述と時期不明の回顧を区別し、179・245・280年の関連記事と相互参照。</li></ul></section><section class="panel"><h2>2026年12月27日｜出典ページの表示統一</h2><ul><li>中国側・朝鮮側の史料情報を同じ開閉式に統一。どちらも初期状態では閉じ、掲載内容・リンクは維持。</li></ul></section><section class="panel"><h2>2026年12月27日｜白井克也論考の引用史料照合</h2><ul><li>220～230頁の史料1～58を全件照合し、年次11・年代不詳7の原文18単位を追加（380→398）。</li><li>卑弥呼・壹与の247年説、魏末の遣使、262年肅慎朝貢、平州設置年の異同を注記。</li><li><a href="/audit.html#shirai-audit">照合明細</a>と<a href="/research.html#shirai-study">先行研究</a>に関連情報を追加。</li></ul></section><section class="panel"><h2>2026年12月27日｜記事表示・フッターの整理</h2><ul><li>記事冒頭の「日本語」「日本語（内容訳）」の定型ラベルを省き、収録方針で内容訳であることを明記。</li><li>全ページ最下部に©USHISUKEとXアカウントへのリンクを追加。</li><li>記事本文・出典・原文・人物索引を維持。</li></ul></section><section class="panel"><h2>2026年12月27日｜人物名の読み確認・分類名の統一</h2><ul><li>310人物項目の索引用日本語読みを確認し、24人の読みを修正（うち5人は複数読みを併記）。毌丘儉の異表記に毋丘儉・毋丘倹・毋丘俭を追加。</li><li>修正に基づき索引順を再構成し、複数読み・追加異表記による検索に対応。人物ID・原文・内容訳・記事配置は維持。</li><li>五分野の表示名を「中国側」から「中国」に統一。史料の視点・出自を指す「中国側史料」等は保持。</li></ul></section><section class="panel"><h2>2026年12月27日｜人物索引の展開</h2><ul><li>人物索引を310人に拡充。収録記事への相互参照・名前や読みでの絞り込みを追加。</li><li>個別ページの「詳細」を「史料上の補足」に変更。系譜・回顧・時代外の人物等は区分を明示。</li><li>読みを確認・修正するためのCSVを追加。原文・年次・記事IDを維持。</li></ul></section><section class="panel"><h2>2026年12月27日｜表示整理・史料索引・人物索引（試作）</h2><ul><li>表題と主要年の見出しを変更し、年表の操作説明を簡潔化。</li><li>五分野の<a href="/source-index.html">史料索引</a>を追加。書名・巻または主題別に記事へ移動できる。</li><li><a href="/people.html">人物索引</a>を8人で試作。日本語読み順（暫定）、概要・詳細・事績への史料リンクと年表記事からの相互参照を追加。</li><li>原文380単位・既存の記事ID・年次配置を維持。</li></ul></section>{BIO_HISTORY}{PHOTO_HISTORY}<section class="panel"><h2>2026年12月26日｜紀年・暦法の明示</h2><ul><li>113年すべてに折りたたみの紀年・暦法を追加。中国諸王朝・朝鮮三国の紀年を併記。</li><li>改暦・紀年差・年代比定に注意を要する記事に簡潔な折りたたみを追加。</li><li>霊帝即位・呉平定の暦日参考換算を追加。原文378件と記事の年次配置を維持。</li></ul><p><a href="/calendar.html">紀年・暦法の定義・典拠</a></p></section><section class="panel"><h2>2026年12月26日｜五列対照・対象期間拡張</h2><ul><li>対象を168～280年（113年）に拡張。霊帝即位～西晋統一。</li><li>高句麗・新羅・百済の該当年の本紀記事（{len(K)}件）、中国側関連史料、周辺史料（年次{len(P)}件・別掲{len(U)}件）を追加。</li><li>原文収録単位313件を維持し、拡張時点で378件。第五列の関連リンクは原文を重複計上しない。</li><li>年表と関連史料・研究の双方向リンク、表記揺れ検索、列内ジャンプを追加。</li></ul><p>調査範囲と未確認箇所は<a href="/audit.html">調査監査</a>に記録。</p></section><section class="panel"><h2>2026年12月26日｜ウェブ閲覧版</h2><p>180～280年の四列年表。年ごとのページ分割、漢文原文の開閉、年代不詳・補遺・論点・研究・検索を整備。</p></section><section class="panel"><h2>2026年12月26日｜史料集の構築</h2><p>三国史記本紀・年表・雑志・列伝を国別に整理。中国の正史・編年史・金石文等を対照し、紀年差・成立年代・先行研究・調査範囲を明示。</p></section>''', '/history.html')
save('search.html' ,'史料検索','<h1>史料検索</h1><p class="lead">繁体字・簡体字・日本の新旧字体をまとめて検索できます。人物索引・地名索引も対象で、名前や読みが一致する項目を先頭に表示します。例：毌丘儉／毌丘倹／毌丘俭。原文と表示表記は変更しません。</p><form id="search-form" class="search-form"><label for="q">キーワード</label><div><input id="q" type="search" placeholder="例：公孫康、北沃沮、魏略" required><button type="submit">検索</button></div><label class="search-opt"><input type="checkbox" id="exact"> 字形を区別する（異体字展開なし）</label></form><p id="search-status" role="status" aria-live="polite">検索すると史料データを読み込みます。</p><div id="results"></div>', '/search.html')
(DIST/'search-index.json').write_text(json.dumps(search,ensure_ascii=False,separators=(',',':')),encoding='utf8',newline='\n')
# Structural preservation check: every ancient original in source appears once in the pages.
orig=lambda d:Counter(x.text_content() for x in d.xpath('//*[contains(concat(" ",normalize-space(@class)," ")," original ")]'))
before=orig(doc); after=Counter()
pages=list(DIST.rglob('*.html'))
for p in pages:
 d=html.parse(str(p),html.HTMLParser(encoding='utf8'));after.update(orig(d))
assert not (historical_originals-after), historical_originals-after
assert before==after,(sum(before.values()),sum(after.values()),before-after,after-before)
# Verify all local links and anchors are resolvable from any page.
allids={}
for p in pages:
 d=html.parse(str(p),html.HTMLParser(encoding='utf8'))
 allids['/'+p.relative_to(DIST).as_posix()]=set(d.xpath('//*[@id]/@id'))
for p in pages:
 d=html.parse(str(p),html.HTMLParser(encoding='utf8'))
 for href in d.xpath('//a/@href'):
  if href.startswith('/'):
   parts=urlsplit(href);target=parts.path;anchor=parts.fragment;target='/index.html' if target=='/' else target
   assert target in allids or (not anchor and (DIST/target.lstrip("/")).is_file()),(p,href)
   assert not anchor or anchor in allids[target],(p,href)
assert len(rows)==113
assert all(len(r.xpath("./td"))==5 for r in rows)
print(json.dumps({'pages':len(pages),'years':len(rows),'originals':sum(after.values()),'undated':len(units),'search_entries':len(search)},ensure_ascii=False))
