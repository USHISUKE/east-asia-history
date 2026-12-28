(()=>{
"use strict";
const $=id=>document.getElementById(id);
const BASE=new URL(".",document.currentScript.src).pathname;
const labels={A:"A 遺跡位置",B:"B 概略・有力説",C:"C 異説・候補",D:"D 地域の目安",E:"E 比定根拠未確認"};
const colors={A:"#286d63",B:"#a26927",D:"#627eaa"};
const groupNames={china:"中国",gog:"高句麗",silla:"新羅",baekje:"百済",peoples:"周辺諸族・諸国"};
const FIRST=168,LAST=280,PAGE_SIZE=20;
let data,placeById,articleById,map,layer,markerById=new Map(),mode="single",year=168,start=168,end=280,filter="all",query="",selected=null,activeArticle=null,articleQuery="",page=1;
let drawnGroups=[],drawnZoom=null;


const collator=new Intl.Collator("ja",{usage:"sort",sensitivity:"variant"});
const readingKey=s=>String(s??"").normalize("NFKC").trim().replace(/[ァ-ヶ]/g,c=>String.fromCharCode(c.charCodeAt(0)-0x60));
function comparePlaces(a,b){return collator.compare(readingKey(a.reading),readingKey(b.reading))||collator.compare(a.name,b.name)||a.id.localeCompare(b.id)}
function recordHref(r){return r.url}
function recordLink(txt,r){return link(txt,recordHref(r),undefined,false)}
// Never put the typed search text in the URL: the access counter receives the URL and the referrer.
function persistState(){
 const p=new URLSearchParams();
 if(mode==="single")p.set("year",String(year));else {p.set("mode",mode);if(mode==="range"){p.set("from",String(start));p.set("to",String(end))}}
 if(activeArticle)p.set("article",activeArticle);
 if(selected)p.set("place",selected);
 if(filter!=="all")p.set("filter",filter);if(page>1)p.set("page",String(page));
 history.replaceState(null,"",location.pathname+"?"+p.toString()+location.hash);
}
function elem(tag,cls,txt){const e=document.createElement(tag);if(cls)e.className=cls;if(txt!==undefined)e.textContent=txt;return e}
function link(txt,href,cls,newTab=true){const a=elem("a",cls,txt);a.href=href;if(newTab){a.target="_blank";a.rel="noopener noreferrer"}return a}
function button(txt,cls,fn){const b=elem("button",cls,txt);b.type="button";b.addEventListener("click",fn);return b}
function badge(p){return elem("span","badge "+p.certainty,labels[p.certainty])}
function yearsFor(p){return [...new Set(p.articleIds.map(id=>articleById.get(id)?.year).filter(Number.isFinite))].sort((a,b)=>a-b)}
function recordInPeriod(r){return mode==="all"&&Number.isFinite(r.year)||mode==="undated"&&!Number.isFinite(r.year)||mode==="single"&&r.year===year||mode==="range"&&r.year>=start&&r.year<=end}
function matchesYear(p){return p.articleIds.some(id=>recordInPeriod(articleById.get(id)))}
let variants={};
function norm(s){return Array.from(readingKey(s).toLowerCase().replace(/[\s・]/g,""),c=>variants[c]||c).join("")}

function matchesQuery(p){return !query||norm([p.name,p.reading,p.aliases,p.modern].join(" ")).includes(norm(query))}
function visible(){return data.places.filter(p=>matchesYear(p)&&matchesQuery(p)&&(!activeArticle||p.articleIds.includes(activeArticle))&&(filter==="all"||Boolean(p.coord)===(filter==="mapped"))).sort(comparePlaces)}
function setPressed(selector,test){document.querySelectorAll(selector).forEach(b=>b.setAttribute("aria-pressed",String(test(b))))}
function normalizeSelection(){const v=visible();if(!v.some(p=>p.id===selected))selected=v.find(p=>p.coord)?.id||v[0]?.id||null}
function resetPage(){page=1;normalizeSelection()}
function periodDisplay(){
 $("mode").value=mode;$("year-select").value=String(year);$("range-start").value=String(start);$("range-end").value=String(end);
 $("single-controls").hidden=mode!=="single";$("range-controls").hidden=mode!=="range";
 $("prev-year").disabled=year===FIRST;$("next-year").disabled=year===LAST;
 const a=$("year-link");a.hidden=mode!=="single";a.textContent=year+"年の年表を開く";a.href=BASE+"year/"+year+".html";
 $("undated-links").hidden=mode!=="undated";$("period-links").hidden=mode!=="single"&&mode!=="undated";
 const rs=data.articles.filter(recordInPeriod);
 const label=mode==="undated"?"年代不詳・補遺":mode==="single"?year+"年":mode==="range"?start+"～"+end+"年":"168～280年（年次記事）";
 $("period-note").textContent=label+"｜"+rs.length+"記事";

}
function changePeriod(){activeArticle=null;articleQuery="";$("article-search").value="";resetPage();render(true)}
function resetSearch(){filter="all";query="";$("q").value="";setPressed("[data-filter]",b=>b.dataset.filter==="all")}
function focusPlace(id,scroll=false){
 const p=placeById.get(id);if(!p)return;if(!matchesYear(p))mode=yearsFor(p).length?"all":"undated";
 activeArticle=null;resetSearch();articleQuery="";$("article-search").value="";selected=id;page=Math.floor(visible().findIndex(v=>v.id===id)/PAGE_SIZE)+1;render(false);selectPlace(id,scroll);
}
function selectPlace(id,fromIndex=false){
 selected=id;renderDetail();const i=visible().findIndex(p=>p.id===id);if(i>=0)page=Math.floor(i/PAGE_SIZE)+1;renderPlaces();
 const p=placeById.get(id);if(p.coord&&map){
  const z=p.certainty==="A"?Math.max(map.getZoom(),12):Math.max(map.getZoom(),8);
  map.closePopup();map.setView(p.coord,z,{animate:false});if(drawnZoom!==map.getZoom())drawMarkers();
  const marker=markerById.get(id);if(marker)marker.openPopup();
 }
 if(fromIndex&&matchMedia("(max-width:760px)").matches)$("detail").scrollIntoView({behavior:"smooth",block:"start"});persistState();
}
// Start around East Asia; distant places (e.g. the Western Regions) are shown by the fit button or when one article is selected.
const inEastAsia=([lat,lon])=>lat>=28&&lat<=50&&lon>=110&&lon<=142;
function fitPoints(everything=false){if(!map)return;let coords=visible().filter(p=>p.coord).map(p=>p.coord);if(!everything&&!activeArticle){const near=coords.filter(inEastAsia);if(near.length)coords=near}if(!coords.length){map.setView([39.9,126.4],5,{animate:false});return}if(coords.length===1)map.setView(coords[0],7,{animate:false});else map.fitBounds(L.latLngBounds(coords).pad(.16),{padding:[22,25],maxZoom:7,animate:false})}
function addMap(){
 if(typeof L==="undefined"){$("map").textContent="地図の読み込みに失敗しました。地名索引は利用できます。";return}
 map=L.map("map",{scrollWheelZoom:false,preferCanvas:false,minZoom:3,maxZoom:17,zoomControl:true}).setView([39.9,126.4],5);
 const tiles=L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png",{maxZoom:19,attribution:'© <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a> contributors'}).addTo(map);
 tiles.on("tileerror",()=>{$("tile-error").hidden=false});
 tiles.on("load",()=>{if(document.querySelector("#map .leaflet-tile-loaded"))$("tile-error").hidden=true});
 layer=L.layerGroup().addTo(map);map.on("zoomend",()=>{if(drawnZoom!==map.getZoom())drawMarkers()});
}
// Group nearby display symbols by projected screen distance, not historical geography.
function cluster(ps,zoom){
 // Each group keeps a fixed anchor, so a chain of neighbours cannot merge a whole region into one symbol.
 const groups=[];
 for(const p of ps){const px=map.project(p.coord,zoom);let best=null,near=54;for(const g of groups){const d=g.anchor.distanceTo(px);if(d<near){near=d;best=g}}if(best)best.members.push(p);else groups.push({anchor:px,members:[p]})}
 return groups.map(g=>g.members);
}
function drawMarkers(){
 if(!map)return;
 layer.clearLayers();markerById=new Map();const ps=visible().filter(p=>p.coord);drawnZoom=map.getZoom();drawnGroups=cluster(ps,drawnZoom);
 const showLabels=drawnGroups.length<=10;
 for(const members of drawnGroups){
  if(members.length>1){
   const center=[members.reduce((n,p)=>n+p.coord[0],0)/members.length,members.reduce((n,p)=>n+p.coord[1],0)/members.length];
   const icon=L.divIcon({className:"cluster-marker",html:String(members.length),iconSize:[38,38],iconAnchor:[19,19]});
   const marker=L.marker(center,{icon,title:members.length+"地名の集合",keyboard:true});marker.addTo(layer);
   const popup=elem("div","cluster-popup");popup.append(elem("h3","",members.length+"地名"),elem("p","","地点を選択すると詳細を表示します。"));
   const list=elem("div","cluster-list");members.forEach(p=>list.append(button(p.name,"",()=>selectPlace(p.id,true))));popup.append(list);
   popup.append(button("この集合を拡大","",()=>{map.closePopup();map.fitBounds(L.latLngBounds(members.map(p=>p.coord)),{padding:[40,40],maxZoom:Math.min(17,Math.max(12,map.getZoom()+2)),animate:false})}));
   marker.bindPopup(popup);members.forEach(p=>markerById.set(p.id,marker));continue;
  }
  const p=members[0],color=colors[p.certainty]||"#667680";
  const marker=p.radius?L.circle(p.coord,{radius:p.radius,color,weight:2,opacity:.9,dashArray:"5 5",fillColor:color,fillOpacity:.15}):L.circleMarker(p.coord,{radius:7,color:"#fff",weight:2,fillColor:color,fillOpacity:1});
  const popup=elem("div");popup.append(elem("h3","",p.name),badge(p),elem("p","",p.modern),button("地名詳細・関連記事を見る","",()=>selectPlace(p.id,true)));
  marker.bindPopup(popup);marker.on("click",()=>{selected=p.id;renderDetail();const i=visible().findIndex(v=>v.id===p.id);page=Math.floor(Math.max(0,i)/PAGE_SIZE)+1;renderPlaces();persistState()});
  marker.addTo(layer);markerById.set(p.id,marker);
  marker.bindTooltip(p.name,{permanent:showLabels,direction:"top",offset:[0,-8],opacity:1});
 }
 const clusters=drawnGroups.filter(g=>g.length>1).length;
 $("map-status").textContent="地図 "+ps.length+"地名 / 関連 "+visible().length+"地名"+(clusters?"（集合 "+clusters+"）":"");
}
function renderMarkers(refit){if(!map)return;if(refit)fitPoints();drawMarkers()}
function yearLabel(p){const ys=yearsFor(p);if(!ys.length)return"年代不詳";if(ys.length===1)return ys[0]+"年";if(ys.length<=3)return ys.map(y=>y+"年").join("・");return ys[0]+"～"+ys.at(-1)+"年（"+ys.length+"年分）"}
function periodRelated(p){return p.articleIds.map(id=>articleById.get(id)).filter(r=>recordInPeriod(r))}
function renderPlaces(){
 const v=visible(),pages=Math.max(1,Math.ceil(v.length/PAGE_SIZE));page=Math.max(1,Math.min(page,pages));
 $("place-count").textContent=v.length+"件（地図 "+v.filter(p=>p.coord).length+"件、未プロット "+v.filter(p=>!p.coord).length+"件）";
 const el=$("places");el.replaceChildren();
 if(!v.length)el.append(elem("p","","該当地名なし。表示対象または検索条件を変更してください。"));
 for(const p of v.slice((page-1)*PAGE_SIZE,page*PAGE_SIZE)){
  const b=button("","place-card"+(p.id===selected?" selected":""),()=>selectPlace(p.id,true));b.setAttribute("aria-pressed",String(p.id===selected));
  const top=elem("div","card-top");top.append(elem("span","",p.name),badge(p));b.append(top,elem("small","",p.reading+"｜"+p.modern),elem("small","",yearLabel(p)+"｜"+periodRelated(p).length+"記事（選択期間）"));el.append(b)
 }
 $("page-info").textContent=v.length?((page-1)*PAGE_SIZE+1)+"～"+Math.min(page*PAGE_SIZE,v.length)+" / "+v.length+"件（"+page+"/"+pages+"ページ）":"0件";
 $("prev-page").disabled=page<=1;$("next-page").disabled=page>=pages;
}
function detailField(title,content){const dl=elem("dl","field");dl.append(elem("dt","",title),elem("dd","",content));return dl}
function relatedList(rs){
 const list=elem("ul","rel-list");for(const r of rs){const li=elem("li"),row=elem("div","ref-row");row.append(recordLink("記事："+(r.year?r.year+"年":r.collection==="supplement"?"補遺":"年代不詳")+"｜"+r.id,r),button("この記事の全地名","ref-map",()=>showArticle(r.id)));li.append(row,elem("small","",r.source));const ev=placeById.get(selected)?.evidence?.[r.id];if(ev?.length)li.append(elem("small","geo-evidence",ev.join(" ／ ")));if(r.id===activeArticle)li.classList.add("active-ref");list.append(li)}return list
}
function appendRefs(el,rs,limit=4){
 if(!rs.length)return;
 el.append(relatedList(rs.slice(0,limit)));
 if(rs.length>limit){const more=elem("details","more-refs");more.append(elem("summary","","残り"+(rs.length-limit)+"件"),relatedList(rs.slice(limit)));el.append(more)}
}
function renderDetail(){
 const el=$("detail");el.replaceChildren();const p=placeById.get(selected);
 if(!p){el.append(elem("h2","","地名を選択"),elem("p","","地図上の地点か地名索引を選ぶと、位置の典拠と関連記事を表示します。"));return}
 el.append(elem("div","reading",p.reading+(p.readingConfirmed?"（索引用）":"（索引用・暫定）")),elem("h2","",p.name),badge(p),elem("p","",p.overview),detailField("現代地理との対応",p.modern),detailField("史料上の異表記・関連表記",p.aliases),elem("p","note",p.note));
 const dl=elem("div","detail-links");if(p.related){const related=placeById.get(p.related);if(related)dl.append(button("関連候補："+related.name,"secondary",()=>focusPlace(p.related)))}
 if(!p.coord&&!p.related)dl.append(elem("span","reading","位置の比定・典拠の確定待ちのため地図には表示していません。"));
 if(dl.childNodes.length)el.append(dl);
 el.append(button("地名索引へ","secondary detail-index-link",()=>$("places").scrollIntoView({behavior:"smooth",block:"center"})));
 const current=periodRelated(p),other=p.articleIds.map(id=>articleById.get(id)).filter(r=>!recordInPeriod(r));
 el.append(elem("h3","","関連記事（選択期間 "+current.length+"件）"));appendRefs(el,current);
 if(other.length){const more=elem("details","more-refs");more.append(elem("summary","","選択期間外の関連記事（"+other.length+"件）"));appendRefs(more,other);el.append(more)}
 if(p.sources.length){el.append(elem("h3","","位置の典拠・参考"));const ul=elem("ul","source-list");p.sources.forEach(([t,u])=>{const li=elem("li");li.append(link(t,u));ul.append(li)});el.append(ul)}
 else el.append(elem("p","reading","比定根拠の追加調査待ち（出典は関連記事を参照）。"))
}
function renderArticlePicker(){
 const rs=data.articles.filter(recordInPeriod),q=norm(articleQuery);
 const matches=rs.filter(r=>!q||norm([r.id,r.title,r.summary,r.source].join(" ")).includes(q));
 const select=$("article-select");select.replaceChildren();const first=elem("option","","記事を選択（絞り込みなし）");first.value="";select.append(first);
 if(matches.length>60&&!q){const o=elem("option","","記事検索または期間を指定（"+matches.length+"件）");o.disabled=true;select.append(o)}
 else for(const r of matches.slice(0,60)){const o=elem("option","",(r.year?r.year+"年":r.collection==="supplement"?"補遺":"年代不詳")+"｜"+r.id+" "+r.title+"｜"+String(r.summary).slice(0,26));o.value=r.id;select.append(o)}
 if(activeArticle&&!Array.from(select.options).some(o=>o.value===activeArticle)){const r=articleById.get(activeArticle),o=elem("option","",r.id+" "+r.title);o.value=r.id;select.append(o)}
 select.value=activeArticle||"";$("clear-article").disabled=!activeArticle;
 $("article-count").textContent=activeArticle?"｜"+activeArticle+" 選択中":"（"+rs.length+"件）";
 const box=$("article-summary");box.replaceChildren();
 if(matches.length>60&&q)box.append(elem("p","reading","検索結果が60件を超えています。検索語または期間を絞ってください。"));
 const r=articleById.get(activeArticle),active=$("article-active");active.replaceChildren();active.hidden=!r;
 if(r){
  const amount=data.places.filter(p=>p.articleIds.includes(r.id)).length;
  const chip=elem("div","active-description");chip.append(elem("strong","","記事指定："+(r.year?r.year+"年 ":"")+r.id),elem("span",""," · 関連地名 "+amount+"件"),recordLink("該当記事へ",r));
  active.append(chip,button("記事指定を解除","secondary",()=>{activeArticle=null;resetPage();render(true)}));
  box.append(elem("p","reading",(r.year?r.year+"年":r.collection==="supplement"?"補遺":"年代不詳")+" · "+(groupNames[r.group]||r.group)+" · "+r.source),elem("p","",r.summary));

  if(!data.places.some(p=>p.articleIds.includes(r.id)))box.append(elem("p","reading","この記事に関連地名の登録はありません。"));
 }
}
function showArticle(id){const r=articleById.get(id);if(!r)return;mode=Number.isFinite(r.year)?"single":"undated";if(Number.isFinite(r.year))year=r.year;activeArticle=id;articleQuery="";$("article-search").value="";resetSearch();resetPage();render(true);$("article-active").scrollIntoView({behavior:"smooth",block:"start"})}
function render(refit){periodDisplay();renderArticlePicker();renderMarkers(refit);renderPlaces();renderDetail();persistState()}
async function init(){try{
 const [res,vr]=await Promise.all([fetch(BASE+"geography-data.json"),fetch(BASE+"variants.json")]);if(!res.ok)throw Error(res.status);data=await res.json();if(vr.ok)variants=await vr.json();
 placeById=new Map(data.places.map(p=>[p.id,p]));articleById=new Map(data.articles.map(r=>[r.id,r]));
 for(const id of ["year-select","range-start","range-end"]){const select=$(id);for(let y=FIRST;y<=LAST;y++){const o=elem("option","",y+"年");o.value=String(y);select.append(o)}}
 $("mode").addEventListener("change",()=>{mode=$("mode").value;changePeriod()});
 $("year-select").addEventListener("change",()=>{year=Number($("year-select").value);changePeriod()});
 $("prev-year").addEventListener("click",()=>{if(year>FIRST){year--;changePeriod()}});
 $("next-year").addEventListener("click",()=>{if(year<LAST){year++;changePeriod()}});
 $("range-start").addEventListener("change",()=>{start=Number($("range-start").value);if(end<start)end=start;changePeriod()});
 $("range-end").addEventListener("change",()=>{end=Number($("range-end").value);if(start>end)start=end;changePeriod()});
 document.querySelectorAll("[data-filter]").forEach(b=>b.addEventListener("click",()=>{filter=b.dataset.filter;setPressed("[data-filter]",x=>x.dataset.filter===filter);resetPage();render(true)}));
 $("fit").addEventListener("click",()=>{fitPoints(true);drawMarkers()});
 $("q").addEventListener("input",()=>{query=$("q").value;resetPage();render(true)});
 $("article-search").addEventListener("input",()=>{articleQuery=$("article-search").value;renderArticlePicker()});
 $("article-select").addEventListener("change",()=>{activeArticle=$("article-select").value||null;resetSearch();resetPage();render(true)});
 $("clear-article").addEventListener("click",()=>{activeArticle=null;resetPage();render(true)});
 $("prev-page").addEventListener("click",()=>{page--;renderPlaces();persistState();$("places").scrollIntoView({block:"nearest"})});
 $("next-page").addEventListener("click",()=>{page++;renderPlaces();persistState();$("places").scrollIntoView({block:"nearest"})});
 const params=new URLSearchParams(location.search),validYear=v=>v!==null&&Number.isInteger(Number(v))&&Number(v)>=FIRST&&Number(v)<=LAST;
 if(["single","range","all","undated"].includes(params.get("mode")))mode=params.get("mode");
 if(validYear(params.get("year"))){year=Number(params.get("year"));mode="single"}
 if(mode==="range"){if(validYear(params.get("from")))start=Number(params.get("from"));if(validYear(params.get("to")))end=Number(params.get("to"));if(end<start)end=start;}
 const requestedArticle=params.get("article"),requestedPlace=params.get("place");
 if(requestedArticle&&articleById.has(requestedArticle)){
  const r=articleById.get(requestedArticle);activeArticle=r.id;
  if(!recordInPeriod(r)){mode=Number.isFinite(r.year)?"single":"undated";if(Number.isFinite(r.year))year=r.year;}
 }
 if(["all","mapped","unmapped"].includes(params.get("filter")))filter=params.get("filter");
 setPressed("[data-filter]",b=>b.dataset.filter===filter);
 if(requestedPlace&&placeById.has(requestedPlace)){
  const p=placeById.get(requestedPlace);if(!activeArticle&&!matchesYear(p)&&!params.has("year")&&!params.has("mode"))mode=yearsFor(p).length?"all":"undated";
  if(visible().some(x=>x.id===p.id))selected=p.id;
 }
 addMap();normalizeSelection();page=Math.max(1,Number(params.get("page"))||1);
 if(requestedPlace===selected&&!params.has("page")){const i=visible().findIndex(p=>p.id===selected);page=Math.floor(Math.max(0,i)/PAGE_SIZE)+1}
 render(true);
 if(requestedPlace===selected){const p=placeById.get(selected);if(p?.coord)selectPlace(selected);else requestAnimationFrame(()=>$("detail").scrollIntoView({block:"start"}));}

 }catch(e){console.error(e);$("map-status").textContent="地名データの読み込みに失敗しました。"}}
document.addEventListener("DOMContentLoaded",init);

})();
