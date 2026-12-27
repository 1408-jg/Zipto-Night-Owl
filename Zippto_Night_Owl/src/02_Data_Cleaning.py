# Generated from notebooks/02_Data_Cleaning.ipynb by src/build_scripts.py. Edit the notebook, then regenerate.
import os
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)        # so the relative data paths work from anywhere
os.environ.setdefault('MPLBACKEND', 'Agg')       # save charts without opening windows
from IPython.display import display


# ----------------------------------------------------------------------
# 02 Data Cleaning
from pathlib import Path
import pandas as pd
RAW = Path('../data/raw'); CLEAN = Path('../data/cleaned'); TABLES = Path('../outputs/tables')
CLEAN.mkdir(parents=True, exist_ok=True); TABLES.mkdir(parents=True, exist_ok=True)

raw = pd.read_csv(RAW/'orders.csv', dtype=str, keep_default_na=False)
df = raw.copy()
log = []
def log_step(issue, affected, original, method, before, after):
    log.append(dict(issue=issue, rows_affected=int(affected), original_values=original,
                    method=method, rows_before=int(before), rows_after=int(after)))

# ----------------------------------------------------------------------
# Step 1: City names
CITY_MAP = {'bengaluru':'Bengaluru', 'bangalore':'Bengaluru', 'blr':'Bengaluru',
            'mumbai':'Mumbai', 'bombay':'Mumbai',
            'gurugram':'Gurugram', 'gurgaon':'Gurugram',
            'hyderabad':'Hyderabad', 'hyd':'Hyderabad'}
df['cleaned_city'] = df.city.str.strip().str.lower().map(CITY_MAP)
assert df.cleaned_city.notna().all(), 'unmapped city spelling'
mapping = df.groupby(['city','cleaned_city']).size().rename('rows').reset_index()
mapping.to_csv(TABLES/'city_mapping.csv', index=False)
changed = (df.city != df.cleaned_city).sum()
log_step('Inconsistent city spellings', changed, ', '.join(repr(c) for c in sorted(df.city.unique())),
         'trim, lower-case, documented mapping (city_mapping.csv)', len(df), len(df))
mapping

# ----------------------------------------------------------------------
# Step 2: Timestamps to IST\n`app` rows have no suffix and are already IST. `legacy_pos` rows end in `Z` and are UTC.
is_utc = df.created_at.str.endswith('Z')
assert (is_utc == (df.source_system == 'legacy_pos')).all()
ist = pd.Series(pd.NaT, index=df.index, dtype='datetime64[ns, Asia/Kolkata]')
ist[~is_utc] = pd.to_datetime(df.loc[~is_utc,'created_at'], format='%Y-%m-%d %H:%M:%S').dt.tz_localize('Asia/Kolkata')
ist[is_utc]  = pd.to_datetime(df.loc[is_utc,'created_at'], format='%Y-%m-%dT%H:%M:%SZ', utc=True).dt.tz_convert('Asia/Kolkata')
df['created_at_ist'] = ist
assert ist.notna().all()
log_step('UTC and IST timestamps mixed', is_utc.sum(), 'legacy_pos: 2026-..T..Z (UTC); app: naive IST',
         'convert UTC rows to Asia/Kolkata; label app rows as IST', len(df), len(df))
pd.DataFrame({'utc_rows':[is_utc.sum()], 'ist_rows':[(~is_utc).sum()]})

# ----------------------------------------------------------------------
# Step 3: Duplicates
for c in ['gmv','discount','delivery_fee','promised_minutes','delivered_minutes']:
    df[c] = pd.to_numeric(df[c], errors='coerce')
df['is_test'] = df.is_test.map({'True':True, 'False':False})
df['raw_row'] = df.index + 2          # line number in orders.csv

# 3a. byte-identical rows
exact = raw.duplicated()
removed_exact = df[exact].assign(reason='exact duplicate')
before = len(df); df = df[~exact]
log_step('Exact duplicate rows', exact.sum(), 'identical in all 15 columns', 'keep first copy', before, len(df))

# 3b. same order written twice with cosmetic differences
BUSINESS = ['order_id','customer_id','store_id','rider_id','cleaned_city','created_at_ist','status','gmv',
            'discount','delivery_fee','promo_code','promised_minutes','delivered_minutes','is_test']
dup_id = df[df.order_id.duplicated(keep=False)]
conflicts = dup_id.drop_duplicates(BUSINESS).order_id.duplicated().sum()
assert conflicts == 0, 'same order_id with different business data: investigate, do not delete'
df = df.sort_values(['order_id','source_system','raw_row'])      # 'app' sorts before 'legacy_pos'
second = df.order_id.duplicated(keep='first')
removed_logical = df[second].assign(reason='same order, different city spelling / timestamp format / system')
before = len(df); df = df[~second]
log_step('Repeated order_id (same business data)', second.sum(), 'differs only in city, created_at format, source_system',
         'verified identical after steps 1-2; keep the app row when both exist', before, len(df))
