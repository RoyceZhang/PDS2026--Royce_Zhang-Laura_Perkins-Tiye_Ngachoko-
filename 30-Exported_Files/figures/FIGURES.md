# Figure guide (memo and appendix)

## Mortality figures in the final memo candidate

`mortality/` contains the six population-weighted D1 + D4 figures used in
Figure 2 and Appendices A1 and A2. Regenerate them with
`20-Python_Code/plot_mortality.py` after running the mortality analysis.
The shaded regions are feasible death rates under the release rule. Every
county appears in the denominator, including Maryland and Montana.
The D1-only plots documented below are retained for review of the old
specification. The shipment figures below are still used in the memo.

`mortality/suppression_methods.png` is Figure B1. It compares the annual
county bounds with the state-rate fill and published state totals, using the
same denominators for all series. Regenerate it with
`20-Python_Code/validate_suppression_methods.py`.

What each figure shows, a suggested caption, what it tells us, and what to be careful about.
Figures are made by `20-Python_Code/plots.py` and `20-Python_Code/maps.py`; rerun them after any
data or design change and update this guide if a result changes.

Files are named `<type>_<STATE>_<outcome>.png`, with outcome `mme_per_capita` (shipments) or
`unintentional_overdose_death_rate` (deaths).

---

## How to read every figure

- **Dashed line = year of intervention (YOI):** FL 2010, WA 2012. The YOI counts as the first
  "after" year. Windows: 3 years before, the YOI, and 3 years after (FL 2007–2013, WA 2009–2015).
- **Shipments** = opioid MME (morphine milligram equivalents) shipped per person.
  A county-year with no ARCOS record received no shipments and counts as 0 (52 county-years in
  small rural counties, mostly Montana).
  **Deaths** = unintentional drug overdose deaths per 100,000.
- **DiD and pre-post plots:** lines are straight-line trends fitted separately before and after
  the policy, shaded bands are 95% confidence intervals, dots are yearly averages.
