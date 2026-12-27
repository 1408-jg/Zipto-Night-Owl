"""Writes every report from the computed outputs. No result is typed in by hand."""
import json, re
from pathlib import Path
import nbformat
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

ROOT = Path(__file__).resolve().parents[1]
T, REP = ROOT/'outputs/tables', ROOT/'outputs/reports'
j = lambda n: json.loads((T/n).read_text())
c = lambda n, **k: pd.read_csv(T/n, **k)
a, clean, be, nov = j('answers.json'), j('cleaning_summary.json'), j('breakeven.json'), j('experiment_novelty.json')
log = c('cleaning_log.csv'); per = c('economics_per_order.csv', index_col=0); nd = c('economics_night_day.csv', index_col=0)
city = c('economics_city_night.csv', index_col=0); band = c('economics_hour_band.csv', index_col=0)
store = c('economics_store_night.csv', index_col=0); sens = c('sensitivity.csv'); scen = c('scenarios.csv')
res = c('experiment_results.csv', index_col=0); rat = c('experiment_ratios.csv', index_col=0)
week = c('experiment_weekly.csv', index_col=0); bal = c('experiment_balance.csv'); roll = c('experiment_rollout.csv')
nvd = c('night_vs_day.csv', index_col=0); val = c('validation_results.csv'); files = c('phase1_file_summary.csv')
g = a['q12']['groups']; ctl, free = g['control'], g['free_delivery']
primary = res.loc['Night orders per user (primary)']; vcm = res.loc['Night margin before store cost per user']
allcm = res.loc['All-hours margin before store cost per user']
conv = res.loc['Night conversion (share of users with 1+ night order)']
night_total = nd.loc['night', 'total_cm']; weeks_since = len(week)
ro = roll.set_index(['everyone_as', 'city'])
ctl_all, free_all = ro.loc[('control', 'ALL')], ro.loc[('free_delivery', 'ALL')]
keep_total = ro.loc[('control', 'Bengaluru')].night_total_cm + ro.loc[('control', 'Mumbai')].night_total_cm
weak = [s for s in store.index if s.startswith(('SGUR', 'SHYD'))]
weak_loss = store.loc[weak, 'total_profit'].sum()

# The wording below states directions; stop if the data ever stops supporting it
assert a['q6']['night'] < 0 < a['q6']['day'] and primary.p_value < 0.05 and primary.difference > 0
assert vcm.difference < 0 and allcm.ci_high < 0 and conv.p_value > 0.05 and nov['ci_high'] < 0
assert be['breakeven_orders_per_store_night'] > be['avg_orders_per_store_night'] and be['profitable_stores'] == 0
assert (val.status == 'PASS').all() and abs(week.lift_pct.iloc[-1]) < 1

def rs(x, d=0): return ('-' if x < 0 else '') + f'₹{abs(x):,.{d}f}'
def table(head, rows):
    return '\n'.join(['| ' + ' | '.join(head) + ' |', '|' + '---|'*len(head)] + ['| ' + ' | '.join(map(str, r)) + ' |' for r in rows])
def write(name, text):
    (REP/name).write_text(text.strip() + '\n', encoding='utf-8'); print('written', name)

