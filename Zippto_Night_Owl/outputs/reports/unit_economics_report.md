# Unit economics: since launch (8 weeks)

**Formula:** 22% x (GMV - refunded GMV - discount) + delivery fee - rider cost by IST hour - packaging - night store share.
Each store-night's cost is split equally over its delivered night orders. Empty store-nights (0 of 896 here) are subtracted from totals.

## Per delivered order (₹)
| Component | Night | Day |
|---|---|---|
| goods margin | 99.29 | 121.69 |
| delivery fee | 11.58 | 15.00 |
| rider cost | 58.00 | 34.81 |
| packaging cost | 7.00 | 7.00 |
| store cost | 70.23 | 0.00 |
| total cm | -24.36 | 94.88 |

## Totals (₹)
|  | Night | Day |
|---|---|---|
| orders | 29,343 | 144,383 |
| gmv | 13,940,154 | 83,063,651 |
| refunded gmv | 378,998 | 1,503,783 |
| net gmv | 13,561,156 | 81,559,868 |
| discount | 318,079 | 1,693,107 |
| total cm | -714,893 | 13,699,482 |

**Night orders are not profitable:** -₹714,893 over 8 weeks.

## City (night orders)
| City | Orders | Margin/order | Total |
|---|---|---|---|
| Hyderabad | 5,061 | -₹54.67 | -₹276,700 |
| Gurugram | 5,239 | -₹53.49 | -₹280,222 |
| Mumbai | 8,973 | -₹12.34 | -₹110,718 |
| Bengaluru | 10,070 | -₹4.69 | -₹47,253 |

## Hour band
| Band | Orders | Margin/order |
|---|---|---|
| 00-03 (night) | 29,343 | -₹24.36 |
| 04-11 | 30,545 | ₹95.25 |
| 12-17 | 49,634 | ₹96.14 |
| 18-21 | 49,548 | ₹95.53 |
| 22-23 | 14,656 | ₹87.68 |

## Break-even
A night order contributes ₹45.87 before store cost, so a store needs **50.1 orders a night**.
The average is 32.7. 101 of 896 store-nights made money and 0 of 16 night stores made money overall.

## Sensitivity to the judgement calls (margin per order, ₹)
The primary case is cost_sheet + margin_on_net_gmv. "brief" is GMV x 22% - discount + fee.
| Formula | Refund treatment | Night | Day |
|---|---|---|---|
| brief | deduct_full_refund | -42.89 | 77.61 |
| brief | ignore_refunds | -29.98 | 88.03 |
| brief | margin_on_net_gmv | -32.82 | 85.74 |
| cost_sheet | deduct_full_refund | -34.44 | 86.76 |
| cost_sheet | ignore_refunds | -21.52 | 97.17 |
| cost_sheet | margin_on_net_gmv | -24.36 | 94.88 |

## Static what-ifs (order volume held fixed; not forecasts)
| Scenario | Night total | Per night order |
|---|---|---|
| Current (as observed) | -₹714,893 | -₹24.36 |
| Charge the control night fee to the free-delivery group | -₹321,043 | -₹10.94 |
| Remove NIGHT15 discount | -₹644,916 | -₹21.98 |
| Raise every night fee by Rs 10 | -₹421,463 | -₹14.36 |

## Limits
- Day margin includes no fixed store cost, so night and day are not fully like-for-like.
- Cancelled orders are assumed to cost nothing.
- Delivery fee is kept when an order is refunded.
