# Generated from notebooks/04_Business_Analysis.ipynb by src/build_scripts.py. Edit the notebook, then regenerate.
import os
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)        # so the relative data paths work from anywhere
os.environ.setdefault('MPLBACKEND', 'Agg')       # save charts without opening windows
from IPython.display import display


# ----------------------------------------------------------------------
# 04 Business Analysis: unit economics and the 12 questions
from pathlib import Path
import json
import numpy as np, pandas as pd, matplotlib.pyplot as plt, seaborn as sns
RAW = Path('../data/raw'); CLEAN = Path('../data/cleaned'); PROC = Path('../data/processed')
CHARTS = Path('../outputs/charts'); TABLES = Path('../outputs/tables')
DAY, NIGHT = '#2a78d6', '#eb6834'
sns.set_theme(style='whitegrid', rc={'axes.spines.top':False, 'axes.spines.right':False, 'grid.color':'#e6e6e6'})
LAUNCH = pd.Timestamp('2026-09-28', tz='Asia/Kolkata')

d = pd.read_csv(PROC/'orders_features.csv')
d['created_at_ist'] = pd.to_datetime(d.created_at_ist, utc=True).dt.tz_convert('Asia/Kolkata')
cost = json.loads((RAW/'cost_sheet.json').read_text())
rider_rate = pd.read_csv(RAW/'cost_rider_by_hour.csv').set_index('hour').rider_cost_per_order
stores = pd.read_csv(CLEAN/'stores.csv'); ex = pd.read_csv(CLEAN/'experiment_assignment.csv')
MARGIN = cost['gross_margin_on_goods']; PACK = cost['packaging_cost_per_order']; STORE = cost['night_store_cost_per_store_per_night_inr']

# ----------------------------------------------------------------------
# A. Store-night grid (includes empty nights)
night_stores = stores.loc[stores.night_enabled, 'store_id']
dates = pd.date_range(LAUNCH.date(), d.created_at_ist.max().date()).date.astype(str)
grid = pd.MultiIndex.from_product([night_stores, dates], names=['store_id','order_date']).to_frame(index=False)
is_night = d.since_launch & (d.night_day=='night')
assert d.loc[is_night,'store_id'].isin(night_stores).all()
counts = d[is_night].groupby(['store_id','order_date']).size().rename('orders').reset_index()
sn = grid.merge(counts, how='left', on=['store_id','order_date']).fillna({'orders':0})
sn['store_cost'] = STORE
empty = sn[sn.orders==0]
print(f'store-nights {len(sn)}, empty {len(empty)}, total store cost {sn.store_cost.sum():,.0f}')

# ----------------------------------------------------------------------
# B. Contribution margin per order
d = d.merge(sn[['store_id','order_date','orders']].rename(columns={'orders':'store_night_orders'}),
            how='left', on=['store_id','order_date'], validate='many_to_one')
is_night = d.since_launch & (d.night_day=='night')
d['goods_margin']   = MARGIN * (d.net_gmv - d.discount)
d['net_revenue']    = d.goods_margin + d.delivery_fee
d['rider_cost']     = d.order_hour.map(rider_rate)
d['packaging_cost'] = PACK
d['store_cost']     = np.where(is_night, STORE / d.store_night_orders, 0.0)
d['cm_before_store']     = d.net_revenue - d.rider_cost - d.packaging_cost
d['contribution_margin'] = d.cm_before_store - d.store_cost
assert np.isclose(d.store_cost.sum() + len(empty)*STORE, len(sn)*STORE)   # no fixed cost lost or doubled
d.to_csv(PROC/'orders_economics.csv', index=False)

# ----------------------------------------------------------------------
# C. Night and day profitability since launch
s = d[d.since_launch].copy()
def economics(group_col, data=s, empty_cost=None):
    g = data.groupby(group_col).agg(orders=('order_id','size'), gmv=('gmv','sum'), refunded_gmv=('refunded_gmv','sum'),
          net_gmv=('net_gmv','sum'), discount=('discount','sum'), delivery_fee=('delivery_fee','sum'),
          goods_margin=('goods_margin','sum'), rider_cost=('rider_cost','sum'), packaging_cost=('packaging_cost','sum'),
          store_cost=('store_cost','sum'), total_cm=('contribution_margin','sum'))
    if empty_cost is not None:
        e = empty_cost.reindex(g.index, fill_value=0)
        g['store_cost'] += e; g['total_cm'] -= e
    g['cm_per_order'] = g.total_cm / g.orders
    return g