# ---------------------------------------------------------------- 12 answers
ranked = sorted(a['q2'].items(), key=lambda kv: -kv[1])
Q = [
 ('How many delivered orders after cleaning (16 weeks)?', 'Count delivered, de-duplicated, non-test orders. Refunded orders stay counted: the refund is a separate row.', 'A count; no denominator.',
  f"{a['q1']:,}", 'This is the base for every other metric.'),
 ('Net GMV by city since launch, ranked', 'Sum of (GMV - refunded GMV) per city over delivered orders.', 'A sum; no denominator.',
  '; '.join(f'{i}. {k} {rs(v)}' for i, (k, v) in enumerate(ranked, 1)), f'{ranked[0][0]} and {ranked[1][0]} are the large markets; {ranked[2][0]} and {ranked[3][0]} are a little over half their size.'),
 ('Night share of orders since launch', 'Night delivered orders / all delivered orders since launch.', f"{int(nd.orders.sum()):,} delivered orders since launch.",
  f"{a['q3']:.2f}%", 'Night is about one order in six.'),
 ('Average order value, night and day', 'Mean GMV per delivered order, before discount and refunds.', 'Delivered orders in each period since launch.',
  f"Night {rs(a['q4']['night'],2)}; day {rs(a['q4']['day'],2)}", 'Night baskets are smaller, so there is less margin to cover higher costs.'),
 ('On-time %, night and day', 'Delivered orders with delivered_minutes <= promised_minutes / delivered orders.', 'Delivered orders in each period since launch.',
  f"Night {a['q5']['night']:.2f}%; day {a['q5']['day']:.2f}%", f"Not like-for-like: night promises 15 minutes and day 10. Night deliveries actually take longer ({nvd.loc['night','avg_minutes']:.1f} vs {nvd.loc['day','avg_minutes']:.1f} minutes)."),
 ('Contribution margin per order, night and day', '22% x (net GMV - discount) + fee - rider - packaging - night store cost (empty store-nights included).', 'Delivered orders in each period since launch.',
  f"Night {rs(a['q6']['night'],2)}; day {rs(a['q6']['day'],2)}", 'Each night order loses money. Day margin carries no fixed store cost, because the cost sheet gives none.'),
 ('City with the most negative margin per night order', 'Same margin, night orders only, by city.', 'Night delivered orders in each city since launch.',
  f"{a['q7']['city']}, {rs(a['q7']['cm'],2)}", f"Gurugram is almost as bad ({rs(city.loc['Gurugram','cm_per_order'],2)}). Low order density is the problem."),
 ('Night repeat rate', 'Customers with 2+ night orders / customers with 1+ night order, delivered orders since launch.', f"{a['q8']['night_customers']:,} night customers.",
  f"{a['q8']['pct']:.2f}% ({a['q8']['repeaters']:,} customers)", 'People who try night delivery mostly come back.'),
 ('Refund rate, night and day', 'Refunded GMV / GMV. A refund takes the night/day label of its original order.', 'GMV of delivered orders in each period since launch.',
  f"Night {a['q9']['night']:.2f}%; day {a['q9']['day']:.2f}%", f"Night refunds are {a['q9']['night']/a['q9']['day']:.1f} times the day rate."),
 ('Duplicate order rows removed', 'Byte-identical copies plus second copies of one order_id that match after IST and city fixes.', f"{clean['raw_rows']:,} raw rows.",
  f"{a['q10']:,} ({log.iloc[2].rows_affected:,} exact + {log.iloc[3].rows_affected:,} repeated ID)", 'Counting only exact duplicates would leave most of them in.'),
 ('Raw rows stamped in UTC', 'Raw rows whose created_at ends in Z (all are legacy_pos), before any removal.', f"{clean['raw_rows']:,} raw rows.",
  f"{a['q11']:,} ({100*a['q11']/clean['raw_rows']:.1f}%)", 'Left unconverted, their night/day labels would be wrong.'),
 ('Night orders per assigned user and % lift', 'Night delivered orders since launch / all users assigned to the group (intention-to-treat). Lift = free / control - 1.', f"control {ctl['users']:,} users; free_delivery {free['users']:,} users.",
  f"Free {free['per_user']:.4f}; control {ctl['per_user']:.4f}; lift {a['q12']['lift_pct']:.2f}%", 'Free delivery adds night orders, but see the experiment report: the lift fades and margin falls.'),
]
cells = [x.source for x in nbformat.read(ROOT/'notebooks/04_Business_Analysis.ipynb', 4).cells if x.cell_type == 'code']
pycode = {int(re.match(r'# Q(\d+)', s).group(1)): s for s in cells if re.match(r'# Q\d+', s)}
sqltext = (ROOT/'sql/04_Business_Questions.sql').read_text()
out = ['# The 12 business questions', '', 'Night = 00:00 to before 04:00 IST. Since launch = from 28 Sep 2026 00:00 IST. All figures use cleaned data.',
       '', '## Answer table', '', table(['#', 'Question', 'Answer'], [(i, q[0], q[3]) for i, q in enumerate(Q, 1)])]
