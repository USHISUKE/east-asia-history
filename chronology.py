"""Editorial chronological metadata; never changes the transcribed source."""
from html import escape
from lxml import html

CHINA = {
    '後漢': [(168,172,'建寧'),(172,178,'熹平'),(178,184,'光和'),(184,189,'中平'),(189,189,'光熹'),(189,189,'昭寧'),(189,189,'永漢'),(190,193,'初平'),(194,195,'興平'),(196,220,'建安'),(220,220,'延康')],
    '魏': [(220,226,'黄初'),(227,233,'太和'),(233,237,'青龍'),(237,239,'景初'),(240,249,'正始'),(249,254,'嘉平'),(254,256,'正元'),(256,260,'甘露'),(260,264,'景元'),(264,265,'咸熙')],
    '蜀': [(221,223,'章武'),(223,237,'建興'),(238,257,'延熙'),(258,263,'景耀'),(263,263,'炎興')],
    '呉': [(222,229,'黄武'),(229,231,'黄龍'),(232,238,'嘉禾'),(238,251,'赤烏'),(251,252,'太元'),(252,252,'神鳳'),(252,253,'建興'),(254,256,'五鳳'),(256,258,'太平'),(258,264,'永安'),(264,265,'元興'),(265,266,'甘露'),(266,269,'宝鼎'),(269,271,'建衡'),(272,274,'鳳凰'),(275,276,'天冊'),(276,276,'天璽'),(277,280,'天紀')],
    '西晋': [(265,274,'泰始'),(275,280,'咸寧'),(280,280,'太康')],
}
KOREA = {
    '高句麗': [(165,179,'新大王'),(179,197,'故国川王'),(197,227,'山上王'),(227,248,'東川王'),(248,270,'中川王'),(270,292,'西川王')],
    '新羅': [(154,184,'阿達羅尼師今'),(184,196,'伐休尼師今'),(196,230,'奈解尼師今'),(230,247,'助賁尼師今'),(247,261,'沾解尼師今'),(262,284,'味鄒尼師今')],
    '百済': [(166,214,'肖古王'),(214,234,'仇首王'),(234,286,'古爾王')],
}
HAN9 = 'https://zh.wikisource.org/zh-hant/後漢書/卷9'
WEI3 = 'https://ctext.org/text.pl?if=gb&node=602047'
WEI4 = 'https://zh.wikisource.org/wiki/三國志/卷04'
WU2 = 'https://ctext.org/text.pl?if=en&node=603909'
JIN3 = 'https://zh.wikisource.org/wiki/晉書/卷003'
KDB29 = 'https://db.history.go.kr/ancient/level.do?levelId=sg_029_0030'
KDB17 = 'https://db.history.go.kr/ancient/level.do?levelId=sg_017r_0020_0080'
MOE1 = 'https://dict.revised.moe.edu.tw/appendix.jsp?ID=3&la=0&powerMode=0&ver=0'
MOE2 = 'https://dict.revised.moe.edu.tw/appendix.jsp?ID=3&la=0&page=2&powerMode=0&ver=0'
CT168 = 'https://ctext.org/date.pl?entityid=771424&if=gb&month=1&year=1'
CT280 = 'https://ctext.org/date.pl?entityid=800321&if=gb&month=3&year=g37'

def link(url, name):
    return f'<a href="{escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">{escape(name)}</a>'

def regnal(name, year, start):
    return name + ('元年' if year==start else str(year-start+1)+'年')

def calendar_rows(year):
    result=[]
    for state, terms in CHINA.items():
        active=[regnal(name,year,a) for a,b,name in terms if a<=year<=b]
        if state=='後漢' and year==189:
            active.append('中平6年（復）')
        if active:result.append((state,'／'.join(active)))
    for state, terms in KOREA.items():
        active=[regnal(name,year,a) for a,b,name in terms if a<=year<=b]
        if state=='百済' and year==234:
            active.insert(1,'沙伴王（即位・廃位）')
        result.append((state,'／'.join(active)))
    return result

CAL_NOTES={
    189: ('', f'後漢で光熹・昭寧・永漢を経て中平六年に復す。{link(HAN9,"後漢書巻9・孝献帝紀")}。'),
    223: ('改暦あり', f'呉は黄武二年正月に四分暦から乾象暦へ変更。{link(WU2,"三国志巻47・呉主伝")}。'),
    237: ('改暦あり', f'魏は建丑の月を正月とする正朔に変更し、景初元年の春三月を孟夏四月とした。月名による単純照合に注意。{link(WEI3,"三国志巻3・明帝紀")}。高句麗本紀も改元への祝賀を記す（{link(KDB17,"東川王11年条")}）。'),
    238: ('暦法注意', f'魏は景初の建丑正朔を継続。呉等の月と単純に一致するとは限らない。{link(WEI3,"三国志巻3・明帝紀")}。'),
    239: ('改暦あり', f'魏は夏正に戻すことを決め、景初三年十二月を後十二月とする扱いをした。{link(WEI4,"三国志巻4・三少帝紀（斉王紀）")}。高句麗の東川王13年は本紀・在位年の連続から採る。韓国国史編纂委員会の巻29年表上の電子本文は十二と表示するため、異文・判読に留意。'),
    240: ('暦法注意', f'魏は正始元年から夏正（建寅）に復した年次として扱う。{link(WEI4,"三国志巻4・三少帝紀（斉王紀）")}。'),
    260: ('', f'魏は甘露五年と景元元年の両方が同一年の史料に見える。{link(WEI4,"三国志巻4・三少帝紀")}。'),
    280: ('', f'西晋では咸寧六年から太康元年へ改元。呉平定の記事は原典の太康元年条に従う。{link(JIN3,"晋書巻3・武帝紀")}。'),
}

