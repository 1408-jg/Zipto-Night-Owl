# Generated from notebooks/05_Experiment_Analysis.ipynb by src/build_scripts.py. Edit the notebook, then regenerate.
import os
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)        # so the relative data paths work from anywhere
os.environ.setdefault('MPLBACKEND', 'Agg')       # save charts without opening windows
from IPython.display import display


# ----------------------------------------------------------------------
# 05 Experiment Analysis: free night delivery
from pathlib import Path
import json
import numpy as np, pandas as pd, matplotlib.pyplot as plt, seaborn as sns
from scipy import stats
from statsmodels.stats.proportion import proportions_ztest, confint_proportions_2indep
CLEAN = Path('../data/cleaned'); PROC = Path('../data/processed'); CHARTS = Path('../outputs/charts'); TABLES = Path('../outputs/tables')
sns.set_theme(style='whitegrid', rc={'axes.spines.top':False, 'axes.spines.right':False, 'grid.color':'#e6e6e6'})
d = pd.read_csv(PROC/'orders_economics.csv')
ex = pd.read_csv(CLEAN/'experiment_assignment.csv'); cu = pd.read_csv(CLEAN/'customers.csv')
post, pre = d[d.since_launch], d[~d.since_launch]
assert (ex.assigned_at=='2026-09-28').all() and ex.customer_id.is_unique

# ----------------------------------------------------------------------
# One row per assigned user
night = post[post.night_day=='night']; day = post[post.night_day=='day']
u = ex.merge(cu, on='customer_id', validate='one_to_one').set_index('customer_id')
def add(name, series): u[name] = series.reindex(u.index).fillna(0)
add('night_orders', night.groupby('customer_id').size()); add('day_orders', day.groupby('customer_id').size())
add('all_orders', post.groupby('customer_id').size())
add('night_gmv', night.groupby('customer_id').gmv.sum())
add('night_cm', night.groupby('customer_id').cm_before_store.sum())
add('total_cm_before_store', post.groupby('customer_id').cm_before_store.sum())
add('pre_orders', pre.groupby('customer_id').size()); add('pre_gmv', pre.groupby('customer_id').gmv.sum())
u['converted_night'] = (u.night_orders>0).astype(int)
u['signup_age_days'] = (pd.Timestamp('2026-09-28') - pd.to_datetime(u.signup_date)).dt.days
u.to_csv(PROC/'user_experiment.csv')
T = u[u.experiment_group=='free_delivery']; C = u[u.experiment_group=='control']
len(T), len(C)

# ----------------------------------------------------------------------
# 1. Randomisation balance
def smd(a,b): return (a.mean()-b.mean())/np.sqrt((a.var()+b.var())/2)
bal=[]
for col in ['pre_orders','pre_gmv','signup_age_days']:
    bal.append(dict(variable=col, control=C[col].mean(), free_delivery=T[col].mean(), std_mean_diff=smd(T[col],C[col]), p_value=stats.ttest_ind(T[col],C[col],equal_var=False).pvalue))
srm_p = stats.chisquare([len(T),len(C)]).pvalue
city_p = stats.chi2_contingency(pd.crosstab(u.experiment_group,u.city))[1]
bal += [dict(variable='group size', control=len(C), free_delivery=len(T), p_value=srm_p), dict(variable='city mix (chi-square)', p_value=city_p)]
bal = pd.DataFrame(bal); bal.to_csv(TABLES/'experiment_balance.csv', index=False); bal.round(4)

# ----------------------------------------------------------------------
# 2. Effects
def compare(metric, label):
    a, b = T[metric], C[metric]
    diff = a.mean()-b.mean()
    va, vb = a.var(ddof=1)/len(a), b.var(ddof=1)/len(b)
    se = np.sqrt(va+vb); t = stats.ttest_ind(a,b,equal_var=False); ci = t.confidence_interval()
    lift = a.mean()/b.mean()-1
    se_log = np.sqrt(va/a.mean()**2 + vb/b.mean()**2) if a.mean()*b.mean()>0 else np.nan      # delta method
    lo, hi = np.exp(np.log(1+lift) + np.array([-1.96,1.96])*se_log) - 1
    return dict(metric=label, control=b.mean(), free_delivery=a.mean(), difference=diff, ci_low=ci.low, ci_high=ci.high,
                lift_pct=100*lift, lift_ci_low=100*lo, lift_ci_high=100*hi, p_value=t.pvalue,
                mannwhitney_p=stats.mannwhitneyu(a,b).pvalue)
res = [compare(m,l) for m,l in [('night_orders','Night orders per user (primary)'), ('day_orders','Day orders per user'),
       ('all_orders','All orders per user'), ('night_cm','Night margin before store cost per user'),
       ('total_cm_before_store','All-hours margin before store cost per user')]]
