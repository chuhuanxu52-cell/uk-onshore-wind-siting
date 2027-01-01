# Where could the UK add 10 GW of onshore wind?

**BENV0093 · Spatial Analysis of Energy Data · Study version 11**

[Open the executed notebook](UK_Onshore_Wind_Review_v11.ipynb)  ·  [Read the Python script](UK_Onshore_Wind_Review_v11.py)  ·  [Find the data](datasets/)  ·  [View the figures](outputs/Report_figures/)  ·  [Check data sources](DATA_SOURCES.md)

The project asks where twenty 500 MW wind farms might fit, whether they could cover their costs and which locations deserve a survey first. All sites are modelled areas. A point identifies a cell inside one area. It does not show a turbine, a planning permission or a grid offer.

## Which sites come first?

[Survey list F](outputs/Selected_20_onshore_sites.csv) uses the original 7.6% real rate. [Alternative H](outputs/Portfolios/High_rate_F.csv) repeats the same search at 8.9%. The two lists overlap. Each represents 10 GW, so they cannot be added together.

| Fixed sites | Rate | Annual output before losses | NPV | LCOE | Positive NPV |
|:---|---:|---:|---:|---:|---:|
| F | 7.6% | 34.12 TWh | £4,033.89m | £52.68/MWh | 20 of 20 |
| H | 7.6% | 36.40 TWh | £5,764.51m | £49.38/MWh | 20 of 20 |
| F | 8.9% | 34.12 TWh | £1,486.28m | £58.33/MWh | 12 of 20 |
| H | 8.9% | 36.40 TWh | £3,006.43m | £54.67/MWh | 20 of 20 |

Read the [comparison at equal rates](outputs/Portfolios/Same_rate_FH.csv) before drawing conclusions from a change in the discount rate. The figures use a common realised price of £62.415/MWh in 2024 pounds.

**Survey priority.** At 7.6%, both lists pass the project test. F has the higher mean suitability score, 4.072 against 3.980. Its shorter distance to lines already contributes to that score. Start with [three shared locations](outputs/Portfolios/FH_first_surveys.csv) in East Lothian, Mid and East Antrim and Mid Ulster. Match sites by `area_id`. F10 and H08, for instance, refer to the same patch.

**Investment alternative.** H has higher total NPV at both rates. If verified routes, capacity, local generation and charges leave every project profitable and H still leads, prefer H for investment. When neither list passes, reconsider the affected sites before committing capital.

![Survey list F and two local views](outputs/Report_figures/Figure_5_Selected_20_sites.png)

## What could change the decision?

The analysis keeps the twelve shared patches at their original cost. The first test raises annual network charges on H’s eight additions only. The second adds the same cost to the eight distinct sites in each list. A separate capital test changes the initial infrastructure allowance. The two cost tests are never added together.

![Annual charges on the eight new sites compared with a common increase](outputs/Report_figures/Figure_E3_FH_network_charges.png)

At 7.6%, replacing £17,700 with £47,041 per MW per year on H’s eight additions reduces H’s lead to £305.28 million. H14, H15 and H18 fall below zero NPV. In the equal-cost comparison H keeps 17 profitable sites and F keeps 12. These scenarios test exposure. A line on a map does not establish a connection tariff.

| Question | Evidence |
|---|---|
| Where did the costs come from? | [Published values and locators](datasets/Network_inputs.csv) · [Replacement amounts](outputs/Portfolios/FH_assumptions.csv) |
| Can a single site fail while the portfolio leads? | [Site limits](outputs/Portfolios/FH_site_limits.csv) · [First loss and tie](outputs/Portfolios/FH_charge_limits.csv) |
| How do the alternatives compare? | [Each site](outputs/Portfolios/FH_grid_by_site.csv) · [Totals](outputs/Portfolios/FH_grid_totals.csv) · [Differences](outputs/Portfolios/FH_grid_gap.csv) · [Decisions](outputs/Portfolios/FH_decision.csv) |
| Why are there no English sites in F? | [Ranks reached in England](outputs/Portfolios/FH_England_check.csv) · [Cornwall swap](outputs/Portfolios/Cutoff_swap.csv) |
| Which criterion separates F and H? | [Weighted components](outputs/Portfolios/FH_score_parts.csv) · [Site changes](outputs/Portfolios/High_rate_changes.csv) |

## Run the study

1. Download the whole folder using **Code → Download ZIP** on GitHub, or clone the repository. Extract the ZIP before opening the notebook. Keep the `datasets` folder beside both code files.
2. Create an environment with Python 3.11. Install the [tested packages](requirements.txt). The national 100 m grids need several GB of memory. Run the notebook and the script separately so they do not write to the same folder at the same time.
3. Run the commands below from the folder containing the script. To use Jupyter instead, select the same Python environment, restart the kernel and run all cells in order. The optional AHPy check can be skipped. NumPy calculates the weights independently.

~~~bash
python -m pip install -r requirements.txt
python UK_Onshore_Wind_Review_v11.py
~~~

The code writes to [outputs](outputs/). Use a fresh copy if you want to keep the files already there. The included land raster avoids a new download. Only the background tiles in the optional interactive map need a network connection. Static maps and the financial tests run offline after installing the packages.

## Follow the calculations

| Notebook section | What to inspect |
|---|---|
| 1–32c | REPD filters, duplicate and missing-coordinate checks, maps of onshore projects and onshore versus offshore density |
| 33–55b | Exclusions, relative scores, both AHP matrices, window size and overlap decisions |
| 56–60h and A1–O5 | Costs, sales and discounted cash flows, with tests of the earlier spatial lists |
| P1–Q18 | [Six original rules](outputs/Portfolios/Portfolio_options.csv), [ranked candidate pool](outputs/Portfolios/All_candidates.csv) and the [F search log](outputs/Portfolios/F_search.csv) |
| R1–S11 | [Window origin and density](outputs/Portfolios/F_redesign.csv), [shared land](outputs/Portfolios/LF_land.csv) and [network tests for L and F](outputs/Portfolios/LF_network.csv) |
| U1–U17 | [Loss sources](datasets/Yield_inputs.csv), [fixed sites](outputs/Portfolios/Yield_fixed.csv), [new searches](outputs/Portfolios/Reselection.csv) and [high-rate cash flows](outputs/Portfolios/High_rate_cash_flows.csv) |
| V1–V11 | Matched fixed lists, score differences, charge stress tests and decision rules |
| 61–82 | Maps and figures, including Figure 7 and Figures E2–E3 |

B and T follow Maklad and Tunalı weights respectively. G and F apply the same rankings with a positive-NPV requirement. L retains eleven profitable B sites. P also retains two projects that pass a separate price test. H applies the F rule at the higher rate. The search ranks sites by suitability and stops at twenty acceptable patches. It does not maximise national NPV.

[Data sources and reuse terms](DATA_SOURCES.md) cover the inputs and maps. The [file checksums](SHA256SUMS.txt) refer to this copy before a rerun. The interactive map generates fresh internal IDs on each run.

This study copy was developed with OpenAI Codex assistance in research, drafting, coding, visualisation and checks. It contains no coursework document, cover page or candidate code.
