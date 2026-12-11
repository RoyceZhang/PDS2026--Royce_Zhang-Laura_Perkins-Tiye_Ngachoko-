# Difference-in-differences models

Script: `20-Python_Code/30-diff-in-diff-models.py`
Outputs: `30-Exported_Files/20-Models/`

## Running it

```
git lfs pull          # once: the merged Parquet files are Git LFS placeholders until pulled
python 20-Python_Code/30-diff-in-diff-models.py
```

| Option | Effect |
|---|---|
| `--unweighted` | Ordinary least squares instead of population-weighted least squares |

The data comes from `10-Clean_Data/merged_county_year_unintentional.parquet`.

The script fits 8 models: 2 treated states × 2 outcomes × 2 specifications.

## Policy memo results

Table B2 uses `b5 + 3 × b7`, the difference between the fitted
treated–comparison gap three years after policy and the extrapolated pre-policy gap.
For shipments, use `did_contrasts_weighted.csv` and `did_sample_weighted.csv`.
The regression uses observed shipment outcomes in 2006–2015. The shorter-window
figures assign zero where ARCOS records no eligible shipments.

For the memo's primary mortality results, run these commands from the repo
root after `git lfs pull` and `pip install -r requirements.txt`:

```sh
python 20-Python_Code/mortality_analysis.py
python 20-Python_Code/validate_suppression_methods.py
python 20-Python_Code/plot_mortality.py
```

The commands use the verified Git LFS county panel. The original WONDER text files
are supplied separately. Pass `--source-dir /path/to/US_VitalStatistics` to either
analysis script to check the export settings and confirm the released D1 and D4 counts
on the Census roster. The primary outcome sums unintentional and undetermined
drug-overdose deaths in every state. Each omitted category count is bounded
independently from 0 to 9. The two linear regression specifications below are
applied to the full roster. Each coefficient or contrast is a linear weighted
sum of outcomes, so its extrema use the low or high endpoint according to the
sign of its observation weight. Each coefficient's bounds are marginal.

`mortality_sensitivity_results.csv` includes annual mean-gap contrasts
(`annual_gap_change`), level models and trend models. Only the annual
descriptive comparison uses the shorter plot windows. It gives equal weight to
each year within its period. The scenario columns select D1 only or D1 + D4,
all controls or Florida without Maryland, and full-roster bounds, uniform
imputation, available cases or a fixed reporting sample. A status explains
comparisons with insufficient data support. `exact_county_years` counts rows
with all components of that scenario observed. Imputation averages 200 draws
using a fixed seed and combines within- and between-draw variance. Its
intervals are conditional on the imputation model and county clustering.
The primary bounds quantify missing-count uncertainty rather than sampling
uncertainty. The annual bounds and coverage tables supply the report figures
and describe the sample's population coverage.

The `state_rate_partial` rows plug in Laura’s same-state, same-year rate
where it exists and retain count bounds for empty donor groups.
`state_rate_pooled` uses an across-year rate to complete those groups. See
[the empirical comparison](Method_Comparison.md) for the holdouts, separate
WONDER state totals, and the interpretation of conditional regression intervals.

## Existing D1 model and shared regression design

| | Florida | Washington |
|---|---|---|
| Policy year (`year_c = 0`) | 2010 | 2012 |
| Pre-period | 2006–2009 (4 years) | 2006–2011 (6 years) |
| Post-period | 2010–2015 (6 years) | 2012–2015 (4 years) |
| Comparison states | RI, MD, PA | CA, MT, MN |

- Comparison states come from `STUDY_GROUPS` in `20-Python_Code/states.py`. If you edit them there, the models update automatically.
- The policy year itself counts as post (`post = 1`). This puts the intercept for the post period at `year_c = 0`, as in the handout.
- The window ends in 2015 because that is the last year in which every merged source (mortality, population, SNAP) has data.

## Input variables (from the merged county-year panel)

One row per county per year (`fips` × `year`).

| Variable | Type | Meaning |
|---|---|---|
| `fips` | text, 5 digits | County FIPS code (state + county, leading zeros kept). Fixed effects and clustering use it. |
| `state` | text | Two-letter state abbreviation |
| `year` | integer, 2006–2015 | Calendar year |
| `population` | number | July 1 county population (Census PEP). The regression weight. |
| `mme_per_capita` | number | **Outcome 1.** Opioid shipments in morphine milligram equivalents (MME) per resident: `total_mme / population` (ARCOS) |
| `unintentional_overdose_death_rate` | number | **Outcome 2.** Unintentional drug overdose deaths per 100,000 residents: `unintentional_overdose_deaths / population × 100,000` (Vital Statistics cause code D1) |

**Why unintentional deaths only:** the study models unintentional drug overdoses (code D1), the accidental deaths most directly tied to the supply of prescription opioids. Suicides (D2), homicides (D3) and deaths of undetermined intent (D4) are excluded. This also keeps more counties: an all-intents total exists only where all four categories are reported, but the D1 count is often reported on its own.

