'use strict';
// APPS and WEB are copies of the tables in lib/justopen/names.py.
const APPS=`
Visual Studio Code | visual-studio-code | vsc code vscode vs visualstudio | p
Cursor | cursor | cur | p
Grok Build | grok-build-app | cursor cur | p
Zed | zed | | p
Windsurf | windsurf | ws | p
Devin | devin-desktop | windsurf ws | p
Sublime Text | sublime-text | subl sublime st | p
Xcode | | xc | p
Android Studio | android-studio | as studio | p
IntelliJ IDEA | intellij-idea | idea ij intellij | p
IntelliJ IDEA CE | intellij-idea-ce | idea ij intellij | p
PyCharm | pycharm | pyc charm | p
WebStorm | webstorm | wstorm | p
PhpStorm | phpstorm | pstorm | p
GoLand | goland | | p
Terminal | | term tty | p
iTerm | iterm2 | iterm2 it2 | p
Warp | warp | | p
Ghostty | ghostty | gty | p
Finder | | files explorer | p
Safari | | saf | b
Google Chrome | google-chrome | chrome gc chr | b
Firefox | firefox | ff fox | b
Arc | arc | | b
Dia | thebrowsercompany-dia | | b
Brave Browser | brave-browser | brave bb | b
Microsoft Edge | microsoft-edge | edge me | b
Opera | opera | | b
Vivaldi | vivaldi | | b
System Settings | | settings prefs preferences sysprefs ss |
App Store | | appstore store |
Activity Monitor | | activity taskmanager am |
Calculator | | calculator calcapp |
Calendar | | ical |
Messages | | imessage sms msg |
Notes | | notesapp |
Reminders | | todo |
Photos | | pics |
Preview | | prev |
QuickTime Player | | quicktime qt |
Microsoft Teams | microsoft-teams | teams mt msteams |
Microsoft Outlook | microsoft-outlook | outlook mo ol |
Microsoft Word | microsoft-word | word msword |
Microsoft Excel | microsoft-excel | excel xl |
Microsoft PowerPoint | microsoft-powerpoint | powerpoint ppt |
Microsoft OneNote | microsoft-onenote | onenote |
Slack | slack | slk |
Discord | discord | dc |
WhatsApp | whatsapp | wa wapp |
Telegram | telegram | tg tele |
Signal | signal | |
zoom.us | zoom | zoom |
Spotify | spotify | spot sp |
VLC | vlc | |
Docker | docker-desktop | dockerdesktop dkr |
Postman | postman | pm |
Insomnia | insomnia | |
Beekeeper Studio | beekeeper-studio | beekeeper bs bks |
TablePlus | tableplus | tp |
DBeaver | dbeaver-community | dbv |
MongoDB Compass | mongodb-compass | mongo compass |
GitHub Desktop | github | ghd |
Figma | figma | fig |
Notion | notion | |
Obsidian | obsidian | obsi |
OBS | obs | obsstudio |
Linear | linear | lin |
1Password | 1password | 1p onepassword |
Bitwarden | bitwarden | bw |
Raycast | raycast | ray |
Rectangle | rectangle | rect |
ChatGPT | chatgpt | gpt |
Claude | claude | cl |
Adobe Photoshop | adobe-creative-cloud | photoshop ps |
Adobe Illustrator | adobe-creative-cloud | illustrator ai |
Adobe Premiere Pro | adobe-creative-cloud | premiere pr |
Adobe After Effects | adobe-creative-cloud | aftereffects ae |
Blender | blender | |
Canva | canva | |
Steam | steam | |
`;
const WEB=`
YouTube | https://www.youtube.com | /results?search_query={q} | yt ytube
YouTube Music | https://music.youtube.com | /search?q={q} | ytm ytmusic
Google | https://www.google.com | /search?q={q} | goog
Google Images | https://images.google.com | https://www.google.com/search?udm=2&q={q} | images img
Google Maps | https://www.google.com/maps | /search/{q} | gmaps
Google Drive | https://drive.google.com | /drive/search?q={q} | drive gdrive
Google Docs | https://docs.google.com/document | | gdocs docs
Google Sheets | https://docs.google.com/spreadsheets | | gsheets sheets
Google Slides | https://docs.google.com/presentation | | gslides slides
Google Calendar | https://calendar.google.com | | gcal
Google Meet | https://meet.google.com | | meet gmeet
Google Photos | https://photos.google.com | /search/{q} | gphotos
Google Translate | https://translate.google.com | /?sl=auto&tl=en&text={q} | translate tr
Google News | https://news.google.com | /search?q={q} | news gnews
Google Cloud | https://console.cloud.google.com | | gcp
Gmail | https://mail.google.com | /mail/u/0/#search/{q} | gm
GitHub | https://github.com | /search?q={q} | gh ghub
GitLab | https://gitlab.com | /search?search={q} | gl
Bitbucket | https://bitbucket.org | |
Gist | https://gist.github.com | /search?q={q} | gists
Stack Overflow | https://stackoverflow.com | /search?q={q} | so sof
MDN | https://developer.mozilla.org | /en-US/search?q={q} | mozilla
npm | https://www.npmjs.com | /search?q={q} | npmjs
PyPI | https://pypi.org | /search/?q={q} | pip
crates.io | https://crates.io | /search?q={q} | crates cargo
Docker Hub | https://hub.docker.com | /search?q={q} | dhub
Homebrew | https://formulae.brew.sh | | formulae
Can I use | https://caniuse.com | /?search={q} | ciu
DevDocs | https://devdocs.io | /#q={q} |
Hugging Face | https://huggingface.co | /search/full-text?q={q} | hf
Kaggle | https://www.kaggle.com | /search?q={q} |
LeetCode | https://leetcode.com | /problemset/?search={q} | lc
Vercel | https://vercel.com | | vc
Netlify | https://app.netlify.com | |
Cloudflare | https://dash.cloudflare.com | | cf
AWS | https://console.aws.amazon.com | |
Azure | https://portal.azure.com | |
Firebase | https://console.firebase.google.com | | fbase
Supabase | https://supabase.com/dashboard | | sb
Hostinger | https://hpanel.hostinger.com | |
App Store Connect | https://appstoreconnect.apple.com | | asc
Play Console | https://play.google.com/console | |
Play Store | https://play.google.com/store | /search?q={q} | gplay playstore
ChatGPT | https://chatgpt.com | /?q={q} | gpt openai
Claude | https://claude.ai | /new?q={q} |
Gemini | https://gemini.google.com | | gem
Perplexity | https://www.perplexity.ai | /search?q={q} | pplx
Copilot | https://copilot.microsoft.com | |
DuckDuckGo | https://duckduckgo.com | /?q={q} | ddg duck
Bing | https://www.bing.com | /search?q={q} |
Wikipedia | https://en.wikipedia.org | /w/index.php?search={q} | wiki wp
Reddit | https://www.reddit.com | /search/?q={q} | rd
Hacker News | https://news.ycombinator.com | https://hn.algolia.com/?q={q} | hn ycombinator
Product Hunt | https://www.producthunt.com | /search?q={q} | ph
Medium | https://medium.com | /search?q={q} |
Dev.to | https://dev.to | /search?q={q} | devto
X | https://x.com | /search?q={q} | twitter tw
LinkedIn | https://www.linkedin.com | /search/results/all/?keywords={q} | li lnkd
Facebook | https://www.facebook.com | /search/top?q={q} | fb
Instagram | https://www.instagram.com | /explore/search/keyword/?q={q} | ig insta
Threads | https://www.threads.net | /search?q={q} |
TikTok | https://www.tiktok.com | /search?q={q} | tt
Pinterest | https://www.pinterest.com | /search/pins/?q={q} | pin
WhatsApp | https://web.whatsapp.com | | wa wapp whatsappweb
Telegram | https://web.telegram.org | | tg
Discord | https://discord.com/app | | dc
Slack | https://app.slack.com/client | | slk
Teams | https://teams.microsoft.com | | msteams
Outlook | https://outlook.office.com/mail | | owa
Office | https://www.office.com | | office365 m365
OneDrive | https://onedrive.live.com | | od
Zoom | https://app.zoom.us/wc | |
Notion | https://www.notion.so | |
Figma | https://www.figma.com/files | | fig
Canva | https://www.canva.com | /search?q={q} |
Dribbble | https://dribbble.com | /search/{q} |
Behance | https://www.behance.net | /search/projects?search={q} |
Unsplash | https://unsplash.com | /s/photos/{q} |
Trello | https://trello.com | /search?q={q} |
Linear | https://linear.app | | lin
Jira | https://home.atlassian.com | | atlassian confluence
Dropbox | https://www.dropbox.com/home | | dbx
iCloud | https://www.icloud.com | |
Spotify | https://open.spotify.com | /search/{q} | spot sp
SoundCloud | https://soundcloud.com | /search?q={q} | sc
Netflix | https://www.netflix.com | /search?q={q} | nf
Prime Video | https://www.primevideo.com | /search?phrase={q} | prime pv
Hotstar | https://www.hotstar.com | | jiohotstar
Twitch | https://www.twitch.tv | /search?term={q} |
IMDb | https://www.imdb.com | /find/?q={q} |
Amazon | https://www.amazon.com | /s?k={q} | amz
Amazon India | https://www.amazon.in | /s?k={q} | amzin
Flipkart | https://www.flipkart.com | /search?q={q} | fk
eBay | https://www.ebay.com | /sch/i.html?_nkw={q} |
TradingView | https://www.tradingview.com | | tv
Speedtest | https://fast.com | | fast
`;
// A browser copy of lib/justopen/{core,cli}.py's matching, run on a made-up Mac.
// tests/test_site.py checks that both give the same answers.
const squash=t=>t.toLowerCase().replace(/[^\p{L}\p{N}]+/gu,'');
const NICKS={app:{},site:{}},KINDS={},CASKS={},SITES={},ICON={};
for(const l of APPS.trim().split('\n')){const [n,cask,nicks,kind]=l.split('|').map(s=>s.trim());NICKS.app[n]=new Set([squash(n),...nicks.split(/\s+/).filter(Boolean)]);KINDS[n]=kind;CASKS[n]=cask}
for(const l of WEB.trim().split('\n')){const [n,home,find,nicks]=l.split('|').map(s=>s.trim());NICKS.site[n]=new Set([squash(n),...nicks.split(/\s+/).filter(Boolean)]);SITES[n]=[home,find.startsWith('/')?home+find:find]}
const DEFAULTS={g:'https://www.google.com/search?q={q}',yt:'https://www.youtube.com/results?search_query={q}',gh:'https://github.com/search?q={q}',maps:'https://www.google.com/maps/search/{q}',wiki:'https://en.wikipedia.org/w/index.php?search={q}',so:'https://stackoverflow.com/search?q={q}',claude:'https://claude.ai/new?q={q}',gmail:'https://mail.google.com',cal:'https://calendar.google.com',dl:'~/Downloads'};
const BONUS={workspace:35,shortcut:30,app:25,folder:3,command:5,site:0,find:0,file:0},SMALL=['in','with','on','using'];
const DOMAIN=/^(localhost|[\w-]+(\.[\w-]+)*\.[a-z]{2,})(:\d+)?(\/\S*)?$/i;
const base=p=>p.slice(p.lastIndexOf('/')+1),plus=t=>encodeURIComponent(t).replace(/%20/g,'+').replace(/[!'()*]/g,c=>'%'+c.charCodeAt(0).toString(16).toUpperCase());

function makeMac({files,apps,workspaces={}}){ // files: full paths, folders end in "/"
  const HOME='~',usage={},learned={};
  const all=files.map(p=>p.endsWith('/')?['folder',base(p.slice(0,-1)),p.slice(0,-1)]:['file',base(p),p]);
  const depth=p=>p.split('/').length-2,near=all.filter(i=>/^~\/(Desktop|Documents|Downloads)\/./.test(i[2])&&depth(i[2])<=4);
  const appItems=apps.map(n=>['app',n,`/Applications/${n}.app`]);
  const spaces=()=>workspaces,exists=p=>p==='~'||p==='.'||p==='..'||all.some(i=>i[2]===p.replace(/\/$/,''))||/^~\/(Desktop|Documents|Downloads)\/?$/.test(p);
  const nicknamed=(k,q,n)=>!!NICKS[k]&&!!NICKS[k][n]&&NICKS[k][n].has(squash(q));
  const findSite=q=>Object.keys(SITES).find(n=>nicknamed('site',q,n))||null,knownApp=q=>Object.keys(KINDS).find(n=>nicknamed('app',q,n))||null;
  const score=(query,name)=>{const q=query.toLowerCase(),n=name.toLowerCase(),stem=n.replace(/(?<=[^.])\.[^.]*$/,'');
    if(q===n||q===stem)return 100;
    const w=name.replace(/(?<=[a-z])(?=[A-Z])/g,' ').toLowerCase().split(/[\s._-]+/).filter(Boolean),sq=squash(q),sn=squash(n);
    if(sq&&sq===sn)return 95;if(n.startsWith(q))return 85;if(w.includes(q))return 80;
    if(q.length>1&&q===w.map(x=>x[0]).join(''))return 75;if(w.some(x=>x.startsWith(q)))return 70;
    const parts=q.split(/\s+/).filter(Boolean);
    if(parts.length>1&&parts.every(p=>w.some(x=>x.startsWith(p))))return 68;
    if(sq.length>2&&sn.startsWith(sq))return 65;if(n.includes(q))return 55;
    if(parts.length>1&&parts.every(p=>sn.includes(p)))return Math.min(...parts.map(p=>p.length))>1?55:50;
    let i=0;for(const c of n)if(c===q[i])i++;return q.length>2&&i===q.length?20:0};
  const match=(q,item)=>{const s=score(q,item[1]);return s<98&&nicknamed(item[0],q,item[1])?98:s};
  const rank=(q,items,limit=50)=>{const hits=[];for(const it of items){let s=q?match(q,it):1;if(s){s+=BONUS[it[0]]+Math.min(usage[it[2]]||0,10);hits.push([it,s,it[0]==='file'||it[0]==='folder'?it[2].split('/').length:0])}}
    hits.sort((a,b)=>b[1]-a[1]||a[2]-b[2]||a[0][1].length-b[0][1].length||(a[0][1].toLowerCase()<b[0][1].toLowerCase()?-1:1));return hits.slice(0,limit)};
  const spotlight=words=>{const q=words.toLowerCase();const noise=p=>[p.startsWith(HOME)?0:1,-score(words,base(p)),p.split('/').length];
    return all.filter(i=>i[1].toLowerCase().includes(q)).sort((a,b)=>{const x=noise(a[2]),y=noise(b[2]);return x[0]-y[0]||x[1]-y[1]||x[2]-y[2]})};
  const ratio=(a,b)=>{let m=0;const st=[[0,a.length,0,b.length]];while(st.length){const [al,ah,bl,bh]=st.pop();let bi=al,bj=bl,k=0;for(let i=al;i<ah;i++)for(let j=bl;j<bh;j++){let l=0;while(i+l<ah&&j+l<bh&&a[i+l]===b[j+l])l++;if(l>k)[bi,bj,k]=[i,j,l]}if(k){m+=k;st.push([al,bi,bl,bj],[bi+k,ah,bj+k,bh])}}return 2*m/(a.length+b.length||1)};
  const closest=(q,names)=>{const s=squash(q);if(s.length<4)return null;const by={};for(const n of names)by[squash(n)]=n;let best=null;for(const x in by){const r=ratio(x,s);if(r>=.8&&(!best||r>best[0]||r===best[0]&&x>best[1]))best=[r,x]}return best&&by[best[1]]};
  const appNamed=(w,least=98)=>{const b=rank(w,appItems,1)[0];return b&&match(w,b[0])>=least?b[0]:null};
  const splitApp=argv=>{
    for(let i=argv.length-2;i>0;i--)if(SMALL.includes(argv[i].toLowerCase())){const a=appNamed(argv.slice(i+1).join(' '),55);if(a)return [a,argv.slice(0,i),true]}
    for(let i=Math.min(3,argv.length-1);i>0;i--){const w=argv.slice(0,i).join(' '),a=appNamed(w,75);if(a&&(match(w,a)!==85||KINDS[a[1]])){const r=argv.slice(i);return [a,r.length>1&&SMALL.includes(r[0].toLowerCase())?r.slice(1):r,true]}}
    const a=argv.length>1?appNamed(argv[argv.length-1]):null;return a&&KINDS[a[1]]?[a,argv.slice(0,-1),false]:[null,argv,false]};
  const webAddress=t=>/^https?:\/\//i.test(t)?t:/^:?\d{4,5}$/.test(t)?'http://localhost:'+t.replace(/^:/,''):DOMAIN.test(t)?(t.startsWith('localhost')?'http://':'https://')+t:null;
  const siteAndWords=argv=>{for(let i=Math.min(3,argv.length);i>0;i--){const n=findSite(argv.slice(0,i).join(' '));if(n)return [n,argv.slice(i).join(' ')]}return [null,'']};
  const shortcutUrl=(t,w)=>(t.includes('{q}')&&!w?t.match(/^[^/]+\/\/[^/]+/)[0]:t).replace('{q}',plus(w));

  function run(text,tty=true){
    const R={lines:[],opens:[],picker:null};
    const say=t=>R.lines.push(t),opened=(label,o,key)=>{say('→ '+label);R.opens.push(o);if(key)usage[key]=(usage[key]||0)+1;return true};
    const url=(u,app,site,words)=>opened(app?`${u} in ${app[1]}`:u,{kind:'site',url:u,name:site||u.replace(/^https?:\/\//,'').split('/')[0],words:words||'',app:app&&app[1]});
    const path=(p,app)=>{const it=all.find(i=>i[2]===p)||['folder',base(p),p];return opened(app?`${p} in ${app[1]}`:p,{kind:it[0],name:it[1],path:p,app:app&&app[1]},p)};
    const site=(n,w='',app)=>{const [home,find]=SITES[n];return n==='GitHub'&&/^[\w-]+\/[\w.-]+$/.test(w)?url(home+'/'+w,app,n,w):url(w&&find?find.replace('{q}',plus(w)):home,app,n,w&&find?w:'')};
    const item=(it,w='')=>{const [k,n,t]=it;
      if(k==='app')return opened(n,{kind:'app',name:n},t);
      if(k==='site')return site(n,w);if(k==='web')return url(t,null,'Google',n.match(/"(.*)"/)?.[1]);
      if(k==='find'){R.picker={items:spotlight(t),words:t};return true}
      if(k==='command'){R.command=n;return true}
      if(k==='workspace'){const s=workspaces[n];opened(`${s.editor}: ${s.dir}`,{kind:'folder',name:base(s.dir),path:s.dir,app:s.editor});say(`→ ${s.run} (starting…)`);url(s.url);for(const x of s.tabs)url(x);R.workspace=n;return true}
      if(k==='shortcut')return /^[a-z][\w+.-]*:/i.test(t)?url(shortcutUrl(t,w),null,findSite(n),w):path(t);
      return path(t)};
    const openWith=(app,argv,sure,guess=true)=>{const t=argv.join(' '),browser=KINDS[app[1]]==='b',projects=KINDS[app[1]]==='p';
      if(workspaces[t.toLowerCase()])return path(workspaces[t.toLowerCase()].dir,app);
      if(t&&exists(t))return path(t,app);if(/^https?:\/\//i.test(t))return url(t,app);
      const target=DEFAULTS[argv[0].toLowerCase()]||'';
      if(target&&(argv.length===1||target.includes('{q}'))){if(!/^[a-z][\w+.-]*:/i.test(target))return path(target,app);if(browser)return url(shortcutUrl(target,argv.slice(1).join(' ')),app)}
      if(browser){const [n,w]=siteAndWords(argv);if(n&&(!w||SITES[n][1]))return site(n,w,app)}
      let pool=near;if(KINDS[app[1]]==='')pool=pool.filter(i=>i[0]==='file');
      for(const g of projects?[pool.filter(i=>i[0]==='folder'),pool]:[pool]){const h=rank(t,g,1);if(h[0]&&match(t,h[0][0])>=(browser?95:55))return path(h[0][0][2],app)}
      if(browser)return url(webAddress(t)||DEFAULTS.g.replace('{q}',plus(t)),app);
      if(!sure||KINDS[app[1]]==='')return null;
      const wide=spotlight(t).filter(i=>!projects||i[0]==='folder');
      if(wide[0]&&score(t,wide[0][1])>=95&&!wide[0][2].includes('/node_modules/'))return path(wide[0][2],app);
      const g=guess&&closest(t,pool.filter(i=>i[0]==='folder').map(i=>i[1]));
      if(g){say(`${t} → ${g}`);return path(pool.find(i=>i[1]===g&&i[0]==='folder')[2],app)}
      return null};
    const missing=n=>{say(`o: ${n} is not installed.${CASKS[n]?` Get it with: o install ${CASKS[n]}`:''}`);R.failed=true;return true};
    const words=argv=>{text=argv.join(' ').trim();argv=text.split(/\s+/);const low=text.toLowerCase(),first=argv[0].toLowerCase(),rest=argv.slice(1).join(' ');
      if(workspaces[low])return item(['workspace',low,null]);
      if(argv.length>2&&SMALL.includes(argv[argv.length-2].toLowerCase())){const a=appNamed(argv[argv.length-1],75);if(a&&KINDS[a[1]]==='b')return openWith(a,argv.slice(0,-2),true)}
      const ours=first in DEFAULTS;
      if(ours&&rest&&findSite(first)&&SITES[findSite(first)][1])return site(findSite(first),rest);
      if(ours&&(!rest||DEFAULTS[first].includes('{q}'))){const a=!rest?appNamed(first):null;return item(a||['shortcut',first,DEFAULTS[first]],rest)}
      if(/^https?:\/\//i.test(text)&&!text.includes(' '))return url(text);
      if((text==='.'||text==='..'||text.includes('/')||text.startsWith('~'))&&exists(text))return path(text);
      if(/^:?\d{4,5}$/.test(text))return url(webAddress(text));
      if(/^[\w.+-]+@[\w-]+(\.[\w-]+)+$/.test(text))return url('mailto:'+text);
      if(argv.slice(1).some(w=>/^((\.{1,2}|~)?\/|(\.{1,2}|~)$)/.test(w))){const [a,o]=splitApp(argv);if(a&&exists(o.join(' ')))return path(o.join(' '),a)}
      const a0=appNamed(text);if(a0)return item(a0);
      const [st,sw]=siteAndWords(argv);if(st&&!sw)return site(st);
      if(learned[low])return item(learned[low]);
      const pool=[...Object.entries(DEFAULTS).map(([k,v])=>['shortcut',k,v]),...appItems,...Object.entries(SITES).map(([n,s])=>['site',n,s[0]]),...near];
      const hits=rank(text,pool),best=hits[0]?match(text,hits[0][0]):0;let app=null,others;
      if(argv.length>1&&best<95){
        const parts=text.split(/,\s+/).map(p=>p.trim()).filter(p=>p.replace(/[ ,]/g,''));
        if(parts.length>1&&!siteAndWords(parts[0].split(/\s+/))[1]){for(const p of parts){words(p.split(/\s+/));if(R.picker)break}return true}
        if(st&&SITES[st][1])return site(st,sw);
        const whole=hits[0]&&squash(hits[0][0][1]).includes(squash(text)),[a,o,sure]=whole?[null,argv,false]:splitApp(argv);app=a;others=o;
        const done=a?openWith(a,o,sure):null;if(done!==null)return done;
        const m=knownApp(argv[0]);if(m&&KINDS[m]&&best<55&&!a)return missing(m);
        if(a&&sure&&best<55&&!tty){say(`o: found ${a[1]}, but nothing called '${o.join(' ')}'.`);R.failed=true;return true}}
      if(best<100&&DOMAIN.test(text))return url(webAddress(text));
      if(best>=55)return item(hits[0][0]);
      const m=knownApp(text);if(m)return missing(m);
      const wide=spotlight(text);
      if(!wide.some(i=>score(text,i[1])>=95)){const far=app?openWith(app,others,true,false):null;if(far!==null)return far;
        const s=rest?closest(argv[0],Object.keys(SITES)):null;
        if(s&&SITES[s][1]){say(`${argv[0]} → ${s}`);return site(s,rest)}
        const names={};for(const i of [...pool].reverse())if(['app','site','folder'].includes(i[0]))names[i[1]]=i;
        const g=closest(text,Object.keys(names));if(g){say(`${text} → ${g}`);return item(names[g])}}
      if(tty){R.picker={items:wide.length?wide:rank(text,pool).map(h=>h[0]),words:text,learn:low};return true}
      say(`o: nothing clearly matches '${text}'.`);for(const [k,n,p] of (wide.length?wide:hits.map(h=>h[0])).slice(0,5))say(`   ${k}: ${p}`);R.failed=true;return true};
    R.pick=(it,learn)=>{R.picker=null;R.lines=[];R.opens=[];if(learn&&['app','site','file','folder'].includes(it[0])){learned[learn]=it;say(`remembered: o ${learn}   (forget it with: o rm ${learn})`)}item(it);return R};
    words(text.trim().split(/\s+/));return R}
  const jump=q=>{if(workspaces[q.toLowerCase()])return workspaces[q.toLowerCase()].dir;for(const pool of [near,spotlight(q)]){const h=rank(q,pool.filter(i=>i[0]==='folder'),1)[0];if(h&&score(q,h[0][1])>=50)return h[0][2]}return null};
  const everything=()=>[...Object.entries(workspaces).map(([k,v])=>['workspace',k,v.dir]),...appItems,...Object.entries(SITES).map(([n,s])=>['site',n,s[0]]),...['battery','dark','mute','ports'].map(c=>['command',c,'']),...near];
  return {run,rank,match,score,spotlight,jump,everything,items:all,near,apps:appItems}}

// The made-up Mac. Several of these sit too deep, or in the wrong place, for a quick look to find.
const FILES=`~/Desktop/ ~/Documents/ ~/Downloads/ ~/Desktop/shop/ ~/Desktop/shop/src/ ~/Desktop/shop/src/cart.js ~/Desktop/shop/package.json ~/Desktop/portfolio/ ~/Desktop/portfolio/index.html ~/Desktop/portfolio/photos/ ~/Desktop/holiday-photos.zip
~/Documents/work/ ~/Documents/work/clients/ ~/Documents/work/clients/northwind/ ~/Documents/work/clients/northwind/2024/ ~/Documents/work/clients/northwind/2024/web/ ~/Documents/work/clients/northwind/2024/web/atlas/ ~/Documents/work/clients/northwind/2024/web/atlas/src/ ~/Documents/work/clients/northwind/2024/web/atlas/package.json ~/Documents/work/clients/northwind/logo.svg ~/Documents/work/clients/lumen/ ~/Documents/work/clients/lumen/brief.docx ~/Documents/work/roadmap.key
~/Documents/tax/ ~/Documents/tax/2026/ ~/Documents/tax/2026/invoice-march.pdf ~/Documents/tax/2026/invoice-april.pdf ~/Documents/tax/2026/receipts/ ~/Documents/tax/2025/ ~/Documents/tax/2025/return.pdf
~/Documents/college/ ~/Documents/college/sem-6/ ~/Documents/college/sem-6/ml/ ~/Documents/college/sem-6/ml/notes.md ~/Documents/recipes/ ~/Documents/recipes/ramen.md
~/Downloads/boarding-pass.pdf ~/Downloads/wallpapers/ ~/Downloads/wallpapers/aurora.heic ~/Downloads/fonts/ ~/Downloads/budget-2026.xlsx
~/code/ ~/code/labs/ ~/code/labs/rust/ ~/code/labs/rust/pixel-engine/ ~/code/labs/rust/pixel-engine/src/ ~/code/labs/go/ ~/code/labs/go/tiny-queue/ ~/code/dotfiles/ ~/Movies/ ~/Movies/edits/ ~/Movies/edits/goa-trip/ ~/Movies/edits/goa-trip/final.mov ~/Music/ ~/Music/demos/ ~/Music/demos/night-drive.wav
/Volumes/Backup/ /Volumes/Backup/old-laptop/ /Volumes/Backup/old-laptop/2021/ /Volumes/Backup/old-laptop/2021/writing/ /Volumes/Backup/old-laptop/2021/writing/novel/ /Volumes/Backup/old-laptop/2021/writing/novel/chapter-1.md`.trim().split(/\s+/);
const SAMPLE={files:FILES,apps:[...Object.keys(KINDS).filter(n=>!['Grok Build','Devin','IntelliJ IDEA CE','Blender','Opera'].includes(n)),'Disk Utility'],workspaces:{shop:{dir:'~/Desktop/shop',editor:'Cursor',run:'npm run dev',url:'http://localhost:3000',tabs:['https://github.com/you/shop']}}};
if(typeof module!=='undefined')module.exports={makeMac,SAMPLE,SITES,KINDS,NICKS};
