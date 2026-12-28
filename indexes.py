"""Compact source indexes and a manually curated eight-person prototype."""
from collections import defaultdict, Counter
from html import escape
from lxml import html
import re
from people_full import sort_person

GROUPS=[('china','中国'),('gog','高句麗'),('silla','新羅'),('baekje','百済'),('peoples','周辺諸族・諸国')]
INDEX_URL={'china':'/index-china.html','gog':'/index-gog.html','silla':'/index-silla.html','baekje':'/index-baekje.html','peoples':'/peoples.html'}
SUPP={'K-U01':'gog','K-U07':'gog','K-U09':'gog','K-U02':'silla','K-U03':'silla','K-U04':'silla','K-U05':'silla','K-U06':'silla','K-U08':'baekje','S001':'silla',**{f'S{i:03}':'gog' for i in range(2,9)}}
CLASS={'A':'年明記','B':'年代比定・幅','C':'研究による比定','D':'制度・地誌','E':'年代不明'}
TOPICS=[('烏丸・烏桓',r'烏丸|烏桓'),('鮮卑',r'鮮卑'),('夫餘・扶余',r'夫餘|扶餘|扶余'),('東沃沮',r'沃沮'),('挹婁・肅慎',r'挹婁|肅慎|粛慎'),('濊・濊貊',r'濊|貊'),('韓・三韓',r'三韓|馬韓|辰韓|弁韓|弁辰|韓国|韓國|韓・|・韓|韓／|伯済国|伯濟國'),('倭',r'倭')]
BOOKS=['漢書','後漢書','三国志','晋書','三国史記','三国遺事','魏書','梁書','隋書','北史','資治通鑑','太平御覧','翰苑','毌丘儉紀功碑','広開土王碑','冊府元亀','日本書紀']
def txt(e):return ' '.join(e.text_content().split())
def fragment(s): return html.fragment_fromstring(s)
def source(a):
    # Preserve the source title as displayed in the yearbook, not the notes/backlinks.
    for p in a.xpath('./p[@class="source"]'):
        if txt(p) and not txt(p).startswith(('関連史料','校勘','照合：')): return txt(p)
    for e in a.xpath('./h4|./p[1]'):
        strong=e.xpath('./strong')
        t=txt(strong[0]) if strong else txt(e)
        if re.search(r'巻[0-9一二三四五六七八九十]+',t):
            t=t.split('｜',1)[-1]
            t=re.split(r'K-(?:GOG|SILLA|BAEKJE|U)\S*',t)[0].strip()
            return '三国史記 '+t if t.startswith('巻') else t
    raise ValueError((a.get('id'),'source not found'))
def jp(a):
    ps=a.xpath('./p[contains(concat(" ",normalize-space(@class)," ")," translation ") or starts-with(normalize-space(.),"日本語")]')
    return re.sub(r'^日本語(?:（内容訳）)?\s*[：:]\s*','',txt(ps[0])) if ps else ''
def group_id(a):
    i=a.get('id')
    if a.get('data-region'):return a.get('data-region')
    if i in SUPP:return SUPP[i]
    if i.startswith(('C','U')):return 'china'
    if i.startswith('P'):return 'peoples'
    if i.startswith('K-'):return i.split('-')[1].lower()
    raise ValueError(i)
def src_group(s):
    # Book is determined by the leading source, not by a quoted book later in the citation.
    pos=[(s.find(b),b) for b in BOOKS if b in s]
    book=min(pos)[1] if pos else s
    v=re.search(r'巻\s*([0-9]+|[一二三四五六七八九十]+)',s)
    volume=v.group(1) if v else ''
    if book=='毌丘儉紀功碑':return ('金石文','',0)
    order=BOOKS.index(book) if book in BOOKS else 99
    return (book,volume,order)
def src_short(s):
    # Two sources can differ by different chronicle or chapter even in the same volume.
    s=re.sub(r'^[一然司馬光]{2}([『])',r'\1',s)
    s=s.replace('『','').replace('』','')
    s=re.sub(r'\s+',' ',s).strip()
    if len(s)>95:s=s[:94]+'…'
    return s
