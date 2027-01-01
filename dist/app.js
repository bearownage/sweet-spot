const $=id=>document.getElementById(id)
const escapeText=x=>String(x).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;')
const day=new Date(feed.date+'T12:00:00')
const weekend=[0,6].includes(day.getDay())
const minutes=t=>{let [,h,m,p]=t.match(/(\d+):(\d+)(am|pm)/);return (h%12)*60+Number(m)+(p==='pm'?720:0)}
const shows=feed.shows.filter(r=>minutes(r.time)>(weekend?720:1020))
const clock=r=>r.time.toUpperCase().replace(/(AM|PM)/,' $1')
const checked=r=>new Date(r.at).toLocaleTimeString('en-US',{timeZone:'America/Los_Angeles',hour:'numeric',minute:'2-digit'})
let party=1,selected
const best=r=>r.choices[party][0]||{color:'unknown',score:null,seats:[]}
const names=g=>g.seats.join(' + ')||'None available'
$('date').textContent=day.toLocaleDateString('en-US',{weekday:'long',month:'long',day:'numeric',year:'numeric'})+'  /  After '+(weekend?'12 PM':'5 PM')
$('status').textContent=feed.mode+' · '+(shows.length?checked(shows.reduce((a,b)=>a.at>b.at?a:b))+' PT':'No results')
function options(id,title,items){
 let el=$(id);el.add(new Option(title,''))
 for(let x of new Set(items))el.add(new Option(x,x))
}
options('movies','All movies',shows.map(r=>r.movie))
options('format','All formats',shows.map(r=>r.format))
function render(){
 for(let [i,id] of ['solo','pair'].entries()){
  $(id).className=party===i+1?'on':''
  $(id).setAttribute('aria-pressed',party===i+1)
 }
 const filtered=shows.filter(r=>(!$('movies').value||r.movie===$('movies').value)&&(!$('format').value||r.format===$('format').value))
 filtered.sort((a,b)=>($('sort').selectedIndex&&((best(b).score??-1)-(best(a).score??-1)))||minutes(a.time)-minutes(b.time))
 if(!filtered.includes(selected))selected=filtered.reduce((a,b)=>!a||(best(b).score??-1)>(best(a).score??-1)?b:a,null)
 $('count').textContent=filtered.length+' screenings'
 $('list').replaceChildren()
 for(let r of filtered){
  let b=document.createElement('button'),g=best(r)
  b.className='show '+g.color+(r===selected?' active':'')
  b.setAttribute('aria-pressed',r===selected)
  b.innerHTML='<span class="time">'+clock(r)+'</span><span>'+escapeText(r.format)+'<small>'+escapeText(r.movie)+'</small></span><span class="badge"><i class="dot"></i>'+(g.score??'—')+'</span><span>›</span>'
  b.onclick=()=>{selected=r;render();if(innerWidth<=850)$('detail').scrollIntoView({behavior:'smooth'});else $('list').children[filtered.indexOf(r)].focus({preventScroll:true})}
  $('list').append(b)
 }
 if(!selected){$('detail').textContent='No screenings match these filters.';return}
 let r=selected,g=best(r)
 $('detail').innerHTML='<div class="line"><div><div class="eyebrow">'+escapeText(r.format)+' · '+clock(r)+'</div><h2>'+escapeText(r.movie)+'</h2><small>'+r.count+' standard seats open · '+checked(r)+' PT</small></div><div class="score '+g.color+'">'+(g.score??'—')+'<small> / 100</small></div></div>'+map(r,g)+'<div class="legend"><span style="--c:#c0f885"><i class="dot"></i>Best pick</span><span style="--c:#89949f"><i class="dot"></i>Open</span><span style="--c:#44484e"><i class="dot"></i>Unavailable / reserved</span></div><div class="line rec"><div><small>Recommended '+(party===1?'seat':'pair')+'</small><h2>'+names(g)+'</h2></div><a class="cta" target="_blank" href="https://www.amctheatres.com/showtimes/'+r.id+'/seats">View on AMC ↗</a></div><div class="alt">'+r.choices[party].slice(1).map(a=>names(a)+' ('+a.score+')').join(' &nbsp; · &nbsp; ')+(r.choices[party].length>1?' &nbsp; alternatives':'')+'</div>'
}
function map(r,g){
 let seats=Object.values(r.rows).flat(),xs=seats.map(s=>s.x),ys=seats.map(s=>s.y)
 let x0=Math.min(...xs),y0=Math.min(...ys),width=Math.max(...xs)-x0
 let size=Math.min(26,390/Math.max(...Object.values(r.rows).map(a=>a.length)))
 let svg='<svg class="map" role="img" aria-label="Seat map, screen at top" viewBox="0 0 500 340"><defs><linearGradient id="light" x2="0" y2="1"><stop stop-color="#bbdbff" stop-opacity=".16"/><stop offset="1" stop-color="#bbdbff" stop-opacity="0"/></linearGradient></defs><path d="M80 32 Q250 4 420 32 L460 76 H40Z" fill="url(#light)"/><path d="M80 32 Q250 4 420 32" stroke="#cad6e6" stroke-width="3" fill="none"/><text x="250" y="46" text-anchor="middle" fill="#bfc6ce" font-size="10" letter-spacing="4">SCREEN</text>'
 for(let [row,ss] of Object.entries(r.rows)){
 let y=76+(ss[0].y-y0)*244/(Math.max(...ys)-y0)
 svg+='<text x="9" y="'+(y+4)+'" fill="#9ca2a8" font-size="12">'+row+'</text>'
 for(let s of ss){
 let x=250+(s.x-x0-width/2)*420/width,pick=g.seats.includes(s.id),open=s.status==='open'
 svg+='<g transform="translate('+x+' '+y+') scale('+size/16+')" fill="'+(pick?'#c0f885':open?'#89949f':'#383c42')+'"><title>'+s.id+' · '+(open?s.score+' / 100':'Unavailable')+'</title><rect class="seat" x="-7" y="-7" width="14" height="11" rx="3"/><rect x="-7" y="5" width="14" height="2" rx="1"/></g>'
 }}
 return svg+'</svg>'
}
$('solo').onclick=()=>{party=1;render()}
$('pair').onclick=()=>{party=2;render()}
for(let id of ['movies','format','sort'])$(id).onchange=()=>{selected=null;render()}
render()
if(location.protocol.startsWith('http'))setInterval(async()=>{
 try{let text=await (await fetch('data.js',{cache:'no-store'})).text()
 if(text.startsWith('window.feed=')&&JSON.stringify(JSON.parse(text.slice(12,-1)))!==JSON.stringify(feed))location.reload()}catch{}
},60000)