def calendar_panel(year):
    rows=calendar_rows(year)
    badge,note=CAL_NOTES.get(year,('',''))
    chip=f'<span class="chronology-chip">{escape(badge)}</span>' if badge else ''
    dl=''.join(f'<dt>{escape(state)}</dt><dd>{escape(v)}</dd>' for state,v in rows)
    notes=f'<p class="calendar-note">{note}</p>' if note else ''
    return (f'<details class="chronology" id="chronology"><summary>紀年・暦法{chip}</summary>'
            f'<div class="chronology-content"><dl>{dl}</dl>{notes}'
            '<p class="calendar-note">西暦年に対応する史書上の紀年。月日は原史料の暦表記。</p>'
            '<a class="calendar-policy-link" href="/calendar.html">紀年・暦法の定義・典拠</a></div></details>')

DISPUTES = {
    'K-GOG-168-01': ('紀年差あり','三国史記168年／中国史書169年','耿臨の高句麗討伐。三国史記・新大王4年条と、後漢書・建寧2年条および三国志高句麗伝に異同がある。両方の年次を維持する。','/year/169.html#C060','169年の中国側記事'),
    'C060': ('紀年差あり','中国史書169年／三国史記168年','後漢書・建寧2年条と三国史記・新大王4年条の対照。','/year/168.html#K-GOG-168-01','168年の高句麗記事'),
    'C061': ('紀年差あり','中国史書169年／三国史記168年','三国志高句麗伝と三国史記・新大王4年条の対照。','/year/168.html#K-GOG-168-01','168年の高句麗記事'),
    'K-GOG-169-01': ('年代比定注意','169年／公孫度の在任期','三国史記と中国側の記録を直ちに同年同一事件とはみなさない。','/year/169.html#C061','関連する中国側記事'),
    'P021': ('紀年差あり','三国志巻1：207年／巻30：206年','武帝紀と烏丸伝の建安十二年・十一年の差。','/year/206.html','206年の参照'),
    'P022': ('紀年差あり','三国志巻30：206年／巻1：207年','巻30の本文の年を保持し、年表上は巻1に従って対照する。','/year/206.html','206年の参照'),
    'C011': ('紀年差あり','景初2年（238年）／景初3年（239年）説','魏志倭人伝の紀年・異文に関する問題。原文の年を置き換えない。','/year/239.html','239年を参照'),
    'C017': ('紀年差・比定','244年／246年（史料差）','高句麗遠征の時期に巻30と巻4・三国史記の差がある。遠征の複数段階を区別する。','/year/246.html#K-GOG-246-01','246年の高句麗記事'),
    'C045': ('年代比定注意','碑文の245年／遠征の年代論','紀功碑の残存文字から得られる年月と、遠征全体の開始・終結時期は別である。','/issues.html#I06','年代論・先行研究'),
    'C027': ('紀年差・比定','246年／244～245年の関連記事','魏三少帝紀と高句麗本紀を対照。巻28・巻30の異なる年次は別記事として保持する。','/year/244.html#C017','244年の魏側記事'),
    'K-GOG-246-01': ('紀年差・比定','三国史記246年／魏側244～245年の関連記事','魏側記事に複数の年次が現れる。単一の年に統合せず関連づける。','/year/245.html#C045','245年の紀功碑'),
}
CONVERSIONS={
    'C059':('建寧元年正月庚子','168年2月17日',CT168),
    'C062':('太康元年三月壬寅','280年5月1日',CT280),
}

def decorate_articles(cell):
    for a in cell.xpath('./article[@id]'):
        ident=a.get('id')
        if ident in DISPUTES:
            label,title,body,url,name=DISPUTES[ident]
            d=html.fragment_fromstring(f'<details class="date-detail"><summary><span class="chronology-chip">{escape(label)}</span> {escape(title)}</summary><div><p>{escape(body)}</p><p><a href="{escape(url)}">{escape(name)}</a></p></div></details>')
            content=d.xpath('./div')[0]
            # Fold only the existing editorial note at a marked record; no source text is changed.
            notes=a.xpath('./*[@class="note"]')
            if notes:
                pos=a.index(notes[0])
                for n in notes:
                    a.remove(n);content.insert(len(content)-1,n)
                a.insert(pos,d)
            else:
                a.append(d)
        if ident in CONVERSIONS:
            source,day,url=CONVERSIONS[ident]
            d=html.fragment_fromstring(f'<details class="date-detail"><summary>暦日換算（参考）</summary><div><dl><dt>原史料の紀日</dt><dd>{escape(source)}</dd><dt>ユリウス暦</dt><dd>{escape(day)}</dd></dl><p class="calendar-note">中国暦の対応表による参考換算。{link(url,"中国哲学書電子化計劃・該当月の暦日表")}。暦表の復元法・異本については独立した検証未了。</p></div></details>')
            a.append(d)
    return cell

