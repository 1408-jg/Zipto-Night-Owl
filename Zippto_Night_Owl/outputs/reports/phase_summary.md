# Phase-by-phase summary

Code is in the listed files. Full execution output is in outputs/reports/logs/ and saved inside each notebook.

## Phase 1 Inspection

**Files:** notebooks/01_Data_Understanding.ipynb, src/01_Data_Understanding.py, outputs/reports/data_dictionary.md, outputs/reports/phase1_inspection_report.md

**Validation:** File shapes and keys confirmed with shell tools.

**Remaining issues:** None.

**Output, end of `01_Data_Understanding`:**
```
source_system                
app            238025       0
legacy_pos          0  102224
exact duplicates 1133 | duplicates after normalising 3702 | repeated order_id rows 3702
refund rows (deduplicated): 10005 | matched: 10005 | original status: <StringArray>
['DELIVERED']
Length: 1, dtype: str
refunds per order, max: 1 | refund share of GMV: 0.2 to 1.0
refund timestamp lag in hours: 6.0 to 6.0
refunds whose own night/day differs from the order: 4303
order period (IST): 2026-08-03 06:00:31 to 2026-11-22 23:59:33
night orders before launch: 0
night orders at non night-enabled stores: 0
store-nights: 896 | with zero delivered orders: 0 | min/max orders: 10 66
```

## Phase 2-3 Quality and cleaning

**Files:** notebooks/02_Data_Cleaning.ipynb, src/02_Data_Cleaning.py, data/cleaned/, outputs/reports/data_quality_report.md

**Validation:** Raw rows reconcile to duplicates + test + refunds + orders.

**Remaining issues:** None.

**Output, end of `02_Data_Cleaning`:**
```
duplicate rows removed: 3702
                                    issue  ...  rows_after
0             Inconsistent city spellings  ...      340249
1            UTC and IST timestamps mixed  ...      340249
2                    Exact duplicate rows  ...      339116
3  Repeated order_id (same business data)  ...      336547
4                             Test orders  ...      335647
5         Refunds stored as negative rows  ...      325642
6                        Cancelled orders  ...      325642

[7 rows x 4 columns]
```

## Phase 4 Features and EDA

**Files:** notebooks/03_EDA_and_Feature_Engineering.ipynb, src/03_EDA_and_Feature_Engineering.py, data/processed/orders_features.csv, outputs/charts/

**Validation:** Weeks fall in 1-16; refunds join one-to-one.

**Remaining issues:** On-time rates are not like-for-like (15 vs 10 minute promise).

**Output, end of `03_EDA_and_Feature_Engineering`:**
```
SMUM05      6233  3509164.25  ...        66.48             2.05

[5 rows x 6 columns]
        orders    net_gmv  ...  on_time_pct  refund_rate_pct
count   240.00     240.00  ...       240.00           240.00
mean    723.86  396337.60  ...        68.87             1.93
std     214.58  117225.71  ...         1.88             0.51
min     470.00  252899.13  ...        64.27             0.67
25%     512.75  280360.81  ...        67.72             1.63
50%     696.00  379448.14  ...        68.93             1.93
75%     932.00  507601.39  ...        70.16             2.25
max    1034.00  579888.29  ...        74.51             4.05

[8 rows x 6 columns]
```

## Phase 5 Business questions and unit economics

**Files:** notebooks/04_Business_Analysis.ipynb, src/04_Business_Analysis.py, outputs/reports/12_business_answers.md, outputs/reports/unit_economics_report.md

**Validation:** Allocated plus empty-night store cost equals the total.

**Remaining issues:** Revenue formula and refund treatment are judgement calls; all six variants are reported.

**Output, end of `04_Business_Analysis`:**
```
Name: cm_per_order, dtype: float64
Hyderabad -54.673071803991306
7687 8968 85.71587867975022
night_day
day      1.810398
night    2.718752
dtype: float64
3702
102224
                  users  night_orders  per_user
experiment_group                               
control           20902       13589.0  0.650129
free_delivery     21098       15754.0  0.746706
14.854997818945147
```

## Phase 6 SQL and validation

**Files:** sql/01 to sql/06, src/validate.py, outputs/reports/validation_report.md

**Validation:** 69 checks passed, 0 failed.

**Remaining issues:** Tested on PostgreSQL 16 on Linux; not tested on Windows.

