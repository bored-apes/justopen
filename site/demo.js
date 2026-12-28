'use strict';
{
const $=id=>document.getElementById(id),el=(t,c,x)=>{const e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e};
const still=matchMedia('(prefers-reduced-motion:reduce)');
const esc=t=>String(t).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const hash=t=>{let h=7;for(const c of t)h=(h*31+c.charCodeAt(0))>>>0;return h};
const glow=t=>{const h=hash(t)%360;return `linear-gradient(145deg,hsl(${h} 95% 84%),hsl(${(h+38)%360} 88% 70%) 60%,hsl(${(h+75)%360} 90% 76%))`};

// ---------- install ----------
const ways={Homebrew:$('cmd').textContent,npm:'npm install -g justopen\no setup',
  curl:'sh -c "$(curl -fsSL https://raw.githubusercontent.com/bored-apes/justopen/main/tools/install.sh)"'};
const tabs=document.querySelector('.tabs');
const pick=name=>{$('cmd').textContent=ways[name];$('copy').textContent='Copy';for(const b of tabs.children){const on=b.textContent===name;b.setAttribute('aria-selected',on);b.tabIndex=on?0:-1}};
for(const name of Object.keys(ways)){const b=el('button','',name);b.setAttribute('role','tab');b.setAttribute('aria-controls','panel');b.onclick=()=>pick(name);tabs.append(b)}
tabs.onkeydown=e=>{const step={ArrowRight:1,ArrowLeft:-1}[e.key];if(!step)return;const all=[...tabs.children],b=all[(all.indexOf(document.activeElement)+step+all.length)%all.length];b.focus();b.click()};
pick('Homebrew');
$('copy').onclick=async()=>{try{await navigator.clipboard.writeText($('cmd').textContent);$('copy').textContent='Copied'}catch{getSelection().selectAllChildren($('cmd'));$('copy').textContent='Press ⌘C'}};

// ---------- the map: every folder, file, app and site as a point of light ----------
let seed=11;const rnd=()=>(seed=(seed*16807)%2147483647)/2147483647;
const nodes=[],byPath={};
const add=(kind,name,path,p,parent,item)=>{const n={kind,name,path,p,parent,item,heat:0,want:0,on:0,x:0,y:0,s:1};nodes.push(n);if(path&&!byPath[path])byPath[path]=n;return n};
const norm=v=>{const l=Math.hypot(...v)||1;return v.map(x=>x/l)};
const home=add('home','~','~',[0,0,0]);
const child=(par,dir,len)=>par.p.map((x,i)=>x+dir[i]*len);
{let k=0;for(const p of SAMPLE.files){const clean=p.replace(/\/$/,''),up=clean.slice(0,clean.lastIndexOf('/')),par=byPath[up]||home,isDir=p.endsWith('/');
  let dir;if(par===home){const a=k++*2.4,y=1-(k%7)/3.2;dir=norm([Math.cos(a),y*.7,Math.sin(a)])}else dir=norm(par.dir.map(x=>x+(rnd()-.5)*1.7));
  const n=add(isDir?'folder':'file',clean.slice(clean.lastIndexOf('/')+1),clean,child(par,dir,par===home?(p.startsWith('/')?.95:.42):isDir?.27:.17),par,[isDir?'folder':'file',clean.slice(clean.lastIndexOf('/')+1),clean]);n.dir=dir;
  if(isDir)for(let i=0;i<4;i++)add('dust','','',child(n,norm([rnd()-.5,rnd()-.5,rnd()-.5]),.07+rnd()*.13),n)}}
SAMPLE.apps.forEach((a,i,l)=>{const t=i/l.length*6.283,r=.66+rnd()*.1;add('app',a,`/Applications/${a}.app`,[Math.cos(t)*r,(rnd()-.5)*.13+Math.sin(t)*.16,Math.sin(t)*r],null,['app',a,''])});
Object.keys(SITES).forEach((s,i,l)=>{const y=1-2*(i+.5)/l.length,r=Math.sqrt(1-y*y),t=i*2.39996;add('site',s,'site:'+s,[Math.cos(t)*r*1.3,y*1.02,Math.sin(t)*r*1.3],null,['site',s,''])});
const HUE={home:'255,224,205',folder:'140,180,255',file:'205,160,255',app:'255,160,140',site:'120,232,232',dust:'150,160,240'};
const DARK={home:'150,20,70',folder:'30,70,200',file:'120,40,180',app:'190,40,50',site:'0,100,115',dust:'90,100,180'};
const sprite={};for(const set of [HUE,DARK])for(const k in set){const c=document.createElement('canvas');c.width=c.height=64;const g=c.getContext('2d'),r=g.createRadialGradient(32,32,0,32,32,32);r.addColorStop(0,set===HUE?'rgba(255,255,255,1)':`rgba(${set[k]},1)`);r.addColorStop(.16,`rgba(${set[k]},.95)`);r.addColorStop(.42,`rgba(${set[k]},.22)`);r.addColorStop(1,`rgba(${set[k]},0)`);g.fillStyle=r;g.fillRect(0,0,64,64);sprite[(set===HUE?'':'d')+k]=c}
const cv=$('stars'),g=cv.getContext('2d');
let yaw=.5,aim=null,zoom=1,trail=[],grow=0,light=false,mapT=0,W=0,H=0;
const small=()=>W<640;
const drawMap=(t,dt)=>{
  const dpr=Math.min(devicePixelRatio||1,2),cw=cv.clientWidth,ch=cv.clientHeight;if(!cw)return;
  if(cv.width!==Math.round(cw*dpr)||cv.height!==Math.round(ch*dpr)){cv.width=Math.round(cw*dpr);cv.height=Math.round(ch*dpr)}W=cw;H=ch;
  const k=still.matches?1:1-Math.pow(.0022,dt),k2=still.matches?1:1-Math.pow(.00002,dt);
  if(aim===null)yaw+=still.matches?0:dt*.13;else{let d=(aim-yaw)%6.2832;if(d>3.1416)d-=6.2832;if(d<-3.1416)d+=6.2832;yaw+=d*k*.7}
  zoom+=((trail.length?1.16:1)-zoom)*k*.6;grow=Math.min(trail.length,grow+dt*(still.matches?99:14));
  g.setTransform(dpr,0,0,dpr,0,0);g.clearRect(0,0,W,H);
  const cx=W*(small()?.5:.61),cy=H*(small()?.68:.5),R=(small()?W*.36:Math.min(W*.27,H*.44))*zoom,cs=Math.cos(yaw),sn=Math.sin(yaw),cp=Math.cos(.32),sp=Math.sin(.32);
  for(const n of nodes){const [a,b,c]=n.p,x=a*cs-c*sn,z0=a*sn+c*cs,y=b*cp-z0*sp,z=b*sp+z0*cp,f=3.4/(3.4+z);n.s=f;n.x=cx+x*R*f;n.y=cy-y*R*f;n.heat+=(n.want-n.heat)*k;
    const i=trail.indexOf(n);n.on+=((i>=0&&i<grow?1:0)-n.on)*k2;
    if(n.slot){n.x+=(n.slot[0]*W-n.x)*n.on;n.y+=(n.slot[1]*H-n.y)*n.on;if(i<0&&n.on<.02)n.slot=null}}
  const pre=light?'d':'',set=light?DARK:HUE,busy=trail.length||nodes.some(n=>n.want>0);
  g.globalCompositeOperation=light?'source-over':'lighter';g.lineWidth=1;
  for(const n of nodes)if(n.parent&&n.on<.02&&n.kind!=='dust'){g.strokeStyle=`rgba(${set.folder},${(busy?.13:.24)*n.s})`;g.beginPath();g.moveTo(n.parent.x,n.parent.y);g.lineTo(n.x,n.y);g.stroke()}
  for(const n of nodes){const hot=Math.max(n.heat,n.on),size=((n.kind==='dust'?6:n.kind==='home'?38:17)+hot*34)*n.s;g.globalAlpha=Math.min(1,(n.kind==='dust'?.5:.8)*(busy?.42+hot:1)*n.s);g.drawImage(sprite[pre+n.kind],n.x-size/2,n.y-size/2,size,size)}
  g.globalAlpha=1;
  // the winning path unfolds into a readable line of folders
  const lit=trail.filter(n=>n.on>.02);
  if(lit.length>1){const gr=g.createLinearGradient(lit[0].x,lit[0].y,lit[lit.length-1].x+1,lit[lit.length-1].y+1);gr.addColorStop(0,light?'#3b55d9':'#7f9bff');gr.addColorStop(1,light?'#d01c5c':'#ff9db8');g.strokeStyle=gr;
    for(const [w,a] of [[9,.22],[2.5,1]]){g.lineWidth=w;g.globalAlpha=a;g.beginPath();lit.forEach((n,i)=>i?g.lineTo(n.x,n.y):g.moveTo(n.x,n.y));g.stroke()}g.globalAlpha=1}
  g.globalCompositeOperation='source-over';g.textBaseline='middle';
  const label=(n,txt,a,big)=>{g.globalAlpha=a;g.font=`${big?700:500} ${big?15:12}px Outfit,sans-serif`;const w=g.measureText(txt).width;let x=n.x-w/2,y=n.y+(big?26:21);if(small()&&n.on>.5){x=n.x+16;y=n.y}x=Math.max(8,Math.min(W-w-8,x));
    g.fillStyle=light?'rgba(255,255,255,.72)':'rgba(10,13,43,.62)';g.beginPath();g.roundRect(x-6,y-10,w+12,20,7);g.fill();g.fillStyle=light?'#12184a':'#fff';g.fillText(txt,x,y+.5)};
  lit.forEach((n,i)=>label(n,n.name==='~'?(trail[1]&&trail[1].path.startsWith('/')?'This Mac':'Home'):n.name,n.on,i===trail.length-1));
  if(!trail.length)nodes.filter(n=>n.heat>.45&&n.name).sort((a,b)=>b.heat-a.heat).slice(0,6).forEach(n=>label(n,n.name,Math.min(1,n.heat*1.2)));
  g.globalAlpha=1};
const heat=texts=>{const qs=texts.map(q=>q.trim()).filter(q=>q.length>1);let top=null;for(const n of nodes){n.want=n.item?Math.max(0,...qs.map(q=>{const s=mac.match(q,n.item);return s>=50?s/100:0})):0;if(n.want&&(!top||n.want>top.want))top=n}aim=top&&top.want>.6?face(top):null};
const face=n=>Math.atan2(n.p[2],n.p[0])+.45;
const lay=t=>{const m=t.length-1||1;return t.map((n,i)=>small()?[.12+.05*i,.48+i*Math.min(.066,.46/m)]:[.07+.86*(t.length<4?.42+.5*i/m:i/m),.9-.05*Math.sin(i/m*3.14)])};
const show=target=>{ // light the way from home to the thing
  for(const n of trail)n.on=Math.min(n.on,.4);let t=[];
  if(target.kind==='app'||target.kind==='site'&&!target.path){const n=target.kind==='app'?byPath[`/Applications/${target.name}.app`]:byPath['site:'+target.name];t=n?[home,n]:[home]}
  else for(let n=byPath[target.path];n;n=n.parent)t.unshift(n);
  trail=t;grow=0;const s=lay(t);t.forEach((n,i)=>n.slot=s[i]);if(t.length)aim=face(t[t.length-1]);return t.length?s[s.length-1]:[.6,.55]};
const calm=()=>{trail=[];aim=null;for(const n of nodes)n.want=0};

// ---------- windows for whatever gets opened ----------
const bars=(...w)=>w.map(x=>`<div class="bar" style="--w2:${x}%"></div>`).join('');
const tile=(c,r,t)=>`<div><i style="--g:${c};--r:${r}"></i>${t}</div>`;
const shop=`<div class="shop"><h4>Slow mornings, good cups</h4><div class="goods">${tile('linear-gradient(150deg,#ffd2b8,#ff8e8e)','8% 8% 45% 45%','Mug, $24')}${tile('linear-gradient(150deg,#b8d4ff,#7f8cff)','50%','Plate, $18')}${tile('linear-gradient(150deg,#e3ccff,#a57bff)','45% 45% 12% 12%','Vase, $42')}</div></div>`;
const mail=`<div class="mail">${[['Maya','Photos from Saturday'],['GitHub','Your build passed'],['Sam','Lunch on Thursday?'],['Shop','New order: 2 mugs'],['Library','Your book is ready'],['Dad','Call when you can']].map(m=>`<div><b>${m[0]}</b><span>${m[1]}</span></div>`).join('')}</div>`;
const down=`<div class="down"><b>Can't open this page</b><span>Nothing is running on localhost:3000.</span></div>`;
const kids=p=>SAMPLE.files.map(f=>f.replace(/\/$/,'')).filter(f=>f.slice(0,f.lastIndexOf('/'))===p).map(f=>[f.slice(f.lastIndexOf('/')+1),SAMPLE.files.includes(f+'/')]);
const editor=(name,path)=>{const k=path?kids(path):[],l=k.length?k:[['src',true],['README.md',false]];return `<div class="ed"><ul><li class="on">${esc(name)}</li>${l.map(([n,d])=>`<li>&nbsp;${d?'▸':'&nbsp;'} ${esc(n)}</li>`).join('')}</ul><pre><span class="k">import</span> { start } <span class="k">from</span> <span class="s">'./src'</span>

<span class="k">export default function</span> <span class="f">main</span>() {
  <span class="k">const</span> name = <span class="s">'${esc(name)}'</span>
  <span class="k">return</span> <span class="f">start</span>({
    name,
    ready: <span class="k">true</span>,
  })
}</pre></div>`};
const finder=path=>`<div class="fi">${(kids(path).length?kids(path):[['notes.txt',false],['drafts',true]]).map(([n,d])=>`<div><i class="${d?'':'f'}"></i>${esc(n)}</div>`).join('')}</div>`;
const videos=w=>`<div class="vid">${[[' for a rainy night','Live now','#4b38b8,#ff8fb4'],[' to write code to','2 hours','#0d7b8a,#b4f0bd'],[', Sunday morning','48 minutes','#e2614a,#ffdca0'],[', no talking','3 hours','#2b48a8,#9cd0ff']].map(v=>`<div><i style="--g:linear-gradient(135deg,${v[2]})"></i><span><b>${esc(w[0].toUpperCase()+w.slice(1)+v[0])}</b><small>${v[1]}</small></span></div>`).join('')}</div>`;
const page=o=>`<div class="page"><div class="hd"><span class="ic" style="--g:${glow(o.name)}">${esc(o.name[0].toUpperCase())}</span>${esc(o.name)}</div>${o.words?`<div class="pill">${esc(o.words)}</div>`:''}${bars(74,92,58)}<div class="goods">${[1,2,3].map(i=>tile(glow(o.name+i),'30%','')).join('')}</div>${bars(88,66)}</div>`;
const face1=o=>{ // [front app, title, html, is it an address]
  if(o.kind==='site'){const u=o.url.replace(/^https?:\/\/(www\.)?/,'');return [o.app||'Safari',u,u.startsWith('localhost')?shop:o.name==='YouTube'&&o.words?videos(o.words):o.name==='Gmail'||u.startsWith('mail.google')?mail:page(o),true]}
  if(o.kind==='app')return KINDS[o.name]==='p'&&!['Finder','Terminal','iTerm','Warp','Ghostty'].includes(o.name)?[o.name,o.name,editor('welcome')]:o.name==='Finder'?['Finder','Home',finder('~')]:[o.name,o.name,`<div class="appv"><span class="ic" style="--g:${glow(o.name)}">${esc(o.name.replace(/^(Microsoft|Adobe|Google) /,'')[0].toUpperCase())}</span>${esc(o.name)}</div>`];
  if(o.kind==='folder')return o.app&&o.app!=='Finder'?[o.app,`${o.name}, ${o.app}`,editor(o.name,o.path)]:['Finder',o.name,finder(o.path)];
  const app=o.app||(/\.pdf$/.test(o.name)?'Preview':/\.heic$|\.svg$/.test(o.name)?'Preview':/\.xlsx$/.test(o.name)?'Microsoft Excel':/\.docx$/.test(o.name)?'Microsoft Word':/\.key$/.test(o.name)?'Keynote':'TextEdit');
  return [app,o.name,/\.heic$/.test(o.name)?'<div class="pic"></div>':`<div class="doc"><b>${esc(o.name.replace(/\.[^.]+$/,'').replace(/[-_]/g,' ').replace(/^./,c=>c.toUpperCase()))}</b>${bars(60,95,88,92,40,90,96,70,84)}</div>`]};
const BOX={1:[[50,8,47.5,69]],2:[[49,7,38,53],[58.5,21,39,57]],3:[[49,7,34,46],[56,17,34,48],[63.5,27,34,51]]};
const wins=$('wins'),log=$('log'),q=$('q'),ln=$('ln'),rows=$('rows'),box=$('mac');
const place=(o,i,n,from)=>{const [app,title,html,url]=face1(o),[l,t,w,h]=(BOX[Math.min(n,3)]||BOX[1])[i%3]||BOX[1][0],x=el('div','w in'),bar=el('div','tb'),inner=el('div','in2');
  bar.append(el('i'),el('i'),el('i'),el('span',url?'url':'',title));inner.innerHTML=html;x.append(bar,inner);
  x.style.cssText=`--l:${l}%;--t:${t}%;--w:${w}%;--h:${h}%;--i:${i};--fx:${from[0]*100-l-w/2}cqw;--fy:${(from[1]*100-t-h/2)*(H/W||.58)}cqw`;wins.append(x);$('front').textContent=app;return x};

// ---------- the terminal ----------
let mac=makeMac(SAMPLE),run=0,paused=false,seen=false,now=0,auto=true,choice=null,sel=0;
const clock=d=>(d.getHours()%12||12)+':'+String(d.getMinutes()).padStart(2,'0');
const wait=async(ms,id)=>{if(id!==run)throw 0;if(still.matches)return;let left=ms,last=performance.now();while(left>0){await new Promise(r=>setTimeout(r,Math.min(left,50)));if(id!==run)throw 0;const t=performance.now();if(!auto||!paused&&seen&&!document.hidden)left-=t-last;last=t}};
const fit=()=>{const o=$('out');o.scrollTop=o.scrollHeight;while(log.children.length>14)log.firstChild.remove()};
const print=(t,c='a')=>{log.append(el('div',c,t));fit()};
const setQ=v=>{q.value=v;q.style.setProperty('--n',[...v].length)};
const words=t=>{const last=t.split(/,\s*/).pop().trim(),w=last.split(/\s+/),o=[last,w.filter(x=>!SMALL.includes(x)).join(' ')];for(let i=1;i<w.length;i++){o.push(w.slice(0,i).join(' '),w.slice(i).filter(x=>!SMALL.includes(x)).join(' '))}return o};
const clear=()=>{choice=null;rows.hidden=true;rows.replaceChildren();wins.replaceChildren();calm();$('ps').textContent='❯ ';ln.children[1].hidden=false;$('cwd').textContent='~ zsh'};
const fresh=()=>{clear();log.replaceChildren();light=false;box.classList.remove('light');$('front').textContent='Terminal';$('clock').textContent=clock(new Date);setQ('')};
const close=async id=>{if(!wins.children.length)return;for(const w of wins.children)w.classList.add('out');await wait(250,id);wins.replaceChildren()};
const openAll=async(r,id)=>{let k=0;for(const l of r.lines){const o=l.startsWith('→ ')&&!/\(starting…\)$/.test(l)?r.opens[k]:null;
    if(o){const from=show(o);await wait(o.path?380+trail.length*150:520,id);print(l);place(o,k++,r.opens.length,from);await wait(420,id)}else{print(l);await wait(/starting/.test(l)?1100:420,id)}}};
const list=()=>{const v=choice.auto?'':q.value.trim();let it=v?mac.rank(v,choice.items).map(h=>h[0]):choice.keep?choice.items:mac.rank('',choice.items).map(h=>h[0]);
  const room=small()?4:6;choice.now=it=[...it.slice(0,room),...(v?[['web',`Search the web for "${v}"`,DEFAULTS.g.replace('{q}',encodeURIComponent(v).replace(/%20/g,'+'))]]:[])];sel=Math.max(0,Math.min(sel,it.length-1));
  rows.hidden=false;rows.replaceChildren(...it.map((h,i)=>{const li=el('li');li.setAttribute('role','option');li.setAttribute('aria-selected',i===sel);li.append(el('span','',h[0]),el('b','',h[1]),el('small','',/^(file|folder)$/.test(h[0])?h[2].slice(0,h[2].lastIndexOf('/')):''));li.onclick=()=>{sel=i;enter()};return li}));
  if(it[sel]&&choice.keep){const n=byPath[it[sel][2]];if(n)show({kind:n.kind,name:n.name,path:n.path})}else heat([v]);fit()};
const ask=(items,r,keep,learn)=>{choice={items,r,keep,learn,auto:auto};sel=0;$('ps').textContent='o ❯ ';ln.children[1].hidden=true;setQ('');list()};
const NOTE=t=>print(`(demo) o ${t} needs a real Mac. Install justopen to run it.`);
const SOFT='recent emptytrash info battery mute unmute dark lock screenoff sleep restart shutdown logout ports top paste upgrade version changelog doctor list'.split(' '),HARD='search big reveal trash extract zip shot awake quit ip serve copy note remind say install plugin theme new update setup uninstall stop logs ws sites rm add mkcd'.split(' ');
const hud=(t,v)=>{const h=el('div','hud',t);if(v!=null){const b=el('div');b.style.setProperty('--v',v+'%');h.append(b)}wins.append(h);setTimeout(()=>h.remove(),2600)};
const special=async(t,id)=>{const [c,...rest]=t.split(/\s+/),a=rest.join(' ');
  if(c==='dark'&&!a){light=!light;box.classList.toggle('light',light);print('switched appearance');return true}
  if(c==='vol'){const v=Math.min(100,parseInt(a));if(/^\d+$/.test(a)){print('volume '+v);hud('Volume',v)}else print('o: use a number: o vol 40');return true}
  if((c==='mute'||c==='unmute')&&!a){print(c==='mute'?'muted':'sound on');hud(c==='mute'?'Sound off':'Sound on');return true}
  if(c==='wifi'&&/^(on|off)?$/.test(a)){print(a?'Wi-Fi '+a:'Wi-Fi Power: On');if(a)hud('Wi-Fi '+a);return true}
  if(c==='battery'&&!a){print('78%, discharging, 5:12 left');return true}
  if(c==='calc'&&a){const v=/^[\d\s.+\-*/()%]+$/.test(a)?sum(a):NaN;print(Number.isFinite(v)?String(+v.toFixed(10)):'o: that is not a sum the demo can do');return true}
  if(c==='timer'&&a){const m=rest[0].match(/^(\d+)([smh]?)$/);if(!m){print('o: use: o timer 10m tea');return true}
    const at=new Date(Date.now()+m[1]*{s:1,m:60,'':60,h:3600}[m[2]]*1000),what=rest.slice(1).join(' ')||'Time is up';print(`timer set for ${at.toTimeString().slice(0,8)}: ${what}`);await wait(900,id);
    $('clock').textContent=clock(at);const p=el('div','ping'),s=el('span');s.append(el('b','','o timer'),what);p.append(el('i','ring'),s);wins.append(p);return true}
  if(c==='kill'&&a){if(a.replace(':','')!=='3000'){print('nothing found for '+a);return true}
    const w=place({kind:'site',url:'http://localhost:3000',name:'localhost'},0,1,[.6,.6]);await wait(900,id);const d=el('div','a','Stop node (pid 4121)? [y/N] ');log.append(d);await wait(1000,id);d.append(el('span','c','y'));await wait(400,id);print('asked node (pid 4121) to stop');w.lastChild.innerHTML=down;return true}
  if(c==='cd'&&a){const p=mac.jump(a);if(p){show({kind:'folder',path:p});await wait(900,id);$('cwd').textContent=p+' zsh';print('now in '+p)}else print(`o: no folder matches '${a}'`);return true}
  if(c==='find'&&a){const f=mac.spotlight(a);if(f.length)ask(f,mac.run('.'),true);else print('o: nothing on this Mac has that name');return true}
  if(c==='start'&&a==='shop'){await openAll(mac.run('shop'),id);return true}
  if((c==='help'||c==='-h')&&!a){print('Try any app, site or folder: vsc atlas, ps, reddit mac apps,\ninvoice in preview, gmail, teams, spotify, find goa, dark, vol 40');return true}
  if(c==='apps'){print(SAMPLE.apps.slice(0,24).join(', ')+'…');return true}
  if(SOFT.includes(c)&&!a||HARD.includes(c)||/^(settings|music)$/.test(c)&&rest.length===1){NOTE(t);return true}
  return false};
const sum=s=>{let i=0;s=s.replace(/\s/g,'');const num=()=>{if(s[i]==='-'){i++;return -num()}if(s[i]==='('){i++;const v=add2();i++;return v}const m=/^[\d.]+/.exec(s.slice(i));if(!m)return NaN;i+=m[0].length;return +m[0]},mul=()=>{let v=num();while(/[*/%]/.test(s[i]||'')){const o=s[i++],b=num();v=o==='*'?v*b:o==='/'?v/b:v%b}return v},add2=()=>{let v=mul();while(/[+-]/.test(s[i]||'')){const o=s[i++],b=mul();v=o==='+'?v+b:v-b}return v};const v=add2();return i===s.length?v:NaN};

const submit=async(text,id)=>{text=text.trim().replace(/^o(\s+|$)/,'');const d=el('div');d.append(el('span','p','❯ '),el('span','c',('o '+text).trim()));log.append(d);setQ('');fit();if(!/^(dark|vol|mute|unmute|wifi|battery|calc)$/.test(text.split(/\s/)[0]))await close(id);
  if(!text){calm();return ask(mac.everything(),null,false)}
  if(text.length>90)return print('That is a bit long for the demo.');
  calm();if(await special(text,id))return;
  const r=mac.run(text);if(r.picker){if(r.picker.items.length)return ask(r.picker.items,r,true,r.picker.learn);return print(`o: nothing on the demo Mac matches '${text}'.`)}
  if(r.command)return special(r.command,id);await openAll(r,id)};
const enter=()=>{const id=++run;(async()=>{
  if(choice){const c=choice,it=c.now[sel];choice=null;rows.hidden=true;$('ps').textContent='❯ ';ln.children[1].hidden=false;setQ('');await close(id);if(!it)return;
    if(it[0]==='command')return void await special(it[1],id);const r=mac.run('.').pick(it,c.learn);return void await openAll(r,id)}
  await submit(q.value,id)})().catch(e=>{if(e)throw e})};

// ---------- the show ----------
const scenes=[
  {t:'vsc atlas',say:'This folder is seven levels down. You type two words, and it opens in VS Code.'},
  {t:'yutube lofi beats',say:'Misspelled the site? It fixes that, and searches for the rest.'},
  {t:'novel',say:'This one is on a backup disk. Press Enter once, and justopen remembers it for next time.'},
  {t:'invoice march in preview',say:'Part of the file name and the app you want is all it needs.'},
  {t:'gmail, teams, vsc portfolio',say:'A website, an app and a project, all from one line.'},
  {t:'shop',say:'One word opens the editor, starts the server and brings up your tabs.'},
  {t:'dark',over:'gmail, vsc portfolio',say:'It controls the Mac too: dark mode, volume, Wi-Fi, timers and more.'}];
const mark=n=>[...$('picks').children].forEach((b,i)=>b.setAttribute('aria-pressed',i===n));
const icon=()=>{const p=paused||!auto||still.matches;$('play').innerHTML=p?'<svg viewBox="0 0 20 20"><path d="M5 2v16l13-8z"/></svg>':'<svg viewBox="0 0 20 20"><path d="M4 2h4v16H4zM12 2h4v16h-4z"/></svg>';$('play').setAttribute('aria-label',p?'Play the demo':'Pause the demo')};
const act=async(text,id)=>{await wait(700,id);box.classList.remove('idle');let v='';for(const c of text){v+=c;setQ(v);heat(words(v));fit();await wait(c===' '?150:75+Math.random()*70,id)}
  await wait(650,id);await submit(text,id);if(choice){await wait(1700,id);const c=choice,it=c.now[0];choice=null;rows.hidden=true;$('ps').textContent='❯ ';ln.children[1].hidden=false;await openAll(mac.run('.').pick(it,c.learn),id)}box.classList.add('idle')};
const play=(text,say,n)=>{const id=++run;now=n??now;auto=true;paused=false;mac=makeMac(SAMPLE);box.classList.add('auto','idle');q.blur();fresh();mark(n??-1);$('say').textContent=say;icon();if(scenes[n]?.over){const o=mac.run(scenes[n].over).opens;o.forEach((x,i)=>place(x,i,o.length,[.6,.55]))}
  act(text,id).then(async()=>{if(still.matches||n==null)return;await wait(3600,id);await close(id);play(scenes[(n+1)%scenes.length].t,scenes[(n+1)%scenes.length].say,(n+1)%scenes.length)}).catch(e=>{if(e)throw e})};
const scene=n=>play(scenes[n].t,scenes[n].say,n);
const see=()=>$('demo').scrollIntoView({behavior:still.matches?'auto':'smooth'});
const tryIt=(t,say)=>{see();const n=scenes.findIndex(s=>s.t===t);n>=0?scene(n):play(t,say||`o ${t}`)};
const mineNow=()=>{if(!auto)return;run++;auto=false;box.classList.remove('auto','idle');fresh();mac=makeMac(SAMPLE);mark(-1);icon();$('say').textContent='Your turn. This sample Mac has 76 apps, 96 websites and folders all over. Press Enter with nothing typed to browse it.'};
q.onfocus=mineNow;$('term').onclick=e=>{if(!e.target.closest('li')&&!String(getSelection()))q.focus({preventScroll:true})};
$('mine').onclick=()=>{see();q.focus({preventScroll:true})};
q.oninput=()=>{sel=0;if(choice)return list();calmTrail();heat(words(q.value))};
const calmTrail=()=>{if(trail.length&&!wins.children.length)trail=[]};
q.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();enter()}else if(choice&&(e.key==='ArrowDown'||e.key==='ArrowUp')){e.preventDefault();sel+=e.key==='ArrowDown'?1:-1;list()}else if(e.key==='Escape'&&choice){run++;clear()}};
$('play').onclick=()=>{if(still.matches)return scene((now+1)%scenes.length);if(!auto)return scene(now);paused=!paused;icon()};
scenes.forEach((s,i)=>{const b=el('button','chip','o '+s.t);b.onclick=()=>scene(i);$('picks').append(b)});

