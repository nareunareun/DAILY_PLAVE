'use strict';
const $ = s => document.querySelector(s);
const main = $('main'), pop = $('dialog');
const base = new URL('.', document.currentScript.src);
const names = ['전체','예준','노아','밤비','은호','하민'];
const today = new Intl.DateTimeFormat('sv-SE',{timeZone:'Asia/Seoul'}).format(new Date());
const [year,month,day,...totals] = $('.hero-badge').textContent.replaceAll(',', '').match(/\d+/g);
const date = [year,month.padStart(2,'0'),day.padStart(2,'0')].join('-');
const dates = [...new Set([date,...(window.ARCHIVE_DATES || []),
    ...Array.from(document.querySelectorAll('#archive-sel option'),o=>o.textContent.trim())
])].filter(d=>/^\d{4}-\d{2}-\d{2}$/.test(d)).sort();
const latest = dates.at(-1);
let member = 0, future = [];
// Keep posts and totals in sync with the static archive, even for pre-JSON dates.
function readArchive(){
    const counts={}, popular={};
    const labels=['디시','더쿠','뉴덕','인스티즈'];
    document.querySelectorAll('.posts-table').forEach((table,i)=>{
        const rows=Array.from(table.querySelectorAll('tbody tr')).filter(tr=>tr.querySelector('a'));
        counts[labels[i]]=Number(totals[i]||rows.length);
        popular[labels[i]]=rows.slice(0,15).map(row=>{
            const link=row.querySelector('a');
            const number=i=>Number(row.cells[i].textContent.replace(/\D/g,''));
            return [link.textContent,link.href,number(3),number(2)];
        });
    });
    const mood=$('.mood-bar').textContent.replace(/^\s*DAILY RECAP\s*·\s*/,'').trim();
    const stories=Array.from(document.querySelectorAll('.issue-card[data-keywords]'),card=>[
        card.querySelector('.issue-title').textContent,card.querySelector('.issue-summary').textContent,[],[],
        Array.from(card.querySelectorAll('.source-chip'),s=>s.textContent==='인티'?'인스티즈':s.textContent),
        card.dataset.keywords.split(',')
    ]).slice(0,6);
    const fallback=[[mood||'아직 요약이 준비되지 않았어요.'],stories,[]];
    return [counts,...(window.DAILY_HIGHLIGHTS?.[date]||fallback),popular];
}
const days = {[date]:readArchive()};
function safeLink(url){
    return /^https?:\/\//i.test(url) ? esc(url) : '#';
}
const esc=t=>String(t).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;'),fmt=n=>n.toLocaleString('ko-KR'),week=d=>'일월화수목금토'[new Date(d+'T12:00:00').getDay()],pretty=d=>`${d.slice(0,4)}년 ${+d.slice(5,7)}월 ${+d.slice(8)}일 ${week(d)}요일`,a=(url,body,c='',title='')=>!url?`<div class="newsrow recorded">${body}</div>`:`<a href="${safeLink(url)}" target="_blank" rel="noopener noreferrer" class="${c}" title="${esc(title)}">${body}</a>`;

function calendar(m=date.slice(0,7)){
const months=[...new Set(dates.map(x=>x.slice(0,7)))],ix=months.indexOf(m),n=new Date(+m.slice(0,4),+m.slice(-2),0).getDate();
pop.innerHTML=`<div class="calhead"><button aria-label="이전 달" ${ix?'':'disabled'} onclick="calendar('${months[ix-1]}')">‹</button><b>${m.slice(0,4)}년 ${+m.slice(-2)}월</b><button aria-label="다음 달" ${ix<months.length-1?'':'disabled'} onclick="calendar('${months[ix+1]}')">›</button></div><div class="days">${[...'일월화수목금토'].map(x=>`<small>${x}</small>`).join('')}${'<span></span>'.repeat(new Date(m+'-01T12:00:00').getDay())}${Array.from({length:n},(_,i)=>{let d=m+'-'+String(i+1).padStart(2,'0');return `<button class="${date===d?'picked':''}" aria-label="${pretty(d)}" ${dates.includes(d)?'':'disabled'} onclick="move('${d}')">${i+1}</button>`}).join('')}</div><div class="between bottom"><button class="more" onclick="move(latest)">최신 소식으로</button><button class="more" onclick="pop.close()">닫기</button></div>`;
if(!pop.open)pop.showModal()
}
function move(d){
    if(!dates.includes(d))return;
    pop.close();
    location.href=new URL(d===latest?'index.html':'archive/'+d+'.html',base).href;
}
pop.onclick=e=>{const rect=pop.getBoundingClientRect();if(e.target===pop&&(e.clientX<rect.left||e.clientX>rect.right||e.clientY<rect.top||e.clientY>rect.bottom))pop.close()};
function schedule(list){
    return list.map(([d,t,u])=>{
        const diff=Math.round((Date.parse(d)-Date.parse(today))/86400000);
        const live=t.match(/^(PLAVE LIVE)\s*((?:[💙💜💗🩷❤🖤]\uFE0F?\s*){1,5})$/iu);
        const hearts=live ? `<span class="lineup">${live[2].replace(/\s/g,'')}</span>` : '';
        const tile=`<div class="tile"><b>${+d.slice(5,7)}.${d.slice(8)}</b><small>${week(d)}</small></div>`;
        const tag=`<span class="tag">${diff?'D-'+diff:'D-DAY'}${hearts}</span>`;
        return a(u,`${tile}<div>${tag}<strong>${esc(live ? live[1] : t)}</strong></div>`,'event');
    }).join('')||'<p class="empty">예정된 일정이 없어요.</p>';
}

