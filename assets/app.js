'use strict';
// A project site can be served below /repository/; derive paths from the own script URL.
const SITE_ROOT=new URL('.',document.currentScript.src);
const sitePath=p=>new URL(p.replace(/^\/+/,''),SITE_ROOT).pathname;
document.querySelectorAll('[data-year-form]').forEach(form=>form.addEventListener('submit',e=>{
 e.preventDefault();const y=Number(new FormData(form).get('year'));if(Number.isInteger(y)&&y>=168&&y<=280) location.href=sitePath('year/'+y+'.html');
}));
const comparison=document.querySelector('[data-compare]');
const layoutBtn=document.querySelector('[data-layout]');
if(comparison&&layoutBtn){
 const narrow=matchMedia('(max-width:900px)');
 let mode='';try{mode=localStorage.getItem('easia-layout')||''}catch{}
 function update(){const horizontal=mode==='horizontal'||(!mode&&!narrow.matches);comparison.classList.toggle('horizontal',mode==='horizontal');comparison.classList.toggle('vertical',mode==='vertical');layoutBtn.setAttribute('aria-pressed',String(horizontal));layoutBtn.textContent=horizontal?'縦表示':'五列表示'}
 update();narrow.addEventListener?.('change',update);
 layoutBtn.addEventListener('click',()=>{mode=layoutBtn.getAttribute('aria-pressed')==='true'?'vertical':'horizontal';try{localStorage.setItem('easia-layout',mode)}catch{}update()});
}
document.querySelectorAll('[data-originals]').forEach(button=>button.addEventListener('click',()=>{
 const open=button.getAttribute('aria-pressed')!=='true';
 document.querySelectorAll('.original-wrap').forEach(d=>d.open=open);
 button.setAttribute('aria-pressed',String(open));button.textContent=open?'原文をすべて閉じる':'原文をすべて開く';
}));
// When an article was reached from a year, offer an exact return to that reference.
const params=new URLSearchParams(location.search);
const from=params.get('from'), anchor=params.get('anchor');
if(from&&/^[0-9]{3}$/.test(from)&&Number(from)>=168&&Number(from)<=280&&anchor&&new RegExp('^back-y'+from+'-[0-9]{3}$').test(anchor)){
 const target=document.getElementById(location.hash.slice(1));
 let link=target?.querySelector('.context-return');
 if(!link&&target?.nextElementSibling?.classList.contains('return-panel'))link=target.nextElementSibling.querySelector('.context-return');
 if(link){link.href=sitePath('year/'+from+'.html')+'#'+anchor;link.textContent=from+'年の参照箇所に戻る';link.hidden=false}
}
const searchForm=document.getElementById('search-form');
if(searchForm){
 let data=null, variants=null, indexed=null, matches=[], offset=0, query='', exact=false, request=0;
 const results=document.getElementById('results'), status=document.getElementById('search-status'), q=document.getElementById('q');
 const exactBox=document.getElementById('exact');
 const basic=s=>s.normalize('NFKC').toLowerCase();
 const fold=s=>Array.from(basic(s),c=>variants?.[c]||c).join('');
 const norm=s=>exact?basic(s):fold(s);
 function excerpt(text){
  const i=norm(text).indexOf(norm(query.split(/\s+/)[0]));const st=Math.max(0,i-28);
  return (st?'…':'')+text.slice(st,st+130)+(text.length>st+130?'…':'');
 }
 const next=document.createElement('button');next.type='button';next.className='secondary';next.textContent='さらに50件表示';next.addEventListener('click',render);
 function render(){
  next.remove();for(const r of matches.slice(offset,offset+50)){
   const a=document.createElement('a');const dest=new URL(r.url,location.origin);if(dest.origin!==location.origin||!dest.pathname.startsWith(SITE_ROOT.pathname))continue;a.href=dest.href;a.className='search-result';const small=document.createElement('small');small.textContent=r.kind;const b=document.createElement('b');b.textContent=r.title;const p=document.createElement('p');p.textContent=excerpt(r.text);a.append(small,b,p);results.append(a);
  }offset+=50;if(offset<matches.length)results.append(next);
  status.textContent=matches.length?matches.length+'件（'+Math.min(offset,matches.length)+'件表示）':'0件。検索語を短くするか、異体字を区別しない検索をお試しください。';
 }
 async function run(){
  const current=++request;query=q.value.trim();if(!query)return;exact=exactBox.checked;results.replaceChildren();offset=0;status.textContent='検索しています…';
  try{
   if(!data||!variants){
    const responses=await Promise.all([fetch(sitePath('search-index.json')),fetch(sitePath('variants.json'))]);
    if(responses.some(r=>!r.ok))throw Error('load');
    [data,variants]=await Promise.all(responses.map(r=>r.json()));
    indexed=data.map(r=>({exact:basic(r.title+' '+r.text),folded:fold(r.title+' '+r.text),terms:r.terms||[]}));
   }
   if(current!==request)return;
   const words=norm(query).split(/\s+/);const whole=norm(query);
   // Person and place entries named by the query come first: 0 exact, 1 starts with it (two characters or more), 2 the rest in the usual order.
   const rank=i=>{let best=2;for(const t of indexed[i].terms){const n=norm(t);if(n===whole)return 0;if(Array.from(whole).length>1&&n.startsWith(whole))best=1}return best};
   matches=data.map((r,i)=>i).filter(i=>words.every(w=>indexed[i][exact?'exact':'folded'].includes(w))).map(i=>[rank(i),i]).sort((a,b)=>a[0]-b[0]||a[1]-b[1]).map(x=>data[x[1]]);render();
  }catch(err){if(current===request)status.textContent='史料データを読み込めませんでした。再度検索してください。'}
 }
 searchForm.addEventListener('submit',e=>{e.preventDefault();run()});
}

