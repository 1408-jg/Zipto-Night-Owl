"""Automated validation: Python outputs against PostgreSQL results. Run after the notebooks/scripts and sql/*.sql.
Connection comes from the standard PG* environment variables. Exits with code 1 if any check fails."""
import io, json, subprocess, sys
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
T, P, C, R = ROOT/'outputs/tables', ROOT/'data/processed', ROOT/'data/cleaned', ROOT/'data/raw'

def sql(query):
    out = subprocess.run(['psql', '-X', '-q', '-v', 'ON_ERROR_STOP=1', '-c',
                          f'COPY ({query}) TO STDOUT WITH CSV HEADER'],
                         capture_output=True, text=True, check=True).stdout
    return pd.read_csv(io.StringIO(out))

rows = []
def check(metric, py, db, tol=1e-6):
    diff = float(py) - float(db)
    rows.append(dict(metric=metric, python=float(py), sql=float(db), difference=diff,
                     status='PASS' if abs(diff) <= tol else 'FAIL'))

# ---- the 12 answers
a = json.loads((T/'answers.json').read_text())
db = sql('SELECT metric, value FROM zippto.sql_results').set_index('metric').value
py = {'q1_delivered_orders': a['q1'], 'q3_night_share_pct': a['q3'], 'q10_duplicate_rows_removed': a['q10'],
      'q11_utc_raw_rows': a['q11'], 'q8_night_customers': a['q8']['night_customers'],
      'q8_repeaters': a['q8']['repeaters'], 'q8_repeat_rate_pct': a['q8']['pct'], 'q12_lift_pct': a['q12']['lift_pct']}
py |= {f'q2_net_gmv_{k}': v for k, v in a['q2'].items()}
for q, name in [('q4', 'q4_aov'), ('q5', 'q5_on_time_pct'), ('q6', 'q6_cm_per_order'), ('q9', 'q9_refund_rate_pct')]:
    py |= {f'{name}_{k}': v for k, v in a[q].items()}
city = pd.read_csv(T/'economics_city_night.csv').set_index('cleaned_city').cm_per_order
py |= {f'q7_city_cm_{k}': v for k, v in city.items()}
for g, v in a['q12']['groups'].items():
    py |= {f'q12_users_{g}': v['users'], f'q12_night_orders_{g}': v['night_orders'], f'q12_per_user_{g}': v['per_user']}
assert set(py) == set(db.index), set(py) ^ set(db.index)
for k in sorted(py):
    check(k, py[k], db[k], tol=1e-6)

# ---- row counts and money totals
s = json.loads((T/'cleaning_summary.json').read_text())
n = sql('''SELECT (SELECT count(*) FROM zippto.raw_orders) raw_rows,
 (SELECT count(*) FROM zippto.clean_orders) clean_order_rows, (SELECT count(*) FROM zippto.clean_refunds) refund_rows,
 (SELECT count(*) FROM zippto.dedup_orders WHERE is_test) test_rows_removed,
 (SELECT count(*) FROM zippto.clean_orders WHERE status='CANCELLED') cancelled''').iloc[0]
for k in n.index:
    check(k, s[k], n[k])
e = pd.read_csv(P/'orders_economics.csv')
ref = pd.read_csv(C/'refunds_clean.csv')
m = sql('''SELECT (SELECT sum(refund_amount) FROM zippto.clean_refunds) refunds, sum(gmv) gmv, sum(net_gmv) net_gmv,
 sum(discount) discount, sum(delivery_fee) fee, sum(contribution_margin) cm FROM zippto.order_economics''').iloc[0]
for k, v in [('refunds', ref.refund_amount.sum()), ('gmv', e.gmv.sum()), ('net_gmv', e.net_gmv.sum()),
             ('discount', e.discount.sum()), ('fee', e.delivery_fee.sum()), ('cm', e.contribution_margin.sum())]:
    check(f'total_{k}', v, m[k], tol=0.01)