- **Control line:** counties weighted by population, so every person counts the same (the same as
  the control states' total shipments or deaths divided by their total population).
- **State trend plots** (`controls_*`): one line per state, population-weighted across its counties.
  *Actual* = real per-person levels. *Relative* = each state divided by its own pre-policy
  average (= 100), so states at different levels can be compared on how fast they change.
- **Death figures** use only counties with a reported count in every window year; the footnote
  says how many counties and what share of each state's population that is.

---

## Memo figures

### 1. Florida shipments: difference-in-differences

`did_FL_mme_per_capita.png`

- **Caption:** Opioid shipments per person in Florida vs. its control states (RI, MD, PA), 2007–2013.
- **Takeaway:** Before 2010, shipments rose in both Florida and its control states. After 2010
  they fell sharply in Florida (about 1,760 to 1,085 mg per person by 2013) while they kept
  rising slowly in the control states. This is the clearest result in the project, especially with the appendix version.

### 2. Florida deaths: difference-in-differences

`did_FL_unintentional_overdose_death_rate.png`

- **Caption:** Unintentional overdose deaths per 100,000 in Florida vs. its control states, 2007–2013.
- **Takeaway:** Before 2010, Florida and its controls moved almost together (about 13 to 14
  per 100,000). After 2010, Florida's rate fell to about 10.5 while the control states rose to about 19.
- **Careful:**
  - **Maryland drops out of this figure:** none of its 24 counties report D1 deaths in every
    year, so the control line uses reporting counties in Rhode Island and Pennsylvania,
    weighted by population.

### 3. Washington shipments: difference-in-differences

`did_WA_mme_per_capita.png`

- **Caption:** Opioid shipments per person in Washington vs. its control states (CA, MT, MN), 2009–2015.
- **Takeaway:** Washington's shipments were flat before 2012 and fell slightly after. The
  control states were rising before 2012 and also fell after. The change after the policy is
  small and in the same direction for both, so there is no clear policy effect.
- **Careful:** Washington stopped rising around two years before the rule & pre-trends are not parallel, which weakens the comparison.

### 4. Washington deaths: difference-in-differences

`did_WA_unintentional_overdose_death_rate.png`

- **Caption:** Unintentional overdose deaths per 100,000 in Washington vs. its control states, 2009–2015.
- **Takeaway:** Washington's death rate stayed roughly flat around the policy, while the control states rose slowly.
- **Careful:** Check the footnote: Montana's small counties are mostly suppressed, so it
  adds little or nothing. California changed its prescribing guidelines in 2014 and Minnesota
  started a program in 2015, both inside this window.

### 5–8. State trends, actual levels

`controls_actual_window_FL_mme_per_capita.png`, `controls_actual_window_FL_unintentional_overdose_death_rate.png`,
`controls_actual_window_WA_mme_per_capita.png`, `controls_actual_window_WA_unintentional_overdose_death_rate.png`

- **Caption:**   and each of its control states, per-person levels, <window></window>.
- **Shows:** each control state separately, so readers can see which state drives the pooled control line.
- **Takeaways:**
  - **FL shipments:** Florida had the highest level and is the only state that drops after 2010.
  - **FL deaths:** Florida is the only state whose rate falls. Maryland sits far below the others
    because of how its deaths are coded (see caveats).
  - **WA shipments:** all states level off or fall after 2012. Montana is closest to Washington
    in level; Minnesota keeps rising.
  - **WA deaths:** Washington stays flat; California and Minnesota rise; Montana jumps around and has gaps.
- **Careful:** these plots use all counties with data in each year, not only counties reporting
  every year as the DiD plots do, so their death lines can differ slightly from the DiD.

---

## Appendix figures

| Figure                 | Files                                                    | What it is for                                                                   |
| ---------------------- | -------------------------------------------------------- | -------------------------------------------------------------------------------- |
| Pre-post               | `prepost_<ST>_<outcome>.png`                           | Treated state alone, before vs. after (required pre-post plots)                  |
| State trends, relative | `controls_relative_window_<ST>_<outcome>.png`          | Checks parallel pre-trends: do states change at the same pace before the policy? |
| Longer history         | `controls_actual_long_*`, `controls_relative_long_*` | Same plots from 2006, for a longer pre-period                                    |
| Drug types             | `drugs_<ST>.png`                                       | Shipments per person by drug, treated state (top row) and its controls           |
| Without buprenorphine  | `did_<ST>_mme_per_capita_no_bup.png`                   | Does the shipment result hold for pain opioids only?                             |
| Maps                   | `map_before_after_mme_per_capita_<ST>.png`             | County shipments before vs. after, and % change                                  |

Notes for the appendix figures:

- **FL relative shipments:** Florida and all three controls track almost exactly from 2006 to
  2009. This is the strongest evidence that the controls fit.
- **FL relative deaths:** pre-trends are close. Maryland's line rises to about 230 because its
  D1 rate starts very low and only a few counties report, so small changes look large.
- **WA relative shipments:** Washington flattens from 2010 while CA, MT and MN keep rising until
  2012. Pre-trends are not parallel. One possible reason is that Washington's prescribing law passed
  in 2010, and the rules took effect in 2012; verify before putting this in the memo.
- **WA relative deaths:** noisy; Montana has a gap in 2011 (suppressed) and swings widely.
- **Drug types, FL:** Florida's rise and drop is almost all **oxycodone** (about 330 mg per person
  in 2006, 970 in 2010, 290 by 2013); other drugs stay roughly flat. This fits the pill-mill story.
- **Drug types, controls:** **buprenorphine** rises in almost every state (RI about 100 to 720,
  PA 50 to 480, MD 55 to 420, WA 30 to 240). Buprenorphine treats opioid addiction; it is not a
  painkiller. So part of the controls' rise in total shipments after 2010 is treatment expanding,
  not more pain prescribing (see caveats).
- **Drug types, WA:** methadone falls steadily from 2007 while buprenorphine rises, which is part
  of why Washington's total looks flat.
- **Without buprenorphine, FL:** the comparison states stay roughly flat after 2010 instead of
  rising, and Florida still drops sharply, so Florida's shipment result does not depend on the
  growth of addiction-treatment drugs.
- **Without buprenorphine, WA:** still no clear change relative to controls, but Washington's
  pain-opioid shipments were already falling from 2009 to 2011, before the 2012 rules. Rising
  buprenorphine hid that decline in total shipments. Consistent with the phased rollout (2010 law).
- **Pre-post plots** show only the treated state, so they can't separate the policy from
  national trends. That is why the DiD plots are the main result.

---

## Decisions we made and why

### Equal state weights vs. population weights

The control line has to combine three states. There are two ways to weight them, and each causes a problem:

- **Population weights** (every person counts the same): the largest state dominates.
  California was about 94% of Washington's control line, and Pennsylvania about 65% of Florida's.
  The "control group" was nearly one state.
- **Equal state weights** (each state counts one third): no state dominates, but small states
  count as much as large ones. Rhode Island (5 counties, about 1 million people) counts as much
  as Pennsylvania (67 counties, about 13 million).

**Rough draft:** we used equal state weights, so a control group that is really one state
wasn't a group.

**Final report: population weights** (changed after rough-draft feedback). Mixing county rates
with equal state averages gave each state an odd implicit weight. With population weights every
person counts the same, and each line equals the group's total divided by its total population.

**The cost:** large states dominate the control lines (California for Washington, Pennsylvania
for Florida), so results lean on those states. The setting is `WEIGHTING` in `plots.py`.

### Unintentional overdose deaths (D1), not all overdose deaths

The source splits overdose deaths by intent: unintentional (D1), suicide (D2), homicide (D3)
and undetermined (D4). We use **unintentional** deaths because:

- The policies target the supply of prescription opioids. Accidental overdoses are the
  deaths most directly linked to supply. Suicides and homicides depend on many other factors.
- Each category is suppressed separately when it has fewer than 10 deaths, so adding the
  categories together would still miss any category suppressed in that county-year.

**The cost:** states code intent differently. Maryland codes many overdose deaths as
**undetermined** (D4), so its D1 rate is far lower than its true overdose rate (about 2 per
100,000 vs. 12 to 14 in the other states). See the intent table in
`30-Exported_Files/data_quality_report.md`. Also, D1 covers all drugs, not only opioids.

### Suppressed death counts: no filling in

CDC hides counts below 10. Filling them with 0, 10, or an average would invent data, and
the assignment rules out those fixes. **We keep only counties that report a count in every
year of the window** (a balanced sample), so the average doesn't jump when counties drop in and out.

**The cost:** small counties drop out. The death results describe mostly large counties.
Each death figure's footnote lists how many counties and what share of the population remain.
For Florida: FL 28/67 counties (87% of people), RI 3/5 (87%), MD 0/24 (0%), PA 24/67 (77%).

### Control states

Chosen by Royce's `select_controls.py` (details in the README): closest pre-policy
shipment trend, after removing states with overlapping opioid policies.

| State             | Concern                                                                                                                                                              |
| ----------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Rhode Island (FL) | Very small (5 counties, about 1 million people) vs. Florida (67 counties, about 19 million); a third of the shipment control line and half of the death control line |
| Maryland (FL)     | D1 death rate far too low (intent coding); no counties in the death comparison                                                                                       |
| Montana (WA)      | Small counties suppressed in most years; some counties have no shipments. **Likely to be replaced.**                                                           |
| California (WA)   | Updated prescribing guidelines in 2014, inside Washington's window                                                                                                   |
| Minnesota (WA)    | Started a prescribing improvement program in 2015, the last year of the window; replaced Hawaii (similar fit, many more counties and reported deaths)                |

### Actual vs. relative trend plots

Actual levels (memo) are easiest for a stakeholder to read. But states start at different levels, so lines that look far apart can still be changing at the same pace. Relative plots (appendix) divide each state by its own pre-policy average to show exactly: whether pre-trends are parallel, which is the main assumption of difference-in  cfrdifferences.

### Shipments include addiction-treatment drugs

Total MME adds up every opioid, including **buprenorphine** (and methadone, which is used both for
pain and for addiction treatment). Buprenorphine shipments grew fast in most control states,
which pushes the control line up after 2010 for reasons unrelated to pain prescribing. Rhode Island
is the most affected, and it is a third of Florida's control line. Ask Royce how MME is computed
for buprenorphine in the drug file; a high conversion factor would make this larger.

### To do before the final report: drug-type calculations

- Rerun the shipments DiD with **pain opioids only** (without buprenorphine, and a version also
  without methadone), to see whether the Florida gap holds and whether Washington changes.
- Compare oxycodone alone, treated vs. controls, since it drives Florida's change.
- Update the takeaways above if the results change.

### Other limits to mention

- Shipments measure opioids sent to pharmacies and practitioners, not prescriptions filled
  or pills taken.
- These are comparisons of trends, not a regression with controls. Other changes happening at the same time
  (the recession and recovery, the national shift to heroin and fentanyl, other state laws) could
  explain part of the differences.