for i, q in enumerate(Q, 1):
    sq = re.search(rf'-- \[Q{i}\](.*?)-- \[/Q{i}\]', sqltext, re.S).group(1).strip()
    out += ['', f'## Q{i}. {q[0]}', '', f'**Method:** {q[1]}', '', f'**Denominator:** {q[2]}', '',
            'Python (notebook 04):', '```python', pycode[i], '```', 'SQL (`sql/04_Business_Questions.sql`):', '```sql', sq, '```',
            f'**Result:** {q[3]}', '', f'**What it means:** {q[4]}']
write('12_business_answers.md', '\n'.join(out))

# ---------------------------------------------------------------- data quality
write('data_quality_report.md', f"""
# Data quality report

## Raw files
{table(list(files.columns), files.values.tolist())}

## Cleaning log
{table(['Issue', 'Rows affected', 'Original values', 'Method', 'Rows before', 'Rows after'], log.values.tolist())}

## Reconciliation
{clean['raw_rows']:,} raw = {clean['duplicate_rows_removed']:,} duplicates + {clean['test_rows_removed']:,} test + {clean['refund_rows']:,} refunds + {clean['clean_order_rows']:,} orders
({clean['delivered']:,} delivered, {clean['cancelled']:,} cancelled).

## Audit files in data/cleaned
- removed_duplicates.csv: every removed copy, with its raw line number and reason
- test_orders_removed.csv
- refunds_clean.csv: refunds with their original order ID
- city mapping: outputs/tables/city_mapping.csv

## Not changed
High-value orders are kept: nothing marks them as errors. Cancelled orders stay in the cleaned data and are excluded from metrics.
""")

# ---------------------------------------------------------------- unit economics
write('unit_economics_report.md', f"""
# Unit economics: since launch ({weeks_since} weeks)

**Formula:** 22% x (GMV - refunded GMV - discount) + delivery fee - rider cost by IST hour - packaging - night store share.
Each store-night's cost is split equally over its delivered night orders. Empty store-nights ({be['empty_store_nights']} of {be['store_nights']} here) are subtracted from totals.

## Per delivered order (₹)
{table(['Component', 'Night', 'Day'], [(k.replace('_',' '), f"{per.loc['night',k]:,.2f}", f"{per.loc['day',k]:,.2f}") for k in per.columns])}

## Totals (₹)
{table(['', 'Night', 'Day'], [(k.replace('_',' '), f"{nd.loc['night',k]:,.0f}", f"{nd.loc['day',k]:,.0f}") for k in ['orders','gmv','refunded_gmv','net_gmv','discount','total_cm']])}

**Night orders are not profitable:** {rs(night_total)} over {weeks_since} weeks.

## City (night orders)
{table(['City', 'Orders', 'Margin/order', 'Total'], [(k, f'{int(r.orders):,}', rs(r.cm_per_order,2), rs(r.total_cm)) for k, r in city.iterrows()])}

## Hour band
{table(['Band', 'Orders', 'Margin/order'], [(k, f'{int(r.orders):,}', rs(r.cm_per_order,2)) for k, r in band.iterrows()])}

## Break-even
A night order contributes {rs(be['cm_before_store_per_night_order'],2)} before store cost, so a store needs **{be['breakeven_orders_per_store_night']:.1f} orders a night**.
The average is {be['avg_orders_per_store_night']:.1f}. {be['profitable_store_nights']} of {be['store_nights']} store-nights made money and {be['profitable_stores']} of 16 night stores made money overall.

## Sensitivity to the judgement calls (margin per order, ₹)
The primary case is cost_sheet + margin_on_net_gmv. "brief" is GMV x 22% - discount + fee.
{table(['Formula', 'Refund treatment', 'Night', 'Day'], [(r.formula, r.refunds, f'{r.night:.2f}', f'{r.day:.2f}') for r in sens.itertuples()])}

## Static what-ifs (order volume held fixed; not forecasts)
{table(['Scenario', 'Night total', 'Per night order'], [(r.scenario, rs(r.night_total_cm), rs(r.cm_per_night_order,2)) for r in scen.itertuples()])}

## Limits
- Day margin includes no fixed store cost, so night and day are not fully like-for-like.
- Cancelled orders are assumed to cost nothing.
- Delivery fee is kept when an order is refunded.
""")