// ---------- the sky ----------

{const c=$('sky'),gl=c.getContext('webgl',{antialias:false,powerPreference:'low-power'});
const sh=(k,src)=>{const s=gl.createShader(k);gl.shaderSource(s,src);gl.compileShader(s);return s};
let paint=null;
if(gl){const p=gl.createProgram();
gl.attachShader(p,sh(gl.VERTEX_SHADER,'attribute vec2 a;void main(){gl_Position=vec4(a,0,1);}'));
gl.attachShader(p,sh(gl.FRAGMENT_SHADER,`precision highp float;uniform vec2 r;uniform float t,s;
float h(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float v(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*f*(f*(f*6.-15.)+10.);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y);}
float b(vec2 p){float o=0.,a=.5;for(int i=0;i<4;i++){o+=a*v(p);p=mat2(1.6,1.2,-1.2,1.6)*p;a*=.5;}return o;}
void main(){vec2 u=gl_FragCoord.xy/r;vec2 q=vec2(u.x*r.x/r.y,u.y)*1.25+vec2(0,-s*.55);
vec2 w=vec2(b(q+t*.02),b(q+vec2(4.7,1.3)-t*.016));vec2 w2=vec2(b(q+w*2.1+vec2(1.7,9.2)+t*.012),b(q+w*2.1+vec2(8.3,2.8)));float f=b(q+w2*2.2);
vec3 base=mix(vec3(.035,.05,.2),vec3(.09,.12,.42),smoothstep(.25,.7,w.x));
vec3 rose=mix(vec3(.62,.17,.36),vec3(.2,.16,.62),smoothstep(0.,1.6,mod(s,3.2)));vec3 sea=mix(vec3(.08,.32,.7),vec3(.05,.42,.52),smoothstep(.6,2.6,s));
vec3 d=mix(base,sea,smoothstep(.36,.66,w2.x)*.95);d=mix(d,rose,smoothstep(.4,.64,w2.y)*.92);
float fold=pow(smoothstep(.36,.62,f)*(1.-smoothstep(.62,.8,f)),3.);d+=vec3(.42,.24,.26)*fold*.75;
d+=(h(gl_FragCoord.xy)-.5)*.014;d*=1.08;d=d/(1.+max(0.,dot(d,vec3(.3,.6,.1))-.16)*2.4);gl_FragColor=vec4(d,1);}`));
gl.linkProgram(p);
if(gl.getProgramParameter(p,gl.LINK_STATUS)){gl.useProgram(p);const a=gl.getAttribLocation(p,'a');gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer());gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,3,-1,-1,3]),gl.STATIC_DRAW);gl.enableVertexAttribArray(a);gl.vertexAttribPointer(a,2,gl.FLOAT,false,0,0);
const U=n=>gl.getUniformLocation(p,n),ur=U('r'),ut=U('t'),us=U('s');let at=scrollY/innerHeight;
paint=t=>{const w=Math.round(innerWidth*.4),h=Math.round(innerHeight*.4);if(c.width!==w||c.height!==h){c.width=w;c.height=h;gl.viewport(0,0,w,h)}at+=(scrollY/innerHeight-at)*(still.matches?1:.08);gl.uniform2f(ur,w,h);gl.uniform1f(ut,still.matches?12:t/1000);gl.uniform1f(us,at);gl.drawArrays(gl.TRIANGLES,0,3)}}}
if(!paint)c.remove();
let last=0;const loop=t=>{const dt=Math.min(.25,(t-last)/1000);if(dt>.015){last=t;if(paint)paint(t);if(seen)drawMap(t,dt)}requestAnimationFrame(loop)};requestAnimationFrame(loop)}
new IntersectionObserver(e=>{seen=e[0].isIntersecting},{threshold:.15}).observe(box);
scene(0);

