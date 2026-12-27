# Generated from notebooks/03_EDA_and_Feature_Engineering.ipynb by src/build_scripts.py. Edit the notebook, then regenerate.
import os
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)        # so the relative data paths work from anywhere
os.environ.setdefault('MPLBACKEND', 'Agg')       # save charts without opening windows
from IPython.display import display


# ----------------------------------------------------------------------
# 03 Feature Engineering and EDA
from pathlib import Path
import numpy as np, pandas as pd, matplotlib.pyplot as plt, seaborn as sns
CLEAN = Path('../data/cleaned'); PROC = Path('../data/processed'); CHARTS = Path('../outputs/charts'); TABLES = Path('../outputs/tables')
PROC.mkdir(parents=True, exist_ok=True); CHARTS.mkdir(parents=True, exist_ok=True)
DAY, NIGHT = '#2a78d6', '#eb6834'
sns.set_theme(style='whitegrid', rc={'axes.spines.top':False, 'axes.spines.right':False, 'grid.color':'#e6e6e6'})
LAUNCH = pd.Timestamp('2026-09-28', tz='Asia/Kolkata'); START = pd.Timestamp('2026-08-03', tz='Asia/Kolkata')
def save(name):
    plt.tight_layout(); plt.savefig(CHARTS/f'{name}.png', dpi=150); plt.show()

orders = pd.read_csv(CLEAN/'orders_clean.csv')
orders['created_at_ist'] = pd.to_datetime(orders.created_at_ist, utc=True).dt.tz_convert('Asia/Kolkata')
refunds = pd.read_csv(CLEAN/'refunds_clean.csv')

# ----------------------------------------------------------------------
# Features
d = orders[orders.status=='DELIVERED'].copy()
refund_by_order = refunds.set_index('base_order_id').refund_amount   # one refund per order (checked in notebook 02)
assert refund_by_order.index.is_unique
d['refunded_gmv'] = d.order_id.map(refund_by_order).fillna(0.0)
d['net_gmv']      = d.gmv - d.refunded_gmv
d['order_date']   = d.created_at_ist.dt.date
d['order_hour']   = d.created_at_ist.dt.hour
d['order_week']   = (d.created_at_ist.dt.normalize() - START).dt.days // 7 + 1
d['night_day']    = np.where(d.order_hour < 4, 'night', 'day')        # 00:00 <= t < 04:00 IST
d['since_launch'] = d.created_at_ist >= LAUNCH
d['delivery_duration'] = d.delivered_minutes
d['on_time_status']    = np.where(d.delivered_minutes <= d.promised_minutes, 'on_time', 'late')
d['customer_order_count'] = d.groupby('customer_id').order_id.transform('size')
assert d.order_week.between(1,16).all()
d.to_csv(PROC/'orders_features.csv', index=False)
d[['order_id','created_at_ist','order_date','order_hour','order_week','night_day','since_launch','on_time_status','customer_order_count']].head()

# ----------------------------------------------------------------------
# 1. Weekly and daily trends
weekly = d.pivot_table(index='order_week', columns='night_day', values='order_id', aggfunc='size', fill_value=0)
weekly.to_csv(TABLES/'weekly_orders.csv')
ax = weekly[['day','night']].plot.bar(stacked=True, color=[DAY,NIGHT], figsize=(10,4), width=0.8, edgecolor='white')
ax.set_ylim(0, weekly.sum(axis=1).max()*1.18); ax.axvline(7.5, color='#555', ls='--', lw=1); ax.text(7.6, ax.get_ylim()[1]*0.92, 'night launch (week 9)')
ax.set(title='Delivered orders per week', xlabel='Week (week 1 starts 3 Aug 2026)', ylabel='Orders'); plt.xticks(rotation=0); ax.legend(title='', loc='upper left')
save('01_weekly_orders')
daily = d.groupby('order_date').size()
ax = daily.plot(figsize=(10,3.5), color=DAY); ax.set(title='Delivered orders per day', xlabel='', ylabel='Orders'); save('02_daily_orders')

