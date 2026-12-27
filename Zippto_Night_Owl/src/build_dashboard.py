"""Builds outputs/dashboard.html: one self-contained interactive page (no internet needed)."""
import json
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]; T = ROOT/'outputs/tables'
c = lambda n: pd.read_csv(T/n)
a = json.loads((T/'answers.json').read_text()); be = json.loads((T/'breakeven.json').read_text())
nd = c('economics_night_day.csv').set_index('night_day'); per = c('economics_per_order.csv').set_index('night_day')
data = dict(
  tiles=[['Night result since launch', f"-Rs {abs(nd.total_cm['night']):,.0f}" if nd.total_cm['night'] < 0 else f"Rs {nd.total_cm['night']:,.0f}"],
         ['Margin per night order', f"Rs {a['q6']['night']:.2f}"], ['Margin per day order', f"Rs {a['q6']['day']:.2f}"],
         ['Night share of orders', f"{a['q3']:.1f}%"], ['Orders per store-night', f"{be['avg_orders_per_store_night']:.1f} (need {be['breakeven_orders_per_store_night']:.1f})"],
         ['Free-delivery lift', f"{a['q12']['lift_pct']:+.1f}%"]],
  weekly=c('weekly_orders.csv').to_dict('records'),
  hour=c('economics_hour.csv')[['order_hour','cm_per_order','orders']].to_dict('records'),
  city=c('economics_city_night.csv')[['cleaned_city','cm_per_order','orders','total_cm']].to_dict('records'),
  exp=c('experiment_weekly.csv').to_dict('records'),
  stores=c('economics_store_night.csv').round(1).to_dict('records'),
  cost=[['contribution margin' if k=='total_cm' else k.replace('_',' '), round(per.loc['night',k],2), round(per.loc['day',k],2)] for k in per.columns])