empty_nd = pd.Series({'night': len(empty)*STORE, 'day': 0.0})
nd = economics('night_day', empty_cost=empty_nd); nd.to_csv(TABLES/'economics_night_day.csv')
per_order = nd[['goods_margin','delivery_fee','rider_cost','packaging_cost','store_cost','total_cm']].div(nd.orders, axis=0)
per_order.to_csv(TABLES/'economics_per_order.csv'); display(nd.T.round(0)); display(per_order.T.round(2))
x = per_order.loc['night']
steps = [('Goods margin',x.goods_margin),('Delivery fee',x.delivery_fee),('Rider',-x.rider_cost),('Packaging',-x.packaging_cost),('Night store',-x.store_cost)]
fig, ax = plt.subplots(figsize=(9,4)); run = 0
for i,(name,v) in enumerate(steps):
    ax.bar(i, abs(v), bottom=run if v>0 else run+v, color='#2a78d6' if v>0 else '#eb6834')
    ax.text(i, max(run, run+v)+1, f'{v:+.1f}', ha='center'); run += v
ax.bar(len(steps), run, color='#555'); ax.text(len(steps), min(run,0)-6, f'{run:+.1f}', ha='center')
ax.axhline(0, color='black', lw=.8); ax.set_xticks(range(len(steps)+1), [n for n,_ in steps]+['Margin'])
ax.set(title='Where one night order goes (rupees per order since launch)', ylabel='Rupees', ylim=(min(run,0)-12, None))
plt.tight_layout(); plt.savefig(CHARTS/'07_night_order_waterfall.png', dpi=150); plt.show()

# ----------------------------------------------------------------------
# D. City, hour and hour band
night = s[s.night_day=='night']
empty_city = empty.store_id.map(stores.set_index('store_id').city).value_counts()*STORE
city_night = economics('cleaned_city', night, empty_city).sort_values('cm_per_order'); city_night.to_csv(TABLES/'economics_city_night.csv')
city_all = s.groupby(['cleaned_city','night_day']).contribution_margin.sum().unstack()
city_all.to_csv(TABLES/'economics_city_total.csv')
hour = economics('order_hour', empty_cost=None); hour.to_csv(TABLES/'economics_hour.csv')   # empty cost has no hour
s['hour_band'] = pd.cut(s.order_hour, [-1,3,11,17,21,23], labels=['00-03 (night)','04-11','12-17','18-21','22-23'])
band = economics('hour_band', s, pd.Series({'00-03 (night)': len(empty)*STORE})); band.to_csv(TABLES/'economics_hour_band.csv')
display(city_night[['orders','cm_per_order','total_cm']].round(2)); display(band[['orders','cm_per_order','total_cm']].round(2))
fig, ax = plt.subplots(figsize=(10,3.8))
ax.bar(hour.index, hour.cm_per_order, color=[NIGHT if h<4 else DAY for h in hour.index]); ax.axhline(0,color='black',lw=.8)
ax.set(title='Contribution margin per order by hour since launch (orange = night)', xlabel='Hour (IST)', ylabel='Rupees per order'); ax.set_xticks(range(24))
plt.tight_layout(); plt.savefig(CHARTS/'08_cm_by_hour.png', dpi=150); plt.show()

# ----------------------------------------------------------------------
# E. Break-even and store-night spread
var_cm = night.cm_before_store.mean()
be = STORE/var_cm
sn = sn.merge(night.groupby(['store_id','order_date']).cm_before_store.sum().rename('cm_before_store').reset_index(), how='left').fillna({'cm_before_store':0})
sn['profit'] = sn.cm_before_store - sn.store_cost
sn.to_csv(PROC/'store_nights.csv', index=False)
store_night = sn.groupby('store_id').agg(nights=('profit','size'), avg_orders=('orders','mean'), total_profit=('profit','sum'),
                                        profitable_nights=('profit', lambda p:(p>0).sum()))
store_night.to_csv(TABLES/'economics_store_night.csv')
breakeven = dict(cm_before_store_per_night_order=var_cm, breakeven_orders_per_store_night=be, avg_orders_per_store_night=sn.orders.mean(),
   store_nights=len(sn), empty_store_nights=len(empty), profitable_store_nights=int((sn.profit>0).sum()), profitable_stores=int((store_night.total_profit>0).sum()))
(TABLES/'breakeven.json').write_text(json.dumps(breakeven, indent=1, default=float))
print(json.dumps(breakeven, indent=1, default=float))
ax = sn.orders.plot.hist(bins=range(0,int(sn.orders.max())+4,3), color=NIGHT, edgecolor='white', figsize=(9,3.6))
ax.axvline(be, color='black', ls='--'); ax.text(be+.5, ax.get_ylim()[1]*.9, f'break-even = {be:.0f} orders')
ax.set(title='Night orders per store-night', xlabel='Orders', ylabel='Store-nights')
plt.tight_layout(); plt.savefig(CHARTS/'09_breakeven.png', dpi=150); plt.show()

# ----------------------------------------------------------------------
# F. Sensitivity to the two judgement calls
rows=[]
for formula in ['cost_sheet','brief']:
    for treatment in ['ignore_refunds','margin_on_net_gmv','deduct_full_refund']:
        base = s.net_gmv if treatment=='margin_on_net_gmv' else s.gmv
        rev = (MARGIN*(base - s.discount) if formula=='cost_sheet' else MARGIN*base - s.discount) + s.delivery_fee
        if treatment=='deduct_full_refund': rev = rev - s.refunded_gmv
        cm = rev - s.rider_cost - s.packaging_cost - s.store_cost
        for k in ['night','day']:
            m = s.night_day==k
            total = cm[m].sum() - (len(empty)*STORE if k=='night' else 0)
            rows.append(dict(formula=formula, refunds=treatment, period=k, cm_per_order=total/m.sum()))
