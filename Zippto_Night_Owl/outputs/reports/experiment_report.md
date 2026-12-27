# Experiment report: free night delivery

## Design
- 42,000 customers assigned on 28 Sep 2026; control 20,902, free_delivery 21,098.
- Intention-to-treat. Window: 8 weeks from launch.
- Primary metric: night orders per assigned user. H0: equal means. H1: different means (two-sided, alpha 0.05).
- Test: Welch's t-test (unequal variances, large samples); Mann-Whitney U as a rank-based cross-check; two-proportion z-test for conversion.
- In the data, control paid the night fee and free_delivery paid nothing.

## Balance
| Variable | Control | Free delivery | Std. mean diff | p |
|---|---|---|---|---|
| pre_orders | 3.414 | 3.408 | -0.002 | 0.826 |
| pre_gmv | 1,972.911 | 1,961.779 | -0.006 | 0.534 |
| signup_age_days | 256.569 | 253.617 | -0.026 | 0.009 |
| group size | 20,902.000 | 21,098.000 |  | 0.339 |
| city mix (chi-square) |  |  |  | 0.492 |

Signup age differs with p < 0.05 but the standardised difference is under 0.03, which is negligible. Pre-launch ordering, the best predictor, is balanced.

## Results (difference = free delivery - control)
| Metric | Control | Free | Difference | 95% CI | Lift | p |
|---|---|---|---|---|---|---|
| Night orders per user (primary) | 0.6501 | 0.7467 | +0.0966 | 0.0670 to 0.1262 | +14.85% | 1.7e-10 |
| Day orders per user | 3.4213 | 3.4539 | +0.0326 | -0.0260 to 0.0912 | +0.95% | 0.275 |
| All orders per user | 4.0714 | 4.2006 | +0.1292 | 0.0635 to 0.1949 | +3.17% | 0.00012 |
| Night margin before store cost per user | 38.4422 | 25.7081 | -12.7341 | -14.3469 to -11.1213 | -33.13% | 7.3e-54 |
| All-hours margin before store cost per user | 362.1180 | 354.3653 | -7.7527 | -13.9342 to -1.5712 | -2.14% | 0.014 |
| Night conversion (share of users with 1+ night order) | 0.2118 | 0.2153 | +0.0035 | -0.0043 to 0.0114 | +1.67% | 0.377 |

Lift on the primary metric: 14.85% (95% CI 10.1% to 19.8%).

| Ratio metric | Control | Free | Difference | 95% CI | p |
|---|---|---|---|---|---|
| Night orders per night buyer | 3.070 | 3.469 | +0.398 | 0.329 to 0.467 | 1.4e-29 |
| Average night order value | 474.543 | 475.536 | +0.993 | -4.207 to 6.193 | 0.708 |
| Margin before store cost per night order | 59.130 | 34.429 | -24.701 | -25.862 to -23.541 | 0 |

## Novelty effect
| Week | Control | Free | Lift |
|---|---|---|---|
| 9 | 0.0794 | 0.1084 | +36.6% |
| 10 | 0.0789 | 0.1003 | +27.2% |
| 11 | 0.0851 | 0.0954 | +12.0% |
| 12 | 0.0790 | 0.0904 | +14.4% |
| 13 | 0.0801 | 0.0883 | +10.2% |
| 14 | 0.0815 | 0.0917 | +12.5% |
| 15 | 0.0819 | 0.0880 | +7.5% |
| 16 | 0.0843 | 0.0842 | -0.0% |

The per-user gap in weeks 13-16 was smaller than in weeks 9-12 by 0.0477 orders (95% CI 0.0317 to 0.0637, p = 5e-09). The lift faded.

## Interpretation
- **Statistical:** free delivery raised night orders per user. It did not detectably raise the share of users who order at night (p = 0.38); the increase shows up mainly as more orders per night buyer (a descriptive split, since buyers are not a randomised group).
- **Business:** night margin before store cost fell by ₹12.73 per assigned user (-33.1%). All-hours margin also fell (-₹7.75 per user, p = 0.014).
- **Recommendation:** do not extend free night delivery.

## Limits and confounders
8 weeks only; shared stores and riders between arms; NIGHT15 promo present in both arms; secondary metrics are not adjusted for multiple comparisons; store cost is not attributable to individual users.