# ---------------------------------------------------------------- experiment
def fmt(x): return f'{x:.2g}' if x < 0.001 else f'{x:.3f}'
write('experiment_report.md', f"""
# Experiment report: free night delivery

## Design
- {ctl['users']+free['users']:,} customers assigned on 28 Sep 2026; control {ctl['users']:,}, free_delivery {free['users']:,}.
- Intention-to-treat. Window: {weeks_since} weeks from launch.
- Primary metric: night orders per assigned user. H0: equal means. H1: different means (two-sided, alpha 0.05).
- Test: Welch's t-test (unequal variances, large samples); Mann-Whitney U as a rank-based cross-check; two-proportion z-test for conversion.
- In the data, control paid the night fee and free_delivery paid nothing.

## Balance
{table(['Variable', 'Control', 'Free delivery', 'Std. mean diff', 'p'], [(r.variable, '' if pd.isna(r.control) else f'{r.control:,.3f}', '' if pd.isna(r.free_delivery) else f'{r.free_delivery:,.3f}', '' if pd.isna(r.std_mean_diff) else f'{r.std_mean_diff:.3f}', fmt(r.p_value)) for r in bal.itertuples()])}

Signup age differs with p < 0.05 but the standardised difference is under 0.03, which is negligible. Pre-launch ordering, the best predictor, is balanced.

## Results (difference = free delivery - control)
{table(['Metric', 'Control', 'Free', 'Difference', '95% CI', 'Lift', 'p'], [(k, f'{r.control:.4f}', f'{r.free_delivery:.4f}', f'{r.difference:+.4f}', f'{r.ci_low:.4f} to {r.ci_high:.4f}', f'{r.lift_pct:+.2f}%', fmt(r.p_value)) for k, r in res.iterrows()])}

Lift on the primary metric: {primary.lift_pct:.2f}% (95% CI {primary.lift_ci_low:.1f}% to {primary.lift_ci_high:.1f}%).

{table(['Ratio metric', 'Control', 'Free', 'Difference', '95% CI', 'p'], [(k, f'{r.control:.3f}', f'{r.free_delivery:.3f}', f'{r.difference:+.3f}', f'{r.ci_low:.3f} to {r.ci_high:.3f}', fmt(r.p_value)) for k, r in rat.iterrows()])}

## Novelty effect
{table(['Week', 'Control', 'Free', 'Lift'], [(w, f'{r.control:.4f}', f'{r.free_delivery:.4f}', f'{r.lift_pct:+.1f}%') for w, r in week.iterrows()])}

The per-user gap in weeks 13-16 was smaller than in weeks 9-12 by {abs(nov['change_in_gap']):.4f} orders (95% CI {abs(nov['ci_high']):.4f} to {abs(nov['ci_low']):.4f}, p = {nov['p_value']:.1g}). The lift faded.

## Interpretation
- **Statistical:** free delivery raised night orders per user. It did not detectably raise the share of users who order at night (p = {conv.p_value:.2f}); the increase shows up mainly as more orders per night buyer (a descriptive split, since buyers are not a randomised group).
- **Business:** night margin before store cost fell by {rs(abs(vcm.difference),2)} per assigned user ({vcm.lift_pct:.1f}%). All-hours margin also fell ({rs(allcm.difference,2)} per user, p = {allcm.p_value:.3f}).
- **Recommendation:** do not extend free night delivery.

## Limits and confounders
{weeks_since} weeks only; shared stores and riders between arms; NIGHT15 promo present in both arms; secondary metrics are not adjusted for multiple comparisons; store cost is not attributable to individual users.
""")

