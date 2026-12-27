"""Add the two missing Mingnim Dapbu excerpts and record the biography review.
Ancient texts are transcribed from the National Institute of Korean History DB.
Editorial notes distinguish transmitted events, chronological inference and later sources.
"""
from html import escape
from lxml import html
from additions import entry

DB = 'https://db.history.go.kr/ancient/level.do?levelId='
COMPARE = 'https://db.history.go.kr/item/compareViewer.do?levelId='
W45 = 'https://zh.wikisource.org/wiki/三國史記/卷45'
W48 = 'https://zh.wikisource.org/wiki/三國史記/卷48'
SAND = 'https://db.history.go.kr/common/compareViewer.do?levelId=sg_045_0070_0060&type=ancient'
HISTORY = '''<section class="panel"><h2>2026年12月26日｜列伝の収録照合・出典補完</h2><ul><li>対象期間に具体的な活動記事を持つ5伝・6人の照合結果を反映。明臨答夫伝の172・179年相当記事を独立出典として追加（年次302、別掲78、計380原文収録単位）。同じ事件の別出典であり、独立した事件の新規発見ではない。</li><li>172年の記事に耿臨の名を確認。168／169年の耿臨記事と相互参照し、史料上の記述と編者による同定の可能性を区別。</li><li>勿稽子伝2件をB（本紀による年代比定）に変更。乙巴素伝の人名異文と沙梁伐国の249年説を注記し、補遺の配置を維持。</li></ul><p><a href="/audit.html#biography-audit">列伝の照合結果・対象範囲</a></p></section>'''

RAW172 = '漢玄莬郡大守耿臨發大兵，欲攻我。王問羣臣戰守執便，衆議曰：「漢兵恃衆輕我。若不出戰，彼以我爲怯，數來。且我國山險而路隘。此所謂一夫當関，萬夫莫當者也。漢兵雖衆，無如我何。請出師禦之。」荅夫曰：「不然。漢國大民衆。今以強兵逺闘，其鋒不可當也。而又兵衆者冝戰，兵小者冝守，兵家之常也。今漢人千里轉糧，不能持久。若我深溝髙壘，清野以待之，彼必不過旬月，饑困而歸。我以勁卒迫之，可以得志。」王然之，嬰城固守。漢人攻之，不克。士卒饑餓，引還。荅夫帥師數千騎追之，戰於坐原。漢軍大敗，匹馬不反。王大恱，賜荅夫坐原及質山爲食邑。'
RAW179 = '十五年秋九月卒，年百十三歳。王自臨慟，罷朝七日，以禮葬於質山，置守墓二十家。'
EXISTING = [
 ('明臨答夫（荅夫）','高句麗','45','172・179年',['K-GOG-172-02','K-GOG-179-02'],'2単位を追加。172年の指揮官名は列伝独自。'),
 ('乙巴素','高句麗','45','190～191・203年',['K-GOG-191-03','K-GOG-203-02'],'2単位収録済み。人名異文を注記。'),
 ('密友・紐由','高句麗','45','246年',['K-GOG-246-02'],'1単位収録済み。'),
 ('昔于老','新羅','45','231～253年・沾解王代・味鄒王代',['K-SILLA-231-02','K-SILLA-233-02','K-SILLA-244-02','K-SILLA-245-02','K-SILLA-253-02','K-U02','K-U03','K-U04'],'8単位収録済み（編者評1件を含む）。沙梁伐国を注記。'),
 ('勿稽子','新羅','48','209・212年（本紀から比定）',['K-SILLA-209-02','K-SILLA-212-02'],'2単位収録済み。両方を年代分類Bに修正。'),
]