HTML = r'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Zippto Night Owl</title><style>
:root{--bg:#fff;--ink:#191919;--mut:#666;--line:#e4e4e4;--day:#257de0;--night:#f47230}
@media(prefers-color-scheme:dark){:root{--bg:#191919;--ink:#efefef;--mut:#9c9c9c;--line:#333;--day:#338ced;--night:#e76624}}
body{margin:0;padding:16px;background:var(--bg);color:var(--ink);font:14px system-ui,sans-serif}main{max-width:1100px;margin:auto}
h1{font-size:22px;margin:0 0 4px}h2{font-size:15px;margin:0 0 8px}.mut{color:var(--mut)}
.tiles,.grid{display:grid;gap:12px;margin-top:16px}.tiles{grid-template-columns:repeat(auto-fit,minmax(170px,1fr))}.grid{grid-template-columns:repeat(auto-fit,minmax(420px,1fr))}
@media(max-width:520px){.grid{grid-template-columns:1fr}}.card{border:1px solid var(--line);border-radius:8px;padding:12px;min-width:0;overflow-x:auto}
.v{font-size:22px;font-weight:600;margin-top:4px}svg{width:100%;height:auto}text{fill:var(--mut);font-size:11px}
table{border-collapse:collapse;width:100%}td,th{border-bottom:1px solid var(--line);padding:5px 8px;text-align:right}td:first-child,th:first-child{text-align:left}
.key{display:inline-block;width:10px;height:10px;border-radius:2px;margin:0 4px 0 12px}
#tip{position:fixed;pointer-events:none;background:var(--ink);color:var(--bg);padding:6px 8px;border-radius:6px;font-size:12px;display:none}</style></head><body><main>
<h1>Zippto Night Owl: are late-night orders making money?</h1>
<div class="mut">Delivered orders, IST. Night = 00:00 to before 04:00. Since launch = from 28 Sep 2026.</div>
<div class="tiles" id="tiles"></div><div class="grid">
<div class="card"><h2>Orders per week (all 16 weeks)</h2><div><span class="key" style="background:var(--day)"></span>day<span class="key" style="background:var(--night)"></span>night</div><svg id="weekly"></svg></div>
<div class="card"><h2>Margin per order by hour since launch (Rs)</h2><div><span class="key" style="background:var(--night)"></span>night<span class="key" style="background:var(--day)"></span>day</div><svg id="hour"></svg></div>
<div class="card"><h2>Margin per night order by city (Rs)</h2><svg id="city"></svg></div>
<div class="card"><h2>Experiment: night orders per assigned user</h2><div><span class="key" style="background:var(--day)"></span>control<span class="key" style="background:var(--night)"></span>free delivery</div><svg id="exp"></svg></div>
<div class="card"><h2>Cost per order since launch (Rs)</h2><table id="cost"></table></div>
<div class="card"><h2>Night stores (8 weeks)</h2><table id="stores"></table></div></div></main><div id="tip"></div>
<script>
const D=__DATA__, NS='http://www.w3.org/2000/svg', W=520,H=240,L=40,B=22,tip=document.getElementById('tip');
function el(p,t,at,txt){const e=document.createElementNS(NS,t);for(const k in at)e.setAttribute(k,at[k]);if(txt!=null)e.textContent=txt;p.appendChild(e);return e}
function hover(e,msg){e.onmousemove=v=>{tip.style.display='block';tip.textContent=msg;tip.style.left=Math.min(v.clientX+12,innerWidth-220)+'px';tip.style.top=v.clientY+12+'px'};e.onmouseleave=()=>tip.style.display='none'}
function frame(id,min,max){const s=document.getElementById(id);s.setAttribute('viewBox',`0 0 ${W} ${H}`);const y=v=>8+(max-v)/(max-min)*(H-B-8);
 for(let i=0;i<=4;i++){const v=min+(max-min)*i/4;el(s,'line',{x1:L,x2:W,y1:y(v),y2:y(v),stroke:'var(--line)'});el(s,'text',{x:L-4,y:y(v)+4,'text-anchor':'end'},Math.abs(max)<1?v.toFixed(2):Math.round(v).toLocaleString())}return[s,y]}
function bar(s,y,x,w,from,to,col,msg){const r=el(s,'rect',{x,width:w,y:Math.min(y(from),y(to)),height:Math.max(1,Math.abs(y(from)-y(to))),fill:col,rx:2});hover(r,msg)}
document.getElementById('tiles').innerHTML=D.tiles.map(t=>`<div class="card"><div class="mut">${t[0]}</div><div class="v">${t[1]}</div></div>`).join('');
{const m=Math.ceil(Math.max(...D.weekly.map(r=>r.day+r.night))/5000)*5000,[s,y]=frame('weekly',0,m),step=(W-L)/D.weekly.length;
 D.weekly.forEach((r,i)=>{const x=L+i*step+2;bar(s,y,x,step-4,0,r.day,'var(--day)',`Week ${r.order_week}: ${r.day.toLocaleString()} day orders`);
 if(r.night)bar(s,y,x,step-4,r.day+m*.006,r.day+r.night,'var(--night)',`Week ${r.order_week}: ${r.night.toLocaleString()} night orders`);el(s,'text',{x:x+(step-4)/2,y:H-6,'text-anchor':'middle'},r.order_week)})}
{const [s,y]=frame('hour',-50,110),step=(W-L)/24;for(let h=0;h<24;h++){const r=D.hour.find(d=>d.order_hour==h);if(r)bar(s,y,L+h*step+1,step-2,0,r.cm_per_order,h<4?'var(--night)':'var(--day)',`${h}:00  Rs ${r.cm_per_order.toFixed(2)} per order (${r.orders.toLocaleString()} orders)`);if(h%2==0)el(s,'text',{x:L+h*step+step/2,y:H-6,'text-anchor':'middle'},h)}
 el(s,'line',{x1:L,x2:W,y1:y(0),y2:y(0),stroke:'var(--ink)'})}
{const [s,y]=frame('city',-60,0),step=(W-L)/D.city.length;D.city.forEach((r,i)=>{bar(s,y,L+i*step+24,step-48,0,r.cm_per_order,'var(--night)',`${r.cleaned_city}: Rs ${r.cm_per_order.toFixed(2)} per order, total Rs ${Math.round(r.total_cm).toLocaleString()}`);
 el(s,'text',{x:L+i*step+step/2,y:H-6,'text-anchor':'middle'},`${r.cleaned_city} ${r.cm_per_order.toFixed(1)}`)})}
{const [s,y]=frame('exp',0,0.12),x=i=>L+20+i*(W-L-40)/(D.exp.length-1);[['control','var(--day)'],['free_delivery','var(--night)']].forEach(([k,col])=>{
 el(s,'polyline',{points:D.exp.map((r,i)=>x(i)+','+y(r[k])).join(' '),fill:'none',stroke:col,'stroke-width':2});
 D.exp.forEach((r,i)=>hover(el(s,'circle',{cx:x(i),cy:y(r[k]),r:5,fill:col,stroke:'var(--bg)','stroke-width':2}),`Week ${r.order_week} ${k}: ${r[k].toFixed(4)} (lift ${r.lift_pct.toFixed(1)}%)`))});
 D.exp.forEach((r,i)=>el(s,'text',{x:x(i),y:H-6,'text-anchor':'middle'},r.order_week))}
document.getElementById('cost').innerHTML='<tr><th>Component</th><th>Night</th><th>Day</th></tr>'+D.cost.map(r=>`<tr><td>${r[0]}</td><td>${r[1]}</td><td>${r[2]}</td></tr>`).join('');
document.getElementById('stores').innerHTML='<tr><th>Store</th><th>Orders/night</th><th>Result (Rs)</th><th>Profitable nights</th></tr>'+[...D.stores].sort((a,b)=>b.total_profit-a.total_profit).map(r=>`<tr><td>${r.store_id}</td><td>${r.avg_orders.toFixed(1)}</td><td>${Math.round(r.total_profit).toLocaleString()}</td><td>${r.profitable_nights}/${r.nights}</td></tr>`).join('');
</script></body></html>'''
(ROOT/'outputs/dashboard.html').write_text(HTML.replace('__DATA__', json.dumps(data, default=float)), encoding='utf-8')
print('written outputs/dashboard.html')
