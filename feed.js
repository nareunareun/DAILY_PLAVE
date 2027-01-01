'use strict';
const $ = id => document.getElementById(id);
const names = ['전체','예준','노아','밤비','은호','하민'];
const hearts = ['','💙','💜','💗','❤️','🖤'];
const icons = {'숏폼':'🎞️','라이브':'🎙️','외부 출연':'📺','공지':'📢','사진':'📷','멤버 소식':'💌','공식 콘텐츠':'🎬'};
const tabs = {feed:'떡밥 모아보기', schedule:'일정', saved:'보관함'};
let items = [], tab, member, state = {}, loaded = false;
const storageKey = 'daily-plave.library.v1';
const warn = () => $('warning').textContent='이 브라우저에서는 기록을 저장할 수 없어요. 창을 닫으면 변경 사항이 사라질 수 있어요.';
try { state = JSON.parse(localStorage.getItem(storageKey)) || {}; } catch { warn(); }
function node(tag, text, cls) {
  const el = document.createElement(tag);
  if (text) el.textContent = text;
  if (cls) el.className = cls;
  return el;
}
function link(text, url, cls) {
  const el = node('a',text,cls);
  if (url.startsWith('https://') || /^archive\/\d{4}-\d\d-\d\d\.html$/.test(url)) el.href=url;
  el.target='_blank';
  el.rel='noopener noreferrer';
  return el;
}
function action(label, active, handle) {
  const el = node('button',label);
  el.setAttribute('aria-pressed',String(active));
  el.onclick=handle;
  return el;
}
function toggle(item,key) {
  const record = state[item.id] ||= {};
  record[key]=!record[key];
  if (record.saved) record.item=item;
  else delete record.item;
  if (!record.saved && !record.seen) delete state[item.id];
  try { localStorage.setItem(storageKey,JSON.stringify(state)); } catch { warn(); }
  render();
}
function image(item) {
  const img=node('img');
  img.src='https://i.ytimg.com/vi/'+item.id.slice(3)+'/hqdefault.jpg';
  img.alt='';
  img.loading='lazy';
  img.onerror=()=>img.replaceWith(icons[item.kind]);
  return img;
}
const dayAt = offset => new Date(Date.now()+32400000-offset*86400000).toISOString().slice(0,10);
function heading(day) {
  const dt=new Date(day+'T00:00:00Z');
  return (day===dayAt(0)?'오늘 · ':day===dayAt(1)?'어제 · ':'')+
    dt.toLocaleDateString('ko-KR',{year:'numeric', month:'long',day:'numeric',weekday:'short',timeZone:'UTC'});
}
const who = item => item.members.length===5 ? '완전체' : item.members.join(' · ');
function card(item) {
  const record=state[item.id] || {};
  const box=node('article');
  const thumb=link('',item.url,'thumb');
  thumb.setAttribute('aria-label',item.title);
  thumb.append(item.id.startsWith('yt-') ? image(item) : icons[item.kind]);
  const desc=node('div'), meta=node('div','','meta');
  meta.append(node('b',item.kind),[who(item),item.time].filter(Boolean).join(' · '));
  const links=node('div','','links');
  const shared=['인스티즈','뉴덕','더쿠','디시'].includes(item.source);
  let label=shared ? item.source+' 공유 글' : item.url==='https://plave.global/schedule' ? '공식 일정' :
    item.source==='공식 일정' ? '공식 링크' : item.source+(item.kind==='라이브'?' 다시보기':'');
  links.append(link(label+' ↗',item.url));
  if (item.discussion) links.append(' · ',link('팬 반응 ↗',item.discussion));
  if (shared && item.kind==='라이브') links.append(' · ',link('위버스 목록 ↗','https://weverse.io/plave/live'));
  desc.append(meta,link(item.title,item.url,'title'),links);
  const buttons=node('div','','actions');
  buttons.append(action(record.saved?'★ 저장됨':'☆ 저장',!!record.saved,()=>toggle(item,'saved')));
  if(tab!=='schedule') buttons.append(action(record.seen?'✓ 봤어요':'○ 봤어요',!!record.seen,()=>toggle(item,'seen')));
  box.append(thumb,desc,buttons);
  if (item.note) {
    const details=node('details');
    details.append(node('summary','라이브 요약 · 팬 반응'),node('p',item.note),
      link('이날의 데일리 ↗','archive/'+item.date+'.html'));
    box.append(details);
  }
  return box;
}
function render() {
  if(!loaded) return;
  const now=new Date(Date.now()+32400000).toISOString().slice(0,16);
  const period=$('period').value, kind=$('kind').value, seen=$('seen').value;
  $('day').hidden=period!=='day' || tab==='schedule';
  $('members').replaceChildren(...names.map((n,i)=>action(hearts[i]+n,member===n,()=>{member=n;render();})));
  const all=new Map(items.map(r=>[r.id,r]));
  if(tab==='saved') for(const rec of Object.values(state)) {
    if(rec.saved && rec.item && !all.has(rec.item.id)) all.set(rec.item.id,rec.item);
  }
  const rows=Array.from(all.values()).filter(r=>{
    const rec=state[r.id]||{};
    if(member!=='전체' && !r.members.includes(member)) return false;
    if(kind && kind!==r.kind && !(kind==='멤버 소식' && r.kind==='사진' && r.members.length>0 && r.members.length<5)) return false;
    const future=r.date+'T'+(r.time||'00:00')>now;
    if(tab==='schedule') return future;
    if(tab==='saved' ? !rec.saved : future) return false;
    if(seen && (seen==='yes')!==!!rec.seen) return false;
    return period==='all' || (period==='day' ? r.date===$('day').value : r.date>=dayAt(Number(period)-1));
  });
  if(tab==='schedule') rows.reverse();
  const picks=[];
  for(const r of rows) {
    if(tab!=='feed' || r.date!==dayAt(0) || state[r.id]?.seen || !r.id.startsWith('yt-')) continue;
    const pick=link('',r.url,'pick'), caption=node('span',r.title);
    caption.prepend(node('small','▶ '+[r.kind,who(r)].filter(Boolean).join(' · ')));
    pick.append(image(r),caption);
    picks.push(pick);
    if(picks.length===3) break;
  }
  $('picks').hidden=!picks.length;
  $('featured').replaceChildren(...picks);
  $('count').textContent=(tab==='feed'?'모아본 소식':tab==='saved'?'저장한 소식':'다가오는 일정')+' · '+rows.length;
  const list=$('results');
  list.replaceChildren();
  if(!rows.length) {
    const empty=node('div',tab==='saved' && !Object.values(state).some(r=>r.saved)?
      '다시 보고 싶은 소식에서 ☆ 저장을 눌러 보세요.':'이 조건에 맞는 소식이 없어요.','empty');
    if(tab==='schedule') empty.append(' ',link('공식 일정 확인 ↗','https://plave.global/schedule'));
    list.append(empty);
  }
  let day;
  for(const item of rows) {
    if(item.date!==day) list.append(node('h3',heading(day=item.date)));
    list.append(card(item));
  }
}
function reset() {
  const route=location.hash.slice(1);
  tab=Object.hasOwn(tabs,route)?route:'feed';
  document.querySelectorAll('.plave-tabs a').forEach(a=>{
    if(a.hash==='#'+tab) a.setAttribute('aria-current','page');
    else a.removeAttribute('aria-current');
  });
  document.querySelector('h1').textContent=tabs[tab];
  document.title=tabs[tab]+' · DAILY PLAVE';
  $('intro').textContent={feed:'바쁜 날에도, 보고 싶은 소식부터 챙겨 보세요.',schedule:'공식 일정에 올라온 다음 만남을 확인하세요.',saved:'나중에 보려고 담아 둔 소식이에요.'}[tab];
  member='전체';
  $('seen').hidden=$('period').hidden=tab==='schedule';
  $('seen').value=$('kind').value='';
  $('period').value=tab==='feed'?'7':'all';
  $('day').value=dayAt(0);
  render();
}
$('filters').onchange=render;
$('reset').onclick=reset;
window.onhashchange=()=>{reset(); window.scrollTo(0,0);};
reset();
fetch('feed.json',{cache:'no-cache'}).then(r=>{
  if(!r.ok) throw Error();
  return r.json();
}).then(data=>{items=data;loaded=true;render();})
.catch(()=>{$('count').textContent='목록을 불러오지 못했어요. 잠시 뒤 새로고침해 주세요.';});
