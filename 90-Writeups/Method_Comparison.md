# Comparing methods for withheld overdose deaths

**Final county specification.** Retain all counties, combine unintentional (D1) and undetermined-intent (D4) drug-overdose deaths uniformly, and propagate 0–9 count intervals. Use separately published state totals as an aggregate check and reported-state-rate imputation as a sensitivity analysis.

## What we compared

The 2019 CDC WONDER county extract disabled the display of zero and suppressed values. Contemporary documentation confirms the 0–9 release rule. A missing cause cell can represent a true zero or a suppressed positive count. The verified nationwide query and matching county roster justify that interval for these omissions. Ordinary missing records outside such a verified extract would need separate treatment. The release rule applies separately to D1 and D4. [2019 CDC WONDER documentation](https://downloads.regulations.gov/EPA-HQ-OW-2017-0300-0403/content.pdf#page=1).

**Bounds.** Keep published counts exact and give each omitted count the full 0–9 interval. Propagate the endpoints through annual population-weighted rates and the existing regression contrasts. Interval width reflects uncertainty about counts. It is separate from sampling uncertainty or differences in death certification.

**Reported-state-rate imputation.** Laura’s code in `origin/models` at `a5af53b` divides the published deaths by the population of the reporting counties in the same state and year. It multiplies that rate by the omitted county’s population, rounds down, and caps the result at nine. We reproduced the D1 calculation and applied the same rule separately to D4. The direct formula has no donors in **28 of 160** state-year-intent groups (3 D1 and 25 D4), leaving **1,239 of 6,437** omitted cells unresolved. To compare the same county roster, we report two extensions. One retains intervals in those groups. The other uses the population-weighted reported rate from other years in the same state and intent. The pooled fallback borrows across policy periods and is a sensitivity analysis.

## Validation

We separately queried the public CDC WONDER **Underlying Cause of Death, 1999–2020** release, grouping by state and year and filtering to D1 plus D4, ages and demographics unrestricted, for the eight study states in 2006–2015. The 80 published counts and source populations are archived in `00-Source_Data/wonder_d1_d4_state_year.csv`. This is a separate aggregation of vital records from a later release. It supplies exact published state totals. It cannot validate individual withheld county counts. Comparisons use the original study populations as denominators. [CDC WONDER query](https://wonder.cdc.gov/ucd-icd10.html?lv=true).

| Validation measure | Result |
| --- | ---: |
| Full-county bounds covering a published state total | 80 of 80 |
| State-rate intervals with bounds only for empty donor groups covering a published total | 20 of 80 |
| State-rate fill with pooled fallback, mean absolute state-year error | 63.8 deaths |
| State-rate fill with pooled fallback, state-year RMSE | 104.0 deaths |
| State-rate fill with pooled fallback, mean signed state-year error | +55.1 deaths |

The full-county bounds averaged 724.2 deaths in width at the state-year level, or 19.9 deaths per 100,000 on the study denominators. Their coverage comes with substantial uncertainty, especially for small populations.

The uncapped projection of the reporting-county rates exceeded the state total in 50 of the 52 state-years with donors in both intent categories. Reporting depends on the death count, so those donors can overrepresent higher rates. Rounding lowered the proposed fill by an average of 0.45 deaths per supported omission before capping. The cap affected 386 of 5,198 supported omissions. The overall positive benchmark bias persisted.

County-level checks masked published counts below 20 and 30 in turn, using caps of 19 and 29. The thresholds allow a count to be both known and withheld in the exercise. We also used 100 independent binomial-thinning replicates at each of two retention fractions (25% and 50%, fixed seed 20261210), re-applying the real 10-death release cutoff in each replicate. For every test, all below-cutoff counts were removed before fitting rates. The synthetic counts retain the original exposure and county population. Only originally published cells are eligible for assessment, which limits direct validation of small counties and the real omissions.

| Holdout experiment | Imputation coverage | MAE | RMSE | Signed bias |
| --- | ---: | ---: | ---: | ---: |
| Published 10–19 counts | 88.9% | 4.11 | 5.04 | −0.23 |
| Published 10–29 counts | 86.7% | 5.90 | 7.41 | +1.33 |
| 25% thinning | 87.4% | 2.20 | 2.82 | +0.51 |
| 50% thinning | 89.2% | 2.22 | 2.83 | +0.05 |

Errors are in deaths and use only held-out cells with a donor-based prediction. The CSV also reports errors by state, year, intent, and county size, plus aggregate errors for the scored subset of each held-out state-year-intent group. For 50% thinning, the method averaged −1.82 deaths of error in counties of 25,000–99,999 and +1.09 in counties of 100,000 or more. Only one distinct published cell from a county under 25,000 was eligible for the small-county thinning results. Bounds covered all masked counts by construction. The widths were 19 and 29 in the raised-threshold tests and 9 in the thinning tests.

## Policy comparisons

Both methods retain the same 403 counties and population denominators in the full-roster fits. This gives 1,630 county-years for Florida’s regression design and 2,400 for Washington’s. The shorter descriptive windows contain 1,141 and 1,680 county-years. State totals use the same population denominators. The benchmark trend contrast gives the specification 2 point estimate because its regressors vary only by treatment group and year. County fixed-effects inference still requires county data.

| Method | FL pre–post | WA pre–post | FL three-year trend | WA three-year trend |
| --- | ---: | ---: | ---: | ---: |
| Full-county bounds | −14.4 to +7.7 | −15.7 to +14.7 | −38.6 to +22.0 | −35.2 to +37.8 |
| State-rate fill, bounds in empty groups | −4.1 to −1.7 | −5.6 to +2.9 | −8.3 to −4.8 | −9.0 to +6.2 |
| State-rate fill with pooled fallback | −3.4 | −0.4 | −7.1 | +1.4 |
| Published state totals | −3.6 | −0.7 | −8.8 | +0.7 |

All contrasts are in deaths per 100,000 residents. The pooled fallback’s county-clustered 95% intervals are −11.1 to −3.2 for Florida and −1.4 to +4.2 for Washington. Those intervals condition on the filled counts. The published state aggregates corroborate a relative decline in Florida and a small, model-dependent comparison for Washington. They do not establish causation or recover any county-level pattern. The sparse donor groups, poor coverage of the state benchmark by the narrower imputation ranges, and aggregate errors favor keeping bounds as the primary county analysis. The shipment conclusions and Maryland’s harmonized definition are preserved.

## Reproduce

With the project requirements and Git LFS data installed, run from the repository root:

```sh
python 20-Python_Code/mortality_analysis.py
python 20-Python_Code/validate_suppression_methods.py
python 20-Python_Code/plot_mortality.py
```

These commands use the verified Git LFS panel. Add `--source-dir /path/to/US_VitalStatistics` to either analysis script to check its released counts against the original course extracts.

`suppression_method_comparison.csv` contains `holdout`, `observed_support`, `state_year`, `benchmark_summary`, and `benchmark_contrast` sections. `mortality_sensitivity_results.csv` contains the complete county model outputs. The comparison figure uses the study denominators and contains state-level benchmark points only.