def apply_biography_audit(doc):
    def get(id): return doc.xpath('//*[@id=$id]',id=id)[0]
    def fragment(s): return html.fragment_fromstring(s)
    def detail(a,title,body):
        a.append(fragment(f'<details class="date-detail"><summary>{title}</summary><div>{body}</div></details>'))
    def alink(id,label): return f'<a href="#{id}">{escape(label)}</a>'
    def ext(url,label): return f'<a href="{escape(url)}">{escape(label)}</a>'
    def rel(a,targets):
        a.append(fragment('<p class="source">関連史料：'+ ' ／ '.join(alink(id,label) for id,label in targets)+'</p>'))
    def ref(y,cl,id,label,desc=''):
        cell=get('y'+str(y)).xpath(f'./td[@class="{cl}"]')[0]
        old=cell.xpath('./div[@class="related"]')
        if old and old[0].xpath('.//ul'): ul=old[0].xpath('.//ul')[0]
        else:
            d=fragment('<div class="related"><b>関連史料（年次の断定ではない）</b><ul></ul></div>')
            cell.append(d); ul=d[1]
        if not ul.xpath('.//a[@href=$h]',h='#'+id):
            ul.append(fragment(f'<li>{alink(id,label)}'+(' — '+escape(desc) if desc else '')+'</li>'))
    # New articles follow their annal counterparts.
    a=entry('K-GOG-172-02','高句麗・後漢｜明臨答夫（明臨荅夫）伝・坐原の戦い',
            '三国史記 巻45 列伝第五・明臨答夫伝',DB+'sg_045_0060_0030',RAW172,
            '後漢の玄菟郡太守・耿臨が大軍を発して高句麗を攻めようとした。王が戦うか守るかを諮ると、群臣は険しい地形を利用して迎撃するよう主張した。明臨答夫は漢軍の強さと遠距離の補給負担を指摘し、守備を固め、敵に食糧を得させず疲弊を待つよう進言。王が採用すると漢軍は攻略できず、飢えて撤退した。答夫は坐原で漢軍を破り、王から坐原・質山を食邑として与えられた。',
            '',date='B',typ='三国史記・列伝（本紀との別出典）')
    get('K-GOG-172-01').addnext(a)
    detail(a,'年代・耿臨の同定に注意',
           '<p>列伝本文に年・月の明記がないため、巻16新大王8年冬11月条（172年）と対応させた。巻16の同条には指揮官名がない。列伝には耿臨とあるが、国史編纂委員会の注114・115は編者が新大王4年の耿臨と同定した可能性を指摘する。168／169年の敗戦・降服記事と172年の勝利記事は別の記述として保持し、同じ人物の再遠征が史実として確定したとは扱わない。172年の遠征を裏付ける中国側の同年記事は確認できていない。</p><p>'+ext(COMPARE+'sg_045r_0060_0030','国史編纂委員会・注114、115')+'</p>')
    detail(a,'原典・底本の表記',
           '<p>国史編纂委員会の漢文（0030～0080）を結合し、句読点・空白を整えた。「玄莬／玄菟」「大守／太守」「執／孰」「小／少」等の異文は原典・校勘を参照。「大守」は太守、「戦守執便」は戦守孰便の意に解する。</p><p>'+ ' ／ '.join(ext(DB+'sg_045_0060_'+n,label) for n,label in [('0030','侵攻'),('0040','群臣の議'),('0050','答夫の議'),('0060','退却'),('0070','坐原'),('0080','食邑')])+' ／ '+ext(W45,'維基文庫・巻45')+'</p>')
    rel(a,[('K-GOG-172-01','172年 高句麗本紀'),('K-GOG-168-01','168年 高句麗本紀・耿臨'),('C060','169年 後漢書・耿臨'),('C061','169年 三国志・耿臨')])
    rel(get('K-GOG-172-01'),[('K-GOG-172-02','明臨答夫伝（耿臨を明記）')])
    for id in ['K-GOG-168-01','C060','C061']:
        rel(get(id),[('K-GOG-172-02','172年相当 明臨答夫伝（耿臨の同定注意）')])
    a=entry('K-GOG-179-02','高句麗｜明臨答夫（明臨荅夫）伝・死去',
            '三国史記 巻45 列伝第五・明臨答夫伝',DB+'sg_045_0060_0090',RAW179,
            '新大王15年秋9月、明臨答夫が113歳で死去した。王は自ら弔問して悲しみ、7日間朝会を休んだ。礼に従って質山に葬り、墓を守る20家を置いた。',
            '',typ='三国史記・列伝（本紀との別出典）')
    get('K-GOG-179-01').addnext(a)
    detail(a,'本紀との対照','<p>本紀の179年9月条と同じ出来事。年齢を含め史書上の記載であり、史実性の確定ではない。列伝の冒頭の国相就任は本紀166年に対応し、対象期間外のため年次記事に追加しない。</p><p>'+ext(COMPARE+'sg_045r_0060_0090','国史編纂委員会・本文と訳注')+' ／ '+ext(W45,'維基文庫・巻45')+'</p>')
    rel(a,[('K-GOG-179-01','179年 高句麗本紀')])
    rel(get('K-GOG-179-01'),[('K-GOG-179-02','明臨答夫伝（同年9月）')])
    # Preserve the existing ancient readings; do not convert the base text to another edition.
    a=get('K-GOG-191-03')
    detail(a,'乙巴素伝｜人名の異文（於畀留）',
           '<p>参照した維基文庫本文は「沛者於畀留於卑留」。国史編纂委員会の電子本文は「沛者於㫒留」（校勘：活字本では昇）。同一の外戚の人物名の異表記・重出の可能性があり、別人2名とは扱わない。基礎本文を保持し、内容訳の沛者・於畀留も維持する。版の原画像を通じた確定は未了。</p><p>'+ext(DB+'sg_045_0020_0020','国史編纂委員会・原文と校勘')+' ／ '+ext(W45,'維基文庫・巻45')+'</p>')
    # Dated placement available from annals, but not explicitly in these biography passages.
    for y,explain in [(209,'本文は奈解尼師今時とのみ記す。巻2奈解尼師今14年（209年）の浦上八国・加羅救援記事と照合して配置。列伝の阿羅国・王孫捺音など、本紀との相違は保持する。'),(212,'本文は「後三年」とする。最初の事件を209年とする本紀による比定、および巻2奈解尼師今17年（212年）の竭火城記事に対応させる。')]:
        a=get(f'K-SILLA-{y}-02')
        assert a.get('data-date')=='A'
        a.set('data-date','B')
        detail(a,'<span class="chronology-chip">B｜他記述による年代比定</span>',
               '<p>'+escape(explain)+' 列伝自身が絶対年または在位何年と明記したわけではない。従来の年表配置は維持する。</p><p>'+alink(f'K-SILLA-{y}-01',f'{y}年の新羅本紀')+' ／ '+ext(W48,'巻48・勿稽子伝')+'</p>')
    a=get('K-U02')
    detail(a,'後世の史書による249年説（年未詳のまま）',
           '<p>国史編纂委員会の昔于老伝注142は、後世の『三国史節要』巻3・沾解王3年（249年）正月条と『東国通鑑』巻3・同年春条を挙げる。『三国史記』列伝そのものは沾解王在位中とのみ記すので年未詳の補遺（B）に維持する。249年は後世の編年による参照先であり、原典に年明記があるわけではない。両後世史書の該当本文は未直接照合（国史編纂委員会の訳注を根拠とする）。</p><p>'+ext(SAND,'国史編纂委員会・昔于老伝注142、144')+' ／ '+alink('K-U05','巻34 地理一・尚州（沙伐国）')+'</p>')
    ref(249,'silla','K-U02','沙梁伐国討伐（昔于老伝）','後世史書の249年説。列伝自体は年未詳。')
    ref(249,'baekje','K-U02','沙梁伐国の百済帰属（昔于老伝）','249年は後世史書の編年。')
    # Five biographies and six main figures; the report is not a fresh full sweep of all ten volumes.
    audit='''<section class="panel" id="biography-audit"><h2>列伝の収録照合（168～280年）</h2>
    <p><strong>独立した事件の未収録：共有された照合結果では0件。列伝出典の未収録：2件（補完済み）。</strong> 列伝は巻41～50。対象期間中の具体的活動が記録された主要人物として抽出されたのは巻45の4伝・5人（高句麗4人、新羅1人）、巻48の1伝・1人（新羅）。百済の主役は該当なし。列伝主役以外の人物、関連する故事・追記は別とする。</p>
    <div class="facts"><div><strong>5</strong><span>対象列伝</span></div><div><strong>6</strong><span>主要人物</span></div><div><strong>15</strong><span>列伝収録単位（編者評1含む）</span></div></div>
    <p>共有された照合結果（年次10、補遺3の13単位）を現行ページのIDと照合し、巻45・48の公開漢文と追加・修正箇所の韓国国史編纂委員会データベースを確認した。明臨答夫伝の2単位を追加したため、列伝の年次12、補遺3となる。これは事件の件数ではなく別出典を含む収録単位。</p><ul class="topiclist">'''
    for name,country,vol,year,ids,note in EXISTING:
        audit+=f'<li><strong>{escape(name)}（{country}・巻{vol}）</strong>　<small>{escape(year)}</small><p>{escape(note)}</p><p>'+ ' ／ '.join(alink(id,id) for id in ids)+'</p></li>'
    audit+='''</ul><h3>確認範囲・除外条件</h3><p>明臨答夫の166年の国相就任は期間外。昔于老の妻の活動は味鄒王代（262～284年）で年未詳のため補遺。首露王の建国（42年）、都弥の蓋婁王代（128～166年）など、期間内の具体的事件が特定できない記述は年次記事に追加しない。列伝全10巻の確認結果は共有された調査に基づくもので、ここで全巻の異本・全文照合を独立再実施したわけではない。東洋文庫版列伝の写真は未照合。</p><p>原典：'''+ext(W45,'巻45 列伝第五')+' ／ '+ext(W48,'巻48 列伝第八')+' ／ '+ext(COMPARE+'sg_045r_0060_0030','韓国国史編纂委員会・明臨答夫伝')+'</p></section>'
    get('audit').insert(1,fragment(audit))
    # The photograph audit counts describe its time of review, not totals after new biographies.
    photo=get('photo-audit')
    for p in photo.xpath('./p'):
        if p.text and '既存の三国史記年次記事201単位' in p.text:
            p.text=p.text.replace('既存の三国史記年次記事201単位','写真照合時点の三国史記年次記事201単位')
        if p.text and '特に写真未提供の列伝・雑志は別途調べる必要がある。' in p.text:
            p.text=p.text.replace('特に写真未提供の列伝・雑志は別途調べる必要がある。','写真未提供の列伝は公開原典による別途照合（列伝の収録照合を参照）、雑志は追加調査の対象。')
    return {'new_originals':2,'biography_records':sum(len(e[4]) for e in EXISTING),'modified_dates':2}