def year_and_date(a,where):
    ident=a.get('id'); p=where[ident]; y=re.search(r'/year/(\d+)',p)
    d=a.get('data-date','')
    if y:
        date=y[1]+'年'
        if d in ('B','C'):date+='（比定）'
        return int(y[1]),date
    span=a.xpath('./p[@class="span"]')
    if span: date=txt(span[0]).removeprefix('年代：')
    else:
        date=txt(a.xpath('./h4')[0]).split(' — ')[0] if a.xpath('./h4') else '年代不詳'
    return 9999,date
def index_nav(active):
    return '<nav class="index-nav" aria-label="史料索引の分野"><a href="/source-index.html"'+(' aria-current="page"' if active=='all' else '')+'>全分野</a>'+''.join(f'<a href="{INDEX_URL[g]}"'+(' aria-current="page"' if active==g else '')+f'>{escape(n)}</a>' for g,n in GROUPS)+'</nav>'
def add_person_links(doc,PERSONS):
    arts={a.get('id'):a for a in doc.xpath('//article[@id][.//*[@class="original"]]')}
    back=defaultdict(list)
    for p in PERSONS:
        assert p['group'] in dict(GROUPS)
        for i,(date,title,summary,ids) in enumerate(p['events'],1):
            assert len(ids)==len(set(ids)),(p['slug'],i)
            for ident in ids:
                assert ident in arts,(p['slug'],ident)
                # Link straight back to the specific entry on the person page.
                url=f'/person/{p["slug"]}.html#event-{i}'
                assert not any(x[0]==p['slug'] for x in back[ident]),(p['slug'],ident)
                back[ident].append((p['slug'],p['name'],url))
    for ident,links in back.items():
        a=arts[ident]
        link_html=' ／ '.join(f'<a href="{u}">{escape(n)}</a>' for _,n,u in links)
        if len(links)>4:
            a.append(fragment(f'<div class="person-related"><details><summary>関連人物（{len(links)}人）</summary><div class="person-links">{link_html}</div></details></div>'))
        else:
            a.append(fragment('<div class="person-related"><span>関連人物</span> '+link_html+'</div>'))
    return len(back),sum(map(len,back.values()))

def index_terms(name,*groups):
    """Names, aliases and readings that put an index entry at the top of the search results."""
    return list(dict.fromkeys(t.strip() for g in (name,*groups) for t in re.split(r'[・／/、，,；;｜|\s]+',g or '') if t.strip()))
