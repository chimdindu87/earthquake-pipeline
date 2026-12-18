/* Shared by all three prototypes: data model, formatting, giving. No network calls, 2D canvas only. */
const RG={30:'East Asia',50:'East Asia',60:'South and Southeast Asia',40:'Central Asia',140:'Middle East',110:'Europe',120:'Europe',130:'Europe',10:'Africa',15:'Africa',150:'North America',80:'North America',90:'Caribbean and Central America',100:'Caribbean and Central America',160:'South America',170:'Pacific arcs',20:'Atlantic and Antarctica',70:'Atlantic and Antarctica'};
const NAMES={'2010-1-12':'Haiti','1976-7-27':'Tangshan','2004-12-26':'Indian Ocean','1923-9-1':'Great Kantō','1948-10-5':'Ashgabat','2008-5-12':'Sichuan','2005-10-8':'Kashmir','1970-5-31':'Ancash, Peru','1935-5-30':'Quetta','2023-2-6':'Türkiye and Syria','1927-5-22':'Gansu','1990-6-20':'Rudbar, Iran','1939-12-26':'Erzincan','2003-12-26':'Bam','1939-1-25':'Chillán','1988-12-7':'Spitak, Armenia','1976-2-4':'Guatemala','2001-1-26':'Gujarat','2011-3-11':'Tōhoku','1960-5-22':'Valdivia','1950-8-15':'Assam','1957-3-9':'Andreanof Islands','1965-2-4':'Rat Islands','1946-4-1':'Aleutian Islands','1922-11-11':'Atacama','2026-6-24':'Northern Venezuela','2026-8-10':'Chocó, Colombia','1995-1-16':'Kobe','1994-1-17':'Northridge','2015-4-25':'Gorkha, Nepal','2025-3-28':'Myanmar','2025-7-29':'Kamchatka','2010-2-27':'Maule, Chile','1964-3-28':'Alaska','1999-8-17':'İzmit','1960-2-29':'Agadir','1980-11-23':'Irpinia','2016-4-15':'Kumamoto','2004-10-23':'Niigata','1978-9-16':'Tabas','1993-9-29':'Latur','1974-5-10':'Yunnan','1972-4-10':'Qir, Iran','2024-1-1':'Noto','1999-9-20':'Chi-Chi, Taiwan','1985-9-19':'Mexico City','2018-9-28':'Palu','2006-5-26':'Yogyakarta','1952-11-4':'Kamchatka','1962-9-1':'Buin Zahra','1968-8-31':'Dasht-e Bayaz','2023-9-8':'Marrakech','2026-8-14':'Flores','2026-6-7':'Mindanao'};
const MIN={'1950-8-15':8,'1957-3-9':8,'1965-2-4':8,'1946-4-1':7,'1922-11-11':8,'2023-2-6':7.8,'2025-7-29':8,'2024-1-1':7,'2018-9-28':7,'1960-5-22':9,'2026-6-24':7.5,'1923-9-1':7.9,'1964-3-28':9};
const MON='Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' '), CUM=[0,31,59,90,120,151,181,212,243,273,304,334];
const E=EQ.e.map((r,i)=>{const[y,mo,d,h,mi,mag,dep,lat,lon,c,reg,mmi,dth,dO,inj,dam,aO,hs,tsu,loc]=r;const k=y+'-'+mo+'-'+d;
  const doy=(CUM[Math.max(0,mo-1)]+Math.max(0,d-1)+h/24)/365;
  const nm=NAMES[k]&&mag>=(MIN[k]||5)?NAMES[k]:null;
  return{i,y,mo,d,h,mi,mag,dep,lat,lon,c:EQ.c[c],reg:RG[reg]||'Pacific arcs',mmi,dth,inj,dam,hs,tsu,loc,doy,t:y+doy,nm}});