x = [int(T.converted_night.sum()), int(C.converted_night.sum())]; nobs=[len(T),len(C)]
z,p = proportions_ztest(x,nobs); lo,hi = confint_proportions_2indep(x[0],nobs[0],x[1],nobs[1])
res.append(dict(metric='Night conversion (share of users with 1+ night order)', control=x[1]/nobs[1], free_delivery=x[0]/nobs[0],
      difference=x[0]/nobs[0]-x[1]/nobs[1], ci_low=lo, ci_high=hi, lift_pct=100*((x[0]/nobs[0])/(x[1]/nobs[1])-1), p_value=p))
res = pd.DataFrame(res); res.to_csv(TABLES/'experiment_results.csv', index=False); res.round(4)

# ----------------------------------------------------------------------
# Order frequency among buyers, order value and margin per night order
def ratio(num, den, label):
    out={}
    for k,g in [('free_delivery',T),('control',C)]:
        r = g[num].sum()/g[den].sum()
        se = np.std(g[num]-r*g[den], ddof=1)/np.sqrt(len(g))/g[den].mean()
        out[k]=(r,se)
    diff = out['free_delivery'][0]-out['control'][0]; se = np.hypot(out['free_delivery'][1], out['control'][1])
    return dict(metric=label, control=out['control'][0], free_delivery=out['free_delivery'][0], difference=diff,
                ci_low=diff-1.96*se, ci_high=diff+1.96*se, p_value=2*stats.norm.sf(abs(diff/se)))
rat = pd.DataFrame([ratio('night_orders','converted_night','Night orders per night buyer'),
                    ratio('night_gmv','night_orders','Average night order value'),
                    ratio('night_cm','night_orders','Margin before store cost per night order')])
rat.to_csv(TABLES/'experiment_ratios.csv', index=False); rat.round(3)

# ----------------------------------------------------------------------
# 3. Weekly trend and novelty effect
w = night.merge(ex, on='customer_id').groupby(['order_week','experiment_group']).size().unstack()
w = w / pd.Series({'free_delivery':len(T),'control':len(C)})
w['lift_pct'] = 100*(w.free_delivery/w.control-1)
w.to_csv(TABLES/'experiment_weekly.csv'); display(w.round(4))
fig, ax = plt.subplots(1,2,figsize=(11,3.8))
ax[0].plot(w.index, w.control, color='#2a78d6', lw=2, label='control', marker='o'); ax[0].plot(w.index, w.free_delivery, color='#eb6834', lw=2, label='free delivery', marker='o')
ax[0].set(title='Night orders per assigned user', xlabel='Week', ylim=(0,None)); ax[0].legend()
ax[1].plot(w.index, w.lift_pct, color='#555', lw=2, marker='o'); ax[1].set(title='Lift by week (%)', xlabel='Week', ylim=(0,None))
plt.tight_layout(); plt.savefig(CHARTS/'10_experiment_weekly.png', dpi=150); plt.show()

# Novelty test: did the gap change between weeks 9-12 and weeks 13-16?
early = night[night.order_week<=12].groupby('customer_id').size(); late = night[night.order_week>=13].groupby('customer_id').size()
change = (late.reindex(u.index).fillna(0) - early.reindex(u.index).fillna(0))
a, b = change[u.experiment_group=='free_delivery'], change[u.experiment_group=='control']
t = stats.ttest_ind(a,b,equal_var=False); ci = t.confidence_interval()
novelty = dict(change_in_gap=float(a.mean()-b.mean()), ci_low=float(ci.low), ci_high=float(ci.high), p_value=float(t.pvalue))
(TABLES/'experiment_novelty.json').write_text(json.dumps(novelty, indent=1)); novelty

# ----------------------------------------------------------------------
# 4. Limitations

# ----------------------------------------------------------------------
# 5. What if every assigned user had behaved like one arm?
cost = json.loads(Path('../data/raw/cost_sheet.json').read_text())
sn = pd.read_csv(PROC/'store_nights.csv'); stores = pd.read_csv(CLEAN/'stores.csv')
city_store_cost = sn.groupby(sn.store_id.map(stores.set_index('store_id').city)).store_cost.sum()
rows=[]
for arm,g in [('control',C),('free_delivery',T)]:
    by_city = g.groupby('city')[['night_orders','night_cm']].mean().mul(u.city.value_counts(), axis=0)
    by_city['store_cost'] = city_store_cost
    by_city['night_total_cm'] = by_city.night_cm - by_city.store_cost
    for c,r in by_city.iterrows(): rows.append(dict(everyone_as=arm, city=c, night_orders=r.night_orders, night_total_cm=r.night_total_cm))
    rows.append(dict(everyone_as=arm, city='ALL', night_orders=g.night_orders.mean()*len(u), night_total_cm=g.night_cm.mean()*len(u)-sn.store_cost.sum()))
roll = pd.DataFrame(rows); roll['cm_per_night_order'] = roll.night_total_cm/roll.night_orders
roll.to_csv(TABLES/'experiment_rollout.csv', index=False); roll.round(2)
