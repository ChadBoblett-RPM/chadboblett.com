const b=document.querySelector('.menu-btn'),m=document.getElementById('menu');
if(b&&m){
 b.addEventListener('click',()=>{const o=b.getAttribute('aria-expanded')==='true';b.setAttribute('aria-expanded',!o);m.querySelector('ul').classList.toggle('open',!o);});
 m.querySelectorAll('a').forEach(a=>a.addEventListener('click',()=>{m.querySelector('ul').classList.remove('open');b.setAttribute('aria-expanded','false');}));
}
(function(){
 const L={article:'Articles',podcast:'Podcasts',video:'Videos',talk:'Talks',post:'Posts',photo:'Photos',mention:'Mentions'};
 const LINK={article:'Read article',podcast:'Listen',video:'Watch video',talk:'View talk',post:'View post',photo:'View photo',mention:'View mention'};
 const PAGE=8;
 const list=document.getElementById('media-list'),fl=document.querySelector('.filters');
 const search=document.getElementById('media-search');
 const more=document.getElementById('media-more');
 if(!list||!fl)return;
 const esc=t=>String(t??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
 const safe=u=>/^https?:\/\//i.test(u||'')?u:'#';
 const expand=t=>String(t??'').replace(/RPM Masters/g,'Rate Per Mile Masters');
 const headshot=u=>/headshot(?:-440|-880)?\.(?:jpe?g|webp)/i.test(u||'');
 const localThumb=u=>/^\/assets\/media\/[^"' ]+\.(?:jpe?g|webp|png)$/i.test(u||'')&&!headshot(u);
 const showError=()=>{
  if(list.querySelector('.media-group'))return;
  let empty=document.getElementById('media-empty');
  if(!empty){
   empty=document.createElement('div');
   empty.id='media-empty';
   empty.className='card empty';
   empty.innerHTML='<h3>The media library did not load</h3><p>Refresh the page to try again.</p>';
   list.after(empty);
  }
 };
 const wire=()=>{
  const groups=[...list.querySelectorAll('.media-group')];
  if(!groups.length){showError();return;}
  fl.hidden=false;
  Object.keys(L).forEach(t=>{
   const btn=fl.querySelector(`[data-type="${t}"]`);
   const g=list.querySelector(`.media-group[data-type="${t}"]`);
   if(btn)btn.hidden=!g;
  });
  let shown=PAGE;
  const apply=()=>{
   const q=(search&&search.value||'').trim().toLowerCase();
   const typeBtn=fl.querySelector('.filter[aria-pressed="true"]');
   const type=typeBtn?typeBtn.dataset.type:'all';
   let hiddenExtra=0;
   list.querySelectorAll('.media-group').forEach(g=>{
    const typeOk=type==='all'||g.dataset.type===type;
    let groupShown=0, groupMatch=0;
    g.querySelectorAll('li.card').forEach(li=>{
     const hit=!q||(li.dataset.q||li.textContent.toLowerCase()).includes(q);
     li.classList.toggle('nomatch',!hit);
     if(!hit||!typeOk){li.hidden=true;return;}
     groupMatch++;
     if(groupShown<shown){li.hidden=false;groupShown++;}
     else{li.hidden=true;hiddenExtra++;}
    });
    g.hidden=!typeOk||groupMatch===0;
   });
   if(more){
    if(hiddenExtra){more.hidden=false;more.textContent='Show more ('+hiddenExtra+' remaining)';}
    else{more.hidden=true;}
   }
  };
  if(more) more.addEventListener('click',()=>{shown+=12;apply();});
  fl.addEventListener('click',e=>{const btn=e.target.closest('.filter');if(!btn)return;
   fl.querySelectorAll('.filter').forEach(x=>x.setAttribute('aria-pressed',x===btn?'true':'false'));
   shown=PAGE;apply();});
  if(search) search.addEventListener('input',()=>{shown=PAGE;apply();});
  apply();
 };
 const render=items=>{
  items=items.filter(i=>i&&L[i.type]);
  if(!items.length){showError();return;}
  list.innerHTML='';
  Object.keys(L).forEach(t=>{
   const g=items.filter(i=>i.type===t).sort((a,b)=>String(b.date||'').localeCompare(String(a.date||'')));
   if(!g.length)return;
   const sec=document.createElement('div');sec.className='media-group';sec.dataset.type=t;
   sec.innerHTML=`<h3>${L[t]} <span class="count">(${g.length})</span></h3><ul class="media-items">`+g.map(i=>{
    const title=expand(i.title),outlet=expand(i.outlet),summary=expand(i.summary);
    const url=safe(i.url);
    const thumb=localThumb(i.image)?`<img class="media-thumb" src="${esc(i.image)}" alt="" width="1280" height="720" loading="lazy" decoding="async">`:'';
    const card=thumb?'card video-card':'card press-card';
    const q=[title,outlet,summary,i.date].join(' ').toLowerCase();
    return `<li class="${card}" data-q="${esc(q)}">${thumb}<p class="meta">${esc(outlet)}${i.date?' · <time datetime="'+esc(i.date)+'">'+esc(i.date)+'</time>':''}</p><h4><a href="${esc(url)}">${esc(title)}</a></h4>${summary?'<p>'+esc(summary)+'</p>':''}<p class="media-link"><a href="${esc(url)}">${esc(LINK[i.type]||'Open')}</a></p></li>`;
   }).join('')+'</ul>';
   list.appendChild(sec);
  });
  wire();
 };
 if(list.querySelector('.media-group')) wire();
 else fetch('/media.json').then(r=>r.ok?r.json():[]).catch(()=>[]).then(items=>{
  if(!Array.isArray(items))items=[];
  render(items);
 });
})();
if(b&&m)document.addEventListener('keydown',e=>{if(e.key==='Escape'&&b.getAttribute('aria-expanded')==='true'){m.querySelector('ul').classList.remove('open');b.setAttribute('aria-expanded','false');b.focus();}});