/* dates and totals come from the nightly data files, so nothing here is typed by hand */
const INFO=EQ_INFO,Y0=INFO.first_year,Y1=Math.max(...E.map(e=>e.y)),SPAN=Y1-Y0+1,LONG='January February March April May June July August September October November December'.split(' ');
const dmy=(s,m=MON)=>{const[y,a,b]=s.split('-').map(Number);return[b||'',a?m[a-1]:'',y].join(' ').trim()},ASOF=dmy(INFO.newest);
const YR=Math.max(...E.filter(e=>e.dth).map(e=>e.y)),NOWY=+INFO.noaa_checked.slice(0,4),WHEN=YR==NOWY?'this year':'in '+YR,THIS=YR==NOWY?'This year':String(YR);
const NAMED=n=>E.find(e=>e.nm==n)||E.reduce((a,b)=>b.dth>a.dth?b:a);
const nf=n=>Math.round(n).toLocaleString('en-US');
const big=n=>n>=1e6?(n/1e6).toFixed(2)+' million':nf(n);
const usd=m=>m>=1e6?'$'+(m/1e6).toFixed(1)+' trillion':m>=1e3?'$'+(m/1e3).toFixed(m>=1e4?0:1)+' billion':m>0?'$'+(m<10?m.toFixed(1):nf(m))+' million':'not recorded';
const pct=x=>(x*100<1&&x>0?'<1':Math.round(x*100))+'%';
const esc=s=>String(s).replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';');
const when=e=>(e.d||'')+' '+(e.mo?MON[e.mo-1]:'')+' '+e.y;
const title=e=>e.nm||e.loc.split(';')[0].replace(/:\s*/g,', ').replace(/,\s*,/g,',').slice(0,46);
const magT=e=>e.mag?e.mag.toFixed(1):'unknown';
const dthT=e=>e.dth?nf(e.dth):'none recorded';
const depT=e=>e.dep?nf(e.dep)+' km':'not recorded';
const sum=(a,f)=>{let s=0;for(const x of a)s+=f(x);return s};
const $=s=>document.querySelector(s),$$=s=>[...document.querySelectorAll(s)];
document.querySelectorAll('[data-i]').forEach(e=>e.textContent={deaths:big(INFO.deaths),quakes:nf(E.length),from:Y0,asof:ASOF,when:WHEN}[e.dataset.i]);
const STILL=matchMedia('(prefers-reduced-motion:reduce)').matches;
const ease=t=>t<.5?4*t*t*t:1-Math.pow(-2*t+2,3)/2;
function fit(cv){const r=cv.getBoundingClientRect(),d=Math.min(2,devicePixelRatio||1);cv.width=Math.round(r.width*d);cv.height=Math.round(r.height*d);const g=cv.getContext('2d');g.setTransform(d,0,0,d,0,0);return[g,r.width,r.height]}
const halfK=(a,f)=>{const s=a.map(f).filter(v=>v>0).sort((x,y)=>y-x),T=s.reduce((p,c)=>p+c,0);let c=0,k=0;while(k<s.length&&c<T/2)c+=s[k++];return[k,T]};

/* Giving */
const ROUTES=[
 {id:'ve',tab:'Venezuela, 2026',org:'GlobalGiving Venezuela Earthquake Relief Fund',why:'Funds local groups giving medical care, shelter, food and clean water after the magnitude 7.5 and 7.2 earthquakes of 24 June 2026.',now:[89,'5,074 donors'],url:()=>'https://www.globalgiving.org/projects/venezuela-earthquake-relief-fund/'},
 {id:'co',tab:'Colombia, 2026',org:'GlobalGiving Colombia Earthquake Relief Fund',why:'Funds relief and long-term recovery for communities in western Colombia after the magnitude 7.4 earthquake of 10 August 2026.',now:[77,'2,254 donors'],url:()=>'https://www.globalgiving.org/projects/colombia-earthquake-relief-fund/'},
 {id:'dr',tab:'The next emergency',org:'Direct Relief',why:'Sends medicine and medical supplies to clinics after disasters. Rated 100% by Charity Navigator for 2026.',url:()=>'https://www.directrelief.org/donate/'},
 {id:'bc',tab:'Before it happens',org:'Build Change',why:'Strengthens homes and schools so they stay standing. It has worked in 24 countries, including Colombia.',note:'every.org may suggest an optional tip for itself. You can set it to $0.',amt:1,url:a=>'https://www.every.org/buildchange?amount='+a+'&frequency=ONCE#donate'}];