CALENDAR_PAGE=f'''<h1>紀年・暦法の定義・典拠</h1>
<p class="lead">年表の西暦は、各史書の年次を比較するための共通索引です。個々の月日まで西暦に換算したものではありません。</p>
<section class="panel"><h2>年次の扱い</h2><ul>
<li><b>西暦年：</b>史書上の紀年と西暦の慣用対応を採用する。年は1月1日から12月31日の実日付範囲を厳密に示すものではなく、旧暦年の末尾が翌西暦年に入ることがある。年末・年始の記事も既存の史書上の年次に置く。</li>
<li><b>中国：</b>後漢、魏・蜀・呉、西晋の各年号を別々に対応させる。同一年に改元がある場合は両方を掲げる。220年・265年など王朝の交替年も併記する。年号の表示は当該史書の伝統的編年によるもので、改元の公布日・実際の適用範囲までは表さない。</li>
<li><b>朝鮮：</b>『三国史記』本紀と巻29・30年表の王代・在位年を採用。王位継承年は前王・新王を併記する（234年の沙伴王は即位・廃位として表示）。古爾王は原典の古尒王等に対応する表記。史書の紀年であって在位・建国年の歴史的確定を意味しない。</li>
<li><b>月・日・閏月・干支：</b>漢文原文の表記を保存する。月のみ、季節のみ、年不詳の記事は日付を補わない。異なる暦の同じ月名を同じ期間とみなさない。</li>
<li><b>暦日換算：</b>月・干支を指定でき、対応表と照合したものだけ、参考としてユリウス暦の日付を個別に追加する。グレゴリオ暦を混用しない。収録記事の自動一括換算は行っていない（各国の使用暦・異本等の検証が必要）。</li>
</ul></section>
<section class="panel"><h2>異同・改暦の扱い</h2><p>史料間の年次差は、元の配置を残したまま記事の「紀年差あり」「紀年差・比定」「年代比定注意」の折りたたみに示す。年が異なる記事を永久に同一事件と確定する表示ではない。年代幅・年未詳の史料は従来の別掲分類を維持する。</p>
<p>例えば、<a href="/year/168.html#K-GOG-168-01">耿臨（168／169年）</a>、<a href="/year/238.html#C011">倭女王遣使の紀年</a>、<a href="/issues.html#I06">毌丘儉の遠征年代論</a>。暦法を変更した年は各年の折りたたみに注意を表示する（<a href="/year/223.html#chronology">223年</a>、<a href="/year/237.html#chronology">237年</a>、<a href="/year/239.html#chronology">239年</a>等）。</p><p>暦日換算の実例：<a href="/year/168.html#C059">霊帝即位</a>、<a href="/year/280.html#C062">西晋の呉平定</a>。暦表の復元法は別途検証を要する。</p></section>
<section class="panel"><h2>典拠</h2><ul class="sources">
<li>{link(KDB29,"韓国・国史編纂委員会「韓国古代史料DB」『三国史記』巻29 年表上")}：各王の在位年と中国紀年。280年は年表中（巻30）。239年の高句麗欄の電子本文の異同は当該年に注記。</li>
<li>{link(KDB17,"同DB・高句麗本紀第五 東川王11年条")}：景初元年との対応。</li>
<li>台湾教育部『重編國語辭典修訂本』「中國歷代年號表」（{link(MOE1,"前漢～三国（第1頁）")}・{link(MOE2,"三国～晋（第2頁）")}）：年号の元年・末年。改元年は正史本文と照合。260年甘露五年など表の異同は正史本文を優先。</li>
<li>{link(HAN9,"『後漢書』巻9 孝献帝紀")}：189年の年号復旧。</li>
<li>{link(WEI3,"『三国志』巻3 魏書・明帝紀")}、{link(WEI4,"巻4 魏書・三少帝紀")}：景初改暦・夏正復帰・年号異同。</li>
<li>{link(WU2,"『三国志』巻47 呉書・呉主伝")}：黄武二年の乾象暦採用。</li>
<li>{link(JIN3,"『晋書』巻3 武帝紀")}：咸寧・太康の改元と呉平定。</li>
<li>中国哲学書電子化計劃の暦日表：{link(CT168,"建寧元年正月")}・{link(CT280,"太康元年三月")}。参考換算に限る。</li>
<li><a href="/research.html">先行研究</a>・<a href="/sources.html">出典・収録方針</a>・<a href="/audit.html">調査監査</a>：史料間の異同および従来の確認範囲。</li>
</ul></section>'''