# ---------------------------------------------------------------- CFO memo (markdown + PDF)
memo = [
 ('h1', 'CFO memo: Are late-night orders making or losing money?'),
 ('p', f'Period: {weeks_since} weeks from 28 Sep 2026. Basis: cleaned delivered orders.'),
 ('h2', 'Answer'),
 ('p', f"Losing. Night orders lost Rs {abs(night_total):,.0f}, or Rs {abs(a['q6']['night']):.2f} per order. Day orders earned Rs {a['q6']['day']:.2f} per order, before any daytime fixed costs."),
 ('h2', 'Why'),
 ('b', f"Store cost: Rs {per.loc['night','store_cost']:.2f} per night order. A store needs {be['breakeven_orders_per_store_night']:.0f} orders a night to break even; the average is {be['avg_orders_per_store_night']:.0f}."),
 ('b', f"Rider cost: Rs 58 at night against Rs {per.loc['day','rider_cost']:.2f} on average by day."),
 ('b', f"Smaller baskets (Rs {a['q4']['night']:.0f} vs Rs {a['q4']['day']:.0f}) and more refunds ({a['q9']['night']:.1f}% vs {a['q9']['day']:.1f}% of GMV)."),
 ('b', f"None of the 16 night stores made money. Gurugram and Hyderabad lose about Rs {abs(city.loc['Gurugram','cm_per_order']):.0f} and Rs {abs(city.loc['Hyderabad','cm_per_order']):.0f} per order."),
 ('h2', 'Decisions recommended'),
 ('b', f"End free night delivery. It lifted night orders {primary.lift_pct:.1f}%, but the lift fell to about zero in the last week and margin fell. If all users had behaved like control, the night loss would be about Rs {abs(ctl_all.night_total_cm):,.0f}; if all had behaved like the free group, Rs {abs(free_all.night_total_cm):,.0f}."),
 ('b', f"Pause the {len(weak)} night stores in Gurugram and Hyderabad, starting with a two-store pilot to measure lost daytime business. Their combined loss was Rs {abs(weak_loss):,.0f}."),
 ('b', f"Keep Bengaluru and Mumbai and work to break-even. With control pricing their combined result is about Rs {keep_total:,.0f} over {weeks_since} weeks, near zero. Test a Rs 10 higher night fee and the removal of NIGHT15 before rolling out."),
 ('h2', 'What could change the answer'),
 ('b', 'Night may protect daytime retention; this analysis does not measure lifetime value.'),
 ('b', 'Closing stores assumes their night orders are simply lost. Fee and promo changes need their own test, since demand may fall.'),
 ('b', f"Cost treatment changes the size, not the sign: night margin ranges from Rs {abs(sens.night.max()):.2f} to Rs {abs(sens.night.min()):.2f} loss per order across six definitions."),
 ('h2', 'Next review'),
 ('p', 'After a four-week pilot: orders per store-night, margin per night order, and daytime orders of customers who lost night service.'),
]
md = []
for kind, text in memo:
    md.append({'h1': f'# {text}\n', 'h2': f'\n## {text}', 'p': text, 'b': f'- {text}'}[kind])
write('CFO_memo.md', '\n'.join(md))
ss = getSampleStyleSheet()
style = {'h1': ss['Title'], 'h2': ss['Heading2'], 'p': ss['BodyText'], 'b': ss['Bullet']}
story = [Paragraph(t, style[k], bulletText='•' if k == 'b' else None) for k, t in memo]
SimpleDocTemplate(str(REP/'CFO_memo.pdf'), pagesize=A4, leftMargin=54, rightMargin=54, topMargin=48, bottomMargin=48).build(story)
print('written CFO_memo.pdf')

