# Data quality report

## Actual datasets

- Both merged panels: **4,030 rows × 49 columns**.
- ARCOS county-year table: 3,978 rows; county-year-drug table:
  46,099 rows, 14 drugs.
- ARCOS full stream: 759,908,394 records.

Control states used to build the panel:

- FL: RI, MD, PA
- WA: CA, MT, MN

| State | Counties | Panel rows | Missing shipment totals | D1 observed |
|---|---:|---:|---:|---:|
| CA | 58 | 580 | 3 | 383 |
| FL | 67 | 670 | 3 | 349 |
| MD | 24 | 240 | 0 | 45 |
| MN | 87 | 870 | 0 | 65 |
| MT | 56 | 560 | 46 | 16 |
| PA | 67 | 670 | 0 | 345 |
| RI | 5 | 50 | 0 | 32 |
| WA | 39 | 390 | 0 | 157 |

## Checks passed

Five-digit text FIPS, unique county-year/drug keys, lowercase columns, valid
state/FIPS agreement, positive denominators, unchanged panel row counts,
drug/county quantities and observation-count reconciliation, rate formulas,
race-alone sums, and LAUS labor-force identity passed. Hispanic ethnicity was
not added to race-alone totals. Missing unemployment rates:
0; missing SNAP counts:
0.

County-years with unavailable LAUS or SNAP values:

None.

## Missing and unmatched shipments

Transaction-weighted FIPS match: 99.99993808%;
net-MME match: 99.99998973%.
14 unmatched groups represent
74 source transactions. Their aggregate
values are retained in the ARCOS Parquet metadata; no county was guessed.

County-years without an eligible shipment observation remain NaN:
- Alpine County, CA: 2007, 2013, 2014
- Glades County, FL: 2006, 2007, 2008
- Golden Valley County, MT: 2006, 2007, 2008, 2009, 2010, 2011, 2012, 2013, 2014, 2015
- Granite County, MT: 2007, 2008, 2009
- Petroleum County, MT: 2006, 2007, 2008, 2009, 2010, 2011, 2012, 2013, 2014, 2015
- Prairie County, MT: 2006, 2009, 2010, 2011, 2012, 2013, 2014, 2015
- Treasure County, MT: 2006, 2007, 2008, 2013, 2014, 2015
- Wibaux County, MT: 2007, 2008, 2009, 2010, 2011, 2012, 2013, 2014, 2015

County-year shipment sums with partially observed MME:

- Lee County, FL, 2010: 110,284 of 110,285 records had MME.

Missing dosage-unit measurements remain missing. Dosage units cover multiple
forms of medication. The panel retains all PEP county-years.

## Mortality limitation

Strict all-intents totals observed: 0.
The source omits small and zero counts separately for D1–D4. An omitted category
cannot be assumed zero, so exact totals remain NaN when components are missing.
The reported-component sum is a lower bound, not an exact total.

The explicitly labeled D1 alternative has 1,392
observed unintentional **drug-overdose** counts. It is a separate endpoint and
has not been selected as the group's final outcome. These data are not
opioid-specific. Suppression-related selection remains a modeling concern.

### Unintentional vs. undetermined intent

The figures use unintentional (D1) deaths only. Maryland's D1 rate looks unusually low
(about 2 per 100,000 in our figures, versus 10+ in the other states). A likely reason is
that Maryland classified many drug-overdose deaths as undetermined intent (D4); the table
below shows how the reported deaths split. Reported deaths 2006–2015 (lower bounds,
small counts suppressed):

| State | D1 unintentional | D4 undetermined | D4 share |
|---|---:|---:|---:|
| CA | 32,617 | 703 | 2% |
| FL | 22,265 | 168 | 1% |
| MD | 976 | 5,831 | 86% |
| MN | 2,182 | 60 | 3% |
| MT | 189 | 107 | 36% |
| PA | 17,762 | 439 | 2% |
| RI | 1,632 | 17 | 1% |
| WA | 7,098 | 82 | 1% |

Treat Maryland's D1 death results with caution.

## Validation scope

The county roster comes from the Census PEP input. The two merged panels
reconcile to that roster and cover the same ten years for each county. ARCOS
shipment records and observed-measurement counts reconcile between the drug
and county tables.

No raw ZIP, checkpoints, run logs, or external JSON audits are required by the
submission. Provenance is embedded in Parquet. The data remain subject to the
missingness and endpoint decisions above; validation does not imply that all
outcomes are complete or that the final statistical analysis is finished.