// ---------- six ways to say it ----------
const six=['vsc atlas','atlas in cursor','code atlas','atlas with zed','finder atlas','cd atlas'],svg=document.querySelector('.ways svg');
six.forEach((t,i)=>{const li=el('li'),b=el('button','chip','o '+t),y=(i+.5)/6*100,p=document.createElementNS('http://www.w3.org/2000/svg','path');p.setAttribute('d',`M0 ${y}C55 ${y} 45 50 100 50`);svg.append(p);b.onclick=()=>tryIt(t,'Same folder, said another way.');b.onmouseenter=b.onfocus=()=>p.classList.add('on');b.onmouseleave=b.onblur=()=>p.classList.remove('on');li.append(b);$('six').append(li)});
{let at=$('nest');for(const n of ['Documents','work','clients','northwind','2024','web']){const d=el('div','',n);at.append(d);at=d}at.append(el('strong','','atlas'))}

// ---------- nicknames ----------
const seenNick=new Set,nicks=[];for(const k of ['app','site'])for(const n in NICKS[k]){if(k==='app'&&!SAMPLE.apps.includes(n))continue;const s=[...NICKS[k][n]].slice(1).find(x=>!seenNick.has(x)&&x.length<9);if(!s)continue;const o=mac.run(s).opens[0];if(o&&o.name===n){seenNick.add(s);nicks.push([s,n])}}
nicks.sort((a,b)=>hash(a[1])-hash(b[1]));const third=Math.ceil(nicks.length/3);
for(let r=0;r<3;r++){const row=el('div','row'),part=nicks.slice(r*third,(r+1)*third);row.style.setProperty('--d',part.length*4.4+'s');for(const copy of [0,1])for(const [s,n] of part){const b=el('button','chip'),i=el('i');i.style.setProperty('--g',glow(n));b.append(i,'o '+s,el('span','',n));if(copy){b.tabIndex=-1;b.setAttribute('aria-hidden','true')}b.onclick=()=>tryIt(s,`${s} is short for ${n}.`);row.append(b)}$('wall').append(row)}

