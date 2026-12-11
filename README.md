> This product uses the Census Bureau Data API but is not endorsed or certified by the Census Bureau.

# Opioid prescribing policies: effect on shipments and overdose deaths

**Question:** What was the effect of opioid prescribing regulations in Florida (2010) and
Washington (2012) on (1) the volume of opioids shipped and (2) drug overdose deaths?

**Approach:** pre-post and difference-in-differences comparisons against control states,
using one row per **county-year** (2006–2015).

Team: Royce Zhang, Laura Perkins, Tiye Ngachoko

## Final report and review materials

[Final report (PDF)](90-Writeups/Opioid_Policy_Memo_Final.pdf) · [Editable report (Word)](90-Writeups/Opioid_Policy_Memo_Final.docx)

The final analysis uses full-county mortality bounds and combines unintentional and
undetermined-intent drug-overdose deaths in every state.

- [Methodological decisions and sensitivity checks](90-Writeups/Methodological_Decisions.md)
- [WONDER benchmark and suppression-method comparison](90-Writeups/Method_Comparison.md) · [Results CSV](30-Exported_Files/20-Models/suppression_method_comparison.csv)
- [Mortality sensitivity results](30-Exported_Files/20-Models/mortality_sensitivity_results.csv)
- [Figures and figure guide](30-Exported_Files/figures/FIGURES.md)
- [Reproduction commands and model definitions](90-Writeups/did_models.md)

## Repository layout

| Folder                 | Contents                                                                                                                            |
| ---------------------- | ----------------------------------------------------------------------------------------------------------------------------------- |
| `00-Source_Data/`    | Small raw inputs only. Large raw files (ARCOS ZIP, mortality text files, LAUS Excel, map boundaries) stay local and are git-ignored |
| `10-Clean_Data/`     | Cleaned and merged Parquet files (tracked with Git LFS)                                                                             |
| `20-Python_Code/`    | All scripts; options and details are in the comment at the top of each file                                                         |
| `30-Exported_Files/` | Data quality report and figures                                                                                                     |
| `90-Writeups/`       | Final report, methods, and backwards design                                                                                          |
| `data_dictionary.md` | Every column in the merged panel: units, source, meaning of missing values                                                          |

## Data

| Dataset                | Source                                           | Clean file (`10-Clean_Data/`)                                   | Script                    | Owner        |
| ---------------------- | ------------------------------------------------ | ----------------------------------------------------------------- | ------------------------- | ------------ |
| Opioid shipments       | Washington Post ARCOS, 2006–2019                | `arcos_county_year.parquet`, `arcos_county_year_drug.parquet` | `clean_arcos.py`        | Royce        |
| Overdose deaths        | US Vital Statistics (course extract), 2003–2015 | `mortality_county_year*.parquet`                                | `clean_mortality.py`    | Royce        |
| County crosswalk       | NBER county FIPS file                            | `county_crosswalk.parquet`                                      | `build_crosswalk.py`    | Royce        |
| Population and race    | Census Population Estimates (PEP)                | `pep_county_race_2006_2015.parquet`                             | `prepare_covariates.py` | Laura, Royce |
| SNAP recipients        | Census SAIPE                                     | `saipe_snap_2006_2015.parquet`                                  | `prepare_covariates.py` | Laura, Royce |
| Unemployment           | BLS LAUS annual averages                         | `laus_county_year.parquet`                                      | `clean_laus.py`         | Tiye         |
| **Merged panel** | all of the above, joined on `fips` + `year`  | `merged_county_year*.parquet`                                   | `merge_data.py`         | Royce        |

All files use lowercase column names and a 5-digit text `fips`. The merged panel covers 8 states
(CA, FL, MD, MN, MT, PA, RI, WA): 403 counties × 10 years = 4,030 county-years.
`prepare_covariates.py` combines Laura's original population and SNAP scripts for all study states.
Laura's original scripts are still in `20-Python_Code/` (`10-subset_nber.py`, `15-import_pep.py`,
`17-import_snap.py`, `20-plot_clean_data.py`, with study states in `states.py`); they write the same
two covariate files, and `20-plot_clean_data.py` makes the population and SNAP plots in
`30-Exported_Files/10-Plots/`.

Notes on the covariates (Laura):

- PEP is used instead of the ACS because the ACS 1-year skips counties under 65,000 people and
  the ACS 5-year starts in 2009 and averages five years together.
- PEP race columns are "race alone"; `hispanic_pop` overlaps them and should not be added to the race totals.
- In the PEP 2000–2010 file the all-ages total is `AGEGRP == 99`; in the 2010–2019 file it is `AGEGRP == 0`.
- Old Dade County, FL (`12025`) is dropped from the SNAP data; it is Miami-Dade (`12086`) for all study years.

## How to run

Python 3.10+, from the project root:

```bash
pip install -r requirements.txt
git lfs pull                                   # get the Parquet files
```

To reproduce the final estimates, sensitivity checks, and figures from the supplied
clean county panel, run these commands:

```bash
python 20-Python_Code/validate_data.py
python 20-Python_Code/30-diff-in-diff-models.py
python 20-Python_Code/mortality_analysis.py
python 20-Python_Code/validate_suppression_methods.py
python 20-Python_Code/plot_mortality.py
python 20-Python_Code/plots.py
```

The original course mortality extracts are supplied separately. Use `--source-dir`
with either mortality analysis script to verify the archived counts against those
extracts. The commands below rebuild the clean data if a source changes.

```bash
# 1. covariates
python 20-Python_Code/prepare_covariates.py --snap-input 00-Source_Data/saipe_snap.csv --pep-dir 00-Source_Data/pep
python 20-Python_Code/clean_laus.py            # see top of file: BLS needs BLS_USER_AGENT set

# 2. crosswalk and outcomes (raw ARCOS ZIP / mortality files kept outside Git)
python 20-Python_Code/build_crosswalk.py
python 20-Python_Code/clean_mortality.py --input-dir "$MORTALITY_DIR"
python 20-Python_Code/clean_arcos.py --input "$ARCOS_INPUT"   # ~30 min, streams the 245 GB ZIP

# 3. merge and check
python 20-Python_Code/merge_data.py
python 20-Python_Code/validate_data.py

# 4. figures -> 30-Exported_Files/figures/
python 20-Python_Code/plots.py
python 20-Python_Code/maps.py                  # add --interactive for HTML maps with a year slider
```

What each figure shows, which go in the memo vs. the appendix, and the caveats behind them:
`30-Exported_Files/figures/FIGURES.md`.

## Study design

The specifications below describe the final memo.

| Treated | Year of intervention | Window     | Control states |
| ------- | -------------------- | ---------- | -------------- |
| FL      | 2010                 | 2007–2013 | RI, MD, PA     |
| WA      | 2012                 | 2009–2015 | CA, MT, MN     |

In the figures, counties are weighted by population, so every person counts the same
(changed from equal state weights after rough-draft feedback). Large states (California,
Pennsylvania) carry most of the weight in their control lines.

Montana remains in Washington's primary comparison. Omitted death counts widen its mortality
range, especially in counties with small populations.

**Rhode Island is small compared with Florida:** 5 counties and about 1 million people,
versus Florida's 67 counties and about 19 million. With population weights it now carries
little weight in Florida's control line.

- Death outcome: unintentional and undetermined-intent drug-overdose deaths (D1 + D4) per
  100,000. All counties are included and each omitted category contributes a 0–9 count range.
  See [mortality methods and reproducing the results](90-Writeups/did_models.md).
- Florida passed follow-up measures in 2011 (statewide raids, mandated dispenser reporting) and
  2012 (wholesale distribution rules), inside its window.
- Washington already had a 2007 prescribing guideline, so its pre-period is not policy-free.

### How the controls were chosen

Script: `20-Python_Code/select_controls.py` (Royce). Inputs and the dated policy
exclusion log are in `00-Source_Data/control_mme_state_year.csv` and
`00-Source_Data/control_policy_exclusions.csv`.

1. **Shipment trend per state.** For each state, shipments per person (MME) in each
   pre-policy year (FL 2006–2009, WA 2006–2011), using counties with data in every
   year and covering at least 95% of the state's population.
2. **Compare shapes, not levels.** Each state's own pre-policy average is subtracted, so
   values are "mg per person above or below its usual level".
3. **Fit score (RMSE).** The typical yearly gap between a candidate's trend and the
   treated state's trend; lower = closer. A group's trend is the equal-weight average
   of its states.
4. **Policy screen.** Candidates with overlapping opioid-supply policies inside the
   window were removed (e.g. KY, DE, WV for Florida), using Lee et al. (2021),
   *JAMA Network Open*, supplement eTable 7. Alaska, Texas and D.C. were excluded up front.
5. **Pick the closest remaining states.** Florida: RI, MD, PA.
   Washington: CA, MT and MN. MN and HI fit almost equally well (2006–2011 RMSE 20.45
   vs. 20.90); MN was chosen for its many more counties and reported deaths
   (65 vs. 19 observed county-years).

Notes for the report: Minnesota authorized a prescribing improvement program in 2015
(guidelines released 2018), the last year of Washington's window; Rhode Island's
2015 mandatory PDMP check falls after Florida's window (ends 2013).

## Limitations

- Mortality ranges allow declines and increases in either case. Alternative point estimates
  depend on county reporting or imputation assumptions.
- The primary comparison retains Maryland and uses the same combined outcome in all states
  to reduce sensitivity to differences in the two intent classifications.
- California updated its opioid prescribing guidelines in 2014, inside Washington's 2009–2015
  window. California remains in the comparison group, so the guidance change complicates interpretation.
- Several small Montana counties have no recorded shipments in some or all years
  (see the data quality report). Since ARCOS records every shipment, the figures count these
  county-years as zero shipments rather than missing.
- Death data cover all drug overdoses, not opioids specifically.
- Shipments measure supply to pharmacies and practitioners, not prescriptions filled.

See `30-Exported_Files/data_quality_report.md` for coverage and matching details.