// Person index uses an independent display preference; changing it never changes the annual table.
const peopleGrid=document.querySelector('[data-people-grid]');
const peopleLayout=document.querySelector('[data-people-layout]');
if(peopleGrid&&peopleLayout){
 const narrow=matchMedia('(max-width:900px)');
 let mode='';try{mode=localStorage.getItem('easia-people-layout')||''}catch{}
 function updatePeopleLayout(){
  const horizontal=mode==='horizontal'||(!mode&&!narrow.matches);
  peopleGrid.classList.toggle('horizontal',mode==='horizontal');
  peopleGrid.classList.toggle('vertical',mode==='vertical');
  peopleLayout.setAttribute('aria-pressed',String(horizontal));
  peopleLayout.textContent=horizontal?'縦表示':'五列表示';
 }
 updatePeopleLayout();narrow.addEventListener?.('change',updatePeopleLayout);
 peopleLayout.addEventListener('click',()=>{mode=peopleLayout.getAttribute('aria-pressed')==='true'?'vertical':'horizontal';try{localStorage.setItem('easia-people-layout',mode)}catch{}updatePeopleLayout()});
}

// Person-list filter: name, aliases or Japanese reading. Convert kana and common variants for searching.
const personQuery=document.getElementById('people-q'), personContext=document.getElementById('people-context'), personCount=document.getElementById('people-count');
if(peopleGrid&&personQuery&&personContext&&personCount){
 const items=Array.from(peopleGrid.querySelectorAll('[data-person-key]'));
 let map={};
 const foldPerson=s=>Array.from(s.normalize('NFKC').toLowerCase(),c=>map[c]||(c>='ァ'&&c<='ヶ'?String.fromCharCode(c.charCodeAt(0)-96):c)).join('');
 function filterPeople(){
  const q=foldPerson(personQuery.value.trim()).split(/\s+/).filter(Boolean);
  let total=0;
  for(const item of items){
   const visible=(personContext.checked||!['背景','参考'].includes(item.dataset.personScope))&&q.every(w=>foldPerson(item.dataset.personKey).includes(w));
   item.hidden=!visible;
   if(visible)total++;
  }
  for(const group of peopleGrid.querySelectorAll('.country')){
   const n=group.querySelectorAll('[data-person-key]:not([hidden])').length;
   const count=group.querySelector('h2 span');if(count)count.textContent=n+'人';
  }
  personCount.textContent=total+'人表示';
 }
 personQuery.addEventListener('input',filterPeople);
 personContext.addEventListener('change',filterPeople);
 filterPeople();
 fetch(sitePath('variants.json')).then(r=>r.ok?r.json():{}).then(v=>{map=v;filterPeople()}).catch(()=>{});
}

// Navigation swipe hints: only the sides with more tabs, never intercept touches.
document.querySelectorAll('.tab-scroll-shell').forEach(shell=>{
 const nav=shell.querySelector('.nav');if(!nav)return;
 const update=()=>{shell.classList.toggle('can-scroll-left',nav.scrollLeft>2);shell.classList.toggle('can-scroll-right',nav.scrollLeft+nav.clientWidth<nav.scrollWidth-2)};
 const active=nav.querySelector('[aria-current="page"]');if(active&&nav.scrollWidth>nav.clientWidth)nav.scrollLeft=Math.max(0,active.offsetLeft-(nav.clientWidth-active.offsetWidth)/2);
 nav.addEventListener('scroll',update,{passive:true});window.addEventListener('resize',update);if(typeof ResizeObserver!=='undefined')new ResizeObserver(update).observe(nav);update();
});
