> This product uses the Census Bureau Data API but is not endorsed or certified by the Census Bureau.

# Opioid policy evaluation: county-year data

This folder contains Royce's cleaning and integration contribution for the FL
and WA policy project. It supplies an eight-state 2006–2015 county panel for
pre-post and difference-in-differences analysis.

| Treated state | Controls | Years used for MME matching | Policy screening through |
|---|---|---|---|
| Florida | Rhode Island, Maryland, Pennsylvania | 2006–2009 | 2013 |
| Washington | California, Montana, Hawaii | 2006–2011 | 2015 |

The Florida control selection applies to an analysis that ends in 2013. The
master data also retain 2014–2015 for other uses. Review Rhode Island's 2015
mandatory PDMP policy before extending Florida's window.

## How we selected controls

1. Within each state and pre-policy window, keep the same counties across
   years by requiring an observed MME total in every year. Compute each
   year's MME per person as the sum of county MME divided by the sum of those
   counties' populations. Require at least 95% population coverage in every
   year of the window.
2. Center each state's series by **subtracting** its own arithmetic mean of
   the annual pre-policy MME rates. This keeps the units in mg MME per person.
   For each candidate, subtract the treated state's centered rate from the
   candidate's centered rate in each year. Square those gaps, average them
   over the pre-policy years, and take the square root. Lower root mean squared
   error (RMSE) indicates a closer pre-policy fit. A group's yearly rate for
   this comparison is the equal-weight mean of its members' centered rates.
3. Rank the candidates by full-window RMSE and screen for overlapping opioid
   supply policies from 2006 through the case's screening end year above.
   The initial pool excludes both treated states, Alaska under the project
   instructions, Texas because of its earlier policy intervention, and D.C.

