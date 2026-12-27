"""Person index, grounded solely in the yearbook's existing primary-text units.
Catalog fields are editorial name/reading/identification/selection, not a claim about actual ancient pronunciation.
"""
from pathlib import Path
from collections import defaultdict
from copy import deepcopy
import re, unicodedata, csv, json
from people_poc import PERSONS as PROTOTYPES

ROOT=Path(__file__).resolve().parent
GROUPS={'china':'中国','gog':'高句麗','silla':'新羅','baekje':'百済','peoples':'周辺諸族・諸国'}
CAT=ROOT/'person_catalog.tsv'
READING_REVIEW=json.loads((ROOT/'person_reading_review.json').read_text(encoding='utf8'))['people']
# No external material is imported. Distinguish articles about a named person from reign/related context.
BACKGROUND={'背景','参考'}
EXCLUDE_REIGN={'naehae':{'K-SILLA-230-03'},'jobun':{'K-SILLA-247-03','K-SILLA-247-04'}}
# Original-only names and facts omitted from the existing Japanese summary. Extract the primary text faithfully.
FOCUSED={
 ('cheng-xi','C065'):'征北将軍程喜は鮮卑に関する処分を上奏しなかった杜恕を弾劾した。',
 ('du-ji','C065'):'杜恕の父杜畿は公務で水死しており、その功績によって杜恕は死刑を免れたと記される。',
 ('zhong-hui','C066'):'鍾会は蜀に向けた檄文で、魏の徳により肅慎が貢献したと述べた。',
 ('sima-zhao','P042'):'後世の文帝紀（司馬昭）によると、262年の肅慎の朝貢品を魏の天子が大将軍府に帰属させた。',
 ('cao-pi','P038'):'曹丕の魏王時代、濊貊・扶餘などの遣使が文帝紀に記される。',
 ('cao-rui','P039'):'曹叡の青龍4年（236年）に肅慎が楛矢を献上した。',
 ('cao-pi','U073'):'文帝初、田豫らが鮮卑諸部を担当した。',

 ('wang-zan','C003'):'襄平から玄菟郡に置かれた呉使一行について、原文は玄菟太守を王賛と記す。張松から企てを知らされ、士衆を集めて城門を閉じた。',
 ('zhang-song','C003'):'原文に「部中張松」とあり、秦旦らの企てを告げた。王賛はその知らせを受けて城門を閉じた。',
 ('chen-feng','U012'):'呉使謝宏・陳恂らは校尉陳奉を前もって王宮に会わせようとしたが、奉は魏の意向を聞いて戻ったと原文に記される。',
 ('xia-she','P028'):'田豫が通訳夏舎を軻比能の女婿鬱築鞬の部に遣わしたが、夏舎は鬱築鞬に殺されたと原文にある。',
 ('putou','P028'):'田豫は西部鮮卑の蒲頭と泄帰泥を率いて鬱築鞬を討ち、破ったと原文にある。',
 ('wang-jun-jin','C062'):'原文に王濬が舟師を率いて建業の石頭に至り、孫皓が降伏したと記される。',
 ('sun-hao','C062'):'原文に孫皓が王濬の軍門に降ったと記される。',
 ('zhang-liao','P021'):'原文に曹操が張遼を先鋒として烏丸軍を破ったと記される。',
 ('nanshanyu','P010'):'原文では臧旻が南単于とともに鮮卑遠征に派遣された。南単于の個人名は記されない。',
 ('nanshanyu','P017'):'原文は臧旻が南単于を率いて雁門から出たと記す。個人名は記されない。',
 ('nanshanyu','P018'):'原文では臧旻と南単于が雁門塞を出て鮮卑を討ったと記す。個人名は記されない。',
 ('du-p036','P036'):'原文に曹操が「犢等」を討ったと記される。採録範囲では姓名の詳細は不明。',
 ('wang-mi','C021'):'裴注引『世語』は、王頎の字を孔碩とし、晋の永嘉中の王弥がその孫であると記す。対象期間後の系譜情報である。',
 ('he-kan','C039'):'太熙元年（290年）に馬韓が東夷校尉何龕のもとへ献上したと原文にある。280年より後の記述。',
 ('zhang-ju','C053'):'記事の見出しに張純・張挙の反乱とある。採録原文では「純等」とあり、張挙個人の行動は明記されない。',
}
# Additional references for prototype people; the approved prose and event groups are retained.
P_EXTRA={
 'guanqiu-jian':['U049'],
 'dongcheon':['C004','C019','C020','C024','C025','C046','U050','K-GOG-209-01','K-GOG-213-01','K-GOG-224-01','K-GOG-248-02','K-U07'],
 'goi':['K-BAEKJE-239-01','K-BAEKJE-249-01','K-BAEKJE-257-01','K-BAEKJE-259-01','K-BAEKJE-269-01','K-SILLA-240-01','K-SILLA-255-01','K-SILLA-261-01','K-SILLA-266-01','K-SILLA-272-01','K-SILLA-278-01'],
 'tanshihuai':['P010','U069'],
 'seok-uro':['K-SILLA-262-01'], # removed below if not specifically named
}
P_EXTRA['seok-uro']=[]
def text(e):return ' '.join(e.text_content().split())
def japanese(a):
    ps=a.xpath('./p[contains(concat(" ",normalize-space(@class)," ")," translation ") or starts-with(normalize-space(.),"日本語")]')
    if not ps:return ''
    return re.sub(r'^日本語(?:（内容訳）)?\s*[：:]\s*','',text(ps[0]))