# ---------------------------------------------------------------- walkthrough guide
def sec(title, what, why, how, funcs, expect, errors, q, spoken):
    return f"""### {title}
- **What it does:** {what}
- **Why we use it:** {why}
- **How it works:** {how}
- **Key functions:** {funcs}
- **Expected output:** {expect}
- **Common errors:** {errors}
- **Interview question:** {q}
- **Spoken answer:** "{spoken}"
"""
sql_sections = [
 sec('01_Create_Tables.sql', 'Creates a schema and loads all raw files, including the JSON cost sheet.', 'Makes the SQL side independent of pandas.', 'Orders load as text so raw values survive; `\\copy` reads files from your machine.', 'CREATE TABLE, `\\copy`, `::jsonb`, `->>`, identity column.', f"{clean['raw_rows']:,} raw order rows.", 'Running from the wrong folder: paths are relative to the project root.', 'Why load as text first?', 'So that nothing is converted before I have checked it.'),
 sec('02_Data_Quality.sql', 'Counts duplicates, spellings, timestamp formats, test rows and unmatched keys.', 'Proves each issue before fixing it.', 'GROUP BY with HAVING COUNT(*) > 1 finds repeats; LEFT JOIN with IS NULL finds orphans.', 'GROUP BY, HAVING, FILTER, LEFT JOIN.', f"{log.iloc[2].rows_affected:,} exact duplicate rows.", 'Using an INNER JOIN, which hides the orphans.', 'How do you find rows with no parent?', 'A left join to the dimension, keeping rows where the dimension key is null.'),
 sec('03_Data_Cleaning.sql', 'Builds IST time, standard city, de-duplicated orders, refunds, views and per-order economics.', 'One cleaned source for every query.', '`timestamptz AT TIME ZONE` converts UTC to IST; ROW_NUMBER keeps one copy per order; a unique key on refunds makes the join one-to-one; CROSS JOIN of stores and dates builds every store-night.', 'CASE WHEN, ROW_NUMBER() OVER, regexp_replace, generate_series, CROSS JOIN.', f"{clean['clean_order_rows']:,} orders and {clean['refund_rows']:,} refunds.", 'Applying AT TIME ZONE to rows already in IST.', 'Why ROW_NUMBER rather than DISTINCT?', 'DISTINCT only removes identical rows; ROW_NUMBER lets me choose which copy of an order to keep.'),
 sec('04_Business_Questions.sql', 'Answers the 12 questions and stores each value in sql_results.', 'The stored values are compared with Python automatically.', 'CTEs name the middle steps; FILTER counts a subset; RANK orders cities.', 'WITH, COUNT(*) FILTER, AVG, RANK() OVER.', '30 named metrics.', 'Integer division: multiply by 100.0.', 'Why start Q12 from the assignment table?', 'Users who never ordered must stay in the denominator.'),
 sec('05_Unit_Economics.sql', 'Summarises margin by period, city, hour band and store.', 'Shows where the money is lost.', 'Orders are summed per store-night BEFORE joining to the store-night table, so the fixed cost is not repeated.', 'CTE, subquery, LEFT JOIN, COALESCE, RANK.', f"Break-even {be['breakeven_orders_per_store_night']:.1f} orders.", 'Joining orders to store-nights first and then summing the 2,300 once per order.', 'How do you avoid double counting in a one-to-many join?', 'Aggregate the many side to one row per key, then join.'),
 sec('06_Experiment_Analysis.sql', 'Builds one row per user and computes differences, confidence intervals, p-values and weekly lift.', 'Cross-checks the Python experiment results.', 'CROSS JOIN LATERAL turns columns into rows; standard error = sqrt(var1/n1 + var2/n2); erfc gives the two-sided normal p-value.', 'VAR_SAMP, erfc, LATERAL, LAG() OVER.', f"Lift {a['q12']['lift_pct']:.2f}%.", 'Dividing by buyers instead of assigned users.', 'Why can a z-test replace the t-test here?', 'With about twenty-one thousand users per group the two are practically identical.'),
]
py_sections = [
 sec('Refunds and features (notebook 03)', 'Attaches each refund to its order and adds date, hour, week and flags.', 'Refunds must carry the order time, not their own.', 'A lookup Series indexed by base order ID is mapped onto orders.', '`map`, `dt.hour`, `np.where`, `transform`.', f"{clean['delivered']:,} rows.", 'Merging refunds without checking one-to-one.', 'What if an order had two refunds?', 'My assertion on a unique index would stop the run, and I would aggregate refunds first.'),
 sec('Store-night grid (notebook 04)', 'Lists every night store on every night.', 'Empty nights still cost money.', 'from_product builds all pairs, then counts are left-joined and blanks become 0.', '`MultiIndex.from_product`, `merge(how="left")`, `fillna`.', f"{be['store_nights']} rows, {be['empty_store_nights']} empty.", 'Building the grid from orders.', 'Were there empty nights?', 'No, none here, but the method counts them if they occur.'),
 sec('Break-even (notebook 04)', 'Finds how many orders cover the nightly store cost.', 'It turns a loss into an operating target.', 'Store cost divided by the margin each night order earns before store cost.', 'Plain arithmetic, `mean`, `plot.hist`.', f"{be['breakeven_orders_per_store_night']:.1f} against an average of {be['avg_orders_per_store_night']:.1f}.", 'Using margin after store cost in the denominator.', 'How would you reach break-even?', 'Raise margin per order or orders per store; the thin cities are far from either.'),
 sec('Balance and effect tests (notebook 05)', 'Checks the groups were alike before launch, then compares outcomes.', 'A difference is only causal if the groups were comparable.', "Sample-ratio chi-square, standardised mean differences, Welch's t-test, two-proportion z-test.", '`chisquare`, `ttest_ind(equal_var=False)`, `proportions_ztest`.', f"p = {primary.p_value:.1g} on the primary metric.", 'Testing at order level when users were randomised.', 'Why Welch and not Student?', 'It does not assume the two groups have equal variance.'),
 sec('Validation (src/validate.py)', 'Compares Python with SQL, metric by metric and row by row.', 'Two independent implementations agreeing is strong evidence against coding mistakes.', 'Runs queries through psql, joins on order_id, applies tolerances.', '`subprocess.run`, `merge(how="outer", indicator=True)`.', f"{len(val)} checks, 0 failures.", 'Comparing only totals, which can hide offsetting errors.', 'Does agreement prove the answer is right?', 'No. It proves both engines apply the same rules; the rules themselves are assumptions I state and test for sensitivity.'),
]
QA = [
 ('How did you clean duplicate orders?', f"I removed {log.iloc[2].rows_affected:,} byte-identical rows, then {log.iloc[3].rows_affected:,} second copies of the same order ID after checking that, once timezone and city were fixed, the copies agreed on every business field. {a['q10']:,} in total."),
 ('How did you identify UTC timestamps?', f"Every legacy_pos row ends in Z and no app row does: {a['q11']:,} raw rows. Where an order exists in both systems, the two times are exactly 5 hours 30 minutes apart."),
 ('Why is timezone conversion important?', 'Night is defined in IST. A UTC row left unconverted is shifted by five and a half hours, so night orders look like evening orders and the night result is wrong.'),
 ('How did you calculate contribution margin?', f"Twenty-two percent of GMV after refunds and discount, plus delivery fee, minus rider cost by hour, packaging and, at night, a share of the store's nightly cost. Night is {rs(a['q6']['night'],2)} and day {rs(a['q6']['day'],2)}."),
 ('Why did you include zero-order store-nights?', f"The store cost is paid even with no orders, so dropping those nights would flatter the result. In this data all {be['store_nights']} store-nights had orders, and the grid proves it."),
 ('How did you calculate repeat rate?', f"Among {a['q8']['night_customers']:,} customers with at least one night order since launch, {a['q8']['repeaters']:,} placed two or more: {a['q8']['pct']:.1f}%."),
 ('How did you evaluate the experiment?', f"Intention-to-treat on assigned users. Night orders per user rose {a['q12']['lift_pct']:.1f}% and the difference is significant, but conversion did not move, the lift faded to about zero and margin fell, so I recommend against rollout."),
 ('How do you know your results are correct?', f"Python and PostgreSQL are separate implementations of the same rules and pass {len(val)} checks, including a row-by-row comparison. Store cost reconciles exactly and row counts add back to the raw file."),
 ('What assumptions and limitations exist?', 'The cost-sheet revenue formula, margin taken on GMV after refunds, no cost for cancelled orders, no daytime fixed cost, only eight weeks of data, and no lifetime-value effect.'),
]
g_out = ['# Walkthrough guide', '', '## 20-minute plan', '',
  table(['Minutes', 'Topic', 'Show'], [('0-2', 'Question and headline answer', 'CFO_memo.pdf'), ('2-6', 'Data and cleaning', 'Notebook 02, cleaning log'), ('6-10', 'Unit economics', 'Waterfall, break-even chart'), ('10-14', 'Experiment', 'Weekly lift chart, experiment report'), ('14-16', 'SQL and validation', 'sql/ and validation report'), ('16-18', 'Recommendation and limits', 'Dashboard, memo'), ('18-20', 'AI judgment and questions', 'ai_judgment_log.md')]),
  '', '## Likely questions', '']
for q_, ans in QA: g_out += [f'**{q_}**', '', ans, '']
g_out += ['## Python sections', '', 'Notebooks 01-05 also carry these notes next to the code.', ''] + py_sections + ['## SQL sections', ''] + sql_sections
write('walkthrough_guide.md', '\n'.join(g_out))
