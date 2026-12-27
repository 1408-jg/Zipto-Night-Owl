# Generated from notebooks/01_Data_Understanding.ipynb by src/build_scripts.py. Edit the notebook, then regenerate.
import os
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)        # so the relative data paths work from anywhere
os.environ.setdefault('MPLBACKEND', 'Agg')       # save charts without opening windows
from IPython.display import display


# ----------------------------------------------------------------------
# 01 Data Understanding: Zippto Night Owl
from pathlib import Path
import json
import numpy as np
import pandas as pd
from IPython.display import display
pd.set_option('display.width', 200); pd.set_option('display.max_columns', 30)

RAW = Path('../data/raw'); REPORTS = Path('../outputs/reports'); TABLES = Path('../outputs/tables')
REPORTS.mkdir(parents=True, exist_ok=True); TABLES.mkdir(parents=True, exist_ok=True)
names = ['orders','customers','stores','riders','experiment_assignment','cost_rider_by_hour']
# Read everything as text first, so blanks and trailing spaces stay visible
text = {n: pd.read_csv(RAW/f'{n}.csv', dtype=str, keep_default_na=False) for n in names}
typed = {n: pd.read_csv(RAW/f'{n}.csv') for n in names}
cost_sheet = json.loads((RAW/'cost_sheet.json').read_text())
for f in ['README.md','questions.md','cost_sheet.json','cost_rider_by_hour.csv']:
    print('='*20, f); print((RAW/f).read_text())

# ----------------------------------------------------------------------
# 1. File shapes, duplicates and samples
shape = pd.DataFrame([{'file': f'{n}.csv', 'rows': len(d), 'columns': d.shape[1],
                       'exact_duplicate_rows': int(d.duplicated().sum()),
                       'blank_cells': int((d=='').sum().sum())} for n, d in text.items()])
shape.to_csv(TABLES/'phase1_file_summary.csv', index=False); display(shape)
for n, d in text.items():
    print('\n', n); display(d.head(5))

# ----------------------------------------------------------------------
# 2. Column profile and data dictionary
desc = {
 ('orders','order_id'):'Order identifier. Refund rows carry the original ID plus -R; test orders start with T',
 ('orders','customer_id'):'Customer who ordered', ('orders','store_id'):'Fulfilling store',
 ('orders','rider_id'):'Delivering rider', ('orders','city'):'City as typed (inconsistent spellings)',
 ('orders','created_at'):'Row timestamp: app = IST (no suffix), legacy_pos = UTC (Z suffix)',
 ('orders','source_system'):'System that wrote the row', ('orders','status'):'DELIVERED, CANCELLED or REFUNDED',
 ('orders','gmv'):'Order value in INR (negative on refund rows)', ('orders','discount'):'Discount in INR',
 ('orders','delivery_fee'):'Delivery fee charged in INR', ('orders','promo_code'):'Promo code; blank = none',
 ('orders','promised_minutes'):'Promised delivery time', ('orders','delivered_minutes'):'Actual delivery time; blank if not delivered',
 ('orders','is_test'):'Test order flag',
 ('customers','customer_id'):'Customer identifier', ('customers','city'):'Home city', ('customers','signup_date'):'Signup date',
 ('stores','store_id'):'Store identifier', ('stores','city'):'Store city', ('stores','night_enabled'):'Store takes night orders',
 ('riders','rider_id'):'Rider identifier', ('riders','city'):'Rider city',
 ('experiment_assignment','customer_id'):'Assigned customer', ('experiment_assignment','experiment_group'):'free_delivery or control',
 ('experiment_assignment','assigned_at'):'Assignment date (no time of day)',
 ('cost_rider_by_hour','hour'):'Hour of day 0-23', ('cost_rider_by_hour','rider_cost_per_order'):'Rider cost per order in INR'}
keys = {('orders','order_id'):'PK after cleaning', ('orders','customer_id'):'FK customers', ('orders','store_id'):'FK stores',
 ('orders','rider_id'):'FK riders', ('customers','customer_id'):'PK', ('stores','store_id'):'PK', ('riders','rider_id'):'PK',
 ('experiment_assignment','customer_id'):'PK, FK customers', ('cost_rider_by_hour','hour'):'PK'}
rows = []
for n, d in text.items():
    for c in d.columns:
        s = d[c]; u = s.nunique()
        rows.append({'table': n, 'column': c, 'type_in_pandas': str(typed[n][c].dtype), 'key': keys.get((n,c), ''),
                     'missing': int((s=='').sum()), 'leading_or_trailing_space': int((s != s.str.strip()).sum()),
                     'unique': u, 'example': s[s!=''].iloc[0], 'description': desc[(n,c)]})
