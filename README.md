# Where could the UK add 10 GW of onshore wind?

**BENV0093 · Assessment 2**

This study identifies 20 potential sites for 500 MW wind farms. The final table lists the sites recommended for survey (F).

[Download ZIP](https://github.com/chuhuanxu52-cell/uk-onshore-wind-siting/archive/refs/heads/main.zip) · [20 sites (CSV)](outputs/Selected_20_onshore_sites.csv) · [15 figures](outputs/Report_figures/) · [Data and sources](datasets/)

## Run the analysis

Extract the ZIP and open a terminal in the project folder. Run [the script](Wind_Farm_Analysis.py) with the following commands.

```bash
python -m pip install geopandas matplotlib folium rioxarray scipy netCDF4
python Wind_Farm_Analysis.py
```

In Jupyter, open [the notebook](Wind_Farm_Analysis.ipynb) in the same environment and select **Run All**.

The saved notebook uses the full REPD table (53 columns). This download includes the eight columns used in the analysis. Both inputs yield the same 20 sites and 15 figures.

Both programs write to `outputs/`. Open the [interactive map](outputs/Figure_1_UK_onshore_wind.html) locally after extraction. Its background tiles require internet access.

OpenAI Codex assisted with research, drafting, code, analysis, figures and checks.