# ----------------------------------------------------------------------
# 2. Hourly demand
hourly = d[d.since_launch].groupby('order_hour').size().reindex(range(24), fill_value=0)
ax = hourly.plot.bar(figsize=(10,3.8), color=[NIGHT if h<4 else DAY for h in range(24)], width=0.8)
ax.set(title='Orders by hour of day since launch (IST). Orange = night', xlabel='Hour', ylabel='Orders'); plt.xticks(rotation=0)
save('03_hourly_orders'); hourly.rename('orders').to_csv(TABLES/'hourly_orders.csv')

# ----------------------------------------------------------------------
# 3. City performance
city = d[d.since_launch].groupby('cleaned_city').agg(orders=('order_id','size'), gmv=('gmv','sum'),
        refunded=('refunded_gmv','sum'), net_gmv=('net_gmv','sum'), aov=('gmv','mean'),
        night_share=('night_day', lambda s: 100*(s=='night').mean())).sort_values('net_gmv', ascending=False)
city.to_csv(TABLES/'city_performance.csv')
ax = (city.net_gmv/1e6).plot.barh(figsize=(8,3.2), color=DAY); ax.invert_yaxis()
ax.set(title='Net GMV by city since launch', xlabel='Rupees (millions)', ylabel=''); save('04_city_net_gmv')
city.round(1)

# ----------------------------------------------------------------------
# 4. Night versus day sales, refunds and delivery
nd = d[d.since_launch].groupby('night_day').agg(orders=('order_id','size'), gmv=('gmv','sum'), aov=('gmv','mean'),
      refunded=('refunded_gmv','sum'), refunded_orders=('refunded_gmv', lambda s:(s>0).sum()),
      avg_minutes=('delivery_duration','mean'), avg_promise=('promised_minutes','mean'),
      on_time_pct=('on_time_status', lambda s: 100*(s=='on_time').mean()), discount=('discount','mean'), fee=('delivery_fee','mean'))
nd['refund_rate_pct'] = 100*nd.refunded/nd.gmv
nd.to_csv(TABLES/'night_vs_day.csv'); nd.T.round(2)
s = d[d.since_launch]
fig, ax = plt.subplots(1,2, figsize=(11,3.8))
for name, c in [('day',DAY),('night',NIGHT)]:
    v = s.loc[s.night_day==name,'delivery_duration'].value_counts(normalize=True).sort_index()*100
    ax[0].plot(v.index, v.values, color=c, label=name, lw=2)
ax[0].set(title='Delivery time distribution', xlabel='Minutes', ylabel='% of orders'); ax[0].legend()
ax[1].bar(nd.index, nd.refund_rate_pct, color=[DAY,NIGHT]); ax[1].set(title='Refund rate', ylabel='Refunded GMV as % of GMV')
for i,v in enumerate(nd.refund_rate_pct): ax[1].text(i, v, f'{v:.2f}%', ha='center', va='bottom')
save('05_delivery_and_refunds')

# ----------------------------------------------------------------------
# 5. Customer behaviour
per_customer = d.groupby('customer_id').size()
print(per_customer.describe().round(2))
ax = per_customer.clip(upper=20).value_counts().sort_index().plot.bar(figsize=(10,3.5), color=DAY, width=0.85)
ax.set(title='Delivered orders per ordering customer, 16 weeks (20 = 20 or more)', xlabel='Orders', ylabel='Customers'); plt.xticks(rotation=0)
save('06_orders_per_customer')

# ----------------------------------------------------------------------
# 6. Store and rider performance
def perf(key):
    return d[d.since_launch].groupby(key).agg(orders=('order_id','size'), net_gmv=('net_gmv','sum'),
        night_orders=('night_day', lambda s:(s=='night').sum()), avg_minutes=('delivery_duration','mean'),
        on_time_pct=('on_time_status', lambda s:100*(s=='on_time').mean()), refunded=('refunded_gmv','sum'), gmv=('gmv','sum')
        ).assign(refund_rate_pct=lambda x:100*x.refunded/x.gmv).drop(columns=['refunded','gmv'])
store, rider = perf('store_id'), perf('rider_id')
store.to_csv(TABLES/'store_performance.csv'); rider.to_csv(TABLES/'rider_performance.csv')
display(store.sort_values('on_time_pct').head().round(2)); display(rider.describe().round(2))