sens = pd.DataFrame(rows).pivot_table(index=['formula','refunds'], columns='period', values='cm_per_order')
sens.to_csv(TABLES/'sensitivity.csv'); sens.round(2)

# ----------------------------------------------------------------------
# G. Static what-if scenarios for night orders
group = night.customer_id.map(ex.set_index('customer_id').experiment_group)
night_total = nd.loc['night','total_cm']; n_night = len(night)
add = {'Current (as observed)': 0.0,
 'Charge the control night fee to the free-delivery group': (night.loc[group=='control','delivery_fee'].mean() - night.delivery_fee)[group=='free_delivery'].sum(),
 'Remove NIGHT15 discount': MARGIN*night.discount.sum(),
 'Raise every night fee by Rs 10': 10.0*n_night}
scen = pd.DataFrame([{'scenario':k, 'night_total_cm':night_total+v, 'cm_per_night_order':(night_total+v)/n_night} for k,v in add.items()])
scen.to_csv(TABLES/'scenarios.csv', index=False); scen.round(2)

# ----------------------------------------------------------------------
# H. The 12 business questions

# ----------------------------------------------------------------------
# Question 1
# Q1: delivered orders, all 16 weeks
q1 = len(d)
print(q1)

# ----------------------------------------------------------------------
# Question 2
# Q2: net GMV by city since launch
q2 = s.groupby('cleaned_city').net_gmv.sum().sort_values(ascending=False)
print(q2.round(2))

# ----------------------------------------------------------------------
# Question 3
# Q3: night share of delivered orders since launch
q3 = 100 * (s.night_day=='night').sum() / len(s)
print(q3)

# ----------------------------------------------------------------------
# Question 4
# Q4: average GMV per delivered order (before refunds and discount)
q4 = s.groupby('night_day').gmv.mean()
print(q4)

# ----------------------------------------------------------------------
# Question 5
# Q5: on-time % of delivered orders
q5 = 100 * s.on_time_status.eq('on_time').groupby(s.night_day).mean()
print(q5)

# ----------------------------------------------------------------------
# Question 6
# Q6: contribution margin per delivered order (includes empty store-night cost)
q6 = nd.cm_per_order
print(q6)

# ----------------------------------------------------------------------
# Question 7
# Q7: most negative city per night order
q7 = city_night.cm_per_order.idxmin()
print(q7, city_night.cm_per_order.min())

# ----------------------------------------------------------------------
# Question 8
# Q8: customers with 2+ night orders / customers with 1+ night order
per_cust = s[s.night_day=='night'].groupby('customer_id').size()
q8 = 100 * (per_cust>=2).sum() / len(per_cust)
print((per_cust>=2).sum(), len(per_cust), q8)

# ----------------------------------------------------------------------
# Question 9
# Q9: refunded GMV / GMV
g = s.groupby('night_day')[['refunded_gmv','gmv']].sum()
q9 = 100 * g.refunded_gmv / g.gmv
print(q9)

# ----------------------------------------------------------------------
# Question 10
# Q10: duplicate order rows removed (from the cleaning step)
summary = json.loads((TABLES/'cleaning_summary.json').read_text())
q10 = summary['duplicate_rows_removed']
print(q10)

# ----------------------------------------------------------------------
# Question 11
# Q11: raw rows stamped in UTC
raw_ts = pd.read_csv(RAW/'orders.csv', usecols=['created_at']).created_at
q11 = int(raw_ts.str.endswith('Z').sum())
print(q11)

# ----------------------------------------------------------------------
# Question 12
# Q12: night orders per ASSIGNED user since launch
night_by_cust = s[s.night_day=='night'].groupby('customer_id').size()
e = ex.assign(night_orders=ex.customer_id.map(night_by_cust).fillna(0))
q12 = e.groupby('experiment_group').night_orders.agg(users='size', night_orders='sum', per_user='mean')
q12_lift = 100 * (q12.per_user['free_delivery'] / q12.per_user['control'] - 1)
print(q12); print(q12_lift)
answers = dict(q1=int(q1), q2={k: float(v) for k,v in q2.items()}, q3=float(q3), q4=q4.to_dict(), q5=q5.to_dict(), q6=q6.to_dict(),
  q7=dict(city=q7, cm=float(city_night.cm_per_order.min())), q8=dict(repeaters=int((per_cust>=2).sum()), night_customers=int(len(per_cust)), pct=float(q8)),
  q9=q9.to_dict(), q10=int(q10), q11=q11, q12=dict(groups=q12.to_dict('index'), lift_pct=float(q12_lift)))
(TABLES/'answers.json').write_text(json.dumps(answers, indent=1, default=float))