# ---- row-by-row: same orders, same IST time, same night flag, same margin
q = sql('SELECT order_id, created_ist, night_day, since_launch, city, contribution_margin FROM zippto.order_economics')
j = e.merge(q, on='order_id', how='outer', suffixes=('_py', '_sql'), indicator=True)
check('rows_only_in_one_engine', (j._merge != 'both').sum(), 0)
py_ist = pd.to_datetime(j.created_at_ist, utc=True).dt.tz_convert('Asia/Kolkata').dt.tz_localize(None)
check('rows_with_different_IST_time', (py_ist != pd.to_datetime(j.created_ist)).sum(), 0)
check('rows_with_different_night_flag', (j.night_day_py != j.night_day_sql).sum(), 0)
check('rows_with_different_launch_flag', (j.since_launch_py != j.since_launch_sql.map({'t': True, 'f': False, True: True, False: False})).sum(), 0)
check('rows_with_different_city', (j.cleaned_city != j.city).sum(), 0)
check('max_abs_row_margin_difference', (j.contribution_margin_py - j.contribution_margin_sql).abs().max(), 0, tol=1e-6)

# ---- independent invariants
hour = pd.to_datetime(e.created_at_ist, utc=True).dt.tz_convert('Asia/Kolkata').dt.hour
check('night_flag_violations', ((hour < 4) != (e.night_day == 'night')).sum(), 0)
raw_ts = pd.read_csv(R/'orders.csv', usecols=['order_id', 'created_at', 'source_system'])
utc = raw_ts[raw_ts.created_at.str.endswith('Z')].drop_duplicates('order_id')
app = raw_ts[~raw_ts.created_at.str.endswith('Z')].drop_duplicates('order_id')
pair = utc.merge(app, on='order_id')
gap = pd.to_datetime(pair.created_at_y) - pd.to_datetime(pair.created_at_x.str.rstrip('Z'))
check('app_vs_legacy_pairs_not_330_min_apart', (gap != pd.Timedelta('330min')).sum(), 0)
check('order_id_not_unique_after_cleaning', e.order_id.duplicated().sum(), 0)
sn = pd.read_csv(P/'store_nights.csv')
cost = json.loads((R/'cost_sheet.json').read_text())['night_store_cost_per_store_per_night_inr']
empty = (sn.orders == 0).sum()
check('store_cost_allocated_plus_empty', e.store_cost.sum() + empty*cost, len(sn)*cost, tol=0.01)
night = e[e.since_launch & (e.night_day == 'night')]
check('night_total_two_ways', night.contribution_margin.sum() - empty*cost, night.cm_before_store.sum() - len(sn)*cost, tol=0.01)
for dim, key in [('customers', 'customer_id'), ('stores', 'store_id'), ('riders', 'rider_id')]:
    check(f'unmatched_{key}', (~e[key].isin(pd.read_csv(C/f'{dim}.csv')[key])).sum(), 0)

# ---- experiment
u = pd.read_csv(P/'user_experiment.csv')
g = sql('''SELECT grp, count(*) users, avg(night_orders) night_orders, avg(day_orders) day_orders,
 avg((night_orders>0)::int) converted_night, avg(night_cm) night_cm, avg(total_cm) total_cm_before_store,
 avg(pre_orders) pre_orders FROM zippto.user_metrics GROUP BY grp''').set_index('grp')
for grp, x in u.groupby('experiment_group'):
    check(f'exp_users_{grp}', len(x), g.users[grp])
    for c in ['night_orders', 'day_orders', 'converted_night', 'night_cm', 'total_cm_before_store', 'pre_orders']:
        check(f'exp_{c}_{grp}', x[c].mean(), g[c][grp])

out = pd.DataFrame(rows)
out.to_csv(T/'validation_results.csv', index=False)
failed = (out.status == 'FAIL').sum()
lines = ['# Validation report', '', f'{len(out)} checks, {len(out)-failed} passed, {failed} failed.', '',
         '| Metric | Python | SQL / expected | Difference | Result |', '|---|---:|---:|---:|---|']
lines += [f'| {r.metric} | {r.python:,.4f} | {r.sql:,.4f} | {r.difference:.2e} | {r.status} |' for r in out.itertuples()]
(ROOT/'outputs/reports/validation_report.md').write_text('\n'.join(lines))
print(out.to_string(index=False)); print(f'\n{len(out)} checks, {failed} failed')
sys.exit(1 if failed else 0)