let selected=-1;
const clean=t=>t.normalize('NFKC').toLowerCase().replace(/[\s·#]/g,'');
function highlight(i){
 selected=selected===i?-1:i;
 const story=days[date][2][selected],keys=(story?.[5]||[]).map(clean).filter(Boolean),urls=new Set([...(story?.[3]||[]).map(r=>r[2]),...(story?.[2]||[]).map(r=>r[2])]);
 let found=false;
 document.querySelectorAll('.issue').forEach((el,j)=>{el.classList.toggle('chosen',j===selected);el.querySelector('button').setAttribute('aria-pressed',j===selected)});
 document.querySelectorAll('tbody tr').forEach(tr=>{let link=tr.querySelector('a'),t=clean(link.textContent),hit=urls.has(link.getAttribute('href'))||keys.some(k=>t.includes(k));tr.classList.toggle('match',hit);if(hit)found=true});
 $('#status').innerHTML=!story?'':(found?'관련 글을 보라색으로 표시했어요':'TOP 15에 관련 글이 없어요')+'<button onclick="highlight(selected)">해제</button>';
}
function platform(url, label){
    const host = /^https:\/\/([^/]+)/i.exec(url)?.[1].toLowerCase();
    if(['instagram.com','www.instagram.com'].includes(host))return 'Instagram';
    if(['x.com','twitter.com','www.x.com','www.twitter.com'].includes(host))return 'X';
    if(['youtube.com','www.youtube.com','youtu.be'].includes(host))return 'YouTube';
    return label;
}
function story([t,p,media,links,labels],i){
 let by=labels?.length?labels:[...new Set(links.map(l=>l[0]))];
 return `<article class="box issue" onclick="if(!event.target.closest('a'))highlight(${i})"><h3><span class="index">0${i+1}</span><button aria-pressed="false">${esc(t)}</button></h3><p>${esc(p)}</p>${media.length?`<div class="links">${media.map(([title,s,u])=>a(u,`<span>${esc(title)}<small>${esc(platform(u,s))}</small></span>`,'',s)).join('')}</div>`:`<div class="by">${by.map(esc).join(' · ')}</div>`}</article>`
}
function boards(){
return Object.entries(days[date][4]).map(([k,rows],i)=>`<section class="box"><h3>${k==='디시'?'디시인사이드':k}</h3><table aria-label="${k} 인기글"><thead><tr><th>#</th><th>제목</th><th>조회</th><th>댓글</th></tr></thead><tbody>${rows.map(([t,u,n,v],j)=>`<tr><td>${j+1}</td><td>${a(u,esc(t))}</td><td>${fmt(v)}</td><td>${fmt(n)}</td></tr>`).join('')}</tbody></table>${rows.length?'':'<div class="empty">수집된 게시글이 없어요.</div>'}</section>`).join('')
}

function chips(group,labels,value){return `<div class="filters">${labels.map((x,i)=>`<button class="${i===value?'sel':''}" aria-pressed="${i===value}" onclick="${group}(${i})">${x}</button>`).join('')}</div>`}
function other(i){
member=i;let extras=days[date][3],matches=extras.filter(f=>!i||f[3].includes(names[i]));
$('#other').innerHTML=`<div class="between newshead"><h2>그 밖의 소식</h2>${chips('other',names,i)}</div>`+(matches.map(([t,s,u,m,k])=>a(u,`<span class="kind">${esc(k)}</span><b>${esc(t)}</b><span class="people">${m.length===5?'완전체':m.map(esc).join(' · ')}</span><span class="origin">${esc(platform(u,s))}${u?"":" · 기록"}</span>`,'newsrow')).join('')||'<p class="empty">이 날짜에 '+(i?names[i]+' 태그가 있는 ':'')+'추가 소식이 없어요.</p>')
}
function render(){
let [counts,intro,stories,extras]=days[date],ix=dates.indexOf(date);
main.removeAttribute('id');
main.innerHTML=`<header><h1><span class="logo">DAILY PLAVE</span></h1>
<div class="dates"><button class="go" ${ix?'':'disabled'} aria-label="이전 날짜" onclick="move('${dates[ix-1]}')">‹</button><button id="date" aria-haspopup="dialog" onclick="calendar()">${pretty(date)}</button><button class="go" ${date===latest?'disabled':''} aria-label="다음 날짜" onclick="move('${dates[ix+1]}')">›</button></div>
<div class="counts"><strong>게시글 ${fmt(Object.values(counts).reduce((x,y)=>x+y))}개</strong>${Object.entries(counts).map(([k,n])=>`<span>${k} <b>${fmt(n)}</b></span>`).join('')}</div></header>
<section class="box recap"><h2>오늘의 1분 요약</h2>${intro.map(p=>`<p>${esc(p)}</p>`).join('')}</section>
<section class="box agenda" id="agenda"><div class="between"><h2>다가오는 일정</h2></div>${date!==latest?`<small>${pretty(today)} 기준</small>`:''}<div class="calendarlist" aria-live="polite"></div></section>
<div id="stories" class="area between"><h2>주요 이슈</h2></div>
<div class="issues">${stories.map(story).join('')||'<p class="empty">아직 정리된 이슈가 없어요.</p>'}</div>
${extras.length?'<section class="box newslist" id="other"></section>':''}
<div id="community" class="area between"><h2>커뮤니티별 인기글 TOP 15</h2><span id="status" aria-live="polite"></span></div><div class="boards">${boards()}</div>
<div class="foot"><button class="more" onclick="window.scrollTo(0,0)">맨 위로</button><button class="more" onclick="move(latest)">최신 소식으로</button></div>`;
selected=-1;if(extras.length)other(member)
}
render();

function mergeFeed(feed) {
    const [, , stories, extras] = days[date];
    const seen = new Set();
    const titles = new Set();
    const identity = url => url.match(/^https:\/\/(?:www\.)?(?:x|twitter)\.com\/\w+\/status\/(\d+)/)?.[1]
        || url.match(/^https:\/\/(?:www\.)?instagram\.com\/(?:[\w.]+\/)?(?:p|reel)\/([\w-]+)/)?.[1]
        || url.split('#')[0];
    const remember = ([title,,url]) => {
        if(url)seen.add(identity(url));
        titles.add(clean(title));
    };
    const replaced=new Set(feed.filter(f=>f.date===date).flatMap(f=>f.replaces||[]));
    const prune = items => {
        for(let i=items.length-1;i>=0;i--){
            if(replaced.has(items[i][2]))items.splice(i,1);
            else remember(items[i]);
        }
    };
    prune(extras);
    stories.forEach(s=>prune(s[2]));
    const featured=window.DAILY_HIGHLIGHTS?.[date];
    for (const f of feed) {
        const recordOnly=f.recordOnly===true && !f.url;
        if((!recordOnly && !f.url?.startsWith('https://')) || !f.title || (replaced.has(f.url) && !f.replaces))continue;
        if(f.source==='공식 일정' || (f.source==='Weverse' && f.date>today && f.time)){
            if(f.date>=today)future.push([f.date,f.title,f.url,f.time||'']);
            continue;
        }
        if(f.date!==date || seen.has(identity(f.url||'')) || titles.has(clean(f.title)))continue;
        if(featured && date==='2026-12-31' && f.id==='nd-130697127')continue;
        const item=[f.title,platform(f.url,f.source||''),f.url||''];
        const match = !recordOnly && (stories.find(s=>f.issue && s[0]===f.issue) ||
            (!featured && stories.find(s=>s[5].some(k=>clean(k).length>=3 && clean(f.title).includes(clean(k))))));
        if(match)match[2].push(item);
        else extras.push([...item,Array.isArray(f.members)?f.members:[],f.kind||'소식']);
        remember(item);
    }
    future.sort((a,b)=>(a[0]+a[3]).localeCompare(b[0]+b[3]));
    $('.calendarlist').innerHTML=schedule(future.slice(0,5));
    {
        const active=selected;
        $('.issues').innerHTML=stories.map(story).join('')||$('.issues').innerHTML;
        if(active!==-1){selected=-1;highlight(active)}
    }
    if(!extras.length)$('#other')?.remove();
    if(extras.length){
        if(!$('#other'))$('#community').insertAdjacentHTML('beforebegin','<section class="box newslist" id="other"></section>');
        other(member);
    }
}
async function readFeed(file){
    const response=await fetch(new URL(file,base),{cache:'no-cache'});
    if(!response.ok)throw Error(file);
    const rows=await response.json();
    if(!Array.isArray(rows))throw Error(file);
    return rows;
}
Promise.all([readFeed('social.json').catch(()=>[]),readFeed('feed.json').catch(()=>null)])
    .then(([social,feed])=>{
        mergeFeed([...social,...(feed||[])]);
        if(feed===null) $('.calendarlist').innerHTML='<p class="empty">일정을 불러오지 못했어요. <a class="more" href="https://plave.global/schedule">공식 일정 확인하기</a></p>';
    })
    .catch(()=>{$('.calendarlist').innerHTML='<a class="more" href="https://plave.global/schedule">공식 일정 확인하기</a>'});