pd.concat([removed_exact, removed_logical]).to_csv(CLEAN/'removed_duplicates.csv', index=False)
n_dups = int(exact.sum() + second.sum()); print('duplicate rows removed:', n_dups)

# ----------------------------------------------------------------------
# Step 4: Test orders and refunds
test = df[df.is_test]
assert set(test.customer_id) == {'C_TEST_QA'} and (test.gmv == 1).all()
before = len(df); df = df[~df.is_test]
test.to_csv(CLEAN/'test_orders_removed.csv', index=False)
log_step('Test orders', len(test), 'is_test=True, customer C_TEST_QA, IDs start T, GMV 1', 'exclude', before, len(df))

refunds = df[df.status=='REFUNDED'].copy()
refunds['base_order_id'] = refunds.order_id.str.replace(r'-R$', '', regex=True)
refunds['refund_amount'] = -refunds.gmv
before = len(df); orders = df[df.status!='REFUNDED'].copy()
log_step('Refunds stored as negative rows', len(refunds), 'status=REFUNDED, id = <order_id>-R',
         'moved to refunds_clean.csv and linked by base order_id', before, len(orders))

chk = refunds.merge(orders, left_on='base_order_id', right_on='order_id', suffixes=('_r',''), validate='one_to_one')
assert len(chk)==len(refunds) and (chk.status=='DELIVERED').all() and (chk.refund_amount <= chk.gmv + 0.001).all()

# ----------------------------------------------------------------------
# Step 5: Other quality checks
checks = {
 'invalid status': (~orders.status.isin(['DELIVERED','CANCELLED'])).sum(),
 'non-positive GMV on orders': (orders.gmv<=0).sum(),
 'discount larger than GMV': (orders.discount>orders.gmv).sum(),
 'discount without promo code': ((orders.discount>0)&(orders.promo_code=='')).sum(),
 'delivered without delivery time': ((orders.status=='DELIVERED')&orders.delivered_minutes.isna()).sum(),
 'cancelled with delivery time': ((orders.status=='CANCELLED')&orders.delivered_minutes.notna()).sum(),
 'unknown customer': (~orders.customer_id.isin(pd.read_csv(RAW/'customers.csv').customer_id)).sum(),
 'unknown store': (~orders.store_id.isin(pd.read_csv(RAW/'stores.csv').store_id)).sum(),
 'unknown rider': (~orders.rider_id.isin(pd.read_csv(RAW/'riders.csv').rider_id)).sum(),
}
checks = pd.Series(checks, name='rows').rename_axis('check').reset_index()
checks.to_csv(TABLES/'quality_checks_after_cleaning.csv', index=False)
assert (checks.rows==0).all()
cancelled = (orders.status=='CANCELLED').sum()
log_step('Cancelled orders', cancelled, 'status=CANCELLED, delivered_minutes blank',
         'kept in cleaned data; excluded from business metrics', len(orders), len(orders))
checks

# ----------------------------------------------------------------------
# Save cleaned data and the cleaning log
keep = ['order_id','customer_id','store_id','rider_id','cleaned_city','created_at_ist','source_system','status','gmv',
        'discount','delivery_fee','promo_code','promised_minutes','delivered_minutes']
orders.sort_values('order_id')[keep].to_csv(CLEAN/'orders_clean.csv', index=False)
refunds.sort_values('order_id')[['order_id','base_order_id','created_at_ist','refund_amount']].to_csv(CLEAN/'refunds_clean.csv', index=False)
for f in ['customers','stores','riders','experiment_assignment']:
    pd.read_csv(RAW/f'{f}.csv').to_csv(CLEAN/f'{f}.csv', index=False)
log = pd.DataFrame(log); log.to_csv(TABLES/'cleaning_log.csv', index=False)
summary = dict(raw_rows=len(raw), utc_raw_rows=int(is_utc.sum()), duplicate_rows_removed=n_dups,
               test_rows_removed=len(test), refund_rows=len(refunds), clean_order_rows=len(orders),
               delivered=int((orders.status=='DELIVERED').sum()), cancelled=int(cancelled))
assert summary['raw_rows'] == n_dups + len(test) + len(refunds) + len(orders)
pd.Series(summary).to_json(TABLES/'cleaning_summary.json')
display(log[['issue','rows_affected','rows_before','rows_after']]); summary