## Constructed model variables

`T` = treated state (FL or WA). `C` = comparison states.

| Variable | Values | Meaning |
|---|---|---|
| `policy_state` | 0 / 1 | 1 if the county is in the treated state (handout: *policy_state*) |
| `year_c` | integer | Years relative to the policy: `year − policy year`. FL: −4 … 5; WA: −6 … 3 (handout: *year*) |
| `post` | 0 / 1 | 1 from the policy year on (handout: *post*) |
| `year_x_policy` | integer | `year_c × policy_state` |
| `post_x_policy` | 0 / 1 | `post × policy_state` |
| `post_x_year` | integer | `post × year_c` |
| `post_x_year_x_policy` | integer | `post × year_c × policy_state` |

## Specification 1: level change only

```
Y = a + county FE + b1·post + b2·post_x_policy + e
```

| Term | Meaning |
|---|---|
| `C(fips)` | County fixed effects: each county's own average level. They absorb `policy_state`, so it has no separate term. Not listed in the output. |
| `post` (b1) | Change from pre to post in comparison counties |
| `post_x_policy` (b2) | **DiD estimate:** extra change in treated counties beyond the comparison counties |

This compares average levels before and after. It ignores trends, so it is biased if treated and comparison states were already diverging before the policy.

## Specification 2: level and trend changes

```
Y = a + b1·policy_state + b2·year_c + b3·year_x_policy
      + b4·post + b5·post_x_policy + b6·post_x_year + b7·post_x_year_x_policy + e
```

| Term | Coefficient | Meaning |
|---|---|---|
| `Intercept` | a | Comparison states' level at `year_c = 0`, pre-trend line |
| `policy_state` | b1 | Treated − comparison gap in level at `year_c = 0`, pre-period |
| `year_c` | b2 | Comparison states' slope before the policy |
| `year_x_policy` | b3 | Pre-period slope difference (T − C). **Check of parallel trends:** close to 0 supports the design. |
| `post` | b4 | Jump in comparison states at the policy year |
| `post_x_policy` | b5 | **DiD level change:** extra jump in the treated state at the policy year |
| `post_x_year` | b6 | Change in comparison states' slope after the policy |
| `post_x_year_x_policy` | b7 | **DiD slope change:** extra change in the treated state's slope after the policy |

## Post-regression contrasts (`did_contrasts_*.csv`)

These are combinations of coefficients with their own standard errors, computed with `t_test`.

| Quantity | Formula | How to read it |
|---|---|---|
| Level change | b5 | Policy effect right at the policy year |
| Slope change | b7 | Policy effect on the yearly trend |
| Effect vs. pre-trend, *k* years after | b5 + k·b7 | Treated state's outcome *k* years after, minus where its pre-policy trend relative to the comparison states would have put it. Reported for every post year. |
| DiD, 2 years after vs. 1 year before | 3·b3 + b5 + 2·b7 | The handout's example comparison |

**Correction to the handout.** The handout gives the last line as b3 + b5 + 2·b7. Subtracting the gap 1 year before (b1 − b3) from the gap 2 years after (b1 + 2·b3 + b5 + 2·b7) gives **3·b3** + b5 + 2·b7. A simulation with known coefficients confirms the corrected version. The 3·b3 term is the divergence the pre-existing trend difference alone would produce over those 3 years. So "effect vs. pre-trend" (b5 + k·b7) is the cleaner measure of the policy's effect, and the two are equal when b3 = 0.

## Estimation choices

- **Weights:** population-weighted by default, so large counties count more than tiny ones and the estimates reflect the average resident. Use `--unweighted` as a robustness check.
- **Standard errors:** clustered by county, which allows for correlation within a county across years. The policy varies at the state level, and each design has only 4 states, so state-clustered standard errors would be unreliable, but county clustering may understate the uncertainty. Report this as a limitation.
- **Missing outcomes:** county-years with a missing outcome are dropped from that model and are **not** filled in (see the README's missing-data rule). Vital Statistics suppresses counts under 10, so small counties drop out of the unintentional death models more often, and the mortality estimates mostly reflect larger counties. `did_sample_*.csv` reports, for each model, how many county-years and counties were used out of how many possible.

## Output files

In `30-Exported_Files/20-Models/`, with the suffix `_weighted` or `_unweighted`:

| File | Contents |
|---|---|
| `did_coefficients_*.csv` | Every coefficient (county fixed effects excluded) with standard error, p-value and 95% CI. Columns: `term`, `estimate`, `std_error`, `p_value`, `ci_low`, `ci_high`, `spec`, `treated`, `outcome` |
| `did_contrasts_*.csv` | The post-regression quantities above, same columns plus `quantity` |
| `did_sample_*.csv` | County-years and counties used per model |
