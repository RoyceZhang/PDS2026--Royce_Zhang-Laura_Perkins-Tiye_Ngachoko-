# Opioids: Rough Draft

Tiye Ngachoko, Laura Perkins, and Royce Zhang

## Control-State Selection

We built shipment series for 49 states and ranked eligible candidates using pre-policy shipment trends from 2006–2009 for Florida and 2006–2011 for Washington. Within each state and comparison window, we kept the counties with observed shipments in every year and required them to account for at least 95% of the state’s population in each year. We calculated annual MME per person by dividing total shipments for those counties by their combined population. We then subtracted each state’s own average pre-policy MME per person from each annual value. For a three-state group, we averaged the centered series with equal state weights. Our fit measure was the root mean squared error (RMSE) between the treated and comparison series over the pre-policy years.

We screened for overlapping opioid policies through 2013 for Florida and through 2015 for Washington. Kentucky and West Virginia had both mandatory prescription drug monitoring program checks and pain-clinic regulations. Delaware had mandatory checks. We selected Rhode Island, Maryland, and Pennsylvania for Florida and California, Montana, and Minnesota for Washington. The selected Washington group has a slightly lower full-window RMSE than the group that uses Hawaii in place of Minnesota (20.45 versus 20.90).



Might have Figure here.



*Figure 1. Pre-policy opioid shipment trends for Florida, Washington, and their comparison groups.*

## Data Preparation

### Data Sources

| Source | What it contributes |
|---|---|
| DEA Automation of Reports and Consolidated Orders System (ARCOS) | Transaction quantities, including morphine milligram equivalents (MME), and the locations of recipient businesses. |
| U.S. Vital Statistics | County-year drug-overdose deaths by intent from the course-provided extract. |
| U.S. Census Bureau Population Estimates Program | July county population estimates for outcome denominators and county demographic measures. |
| U.S. Census Bureau SAIPE and Bureau of Labor Statistics LAUS | July SNAP recipients and annual unemployment measures for county socioeconomic context. |

### Data Cleaning and Outcome Construction

For shipments, we streamed the ARCOS archive and retained eligible opioid sales to local dispensers and other patient-facing recipients, such as retail pharmacies, hospitals, and practitioners. We standardized recipient county names and matched them to county FIPS codes within each state. We summed observed MME by county and year and kept the count of transactions with observed MME so that partial totals could be identified. We divide the shipment total by the county population to obtain MME per person. ARCOS measures legal supply delivered to recipient businesses. That measure differs from prescriptions filled or drugs used by individual patients.

The mortality extract reports unintentional, suicide, homicide, and undetermined drug-overdose deaths separately. The extract omits zero counts and suppresses counts below ten. We preserved those omissions as missing. Because every county-year lacks at least one component, the extract provides no exact all-intents totals at that level. We also built a separate D1 measure for reported unintentional drug-overdose deaths across drug types. We express it as deaths per 100,000 county residents and retain the missing observations.

### Data Merge

We used the Census population roster as the base, with one row per county and year. We joined ARCOS shipments, mortality, SNAP, and unemployment using five-digit county FIPS codes and calendar year. We verified that the joins were one-to-one and kept the full population roster. Both versions of the merged panel contain 4,030 rows and 49 columns, covering 403 counties from 2006 through 2015. We also checked that the rate calculations match their numerators and denominators and that the county shipment totals reconcile with the county-by-drug totals.

MME is available for 3,978 county-years (98.7%), with 46 of the 52 missing values in Montana. Population, SNAP, and unemployment values are present for the full panel. D1 is available for 1,392 county-years (34.5%), including just 16 of 560 county-years in Montana and 65 of 870 in Minnesota. These differences in reporting coverage matter for the mortality comparison. Both merged versions preserve shipment and mortality gaps so that the sample for each outcome can be identified and reported.