// ---------- what else ----------
for(const [t,d,say] of [['find goa','Finds any file or folder by name.','Every match on the Mac, ready to open.'],['cd novel','Jumps your terminal to a folder.','No path needed, even on another disk.'],['kill 3000','Stops whatever is stuck on a port, after asking.','It finds what is using the port, asks, then stops it.'],['vol 40','Sets the volume. Wi-Fi and dark mode work too.','Set it without leaving the keyboard.'],['timer 10m tea','Sends a notification when time is up.','Here is what you see ten minutes later.'],['reddit mac apps','Searches a site straight away.','Name the site, then say what to look for.']]){const b=el('button','glass');b.append(el('code','','o '+t),el('span','',d));b.setAttribute('aria-label',`Watch o ${t}. ${d}`);b.onclick=()=>tryIt(t,say);$('cards').append(b)}

// prompts as the real themes draw them: [text, colour, background]
const themes={
  clean:[['~/Projects/shop','#5fd7e6'],[' main','#e08be0'],['*','#e5d35a'],[' 4s','#a5a5b5'],['\n❯','#6bd968'],[' npm test']],
  blocks:[[' shop ','#000','#6ea8ff'],[' main* ','#000','#6bd968'],[' npm test']],
  neon:[['you','#ff7fff'],[' ~/Projects/shop','#5fffff'],[' ‹main*›','#ffff5f'],[' »','#87ff5f'],[' npm test']],
  boxed:[['╭─ ','#a5a5b5'],['you','#6bd968'],[' in ','#a5a5b5'],['~/Projects/shop'],[' on ','#a5a5b5'],['main*','#e5d35a'],['\n╰─','#a5a5b5'],['$','#6bd968'],[' npm test']]};
const wear=name=>{$('look').replaceChildren(...themes[name].map(([t,fg,bg])=>{const s=el('span','',t);if(fg)s.style.color=fg;if(bg)s.style.background=bg;return s}),el('span','','\n\n✓ 12 tests passed'));for(const b of $('themes').children)b.setAttribute('aria-pressed',b.textContent===name)};
for(const name of Object.keys(themes)){const b=el('button','chip',name);b.onclick=()=>wear(name);$('themes').append(b)}
wear('clean');
}