def build_indexes(doc,where,save,search,PERSONS):
    arts=doc.xpath('//article[@id][.//*[@class="original"]]')
    assert all(a.get('id') in where for a in arts),[a.get('id') for a in arts if a.get('id') not in where]
    assert len({a.get('id') for a in arts})==len(arts)
    by_id={a.get('id'):a for a in arts}
    by_group={g:[a for a in arts if group_id(a)==g] for g,_ in GROUPS}
    counts={g:len(v) for g,v in by_group.items()}
    def row(a):
        i=a.get('id'); y,when=year_and_date(a,where); s=source(a)
        preview=jp(a)
        if len(preview)>96: preview=preview[:95]+'…'
        status=CLASS.get(a.get('data-date'),'')
        return f'<li><a href="{escape(where[i])}"><span class="index-date">{escape(when)} <small>{escape(status)} · {escape(i)}</small></span><strong>{escape(src_short(s))}</strong><span class="index-preview">{escape(preview)}</span></a></li>'
    def grouped(items):
        groups=defaultdict(list)
        for a in items:groups[src_group(source(a))].append(a)
        def order(k):
            b,v,o=k
            return o,b,int(v) if v.isdigit() else 0,v
        body=''
        for k,records in sorted(groups.items(),key=lambda item:order(item[0])):
            b,v,_=k
            records=sorted(records,key=lambda a:(year_and_date(a,where)[0],a.get('id')))
            body+=f'<details class="index-group"><summary><strong>{escape(b+(" 巻"+v if v else ""))}</strong><span>{len(records)}件</span></summary><ul class="index-list">'+''.join(row(a) for a in records)+'</ul></details>'
        return body
    # Primary placement follows the five columns; Chinese-side undated items are in China.
    descriptions={'china':'中国側史料・中国側の年代不詳記事（周辺諸族・諸国に関する別掲も含む）','gog':'高句麗本紀・高句麗関係の列伝・雑志・補遺・金石文','silla':'新羅本紀・新羅関係の列伝・雑志・補遺および三国遺事','baekje':'百済本紀・百済関係の雑志・補遺','peoples':'周辺列の年次記事と8主題の関連史料'}
    hub=f'<h1>史料索引</h1><p class="lead">原文収録{len(arts)}単位への入口。分野を選び、書名・巻または主題から探せます。</p><div class="index-home">'
    for g,n in GROUPS:
        text=descriptions[g]
        count=f'{counts[g]}件'+('＋関連史料' if g=='peoples' else '')
        hub+=f'<a class="index-card {g}" href="{INDEX_URL[g]}"><span class="index-card-top"><strong>{escape(n)}</strong><span>{count}</span></span><span>{escape(text)}</span></a>'
    hub+='</div><p class="note">件数は原文の主収録先に基づき、分野間で重複計上しません。周辺諸族・諸国の主題別索引は他列の記事への参照も含むため、主題別件数は重複します。</p>'
    save('source-index.html','史料索引',hub,'/source-index.html')
    for g,n in GROUPS[:-1]:
        items=by_group[g]
        body=f'<h1>{escape(n)}の史料索引</h1>{index_nav(g)}<p class="lead">{len(items)}件。{escape(descriptions[g])}。書名・巻を開くと記事の年代・出典・内容の冒頭を確認できます。</p>'+grouped(items)
        save(INDEX_URL[g],n+'の史料索引',body,'/source-index.html')
    # Retain the historical eight-topic behavior and link to all primary surrounding-column records as well.
    topicbody=f'<h1>周辺諸族・諸国の史料索引</h1>{index_nav("peoples")}<p class="lead">主題別の関連史料。年明記と年代幅・地誌を区別します。韓と新羅・百済、倭・汗国等の同一視には注意してください。</p><section class="panel"><h2>主題別</h2>'
    topic_counts={}
    for name,pattern in TOPICS:
        matches=[]
        for a in arts:
            h=a.xpath('./h4|./h3')
            desc=txt(h[0]) if h else ''
            ident=a.get('id')
            if re.search(pattern,desc) or (ident.startswith('K-') and re.search(pattern,jp(a))):matches.append(a)
        matches.sort(key=lambda a:(year_and_date(a,where)[0],a.get('id')))
        topic_counts[name]=len(matches)
        editorial=[]
        for a in doc.xpath('//article[@id]'):
            ident=a.get('id')
            if ident in by_id or ident not in where or not ident.startswith(('I','R')):continue
            h=a.xpath('./h4|./h3')
            desc=txt(h[0]) if h else ''
            if re.search(pattern,desc):editorial.append((ident,desc))
        extra=''
        if editorial:
            extra='<div class="index-editorial"><h3>関連論点・先行研究（原文収録件数外）</h3><ul class="index-list">'+''.join(f'<li><a href="{escape(where[i])}">{escape(i)}｜{escape(d)}</a></li>' for i,d in editorial)+'</ul></div>'
        topicbody+=f'<details class="index-group"><summary><strong>{escape(name)}</strong><span>{len(matches)}件</span></summary><ul class="index-list">'+''.join(row(a) for a in matches)+'</ul>'+extra+'</details>'
    topicbody+='</section><section class="panel"><h2>周辺列の原文収録記事（'+str(counts['peoples'])+'件）</h2><p>書名・巻別。主題別の参照と重複します。</p>'+grouped(by_group['peoples'])+'</section>'
    save('peoples.html','周辺諸族・諸国の史料索引',topicbody,'/source-index.html')
    # Full person catalogue, with an independent compact name/reading filter.
    all_people=sorted(PERSONS,key=sort_person)
    peoplebody=f'<h1>人物索引</h1><p class="lead">{len(all_people)}人物項目。日本語の読み順。複数の読みは先頭の読みで配列し、いずれの読みでも絞り込めます。</p><div class="controls"><button type="button" class="secondary" data-people-layout aria-pressed="false">五列表示</button><label for="people-q" class="visually-hidden">人物名・読みで絞り込み</label><input id="people-q" class="people-q" type="search" placeholder="人物名・よみ" autocomplete="off"><label class="people-scope"><input type="checkbox" id="people-context" checked> 系譜・時代外の参考人物も表示</label></div><p id="people-count" class="people-count" aria-live="polite"></p><div class="people-grid" data-people-grid>'
    peoplebody=peoplebody.replace('<div class="people-grid" data-people-grid>', '<nav class="index-nav" aria-label="人物の分野">'+''.join(f'<a href="#people-{g}">{escape(n)}</a>' for g,n in GROUPS)+'</nav><div class="people-grid" data-people-grid>')
    for g,n in GROUPS:
        group_people=[p for p in all_people if p['group']==g]
        peoplebody+=f'<section class="country {g}" id="people-{g}"><h2>{escape(n)}<span>{len(group_people)}人</span></h2><ul class="person-names">'+''.join(f'<li data-person-key="{escape(p["name"]+" "+p["reading"]+" "+p["aliases"],quote=True)}" data-person-scope="{escape(p["scope"])}"><a href="/person/{p["slug"]}.html">{escape(p["name"])}</a></li>' for p in group_people)+'</ul></section>'
    peoplebody+='</div><p class="note">本サイト収録記事に現れる人物を対象とし、編者の比較例、系譜・前後の時代の回顧、年代未確定の人物は個別ページの区分で明示。史料の編者名・引用書の著者名だけの記載や、個人を特定できない一般的な役職・集団は原則として対象外。読みは索引用の日本語表記であり、古代の実際の発音を確定するものではない。同名・異名の同定に注意する。表示名は慣用表記・称号を含み、必ずしも史料原文の表記と同じではない。外部史料による経歴の補完は行っていない。</p>'
    save('people.html','人物索引',peoplebody,'/people.html')
    for p in all_people:
        g=p['group']; name=p['name']
        body=f'<nav class="breadcrumb"><a href="/people.html">人物索引</a> / {escape(dict(GROUPS)[g])}</nav><section class="person-hero"><h1>{escape(name)}</h1><dl class="person-meta"><dt>読み</dt><dd>{escape(p["reading"])}</dd><dt>所属・役職</dt><dd>{escape(p["role"])}</dd><dt>掲載年代</dt><dd>{escape(p["period"])}</dd>'
        if p['scope']!='活動':body+=f'<dt>記事の区分</dt><dd>{escape(p["scope"])}</dd>'
        if p['aliases']!=name:body+=f'<dt>異名・表記</dt><dd>{escape(p["aliases"])}</dd>'
        body+=f'</dl></section><section class="panel person-copy"><h2>概要</h2><p>{escape(p["overview"])}</p><h2>史料上の補足</h2><p>{escape(p["details"])}</p></section><section class="panel"><h2>事績・関連史料</h2><div class="person-events">'
        for i,(date,title,summary,ids) in enumerate(p['events'],1):
            body+=f'<section class="person-event" id="event-{i}"><div class="person-event-head"><span class="person-date">{escape(date)}</span><h3>{escape(title)}</h3></div><p>{escape(summary)}</p><ul class="person-sources">'
            for id in ids:
                a=by_id[id];date2=year_and_date(a,where)[1];s=source(a)
                body+=f'<li><a href="{escape(where[id])}"><span>{escape(date2)}</span> {escape(src_short(s))}<small>{escape(id)}</small></a></li>'
            body+='</ul></section>'
        body+='</div></section><p class="note">本サイト収録記事の範囲内での整理。関連記事には本人の直接事績だけでなく、治世・系譜・比較の記録も含む。リンク先の漢文原文・日本語内容訳・注記を参照してください。</p><a class="button secondary" href="/people.html">人物索引へ</a>'
        url=f'/person/{p["slug"]}.html'
        save(url,name+'｜人物索引',body,'/people.html')
        search.append({'url':url,'title':name+'｜人物索引','text':' '.join([name,p['reading'],p['aliases'],p['role'],p['period'],p['overview'],p['details']]),'kind':'人物索引','terms':index_terms(name,p['reading'],p['aliases'])})
    return {'source_index_counts':counts,'topic_counts':topic_counts,'persons':len(PERSONS),'person_events':sum(len(p['events']) for p in PERSONS)}