The [policy exclusion log](00-Source_Data/control_policy_exclusions.csv) lists
each excluded candidate by case, with the policy, effective date and source.
Kentucky had mandatory PDMP checks and pain-clinic regulation in July 2012.
Delaware had mandatory PDMP checks in March 2012. West Virginia had pain-clinic
regulation in June 2012 and mandatory PDMP checks in May 2013. The main source
is [Lee et al., supplement eTable 7](https://jamanetwork.com/journals/jamanetworkopen/fullarticle/2776301).

### Hawaii and Minnesota for Washington

Minnesota ranks third among individual screened candidates and Hawaii ranks
fourth. Hawaii originally got the third spot in the group with California and
Montana because that group fit the last three pre-policy years slightly better.
Minnesota also authorized its Opioid Prescribing Improvement Program in 2015,
the final Washington analysis year. Minnesota released the prescribing
guidelines in 2018, so the 2015 authorization was treated as a consideration in
choosing the group. [Minnesota DHS program and release dates](https://content.govdelivery.com/accounts/MNDHS/bulletins/1ec654b)

| Washington pre-policy window | CA, MT, HI RMSE | CA, MT, MN RMSE |
|---|---:|---:|
| 2006–2011 | 20.90 | 20.45 |
| 2009–2011 | 19.12 | 20.38 |
| 2006–2010 | 13.15 | 10.82 |

For a joint MME and D1 analysis, Minnesota is a strong alternative. The
assigned mortality files report D1 for 65 of its 870 county-years across 87
counties, compared with 19 of 50 county-years across 5 counties in Hawaii.
Minnesota has more observations in absolute terms and a smaller share of
county-years with observed D1. The MME score itself uses neither mortality
coverage nor geography. Compare the two groups when assessing sensitivity to
the Washington control choice.

### Reproduce the rankings

The script uses the included [state-year screening inputs](00-Source_Data/control_mme_state_year.csv),
derived from the 49-state ARCOS and Census population panel. Each window has
its own balanced set of counties. Pass `--county-panel` with a nationwide
county-year Parquet to rebuild the state-year inputs.

```bash
python 20-Python_Code/select_controls.py --treated FL
python 20-Python_Code/select_controls.py --treated WA
python 20-Python_Code/select_controls.py --wa-groups
```

## Contents

| Location | Files |
|---|---|
| `20-Python_Code/` | ARCOS, mortality, and Census input preparation, crosswalk construction, panel assembly, and validation |
| `10-Clean_Data/` | ARCOS county/drug tables, strict and D1 mortality tables, strict and D1 merged panels, crosswalk, and three covariate inputs |
| `00-Source_Data/nber.csv` | Existing NBER county reference used by the crosswalk script |
| `00-Source_Data/control_mme_state_year.csv`, `00-Source_Data/control_policy_exclusions.csv` | State-year inputs and dated exclusions used for control selection |
| `30-Exported_Files/data_quality_report.md` | Actual coverage, matching, validation, and limitations |
| `data_dictionary.md` | All 49 merged columns, units, sources, and missingness |

No raw ARCOS ZIP, raw course mortality files, temporary checkpoints, old partial
panels, or run logs are included. There are no required external audit JSON files.
Generated Parquet files contain provenance in their `pds_pipeline` metadata.

## Data and units

- Unit: one county-year; text `fips` contains five digits, including leading zeros.
- Both merged panels preserve **321 counties × 10 years = 3,210 rows**, with 49 columns.
- ARCOS shipments are a proxy for local supply. See the
  [data quality report](30-Exported_Files/data_quality_report.md) for counts
  and county-level coverage.
- The patient-facing S-sales recipient list is explicit in `clean_arcos.py`.
  Distributors, reverse distributors, laboratories, manufacturers, mail-order,
  and central-fill recipients are excluded from the local supply definition.
- MME uses the supplied transaction total. A 100,000-row source sample matched
  `CALC_BASE_WT_IN_GM * 1000 * MME_Conversion_Factor` within numerical tolerance.
  Raw dates are ISO `YYYY-MM-DD`. Drug names and missing-aware counts are retained.
- Population/race and SNAP follow the definitions in Laura's ACS branch.
  PEP covers small counties for the full study period. Hispanic ethnicity overlaps
  the race categories. SNAP counts July recipients. The county-level LAUS input
  comes from Tiye's BLS preparation. SNAP and LAUS values for Kalawao County,
  Hawaii, are missing for 2006–2015 and remain missing in the panel.
- Shares are fractions, LAUS rates are percentages, and mortality rates are
  deaths per 100,000 persons. No complete-case deletion or zero imputation occurs.

## Mortality endpoint decision

The assigned source reports drug-overdose categories D1 (unintentional,
X40–X44), D2 (suicide, X60–X64), D3 (homicide, X85), and D4 (undetermined,
Y10–Y14) separately. D9 and alcohol/non-drug categories are excluded. These
counts do not identify opioid involvement. The extract omits both small and
zero counts, so an absent category is unknown, not a confirmed zero.

- `mortality_county_year.parquet` and `merged_county_year.parquet`: strict
  all-intents totals require all four components. None are complete in this
  extract, so generic `overdose_deaths` remains NaN for all 3,210 county-years.
- Files ending `_unintentional.parquet`: explicit D1-only alternatives with
  **1,346 observed unintentional drug-overdose counts**. They retain missing
  county-years and include the definition column. This endpoint is not yet a
  final group decision.
- Component counts and the sum of reported components remain in both versions.
  The latter is a lower bound and must not be presented as an exact total.

## Reproduce from the included aggregates

Python 3.10+ and the packages in `requirements.txt` are required. Run from the
project root:

```bash
git lfs pull
python -m pip install -r requirements.txt
python 20-Python_Code/build_crosswalk.py
python 20-Python_Code/merge_data.py
python 20-Python_Code/validate_data.py --self-test
python 20-Python_Code/validate_data.py
```

These commands do not open the raw ARCOS ZIP. The default merger writes both
strict and D1 panels. `--endpoint strict` or `--endpoint unintentional` writes
only the explicitly selected version, preserving its filename suffix.

To regenerate from raw inputs kept outside Git, set `ARCOS_INPUT` and
`MORTALITY_DIR` to your own local paths. Set `SNAP_INPUT` to the Census SAIPE
county SNAP CSV used by the `acs` branch (`00-Source_Data/saipe_snap.csv`).
`prepare_covariates.py` downloads the Census population inputs or reads them
from a local directory when you pass `--pep-dir`.

```bash
python 20-Python_Code/prepare_covariates.py --snap-input "$SNAP_INPUT"
python 20-Python_Code/build_crosswalk.py
python 20-Python_Code/clean_mortality.py --input-dir "$MORTALITY_DIR"
python 20-Python_Code/clean_arcos.py --input "$ARCOS_INPUT"
python 20-Python_Code/merge_data.py
python 20-Python_Code/validate_data.py
```

The ARCOS script streams the ZIP member without extracting the full TSV. The
archive contains 759,908,394 records. For a small test, add
`--max-chunks 1 --output-dir /tmp/pds-arcos-sample`. The merger requires
full-input ARCOS aggregates for all eight configured states.

## Remaining team work

FL's assigned policy year is 2010 and WA's is 2012. Preserve 2006–2015 in the
master. The final analysis must define the intervention-year treatment, the
mortality endpoint, and the model. Income and BEA RPP remain unresolved design
items.

Track generated Parquet files through Git LFS.
