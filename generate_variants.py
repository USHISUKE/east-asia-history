"""Generate the search-only character folding map; source text is never modified."""
import bz2, json
from pathlib import Path
parent={}
def root(x):
    parent.setdefault(x,x)
    while parent[x]!=x:
        parent[x]=parent[parent[x]]
        x=parent[x]
    return x
def union(a,b):
    a,b=root(a),root(b)
    if a!=b:parent[max(a,b)]=min(a,b)
ROOT=Path(__file__).resolve().parent
OUT=ROOT/'assets/variants.json'
p=Path('/usr/share/unicode/Unihan_Variants.txt.bz2')
# Without the Unihan package (e.g. Windows), extend the committed map instead of rebuilding it.
if not p.is_file():
    for a,b in json.loads(OUT.read_text(encoding='utf-8')).items():union(a,b)
for line in bz2.open(p,'rt') if p.is_file() else ():
    if line.startswith('#') or not line.strip():continue
    a,k,b=line.strip().split('\t')
    if k not in ('kSimplifiedVariant','kTraditionalVariant'):continue
    for c in b.split():
        union(chr(int(a[2:],16)), chr(int(c.split('<')[0][2:],16)))
# Frequently encountered Japanese shinjitai, kyujitai and Chinese variants.
groups='''儉倹俭 國国 體体 广廣広 邊邉辺边 龍竜龙 鐵鉄铁 齊斉齐 圖図图 會会 譯訳译 臺台 萬万 與与 孫孙 吳呉吴 濟済济 麗丽 驪骊 壽寿寿 髙高 髮髪发 發発发 盧卢 劉刘 來来 內内 縣県县 廳庁厅 廢廃废 戰戦战 變変变 實実实 學学 觀観观 權権权 傳伝传 團団团 錄録录 醫医 醫毉 當当 兩両两 據拠据 擧舉挙举 穩穏稳 圍囲围 壓圧压 驗験验 驅駆驱 續続续 鑄鋳铸 歸帰归 顏顔颜 聲声 聽聴听 總総总 絲糸丝 絕絶绝 產産产 眾衆众 禪禅禅 禮礼 經経经 緯纬 藝芸艺 眞真 縱縦纵 聯联 價価价 澤沢泽 賣売卖 買买 齒歯齿 讀読读 號号 處処处 盡尽 參参 亂乱 獨独独 儘尽 濕湿 營営营 曉暁晓 舊旧 寶宝 燒焼烧 顯顕显 覺覚觉 餘余 錢銭钱 岁歳歲 歲歳岁 應応应 繪絵绘 靜静 劍剣剑 殺杀 東东 遼辽 亞亜亚 滿満满 彌弥 祕秘 衞衛卫 觸触 覽覧览 雜雑杂 魚鱼 寫写 擇択择 門门 練练 緒绪 島岛 險険险 燈灯 獻献 細细 蠻蛮 權権权 給给 從従从 斷断 讓譲让 館馆 稱称稱 勞労劳 釋釈释 釼劍剣 剝剥 悅悦 勸勧劝 獎奨奖 罰罚 滅灭 輕軽轻 舍舎 鐘钟 鎭鎮镇 槪概 畫画 點点 黨党 開开 階阶 雙双 舉挙举 屬属 紛纷 憲宪 祿禄 厚厚 黎黎 攝摂摄 懷懐怀 懼惧 臨临 蕭萧 曆暦历 歷歴历 乘乗 騎骑 騰腾 駿骏 馬马 鳥鸟 烏乌 諸诸 詔诏 說説说 語语 謂谓 類类 論论 諫谏 請请 議议 轄辖 輿舆 車车 轉転转 載载 轟轰 鬭鬥闘斗 騷騒骚 臟臓脏 脫脱 術术 複复 復复 褒襃 夾夹 華华 華花'''.replace(' 華花','').split()
# Japanese new/old forms not linked by Unihan simplified/traditional data. Same character only:
# pairs that would mix in a different character (弁/辯辨瓣, 予/豫, 欠/缺, 徴/徵=征, 麺/麵=面) are left out.
groups+='''悪惡 壱壹 隠隱 栄榮 駅驛 円圓 塩鹽 縁緣 艶艷 桜櫻 仮假 壊壞 拡擴 岳嶽 楽樂 渇渴 巻卷 陥陷 寛寬 関關
歓歡 気氣 戯戲 犠犧 郷鄕 勲勳 薫薰 恵惠 掲揭 渓溪 蛍螢 継繼 鶏鷄雞 撃擊 研硏 圏圈 検檢 厳嚴 戸戶 娯娛 効效 鉱鑛 黒黑
砕碎 斎齋 剤劑 桟棧 賛贊 児兒 収收 渋澁 獣獸 粛肅 緒緖 叙敍敘 渉涉 浄淨 剰剩 畳疊 縄繩 壌壤 嬢孃 醸釀 慎愼 粋粹 酔醉
穂穗 髄髓 瀬瀨 専專 繊纖 荘莊 捜搜 挿插 巣巢 曽曾 痩瘦 増增 蔵藏 即卽 対對 帯帶 滝瀧 単單 弾彈 遅遲 痴癡 勅敕
逓遞 稲稻 闘鬪 徳德 弐貳 悩惱 脳腦 覇霸 拝拜 抜拔 晩晚 浜濱 瓶甁 払拂 仏佛 併倂 並竝 餅餠 歩步 豊豐 翻飜 毎每
黙默 薬藥 揺搖 様樣 頼賴 猟獵 涙淚 塁壘 戻戾 霊靈 齢齡 錬鍊 郎郞 青靑 清淸 尚尙 群羣 氷冰 隣鄰 窓窗 飲飮 姫姬 尭堯
槙槇 巌巖 篭籠 蝋蠟 頬頰 潅灌 諌諫 峰峯 島嶋 尓爾 并幷'''.split()
for g in groups:
    for c in g[1:]:union(g[0],c)
mapping={c:root(c) for c in parent if c!=root(c)}
OUT.write_text(json.dumps(mapping,ensure_ascii=False,separators=(',',':')),encoding='utf8',newline='\n')
print(len(mapping))