function qr(t){const q=qrcode(0,'M');q.addData(t);q.make();const n=q.getModuleCount();let p='';for(let r=0;r<n;r++)for(let c=0;c<n;c++)if(q.isDark(r,c))p+='M'+c+' '+r+'h1v1h-1z';return`<svg viewBox="-3 -3 ${n+6} ${n+6}" role="img" aria-label="QR code for the donation page" shape-rendering="crispEdges"><path d="M-3-3h${n+6}v${n+6}h-${n+6}z" fill="#fff"/><path d="${p}" fill="#000"/></svg>`}
const G={r:'ve',a:25,e:null};
function give(e,r){G.e=e||G.e;G.r=r||(e&&e.y==2026&&e.c=='Colombia'?'co':e&&e.y==2026&&e.c=='Venezuela'?'ve':e?'dr':'ve');if(G.e)G.a=Math.round(G.e.mag*10)||25;let d=$('#give');if(!d){d=document.createElement('dialog');d.id='give';document.body.append(d);d.addEventListener('click',v=>{if(v.target==d||v.target.closest('[data-x]'))d.close();const t=v.target.closest('[data-r]'),m=v.target.closest('[data-a]');if(t){G.r=t.dataset.r;paintGive()}if(m){G.a=+m.dataset.a;paintGive()}})}paintGive();if(!d.open)d.showModal()}
function paintGive(){const R=ROUTES.find(r=>r.id==G.r),u=R.url(G.a),m=G.e&&G.e.mag?Math.round(G.e.mag*10)/10:null;const as=[...(m?[[Math.round(m*10),'$'+Math.round(m*10)+', ten times its magnitude']]:[]),[25,'$25'],[100,'$100']];
 $('#give').innerHTML=`<div class="gv"><header><h2>Give to people hit by earthquakes</h2><button data-x aria-label="Close">Close</button></header>
 <nav>${ROUTES.map(r=>`<button data-r="${r.id}" aria-pressed="${r.id==G.r}">${r.tab}</button>`).join('')}</nav>
 <section><div><h3>${R.org}</h3><p>${R.why}</p>${R.now?`<div class="gb"><i style="width:${R.now[0]}%"></i></div><p class="gs">About ${R.now[0]}% of its goal raised from ${R.now[1]}, checked 17 Dec 2026.</p>`:!R.amt?'':`<div class="ga">${as.map(([v,l])=>`<button data-a="${v}" aria-pressed="${Math.abs(v-G.a)<.01}">${l}</button>`).join('')}</div>`}
 <a class="gl" href="${esc(u)}" target="_blank" rel="noopener">Open the donation page</a>${R.note?`<p class="gs" style="margin-top:10px">${R.note}</p>`:''}</div><figure>${qr(u)}<figcaption>Scan to give from your phone</figcaption></figure></section>
 <p class="gs">The money goes straight to the organisation. Nothing passes through this app.</p></div>`}
document.head.insertAdjacentHTML('beforeend',`<style>#give{border:0;padding:0;max-width:min(760px,94vw);width:760px;background:var(--gbg);color:var(--gink);font:inherit}#give::backdrop{background:rgba(0,0,0,.55)}
.gv{padding:28px}.gv header{padding:0;display:flex;justify-content:space-between;gap:20px;align-items:start}.gv h2{margin:0;font-size:28px;line-height:1.1}.gv h3{margin:0 0 8px;font-size:20px;line-height:1.2}.gv p{margin:0 0 14px;max-width:56ch}.gv button{font:inherit;font-size:15px;min-height:44px;padding:8px 14px;border:1.5px solid var(--gink);background:none;color:var(--gink);cursor:pointer}.gv button[aria-pressed=true]{background:var(--gink);color:var(--gbg)}
.gv nav{display:grid;grid-template-columns:repeat(4,1fr);margin:22px 0}.gv nav button{margin-left:-1.5px}.gv section{display:grid;grid-template-columns:1fr 190px;gap:28px}.gv figure{margin:0}.gv figure svg{width:100%;display:block}.gv figcaption,.gs{font-size:14px}.gv figcaption{margin-top:8px}.ga{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:16px}.gb{height:12px;background:color-mix(in srgb,var(--gink) 18%,transparent);margin-bottom:8px}.gb i{display:block;height:100%;background:var(--gacc)}.gl{display:inline-flex;align-items:center;min-height:48px;padding:0 20px;background:var(--gacc);color:var(--gat);font-weight:700;text-decoration:none}
@media(max-width:620px){.gv{padding:18px}.gv nav{grid-template-columns:1fr 1fr;gap:6px}.gv section{grid-template-columns:1fr}.gv figure{max-width:180px}}</style>`);