def location(a):
    y=a.xpath('ancestor::tr[starts-with(@id,"y")]')
    if y:
        year=int(y[0].get('id')[1:])
        d=a.get('data-date','')
        return year, f'{year}年'+('（比定）' if d in ('B','C') else '')
    span=a.xpath('./p[@class="span"]')
    if span: label=text(span[0]).removeprefix('年代：').strip()
    else:
        h=a.xpath('./h4|./h3')
        label=text(h[0]).split(' — ')[0] if h else '年代不詳'
    return 9999,label
def reading_key(s):
    # Goju-on primary comparison: base kana first, then voiced/small kana as secondary.
    # NFKC folds halfwidth; NFD removes dakuten/handakuten for primary ordering.
    s=unicodedata.normalize('NFKC',s)
    s=''.join(chr(ord(c)-96) if 'ァ'<=c<='ヶ' else c for c in s)
    little=str.maketrans('ぁぃぅぇぉっゃゅょゎ','あいうえおつやゆよわ')
    n=unicodedata.normalize('NFD',s)
    base=''.join(c for c in n if not unicodedata.combining(c)).translate(little)
    # Compare long mark as preceding vowel; rare in the present Japanese reading keys.
    return base,s
def sort_person(p):
    # Multiple readings remain searchable, but only the first is used to place one person in the index.
    primary=re.split(r'[/／]',p['reading'],maxsplit=1)[0].strip()
    return (reading_key(primary),p['name'],p['slug'])
def get_names(p):
    # Only use multi-character aliases for selecting sentences. Avoid generic titles and one-character text.
    names=[p['name'].split('（')[0]]
    names += re.split('[、／]',p['aliases'])
    return [n.split('（')[0].strip() for n in names if len(n.split('（')[0].strip())>=2]
def excerpts(p,a,limit=250):
    if (p["slug"],a.get("id")) in FOCUSED:return FOCUSED[(p["slug"],a.get("id"))]
    value=japanese(a)
    if not value:return '漢文原文を参照。'
    # For long passages, prioritize sentences in which the person's name (or a genuine alias) appears.
    if len(value)<=limit:return value
    sentences=[s for s in re.split(r'(?<=。)',value) if s]
    names=get_names(p)
    selected=[s for s in sentences if any(n in s for n in names)]
    if not selected:
        # For longer reign/relationship descriptions, give an explicitly labeled excerpt rather than asserting that
        # the person performed every action in that article.
        selected=sentences[:2]
    out=''.join(selected)
    if len(out)>limit:
        # Preserve as much of the relevant text as possible. A visible indication makes truncation explicit.
        out=out[:limit].rstrip('、。')+'…（記事抜粋）'
    elif out!=value:out+='（記事抜粋）'
    return out
def title_for(p,a,s):
    if p['scope'] in BACKGROUND: return '系譜・回顧・比較例'
    if p['scope']=='関連':return '史料中の関連記述'
    if p['scope']=='年代未確定':return '年未詳の関連記述'
    for patterns,label in [
        (('死去','薨去','薨ず','戦死'),'死去・継承の記録'),
        (('即位','擁立','太子'),'王位・継承に関する記録'),
        (('任命','任じ','封じ','昇進','任官'),'任官・封爵'),
        (('遣使','使者','派遣','朝貢','献上','入貢'),'遣使・通交'),
        (('戦い','侵入','攻撃','迎撃','討伐','討ち','襲','出兵','降伏'),'軍事・外交関係'),
        (('祭祀','祭る','参拝'),'祭祀の記録'),
        (('旱魃','飢饉','日食','地震','彗星'),'治世・天変記事'),
        (('狩猟','閲兵'),'狩猟・閲兵'),
        (('救済','赦免','租調','政務'),'国政・民政'),
        (('系譜','娘','息子','父','母'),'系譜・関係人物'),
    ]:
        if any(t in s for t in patterns):return label
    return '史料の記述'