**Output, end of `02_Data_Quality`:**
```

--- Test orders
 customer_id | row_count | min_gmv | max_gmv 
-------------+-----------+---------+---------
 C_TEST_QA   |       917 |     1.0 |     1.0
(1 row)

--- Unmatched foreign keys (LEFT JOIN, keep rows with no parent)
   key    | unmatched 
----------+-----------
 store    |         0
 rider    |         0
 customer |       917
(3 rows)
```

**Output, end of `03_Data_Cleaning`:**
```
 raw_rows | after_dedup | clean_orders | refunds | delivered 
----------+-------------+--------------+---------+-----------
   340249 |      336547 |       325642 |   10005 |    316981
(1 row)
```

**Output, end of `04_Business_Questions`:**
```
 q8_repeat_rate_pct             |       85.7159
 q8_repeaters                   |     7687.0000
 q9_refund_rate_pct_day         |        1.8104
 q9_refund_rate_pct_night       |        2.7188
 q10_duplicate_rows_removed     |     3702.0000
 q11_utc_raw_rows               |   102224.0000
 q12_lift_pct                   |       14.8550
 q12_night_orders_control       |    13589.0000
 q12_night_orders_free_delivery |    15754.0000
 q12_per_user_control           |        0.6501
 q12_per_user_free_delivery     |        0.7467
 q12_users_control              |    20902.0000
 q12_users_free_delivery        |    21098.0000
(30 rows)
```

**Output, end of `05_Unit_Economics`:**
```
 SBEN02   | Bengaluru |   2494 |       -13942 |          4
 SMUM02   | Mumbai    |   2311 |       -21480 |          5
 SMUM00   | Mumbai    |   2169 |       -28250 |          6
 SMUM01   | Mumbai    |   2248 |       -28377 |          7
 SMUM03   | Mumbai    |   2245 |       -32610 |          8
 SHYD03   | Hyderabad |   1298 |       -67642 |          9
 SGUR02   | Gurugram  |   1308 |       -68146 |         10
 SHYD01   | Hyderabad |   1263 |       -69080 |         11
 SHYD02   | Hyderabad |   1240 |       -69563 |         12
 SHYD00   | Hyderabad |   1260 |       -70416 |         13
 SGUR03   | Gurugram  |   1322 |       -70497 |         14
 SGUR01   | Gurugram  |   1340 |       -70707 |         15
 SGUR00   | Gurugram  |   1269 |       -70873 |         16
(16 rows)
```

**Output, end of `06_Experiment_Analysis`:**
```
(5 rows)

--- Weekly night orders per assigned user (novelty check)
 order_week | control | free_delivery | lift_pct | change_vs_prior_week 
------------+---------+---------------+----------+----------------------
          9 | 0.07937 |       0.10840 |    36.57 |                     
         10 | 0.07889 |       0.10034 |    27.19 |                -9.39
         11 | 0.08511 |       0.09536 |    12.05 |               -15.14
         12 | 0.07904 |       0.09044 |    14.42 |                 2.38
         13 | 0.08014 |       0.08830 |    10.19 |                -4.23
         14 | 0.08148 |       0.09167 |    12.51 |                 2.32
         15 | 0.08186 |       0.08797 |     7.47 |                -5.04
         16 | 0.08425 |       0.08423 |    -0.03 |                -7.50
(8 rows)
```

## Phase 7 Experiment

**Files:** notebooks/05_Experiment_Analysis.ipynb, src/05_Experiment_Analysis.py, outputs/reports/experiment_report.md

**Validation:** Group means and counts match SQL.

**Remaining issues:** Eight weeks only; signup age slightly imbalanced (standardised difference under 0.03).

**Output, end of `05_Experiment_Analysis`:**
```
experiment_group  control  free_delivery  lift_pct
order_week                                        
9                  0.0794         0.1084   36.5735
10                 0.0789         0.1003   27.1882
11                 0.0851         0.0954   12.0466
12                 0.0790         0.0904   14.4234
13                 0.0801         0.0883   10.1906
14                 0.0815         0.0917   12.5093
15                 0.0819         0.0880    7.4668
16                 0.0843         0.0842   -0.0289
```

## Phase 8-9 Documents and walkthrough

**Files:** outputs/reports/CFO_memo.pdf, outputs/dashboard.html, outputs/reports/walkthrough_guide.md, README.md, outputs/reports/ai_judgment_log.md, run_all.sh

**Validation:** Full rebuild from raw files reproduced identical answers.

**Remaining issues:** A separate reviewer agent stopped at a usage limit, so no independent review of the written claims was completed. No Power BI .pbix file (the dashboard is HTML).