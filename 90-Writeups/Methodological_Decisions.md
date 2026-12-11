# Methodological decisions for group review

**Proposed primary analysis.** Use all counties in the eight study states. Measure drug-overdose mortality as unintentional plus undetermined intent in every state, retain Maryland, and report bounds for withheld counts. The specification was chosen for coverage and comparability. Estimates under additional assumptions remain sensitivity results.

[The subsequent method comparison](Method_Comparison.md) tests that choice against Laura’s state-rate imputation and separately published CDC WONDER state totals. It recommends keeping the bounds as the primary county specification.

## Suppressed county counts

The course files are CDC WONDER exports from the 1999–2017 Underlying Cause of Death database, downloaded October 1, 2019. The 2006–2015 files all group by county, year, and drug/alcohol-induced cause. Their footers show that totals, zero values, and suppressed results were disabled. The 2019 documentation applies suppression to subnational figures of zero through nine. Each omitted category count is therefore allowed to take any integer from 0 to 9. Released counts are used as recorded. The population roster includes 35 county-years with no released record in any cause category. The nationwide query and small-count rule support including those years in the same interval analysis. [CDC WONDER 2019 documentation](https://downloads.regulations.gov/EPA-HQ-OW-2017-0300-0403/content.pdf#page=1), [CDC WONDER mortality documentation](https://wonder.cdc.gov/wonder/help/ucd.html).

| Approach | Coverage and trade-off |
| --- | --- |
| Fixed D1 reporting | Holds membership constant through the plot window. Includes 55 of 163 counties in the Florida comparison and 50 of 240 in the Washington comparison. Treated and comparison population-year coverage is 87% and 55% for Florida, and 85% and 89% for Washington. Selection on post-policy counts can remove a county when mortality drops below ten. Maryland and Montana disappear from their respective comparisons. |
| Available D1 | Uses 522 of 1,141 Florida design county-years and 451 of 1,680 Washington design county-years. Treated and comparison population coverage rises to 93% and 73% for Florida, and 89% and 91% for Washington. Changes in reporting can alter the annual numerator and the population represented. |
| Available or fixed D1 + D4 | Just 49 Florida design and 35 Washington design county-years have both components released. The available-case descriptive contrast lacks a treated or comparison value in some years for either case. The fixed sample also lacks a valid comparison. |
| Uniform interval imputation | Uses all counties and draws 200 sets of integer counts from 0 to 9 for each omitted cell, independently across cells. This provides a reproducible sensitivity benchmark. The estimated point and the pooled interval rely on equal probabilities and independent draws, features the extract cannot verify. |
| **Full-roster bounds** | Uses the entire county roster, full population denominators, and only the released information and suppression rule. It protects the time comparison from counties entering or leaving the sample when their counts change. Wider intervals, especially in small counties, reduce the precision of the conclusion. |

For descriptive results, sum the count intervals for each year and group and divide by its actual population. Weight years equally within each pre- and post-period. For regression, retain the existing population-weighted county specifications and calculate the smallest and largest coefficient or contrast across feasible counts using its observation weights. These are bounds for individual quantities. They describe suppression uncertainty. For point-estimate sensitivity analyses, the regression output also provides county-clustered intervals, with within- and between-imputation variance combined for the imputed runs. State-level treatment assignment and only four states per case limit policy inference.

## Maryland and comparable intent categories

Across 2007–2013, Maryland has 91 released D4 county-years and 27 released D1 county-years. Released cells account for 3,679 D4 and 493 D1 deaths. These are partial totals because each category is suppressed separately. D1 alone is formally defined the same way across states, but the Maryland pattern and documented variation in intent certification limit its comparability as a proxy for accidental overdose burden. Maryland already combined accidental and undetermined cases in its 2007–2012 state surveillance report. That report uses its own fatality identification and geography, so it supports the grouping without supplying replacement counts. [Maryland’s surveillance methods](https://dlslibrary.state.md.us/publications/Exec/DHMH/DAIDM_2007-2012.pdf#page=4), [Warner and colleagues’ analysis of state certification](https://doi.org/10.23907/2013.029).

Combining ICD-10 X40–X44 with Y10–Y14 uniformly makes the endpoint insensitive to movement between those two categories. It still includes all drugs and can reflect remaining differences in classification, including movement into other intent categories. Removing Maryland changes the Florida comparison group chosen for its pre-policy shipment trajectory and does not solve cross-state classification differences. The reported D1 model, the D1 fixed-sample figure, and versions that exclude Maryland are included in the sensitivity outputs.

## Results for the decision

| Primary result, deaths per 100,000 residents | Florida | Washington |
| --- | ---: | ---: |
| Descriptive change relative to comparisons | −14.4 to +7.7 | −15.7 to +14.7 |
| Three-year regression contrast relative to continuation of the pre-policy gap | −38.6 to +22.0 | −35.2 to +37.8 |

Florida’s harmonized descriptive bounds also span zero when Maryland is excluded (−16.1 to +7.2). A negative Florida point estimate under D1 reporting restrictions or uniform imputation does not determine the direction under the primary specification. Florida’s population-weighted shipment decline remains visible when buprenorphine is excluded. Washington’s shipment pattern had already diverged before its main rules took effect. The findings support further evaluation of Florida’s package and better mortality data before drawing policy conclusions about deaths.