def make_events(p,arts,ids):
    dates=defaultdict(list)
    for ident in ids:
        y,d=location(arts[ident])
        dates[(y,d)].append(ident)
    events=[]
    for (y,d),group in sorted(dates.items(),key=lambda x:(x[0][0],x[0][1])):
        parts=[]
        for ident in group:
            s=excerpts(p,arts[ident])
            if s not in parts:parts.append(s)
        title=title_for(p,arts[group[0]],parts[0])
        # Distinguish excerpts from distinct sources without suggesting their narratives are identical.
        summary=' ／ '.join(parts)
        if not any(n in summary for n in get_names(p)):
            summary='関連する記事の内容：'+summary
        events.append((d,title,summary,group))
    return events
def catalog(doc):
    records=doc.xpath('//article[@id][.//*[@class="original"]]')
    arts={a.get('id'):a for a in records}
    assert len(arts)==len(records),(len(arts),len(records))
    persons=[]
    for p in deepcopy(PROTOTYPES):
        p['scope']='活動'
        p['reading_status']='暫定'
        used={i for e in p['events'] for i in e[3]}
        extra=list(dict.fromkeys(i for i in P_EXTRA.get(p['slug'],[]) if i not in used))
        p['events']+=make_events(p,arts,extra)
        persons.append(p)
    for line in CAT.read_text(encoding='utf8').splitlines():
        if not line or line.startswith('#'):continue
        slug,group,name,reading,aliases,role,overview,note,refs,scope=line.split('|')
        p=dict(slug=slug,group=group,name=name,reading=reading,aliases=aliases,role=role,overview=overview,details=note,scope=scope)
        p['reading_status']='要確認' if group!='china' or any(c in name for c in '衜頎瓘龕邕旻稠冑敞') or '（' in name else '暫定'
        ids=[]
        for i in refs.split():
            if i.startswith('@'):
                match=re.fullmatch(r'@(gog|silla|baekje):(\d+)-(\d+)',i);assert match,i
                g,start,end=match.groups()
                ids.extend(i for i in arts if (m:=re.fullmatch(r'K-'+g.upper()+r'-(\d+)-\d+',i)) and int(start)<=int(m[1])<=int(end) and i not in EXCLUDE_REIGN.get(slug,set()))
            else:ids.append(i)
        ids=list(dict.fromkeys(ids))
        assert all(i in arts for i in ids),(slug,ids)
        assert ids,(slug,'no refs')
        years=sorted({location(arts[i])[0] for i in ids if location(arts[i])[0]!=9999})
        if years:
            p['period']=(str(years[0])+'年の関連記事' if len(years)==1 else f'{years[0]}～{years[-1]}年の関連記事')
            if any(location(arts[i])[0]==9999 for i in ids):p['period']+='・年未詳記事'
        else:p['period']='年未詳・別掲記事'
        if scope in BACKGROUND:p['period']+='（参照記事の掲載位置。本人の活動年ではない）'
        if not note:
            p['details']='本サイトに採録した記事の記述に基づく。生没年や他史料における経歴はここでは補っていない。'
        p['events']=make_events(p,arts,ids)
        persons.append(p)
    for p in persons:
        if READING_REVIEW.get(p['slug'])==[p['name'],p['reading'],p['aliases']]:
            p['reading_status']='確認済み（索引用）'
    assert len({p['slug'] for p in persons})==len(persons)
    assert all(p['reading'] and p['events'] and p['group'] in GROUPS for p in persons)
    return sorted(persons,key=sort_person)
def write_reading_csv(persons,path):
    fieldnames=['人物ID','分野','人物名（漢字）','読み（ひらがな）','異名・異表記','区分','読みの確認','修正後人物名','修正後読み','修正・追記欄']
    with open(path,'w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(fieldnames)
        for group in GROUPS:
            for p in persons:
                if p['group']!=group:continue
                w.writerow([p['slug'],GROUPS[group],p['name'],p['reading'],p['aliases'],p['scope'],p['reading_status'],'','',''])