dictionary = pd.DataFrame(rows)
dictionary.to_csv(TABLES/'data_dictionary.csv', index=False)
lines = ['# Data dictionary', '', '| ' + ' | '.join(dictionary.columns) + ' |', '|' + '---|'*dictionary.shape[1]]
lines += ['| ' + ' | '.join(str(v) for v in r) + ' |' for r in dictionary.itertuples(index=False)]
lines += ['', '## cost_sheet.json', '', '| key | value |', '|---|---|'] + [f'| {k} | {v} |' for k, v in cost_sheet.items()]
(REPORTS/'data_dictionary.md').write_text('\n'.join(lines))
display(dictionary)
for n, cols in {'orders':['city','source_system','status','promo_code','promised_minutes','delivery_fee','is_test'],
                'customers':['city'], 'stores':['city','night_enabled'], 'riders':['city'],
                'experiment_assignment':['experiment_group','assigned_at']}.items():
    for c in cols:
        print(f'\n{n}.{c}'); print(text[n][c].map(repr).value_counts().to_string())

# ----------------------------------------------------------------------
# 3. Relationships
o = typed['orders'].copy()
o['promo_code'] = o.promo_code.fillna('')
checks = []
for col, dim in [('customer_id','customers'), ('store_id','stores'), ('rider_id','riders')]:
    bad = ~o[col].isin(typed[dim][col])
    checks.append({'foreign_key': f'orders.{col} -> {dim}.{col}', 'unmatched_rows': int(bad.sum()),
                   'unmatched_values': sorted(o.loc[bad,col].unique())[:5],
                   'max_orders_per_parent': int(o[col].value_counts().max()), 'dimension_key_unique': typed[dim][col].is_unique})
display(pd.DataFrame(checks))
e = typed['experiment_assignment']
print('customer_id unique in experiment:', e.customer_id.is_unique, '| customers with no assignment:',
      (~typed['customers'].customer_id.isin(e.customer_id)).sum())

# ----------------------------------------------------------------------
# 4. Structural checks needed before cleaning (diagnostic only)
utc = o.created_at.str.endswith('Z')
print(pd.crosstab(o.source_system, utc.rename('has_Z_suffix')))
ts = pd.to_datetime(o.created_at.str.replace('T',' ').str.rstrip('Z'))
o['ist'] = ts.where(~utc, ts + pd.Timedelta(hours=5, minutes=30))
o['city_std'] = o.city.str.strip().str.lower().map({'bengaluru':'Bengaluru','bangalore':'Bengaluru','blr':'Bengaluru',
    'mumbai':'Mumbai','bombay':'Mumbai','gurugram':'Gurugram','gurgaon':'Gurugram','hyderabad':'Hyderabad','hyd':'Hyderabad'})
assert o.city_std.notna().all()
same = [c for c in typed['orders'].columns if c not in ('city','created_at','source_system')] + ['city_std','ist']
exact = int(o[typed['orders'].columns].duplicated().sum())
logical = int(o[same].duplicated().sum()); repeated_id = int(o.order_id.duplicated().sum())
print(f'exact duplicates {exact} | duplicates after normalising {logical} | repeated order_id rows {repeated_id}')
assert logical == repeated_id, 'some repeated IDs carry different business data'
u = o.drop_duplicates(subset=same)
ref = u[u.status=='REFUNDED'].assign(base=lambda d: d.order_id.str.replace(r'-R$','',regex=True))
orig = u[u.status!='REFUNDED'].set_index('order_id')
m = ref.join(orig, on='base', rsuffix='_orig')
ratio = -m.gmv / m.gmv_orig
lag_h = (m.ist - m.ist_orig).dt.total_seconds()/3600
print('refund rows (deduplicated):', len(ref), '| matched:', m.status_orig.notna().sum(), '| original status:', m.status_orig.unique())
print('refunds per order, max:', ref.base.value_counts().max(), '| refund share of GMV:', ratio.min().round(3), 'to', ratio.max().round(3))
print('refund timestamp lag in hours:', lag_h.min(), 'to', lag_h.max())
print('refunds whose own night/day differs from the order:', ((m.ist.dt.hour<4)!=(m.ist_orig.dt.hour<4)).sum())
assert m.status_orig.notna().all() and ratio.max() <= 1.0001
night_stores = typed['stores'].query('night_enabled').store_id
d = u[(u.status=='DELIVERED') & (~u.is_test)]
night = d[(d.ist.dt.hour<4) & (d.ist>=pd.Timestamp('2026-09-28'))]
dates = pd.date_range('2026-09-28', d.ist.max().normalize())
grid = pd.MultiIndex.from_product([night_stores, dates], names=['store_id','night'])
per = night.groupby(['store_id', night.ist.dt.normalize().rename('night')]).size().reindex(grid, fill_value=0)
print('order period (IST):', d.ist.min(), 'to', d.ist.max())
print('night orders before launch:', ((d.ist.dt.hour<4) & (d.ist<pd.Timestamp('2026-09-28'))).sum())
print('night orders at non night-enabled stores:', (~night.store_id.isin(night_stores)).sum())
print('store-nights:', len(per), '| with zero delivered orders:', int((per==0).sum()), '| min/max orders:', per.min(), per.max())
