# %% 1. Open the data file
# Where could the UK add 10 GW of onshore wind?
# BENV0093 · Assessment 2
# OpenAI Codex assisted with research, drafting, code, analysis, figures and checks.
# Write assessed code independently. Keep the datasets folder beside this file.
# A1 to L1 show how the figures in the notes are calculated.
# Notes refer to the supplied data and do not update if the data change.
# Unprefixed site numbers up to O5 refer to B unless labelled otherwise. Figure 5 uses F.
# Renewable Energy Planning Database (DESNZ, 2026d). The October release contains Q3 data.
# https://www.gov.uk/government/publications/renewable-energy-planning-database-quarterly-extract
from pathlib import Path
import pandas as pd

# Run from the assignment folder with the esda kernel.
folder = Path.cwd()
if "__file__" in globals():
    folder = Path(__file__).resolve().parent

csv_file = folder / "datasets" / "REPD_Publication_Q3_2026.csv"
if not csv_file.exists():
    csv_file = folder / "datasets" / "REPD_wind_input_columns.csv"
df = pd.read_csv(csv_file, encoding="cp1252")
print("Table size (rows, columns):", df.shape)


# %% 2. Check the columns and the project types
# Show four columns. Keep all columns in the table.
preview = ["Ref ID", "Site Name", "Technology Type", "Development Status (short)"]
print("\nFirst three rows")
print(df[preview].head(3).to_string(index=False))

counts = df["Technology Type"].value_counts()
print("\nRows by technology type")
print(counts.to_string())


# %% 3. Keep wind projects on land and at sea
# Onshore means on land. Offshore means at sea.
# Keep a row if its type matches either name.
wind = df[df["Technology Type"].isin(["Wind Onshore", "Wind Offshore"])]
print("\nRows for all wind projects:", len(wind))
print(wind["Technology Type"].value_counts().to_string())

# Look at all the stages before we choose three.
print("\nRows at each project stage")
print(wind["Development Status (short)"].value_counts().to_string())


# %% 4. Choose three project stages
# We count planned projects that have approval.
# Leave out projects that are still waiting for a decision.
statuses = ["Operational", "Under Construction", "Awaiting Construction"]
selected = wind[wind["Development Status (short)"].isin(statuses)]

print("\nRows after we choose three stages:", len(selected))
print(selected["Technology Type"].value_counts().to_string())


# %% 5. Find repeated rows
# Check all columns. Show both copies of a repeated row.
repeated = selected[selected.duplicated(keep=False)]
print("\nRepeated rows and their row numbers")
print(repeated[preview].to_string())

# Count only the extra copies.
print("Extra copies:", selected.duplicated().sum())


# %% 6. Remove extra copies and check the IDs
# Keep one copy of each row. Keep projects with missing location data.
projects = selected.drop_duplicates()
print("\nRows removed:", len(selected) - len(projects))
print("Missing project IDs:", projects["Ref ID"].isna().sum())
print("Each ID appears only once:", projects["Ref ID"].is_unique)

# Stop if an ID is missing or appears more than once.
if projects["Ref ID"].isna().any() or not projects["Ref ID"].is_unique:
    raise ValueError("Check the project IDs. An ID is missing or appears more than once.")


# %% 7. Count the projects in each group
# Count the projects for each wind type and each stage.
by_status = (
    projects.groupby(["Technology Type", "Development Status (short)"])
    .size()
    .reset_index(name="projects_count")
)
print("\nProjects by wind type and stage")
print(by_status.to_string(index=False))

final_counts = projects["Technology Type"].value_counts()
print("\nUK projects on land and at sea")
print(final_counts.to_string())
print("Total projects:", len(projects))


# %% 8. Select onshore projects for Figure 1
# Week 4: use a copy so the full table is still ready for the next map.
import geopandas as gpd
import matplotlib.pyplot as plt

onshore = projects[projects["Technology Type"] == "Wind Onshore"].copy()
status = "Development Status (short)"
mw = "Installed Capacity (MWelec)"

# Read the grid coordinates and capacity as numbers.
for column in ["X-coordinate", "Y-coordinate", mw]:
    onshore[column] = pd.to_numeric(onshore[column], errors="coerce")

print("\nOnshore projects:", len(onshore))
print(onshore[["X-coordinate", "Y-coordinate", mw]].isna().sum())


# %% 9. Check the locations and make points
# A project needs both X and Y to appear on the map.
missing_xy = onshore["X-coordinate"].isna() | onshore["Y-coordinate"].isna()
print("\nProjects without a location")
details = ["Ref ID", "Site Name", "Country", status]
print(onshore.loc[missing_xy, details].to_string(index=False))

# Use the British National Grid. X is easting and Y is northing, in metres.
sites = onshore.dropna(subset=["X-coordinate", "Y-coordinate"]).copy()
onshore_gdf = gpd.GeoDataFrame(
    sites,
    geometry=gpd.points_from_xy(sites["X-coordinate"], sites["Y-coordinate"]),
    crs="EPSG:27700"
)
print("Projects on the map:", len(onshore_gdf))
print("Different locations:", onshore_gdf.geometry.nunique())
print(onshore_gdf[["Site Name", "geometry"]].head(3).to_string(index=False))


# %% 10. Read the UK boundary and check the map totals
# ONS: Countries (December 2025) Boundaries UK BGC.
# https://www.arcgis.com/home/item.html?id=c8bea35f51054f0c95aa876f66fe027c
uk = gpd.read_file(folder / "datasets" / "UK_countries_Dec_2025_BGC.geojson")
uk_rep = uk.to_crs(onshore_gdf.crs)
print("\nBoundary CRS:", uk_rep.crs)
print("Point CRS:", onshore_gdf.crs)

# Count projects, even when two projects share the same location.
mapped_counts = onshore_gdf[status].value_counts()
print(mapped_counts.to_string())
print(pd.crosstab(onshore_gdf["Country"], onshore_gdf[status], margins=True).to_string())


# %% 11. Choose colours for status and dot sizes for capacity
# This map shows one technology, so colour shows the project stage.
color_map = {
    "Operational": "#006E78",
    "Under Construction": "#DD560A",
    "Awaiting Construction": "#8343AA"
}

# Size groups only change how the dots look. We keep all capacities.
# A cross will show a project with no capacity value.
onshore_gdf["size"] = 13
onshore_gdf.loc[onshore_gdf[mw] >= 10, "size"] = 36
onshore_gdf.loc[onshore_gdf[mw] >= 50, "size"] = 83
known = onshore_gdf.dropna(subset=[mw])
unknown = onshore_gdf[onshore_gdf[mw].isna()]
print("\nProjects with capacity:", len(known))
print("Projects with no capacity value:", len(unknown))


# %% A1. Count all mapped onshore projects by country
# Count all project rows, including those with no capacity value.
all_counts = onshore_gdf.groupby("Country").size().reset_index(name="n")
print(all_counts)
print("All mapped projects:", len(onshore_gdf))


# %% A2. Count projects with at least 50 MW
# Use the largest size group in Figure 1.
size_limit = 50

# Keep projects at or above the capacity limit.
large_projects = known[known[mw] >= size_limit]
large_counts = large_projects.groupby("Country").size().reset_index(name="n")
print(large_counts)
print("UK projects with at least", size_limit, "MW:", len(large_projects))


# %% A3. Find Scotland's share of both UK totals
target_country = "Scotland"

# Read the count for Scotland from each table.
country_all = all_counts[all_counts["Country"] == target_country]
country_large = large_counts[large_counts["Country"] == target_country]
n_all = country_all["n"].iloc[0]
n_large = country_large["n"].iloc[0]

# Divide each count by the UK total for the same group.
all_pct = n_all / len(onshore_gdf) * 100
large_pct = n_large / len(large_projects) * 100
print(target_country, "among all mapped projects:", n_all, "of", len(onshore_gdf))
print("Share of all mapped projects (%):", round(all_pct, 2))
print(target_country, "among large projects:", n_large, "of", len(large_projects))
print("Share of large projects (%):", round(large_pct, 2))


# %% 12. Plot the UK and the three groups on the same axes
# Week 4: draw the boundary and add points to the same map.
fig, ax = plt.subplots(figsize=(8.6, 12.6))
fig.subplots_adjust(left=0.01, right=0.99, bottom=0.102, top=0.90)
uk_rep.plot(ax=ax, color="#E7EEED")
uk_rep.boundary.plot(ax=ax, edgecolor="#98ADAE", linewidth=0.45)

# Draw the small construction group last so it stays visible.
draw_order = ["Operational", "Awaiting Construction", "Under Construction"]
for stage in draw_order:
    group = known[known[status] == stage]
    group.plot(ax=ax, color=color_map[stage], markersize=group["size"],
               edgecolor="white", linewidth=0.35, alpha=0.85)

if len(unknown) > 0:
    unknown.plot(ax=ax, marker="x", color=unknown[status].map(color_map),
                 markersize=19, linewidth=1)
ax.set_xlim(-140000, 823000)
ax.set_ylim(-25000, 1255000)
ax.set_axis_off()
plt.close(fig)  # Show the map only after adding the labels and legend.


# %% 13. Add a key for status and a key for capacity
from matplotlib.lines import Line2D

status_key = []
for stage in statuses:
    label = f"{stage} ({mapped_counts[stage]:,})"
    dot = Line2D([], [], marker="o", linestyle="none", markersize=10,
                 color=color_map[stage], label=label)
    status_key.append(dot)

key = ax.legend(handles=status_key, title="Project status", loc="upper left",
                bbox_to_anchor=(0.596, 0.852), frameon=False, alignment="left",
                title_fontproperties={"size": 16, "weight": "bold"},
                fontsize=14.5, handlelength=0.9, handletextpad=0.45, labelspacing=0.55, borderpad=0)
ax.add_artist(key)

# The dot size in the legend is the square root of its area on the map.
size_key = []
for area, label in [(13, "Below 10"), (36, "10 to under 50"), (83, "50 or more")]:
    dot = Line2D([], [], marker="o", linestyle="none", markersize=area ** 0.5,
                 color="#49606B", label=label)
    size_key.append(dot)
size_key.append(Line2D([], [], marker="x", linestyle="none", markersize=8, color="#49606B",
                       label=f"Not reported ({len(unknown)})"))
size_legend = ax.legend(
    handles=size_key, title="Capacity (MW)", loc="upper left",
    bbox_to_anchor=(0.596, 0.706), frameon=False, alignment="left",
    title_fontproperties={"size": 16, "weight": "bold"},
    fontsize=14.5, handlelength=0.9, handletextpad=0.45, labelspacing=0.55, borderpad=0
)


# %% 14. Add place names and a scale bar
# The first pair is a point on land. The second pair is the label position.
places = {
    "Scotland": ((232000, 858000), (-18000, 861000)),
    "Northern Ireland": ((124000, 523000), (7000, 403000)),
    "Wales": ((260000, 271000), (101000, 262000)),
    "England": ((530000, 405000), (693000, 420000))
}
country_counts = onshore_gdf["Country"].value_counts()
for name, (point, label) in places.items():
    text = f"{name}\n{country_counts[name]} projects"
    ax.annotate(text, xy=point, xytext=label, ha="center", fontsize=10.5,
                color="#415963", arrowprops=dict(arrowstyle="-", color="#83999E", lw=0.7))

# 100,000 metres on the grid = 100 km.
ax.plot([574000, 674000], [35000, 35000], color="#304851", lw=2, marker="|", ms=7)
ax.text(624000, 51000, "100 km", ha="center", fontsize=10, color="#304851")
ax.annotate("", xy=(-78000, 1171000), xytext=(-78000, 1105000),
            arrowprops=dict(arrowstyle="-|>", color="#304851", lw=1.5))
north = ax.text(-78000, 1181000, "N", ha="center", fontsize=11,
                weight="bold", color="#304851")


# %% 15. Add the title and save Figure 1
fig.text(0.065, 0.956, "UK onshore wind projects", fontsize=24,
         weight="bold", color="#153D47")
fig.text(0.065, 0.924, f"{len(onshore_gdf):,} of {len(onshore):,} projects mapped",
         fontsize=13, color="#3E616C")
n_places = onshore_gdf.geometry.nunique()
note = f"{n_places:,} unique coordinates. Some projects overlap. Records without coordinates: {missing_xy.sum()}."
fig.text(0.065, 0.077, note, fontsize=10, color="#304851")

fig.text(0.065, 0.053, "Projects (DESNZ, 2026d)    •    Country boundaries (ONS, 2026a)",
         fontsize=8.5, color="#506870")
fig.text(0.065, 0.036, "Source: Office for National Statistics licensed under the Open Government Licence v.3.0",
         fontsize=8.5, color="#506870")
fig.text(0.065, 0.019, "Contains OS data © Crown copyright and database right 2026.",
         fontsize=8.5, color="#506870")

output = folder / "outputs"
output.mkdir(exist_ok=True)
(output / "Report_figures").mkdir(exist_ok=True)
map_file = output / "Report_figures" / "Figure_1_UK_onshore_wind.png"
fig.savefig(map_file, dpi=300, facecolor="white")
print("\nSaved:", map_file.relative_to(folder))
if "__file__" not in globals():
    from IPython.display import display
    display(fig)


# %% 16. make a copy for the interactive map
# Week 4: Folium needs latitude and longitude, in that order.
import folium
import numpy as np

gdf = onshore_gdf.copy()
gdf.to_crs(4326, inplace=True)
gdf["lat"] = gdf.geometry.y
gdf["lon"] = gdf.geometry.x

# Use the same three groups as Figure 1. Folium uses a radius in pixels.
gdf["radius"] = 0.7 * np.sqrt(gdf["size"])
print("\nInteractive map")
print(gdf[["Site Name", "lat", "lon", "radius"]].head(3).to_string(index=False))


# %% 17. show project details when the mouse is over a dot
from html import escape

# Each label gives the site name, project ID, status and capacity.
labels = []
for _, row in gdf.iterrows():
    capacity = "Not reported" if pd.isna(row[mw]) else f"{row[mw]:g} MW"
    name = escape(row["Site Name"])
    label = f"<b>{name}</b> (ID {row['Ref ID']})<br>{row[status]} · {capacity}"
    labels.append(label)

# Show all records at the same location, even when one dot hides another.
gdf["label"] = labels
same_place = gdf.groupby(["X-coordinate", "Y-coordinate"])
gdf["tooltip"] = same_place["label"].transform("<hr>".join)


# %% 18. add one map layer for each project stage
m = folium.Map(location=[54.5, -3], zoom_start=6, tiles="CartoDB positron",
               control_scale=True)
for stage in draw_order:
    color = color_map[stage]
    title = f'<span style="color:{color}">●</span> {stage} ({mapped_counts[stage]})'
    layer = folium.FeatureGroup(name=title).add_to(m)
    group = gdf[gdf[status] == stage]

    for _, row in group.iterrows():
        folium.CircleMarker(
            location=[row["lat"], row["lon"]],
            radius=row["radius"],
            color=color, weight=1, fill=pd.notna(row[mw]), fill_opacity=0.5,
            tooltip=row["tooltip"]
        ).add_to(layer)

# Show the islands as well as the mainland.
m.fit_bounds([[gdf["lat"].min(), gdf["lon"].min()],
              [gdf["lat"].max(), gdf["lon"].max()]], padding=(30, 30))
controls = folium.LayerControl(collapsed=False).add_to(m)


# %% 19. add a short key and save the interactive map
# Open this HTML file in a browser with an internet connection.
caption = """
<div style="position:fixed;bottom:52px;left:12px;z-index:999;
            background:white;padding:10px 14px;border-radius:6px;
            color:#153D47;font:13px/1.55 Arial;box-shadow:0 1px 5px #0002">
<b>UK onshore wind projects</b><br>
REPD (DESNZ, 2026d)<br>
Small, medium and large dots (MW)<br>
Below 10 · 10 to under 50 · 50 or more<br>
Open circle = capacity not reported<br>
Hover for all projects at a location.
</div>
"""
m.get_root().html.add_child(folium.Element(caption))
html_file = output / "Figure_1_UK_onshore_wind.html"
m.save(str(html_file))
print("Saved:", html_file.relative_to(folder))


# %% 20. Start Figure 2 with both types of wind project
# Use the full table from step 6. Keep the same three stages as Figure 1.
tech = "Technology Type"
xy = ["X-coordinate", "Y-coordinate"]
wind_map = projects[["Ref ID", "Site Name", tech, status] + xy].copy()
for col in xy:
    wind_map[col] = pd.to_numeric(wind_map[col], errors="coerce")

# Keep the full count. Only the map needs a complete pair of coordinates.
no_xy = wind_map[wind_map[xy].isna().any(axis=1)]
located = wind_map.dropna(subset=xy).copy()
print("\nProjects without coordinates")
print(no_xy[["Ref ID", "Site Name", tech]].to_string(index=False))
print(no_xy[tech].value_counts().to_string())
print("\nProjects with coordinates")
print(pd.crosstab(located[status], located[tech], margins=True).to_string())


# %% 21. Make points for both groups
# Use metres in the British National Grid, as in steps 9 and 10.
wind_points = gpd.GeoDataFrame(
    located,
    geometry=gpd.points_from_xy(located["X-coordinate"], located["Y-coordinate"]),
    crs="EPSG:27700"
)
print("\nPoint CRS:", wind_points.crs)
print("Boundary CRS:", uk_rep.crs)

# Check the offshore locations. Keep the project type given in REPD.
offshore_points = wind_points[wind_points[tech] == "Wind Offshore"]
on_land = gpd.sjoin(offshore_points, uk_rep[["geometry"]], predicate="within")
print("Offshore points inside the land outline:", on_land["Ref ID"].nunique())


# %% 22. Build one grid for both maps
import numpy as np
from shapely.geometry import box

# Each square is 50 km wide. Cover the UK and the offshore points.
cell_km = 50
step = cell_km * 1000
xmin, ymin, xmax, ymax = wind_points.total_bounds
west, south, east, uk_north = uk_rep.total_bounds
x_start = np.floor(min(xmin, west) / step) * step
y_start = np.floor(min(ymin, south) / step) * step

# Draw each row from west to east, starting in the south.
squares = []
for y in np.arange(y_start, max(ymax, uk_north) + 1, step):
    for x in np.arange(x_start, max(xmax, east) + 1, step):
        squares.append(box(x, y, x + step, y + step))

grid = gpd.GeoDataFrame(geometry=squares, crs=wind_points.crs)
grid["cell_id"] = grid.index + 1
grid["area_km2"] = grid.geometry.area / 1000000
print("\nNumber of cells:", len(grid))
print("Area of one cell in km²:", grid["area_km2"].iloc[0])


# %% 23. Give each project one cell ID
# A point on a grid line touches two cells. "intersects" finds both.
joined = gpd.sjoin(wind_points, grid[["cell_id", "geometry"]],
                   how="left", predicate="intersects")
print("\nExtra matches on grid lines:", joined["Ref ID"].duplicated().sum())

# The larger ID picks the cell to the east or north on a line.
# Use the project ID, so two different projects at one place both count.
joined = joined.sort_values("cell_id").drop_duplicates("Ref ID", keep="last")
if joined["cell_id"].isna().any() or len(joined) != len(wind_points):
    raise ValueError("Check the grid. Each project needs one cell.")
print(joined[[tech, "Ref ID", "cell_id"]].head(4).to_string(index=False))
print(joined[tech].value_counts().to_string())


# %% 24. Count projects in each cell
# Week 4: group by area ID, count rows and join the counts back to the map.
land = joined[joined[tech] == "Wind Onshore"]
sea = joined[joined[tech] == "Wind Offshore"]
land_count = land.groupby("cell_id").size().reset_index(name="onshore_n")
sea_count = sea.groupby("cell_id").size().reset_index(name="offshore_n")

# Start with the full grid. Keep cells that have no projects.
density = grid.merge(land_count, on="cell_id", how="left")
density = density.merge(sea_count, on="cell_id", how="left")
count_cols = ["onshore_n", "offshore_n"]
density[count_cols] = density[count_cols].fillna(0).astype(int)
print("\nProjects in the grid")
print(density[count_cols].sum().to_string())
print("Occupied cells by project type")
print((density[count_cols] > 0).sum().to_string())
both = (density["onshore_n"] > 0) & (density["offshore_n"] > 0)
print("Cells with both types:", both.sum())


# %% 25. Calculate project density per 1,000 square kilometres
# Use the full area of each square, including at the coast.
density["onshore_d"] = density["onshore_n"] / density["area_km2"] * 1000
density["offshore_d"] = density["offshore_n"] / density["area_km2"] * 1000

# Check the total in each group before drawing the maps.
if density["onshore_n"].sum() != len(land) or density["offshore_n"].sum() != len(sea):
    raise ValueError("The counts in the grid do not match the project table.")

# Show the two cells with the highest density, one for each group.
density["west_m"] = density.bounds.minx.astype(int)
density["south_m"] = density.bounds.miny.astype(int)
on_peak = density["onshore_d"].idxmax()
off_peak = density["offshore_d"].idxmax()
cols = ["cell_id", "west_m", "south_m", "area_km2", "onshore_n", "onshore_d",
        "offshore_n", "offshore_d"]
print("\nPeak cells for onshore and offshore wind")
print(density.loc[[on_peak, off_peak], cols].to_string(index=False))


# %% 26. Use one colour key for both maps
from matplotlib.patches import Patch

# Darker colours mean more projects per 1,000 km².
# Each band includes its upper limit. Leave cells with zero projects blank.
limits = [0, 0.5, 1, 2, 4, 8, 16, np.inf]
colours = ["#B5E5DB", "#75CEC5", "#35AEB1", "#147F97",
           "#155C80", "#1C4169", "#102343"]
labels = [">0 to 0.5", ">0.5 to 1", ">1 to 2", ">2 to 4",
          ">4 to 8", ">8 to 16", ">16"]

# Use the same limits twice. A given colour always has the same meaning.
density["land_colour"] = pd.cut(density["onshore_d"], bins=limits, labels=colours)
density["sea_colour"] = pd.cut(density["offshore_d"], bins=limits, labels=colours)
land_cells = density[density["onshore_n"] > 0]
sea_cells = density[density["offshore_n"] > 0]


# %% 27. Draw two maps side by side
# Weeks 2 and 5: use one row with two columns.
fig2, ax2 = plt.subplots(1, 2, figsize=(14, 13))
fig2.subplots_adjust(left=0.035, right=0.965, top=0.838, bottom=0.175, wspace=0.055)

# The outlines help us read the map. Do not cut the cells at the coast.
for panel in ax2:
    uk_rep.plot(ax=panel, color="#E8EEEE", zorder=1)
    uk_rep.boundary.plot(ax=panel, color="#72898E", linewidth=0.42, zorder=3)
    panel.set_xlim(-100000, 800000)
    panel.set_ylim(-30000, 1280000)
    panel.set_axis_off()

land_cells.plot(ax=ax2[0], color=land_cells["land_colour"],
                edgecolor="white", linewidth=0.65, zorder=2)
sea_cells.plot(ax=ax2[1], color=sea_cells["sea_colour"],
               edgecolor="white", linewidth=0.65, zorder=2)
plt.close(fig2)  # Add the key and the labels before showing the figure.


# %% 28. Label the panels and mark the highest density in each one
# These names describe the peak cells in the 50 km grid.
titles = ["Onshore", "Offshore"]
totals = [len(land), len(sea)]
original_totals = [final_counts["Wind Onshore"], final_counts["Wind Offshore"]]
used_cells = [len(land_cells), len(sea_cells)]

for i in range(2):
    ax2[i].set_title(titles[i], loc="left", fontsize=18, weight="bold",
                     pad=24, color="#153D47")
    info = f"{totals[i]:,} of {original_totals[i]:,} projects mapped   ·   {used_cells[i]} occupied cells"
    ax2[i].text(0, 1.01, info, transform=ax2[i].transAxes, fontsize=12, color="#3E616C")

# Draw a line around the cell with the most projects in each panel.
for i, row_id in enumerate([on_peak, off_peak]):
    peak_cell = density.loc[[row_id]]
    peak_cell.boundary.plot(ax=ax2[i], color="#D65117", linewidth=2.4, zorder=4)


# %% 29. Add the two peak values and a scale bar
# Place each label in open space. Draw a line to the peak cell.
peak_land = density.loc[on_peak]
peak_sea = density.loc[off_peak]
land_label = f"Southern Scotland\n{peak_land.onshore_n} projects\n{peak_land.onshore_d:.1f} per 1,000 km²"
sea_label = f"Off Lincolnshire\n{peak_sea.offshore_n} projects\n{peak_sea.offshore_d:.1f} per 1,000 km²"

line = dict(arrowstyle="-", color="#C34C15", lw=1.2, shrinkB=13)
ax2[0].annotate(land_label, xy=peak_land.geometry.centroid.coords[0],
                xytext=(629000, 866000), ha="center", linespacing=1.3,
                fontsize=11, color="#8D3410", arrowprops=line, zorder=5)
ax2[1].annotate(sea_label, xy=peak_sea.geometry.centroid.coords[0],
                xytext=(82000, 280000), ha="center", linespacing=1.3,
                fontsize=11, color="#8D3410", arrowprops=line, zorder=5)

for panel in ax2:
    panel.plot([570000, 670000], [24000, 24000], color="#304851", lw=2, marker="|", ms=7)
    panel.text(620000, 44000, "100 km", ha="center", fontsize=10, color="#304851")
    panel.annotate("", xy=(8500, 1160000), xytext=(8500, 1095000),
                   arrowprops=dict(arrowstyle="-|>", color="#304851", lw=1.5))
    panel.text(8500, 1170000, "N", ha="center", weight="bold", color="#304851")


# %% 30. Add one title and one legend
fig2.text(0.05, 0.952, "UK wind project density", fontsize=25, weight="bold", color="#153D47")
subtitle = f"{cell_km} × {cell_km} km grid    /    Operational, under construction and awaiting construction"
fig2.text(0.05, 0.919, subtitle, fontsize=13, color="#3E616C")

key2 = [Patch(facecolor="white", edgecolor="#9FB1B3", label="0")]
for colour, label in zip(colours, labels):
    key2.append(Patch(facecolor=colour, label=label))

fig2.text(0.05, 0.153, "Projects per 1,000 km²", fontsize=18, weight="bold", color="#153D47")
legend2 = fig2.legend(handles=key2, loc="lower left", bbox_to_anchor=(0.05, 0.114, 0.9, 0.033),
                      ncol=8, mode="expand", frameon=False, fontsize=16.5,
                      handlelength=1.25, handleheight=1, handletextpad=0.45,
                      borderaxespad=0, borderpad=0)


# %% 31. Save and show Figure 2
note2 = f"Each full cell covers {cell_km ** 2:,} km², even at the coast. Blank cells have no mapped projects. Orange outlines mark the two peaks."
fig2.text(0.05, 0.086, note2, fontsize=10.5, color="#304851")
fig2.text(0.05, 0.055, "Projects (DESNZ, 2026d)    •    Country boundaries (ONS, 2026a)    •   British National Grid (EPSG:27700).",
          fontsize=9, color="#506870")
fig2.text(0.05, 0.033, "Source: Office for National Statistics licensed under the Open Government Licence v.3.0",
          fontsize=9, color="#506870")
fig2.text(0.05, 0.015, "Contains OS data © Crown copyright and database right 2026.",
          fontsize=9, color="#506870")

output = folder / "outputs"
output.mkdir(exist_ok=True)
density_file = output / "Report_figures" / "Figure_2_UK_wind_density.png"
fig2.savefig(density_file, dpi=300, facecolor="white")
print("\nSaved:", density_file.relative_to(folder))

# Keep the counts and the two densities for each cell.
table_file = output / "Figure_2_grid_counts_and_density.csv"
grid_table = density[cols].rename(columns={
    "onshore_d": "onshore_per_1000_km2",
    "offshore_d": "offshore_per_1000_km2"
})
grid_table.round(3).to_csv(table_file, index=False)
print("Saved:", table_file.relative_to(folder))

if "__file__" not in globals():
    from IPython.display import display
    display(fig2)


# %% 32. Check the effect of grid size
# Use the same grid origin at 50 km and 25 km.
# "//" finds the cell number. A point on a line goes east or north.
peak_groups = []
for side in [50, 25]:
    width = side * 1000
    test = wind_points.copy()
    test["west_km"] = (test.geometry.x // width) * side
    test["south_km"] = (test.geometry.y // width) * side

    # Group by type and by the bottom left corner of the cell.
    by_cell = test.groupby([tech, "west_km", "south_km"]).size().reset_index(name="n")
    by_cell["per_1000_km2"] = by_cell["n"] / (side * side) * 1000
    peak_rows = by_cell.groupby(tech)["n"].idxmax()
    print(f"\nHighest density for each type in the {side} km grid")
    print(by_cell.loc[peak_rows].round(1).to_string(index=False))

    # Keep the same peak groups for the stage check in step 32c.
    for kind, x0, y0 in by_cell.loc[peak_rows, [tech, "west_km", "south_km"]].values:
        in_square = (test[tech] == kind) & (test.west_km == x0) & (test.south_km == y0)
        peak_groups.append((kind, side, int(x0), int(y0), test.loc[in_square].copy()))


# %% 32b. Count projects at each stage in the main onshore peak
# Use mapped projects in the same stage as the denominator.
peak_id = density.loc[on_peak, "cell_id"]
inside_peak = land.loc[land["cell_id"] == peak_id]
stages = pd.DataFrame({
    "In the peak": inside_peak.groupby(status).size(),
    "UK mapped": land.groupby(status).size()
}).fillna(0).astype(int)
stages["UK share (%)"] = 100 * stages["In the peak"] / stages["UK mapped"]
assert stages["In the peak"].sum() == density.loc[on_peak, "onshore_n"]
print(stages.loc[statuses].round(1).to_string())


# %% 32c. Save the numbers behind both peak comparisons
# Step 32 gives four groups. Keep the project stage counts for each one.
records = []
for kind, side, west_km, south_km, group in peak_groups:
    cell_n = group.groupby(status).size().reindex(statuses, fill_value=0)
    uk_group = wind_points[wind_points[tech] == kind]
    uk_n = uk_group.groupby(status).size().reindex(statuses, fill_value=0)
    shares = (100 * cell_n / uk_n).round(1)
    density_peak = round(1000 * len(group) / side ** 2, 1)
    records.append([kind, side, west_km, south_km, len(group), density_peak,
                    *cell_n.tolist(), *uk_n.tolist(), *shares.iloc[:2].tolist()])

peak_table = pd.DataFrame(records, columns=[
    "technology", "cell_side_km", "west_km_EPSG27700", "south_km_EPSG27700",
    "all_projects_in_peak_cell", "projects_per_1000_km2", "operational_in_cell",
    "under_construction_in_cell", "awaiting_construction_in_cell", "UK_mapped_operational",
    "UK_mapped_under_construction", "UK_mapped_awaiting_construction",
    "share_of_UK_mapped_operational_pct", "share_of_UK_mapped_under_construction_pct"])
peak_table = peak_table.sort_values(["technology", "cell_side_km"], ascending=False)
peak_file = output / "Report_figures" / "Figure_2_peak_check.csv"
peak_table.to_csv(peak_file, index=False, lineterminator="\r\n")
print(peak_table.iloc[:, :6].to_string(index=False))
print("Saved:", peak_file.relative_to(folder))


# %% B1. Do the two onshore peak cells share an edge?
# Use the two onshore rows in the table from step 32c.
peak_on_land = peak_table[peak_table["technology"] == "Wind Onshore"]
peak_on_land = peak_on_land.sort_values(by="cell_side_km", ascending=False)
larger_cell = peak_on_land.iloc[0]
smaller_cell = peak_on_land.iloc[1]

x_field = "west_km_EPSG27700"
y_field = "south_km_EPSG27700"
side_field = "cell_side_km"
print(peak_on_land.iloc[:, :4].to_string(index=False))

# Compare the north edge of the large cell with the south edge of the small cell.
big_north = larger_cell[y_field] + larger_cell[side_field]
small_south = smaller_cell[y_field]

# Find how far the two cells overlap from west to east.
big_west = larger_cell[x_field]
small_west = smaller_cell[x_field]
big_east = big_west + larger_cell[side_field]
small_east = small_west + smaller_cell[side_field]
common_width = min(big_east, small_east) - max(big_west, small_west)

# A single corner has zero width.
shares_edge = (big_north == small_south) and (common_width > 0)
print("North edge of the large cell (km):", big_north)
print("South edge of the small cell (km):", small_south)
print("East-west overlap (km):", common_width)
print("Does the small cell touch the north edge of the large cell?", shares_edge)


# %% 33. Set up one grid for the UK
# Use the same countries, wind projects and output folder as in Figures 1 and 2.
import numpy as np
import xarray as xr
import rioxarray
import rasterio
from rasterio.features import rasterize
from rasterio.warp import reproject, Resampling
from rasterio.transform import from_origin
from scipy import ndimage
from shapely.geometry import box
import tempfile
from urllib.request import urlretrieve

data = folder / "datasets"
base_file = data / "UK_land_inputs_100m.tif"
report = output / "Report_figures"
report.mkdir(exist_ok=True)
crs = "EPSG:3035"       # Equal-area grid for the UK
step = 100              # Metres per side
cell_area = (step / 1000) ** 2
countries = uk.to_crs(crs).copy()
xmin, ymin, xmax, ymax = countries.total_bounds
west = int(xmin // 5000 * 5000)
north = int(np.ceil(ymax / 5000) * 5000)
shape = (int(np.ceil((north - ymin) / step)), int(np.ceil((xmax - west) / step)))
transform = from_origin(west, north, step, step)
print("Grid size:", shape, "  Cell area:", round(cell_area, 2), "km²")


# %% 33b. Check the original terrain data before choosing a slope layer
# An all-zero country would appear flat, even where real slopes are steep.
from rasterio.features import geometry_mask
# The public files contain the coverage counts. The original grid is only a check.
terrain_check = pd.read_csv(data / "Terrain_coverage.csv")
if (data / "terrain.tif").exists():
    published_check = terrain_check.copy()
    with rasterio.open(data / "terrain.tif") as src:
        original = src.read(1)
        print("Original cell width (m):", src.res[0])
        checks = []
        for region in uk.to_crs(src.crs).itertuples():
            within = geometry_mask([region.geometry], original.shape, src.transform, invert=True)
            values = original[within]
            checks.append([region.CTRY25NM, values.size, (values == 0).sum()])
    terrain_check = pd.DataFrame(checks, columns=["Country", "Cells", "Zero cells"])
    terrain_check["All zero"] = terrain_check["Cells"] == terrain_check["Zero cells"]
    pd.testing.assert_frame_equal(terrain_check, published_check)
else:
    print("Saved coverage check for the course raster")
print(terrain_check.to_string(index=False))
# Use one alternative source for the whole UK to make slopes comparable.


# %% 34. List the original land data
# The processed input is in datasets. Only rebuild it if the file is missing.
# Separate GB and Northern Ireland habitat layers (JNCC, 2017–2026).
sources = {
    "sac.zip": "https://data.jncc.gov.uk/data/52b4e00d-798e-4fbe-a6ca-2c5735ddf049/GB-SAC-OSGB36-20260331.zip",
    "spa.zip": "https://data.jncc.gov.uk/data/20dbc9b4-ceac-4bf2-8763-4ae387fa88c4/GB-SPA-OSGB36-20260331.zip",
    "sacNI.zip": "https://data.jncc.gov.uk/data/e301ec47-a4e2-402f-8ffd-66a66558ba3e/NI-SAC-TM65-20180530.zip",
    "spaNI.zip": "https://data.jncc.gov.uk/data/8b81cb32-c654-4cf0-b334-571bf523bbe3/NI-SPA-TM65-20171114.zip",
    "ram.zip": "https://data.jncc.gov.uk/data/f0e372e3-1580-4bf4-b31a-2b18ab9ca51d/uk-ramsar-bng-20210308.zip",
    "nsa.zip": "https://maps.gov.scot/ATOM/shapefiles/SG_NationalScenicAreas_1998.zip",
    "npark.geojson": "https://services1.arcgis.com/ESMARspQHYMw9BZ9/arcgis/rest/services/NPARK_DEC_2022_GB_BGC_V3/FeatureServer/0/query?where=1%3D1&outFields=*&outSR=27700&f=geojson",
    "cover.zip": "https://data-package.ceh.ac.uk/data/084e0bc6-e67f-4dad-9de6-0c698f60e34d.zip",
}

def get_file(raw, name, url):
    path = raw / name
    if not path.exists():
        urlretrieve(url, path)
    return path

def burn(shapes, touch=False, dtype="uint8"):
    # A cell normally takes the value at its centre.
    return rasterize(shapes, out_shape=shape, transform=transform, fill=0,
                     default_value=1, all_touched=touch, dtype=dtype)


# %% 35. Prepare land cover and protected areas
# CORINE codes identify land cover (Cole et al., 2021). The dataset was produced with funding by the European Union.
def land_layers(raw):
    import zipfile
    for name, url in sources.items():
        get_file(raw, name, url)
    with zipfile.ZipFile(raw / "cover.zip") as archive:
        for name in archive.namelist():
            if name.startswith("data/clc2018_uk.") and "/" not in name[5:]:
                archive.extract(name, raw)
    cover = gpd.read_file(raw / "data/clc2018_uk.shp", columns=["CODE_18"]).to_crs(crs)
    cover = cover.dropna(subset=["geometry"])
    codes = burn(zip(cover.geometry, cover["CODE_18"].astype(int)), dtype="int16")
    # Mark any cell touched by a protected area. A site can have several designations.
    habitat = np.zeros(shape, dtype="uint8")
    landscape = np.zeros(shape, dtype="uint8")
    for name in ["sac.zip", "spa.zip", "sacNI.zip", "spaNI.zip", "ram.zip"]:
        layer = gpd.read_file(raw / name, columns=[]).to_crs(crs)
        habitat |= burn(layer.geometry, touch=True)
    for name in ["npark.geojson", "nsa.zip"]:
        layer = gpd.read_file(raw / name, columns=[]).to_crs(crs)
        landscape |= burn(layer.geometry, touch=True)
    return codes, habitat, landscape


# %% 36. Put Copernicus GLO-90 on the same grid
# The supplied terrain grid has only zeros in Northern Ireland.
# Use one elevation source for all four countries. Keep missing heights separate.
def read_heights(raw):
    heights = np.full(shape, np.nan, dtype="float32")
    coast = uk.to_crs(4326)
    for lat in range(49, 61):
        for lon in range(-9, 2):
            tile = box(lon - 0.005, lat - 0.005, lon + 1.005, lat + 1.005)
            with np.errstate(invalid="ignore"):
                on_land = coast.intersects(tile).any()
            if not on_land:
                continue
            side = "W" if lon < 0 else "E"
            label = f"N{lat:02d}_00_{side}{abs(lon):03d}_00"
            key = f"Copernicus_DSM_COG_30_{label}_DEM"
            url = f"https://copernicus-dem-90m.s3.amazonaws.com/{key}/{key}.tif"
            path = get_file(raw, label + ".tif", url)
            with rasterio.open(path) as src:
                reproject(rasterio.band(src, 1), heights, dst_transform=transform,
                          dst_crs=crs, resampling=Resampling.bilinear,
                          init_dest_nodata=False)
    # Store height in tenths of a metre to keep the input file small.
    return np.where(np.isfinite(heights), np.rint(heights * 10), -32768).astype("int16")


# %% 37. Read the four input bands
if not base_file.exists():
    with tempfile.TemporaryDirectory() as temp:
        raw = Path(temp)
        codes, habitat, landscape = land_layers(raw)
        height_dm = read_heights(raw)
        with rasterio.open(base_file, "w", driver="GTiff", width=shape[1], height=shape[0],
                           crs=crs, transform=transform, count=4, dtype="int16",
                           tiled=True, compress="deflate", interleave="band") as dst:
            for i, band in enumerate([height_dm, codes, habitat, landscape], 1):
                dst.write(band, i)
            dst.descriptions = ("GLO-90, 0.1 m, -32768 missing", "CORINE 2018, CODE_18",
                                "SAC, SPA and Ramsar", "National Parks and Scottish NSAs")

    del codes, habitat, landscape, height_dm

with rasterio.open(base_file) as src:
    assert src.shape == shape and src.crs == crs and src.transform == transform
    height = src.read(1).astype("float32")
    height[height == -32768] = np.nan
    height /= 10
    cover = src.read(2)
    protected = (src.read(3) == 1) | (src.read(4) == 1)
    print("Input layers:", src.descriptions)


# %% 38. Read the four seasons in the course data
# Use the median for the baseline period only. Do not fill a missing season with zero.
with xr.open_dataset(data / "wind_speed_5km.nc", decode_coords="all") as ds:
    seasons = ds["wind_speed_baseline_median"].load()
annual = seasons.mean(dim="season", skipna=False)
assert annual.rio.crs.to_epsg() == 27700 and seasons.sizes["season"] == 4
centres = annual.to_dataframe(name="speed").dropna(subset=["speed"]).reset_index()
centres = gpd.GeoDataFrame(centres, crs=annual.rio.crs,
                          geometry=gpd.points_from_xy(centres.x, centres.y))
centres = gpd.sjoin(centres, uk_rep[["CTRY25NM", "geometry"]], predicate="within")
wind_cuts = centres["speed"].quantile([0.2, 0.4, 0.6, 0.8]).values
print("UK wind cell centres:", len(centres))
print("Wind breaks in m/s:", wind_cuts.round(3))


# %% 39. Link every small cell to its original wind cell
# Save the wind cell number. Moving to a smaller grid does not improve wind resolution.
wind_ids = np.arange(1, annual.size + 1, dtype="int32").reshape(annual.shape)
wind_ids[annual.isnull().values] = 0
wind_id = np.zeros(shape, dtype="int32")
reproject(wind_ids, wind_id, src_transform=annual.rio.transform(), src_crs=annual.rio.crs,
          dst_transform=transform, dst_crs=crs, resampling=Resampling.nearest)
wind_lookup = np.r_[np.float32(np.nan), annual.values.ravel()]
speed = wind_lookup[wind_id]
land = burn(countries.geometry).astype(bool)
ni = burn(countries.loc[countries.CTRY25NM == "Northern Ireland", "geometry"]).astype(bool)
print("UK land cells without wind data:", (land & (wind_id == 0)).sum())


# %% 40. Calculate slope and distance to built-up areas
# Slope is the change in height per 100 m, in percent, not degrees.
dy, dx = np.gradient(height, step)
slope = np.hypot(dx, dy) * 100
del dx, dy, height
# CORINE 111 and 112 are continuous and discontinuous urban fabric.
urban = np.isin(cover, [111, 112])

def distance_km(target):
    # The nearest target cell has distance zero.
    assert target.any()
    distance = ndimage.distance_transform_edt(~target).astype("float32")
    return distance * (step / 1000)

homes_km = distance_km(urban)
print("Median slope over UK land (%):", round(float(np.nanmedian(slope[land])), 2))


# %% 41. Keep transmission lines at the right voltage
# OSM line IDs can repeat. Check for duplicate geometries after clipping.
import json
with open(data / "uk_transmission_lines.geojson", encoding="utf-8") as file:
    lines = gpd.GeoDataFrame.from_features(json.load(file)["features"], crs=4326)
print("Lines:", len(lines), "  No voltage:", lines.voltage.isna().sum())
live = (lines.disused.fillna("") != "yes") & (lines.frequency.fillna("") != "0")
lines = lines.loc[live, ["voltage", "geometry"]].dropna().to_crs(crs)
lines["voltage"] = lines.voltage.str.split(";")
lines = lines.explode("voltage", ignore_index=True)
lines["voltage"] = pd.to_numeric(lines.voltage, errors="coerce") / 1000

volts = {"England": [275, 400], "Wales": [275, 400],
         "Scotland": [132, 275, 400], "Northern Ireland": [110, 275]}
parts = []
for name, levels in volts.items():
    area = countries[countries.CTRY25NM == name]
    # Check the clipped geometries before using them as distance targets.
    with np.errstate(invalid="ignore"):
        part = gpd.clip(lines[lines.voltage.isin(levels)], area)
    assert part.geometry.is_valid.all() and not part.empty
    part = part[part.length > 0].drop_duplicates("geometry").copy()
    part["network"] = "NI" if name == "Northern Ireland" else "GB"
    parts.append(part)
network = pd.concat(parts, ignore_index=True)
print(network.groupby(["network", "voltage"]).size())


# %% 42. Measure access to the two networks separately
# Keep the two systems apart even where they are close across the sea.
gb_lines = burn(network.loc[network.network == "GB", "geometry"], touch=True).astype(bool)
ni_lines = burn(network.loc[network.network == "NI", "geometry"], touch=True).astype(bool)
grid_km = distance_km(gb_lines)
rows, cols = ndimage.find_objects(ni.astype("uint8"))[0]
ni_dist = distance_km(ni_lines[rows, cols])
grid_km[ni] = ni_dist[ni[rows, cols]]
# A land mass needs a mapped transmission line for an inland connection.
masses, _ = ndimage.label(land)
served = np.unique(masses[land & (gb_lines | ni_lines)])
inland = np.isin(masses, served)
del masses, gb_lines, ni_lines, ni_dist
print("Land with a line on the same land mass (km²):", round(inland.sum() * cell_area))


# %% 43. Apply the exclusions before assigning scores
# The land classes are from CORINE 2018. Agriculture and turbines can share land.
# Exclude the protected habitats and landscapes built in step 35.
# The 18% slope and 500 m distance are study assumptions, not UK legal limits.
# UK screening rules adapted from the European scenarios (Elsner et al., 2026, pp. 16–17). https://doi.org/10.2760/4154939
max_slope_pct = 18
urban_buffer_km = 0.5
use_land = ((cover >= 200) & (cover < 300)) | np.isin(cover, [321, 322, 324])
observed = land & (wind_id > 0) & np.isfinite(slope) & (cover > 0)
suitable_cover = observed & use_land
outside_protection = suitable_cover & ~protected
screen = outside_protection & (slope < max_slope_pct)
eligible = screen & (homes_km >= urban_buffer_km)
for title, mask in [("UK outline", land), ("Complete data", observed),
                    ("Land cover", suitable_cover), ("Outside protected areas", outside_protection),
                    ("Below the slope limit", screen), ("After settlement buffer", eligible)]:
    print(title, round(mask.sum() * cell_area, 1), "km²")
del use_land, suitable_cover, outside_protection, urban, cover


# %% 44. Turn each factor into a score from 1 to 5
# Quintiles compare local ranks in different units. They are not design limits.
# Split each factor at its 20th, 40th, 60th and 80th percentiles.
# Use the original UK wind cells once each. Use eligible land for the other three factors.
# A value on a break stays in the lower interval. Reverse the score for grid and slope.
def rate(values, cuts, high_is_good):
    rating = np.searchsorted(cuts, values[eligible], side="left").astype("uint8") + 1
    if not high_is_good:
        rating = 6 - rating
    result = np.zeros(shape, dtype="uint8")
    result[eligible] = rating
    return result

def breaks(values):
    return np.percentile(values[eligible], [20, 40, 60, 80])

grid_cuts, slope_cuts, home_cuts = breaks(grid_km), breaks(slope), breaks(homes_km)
factors = ["Wind", "Grid", "Slope", "Settlement"]
cuts = pd.DataFrame([wind_cuts, grid_cuts, slope_cuts, home_cuts],
                    index=factors, columns=["P20", "P40", "P60", "P80"])
print(cuts.round(3).to_string())
wind_score = rate(speed, wind_cuts, True)
grid_score = rate(grid_km, grid_cuts, False)
slope_score = rate(slope, slope_cuts, False)
home_score = rate(homes_km, home_cuts, True)


# How a value gets a score · Table 2
# Read the four cuts from left to right. The five intervals end at P20, P40, P60 and P80,
# followed by the values above P80. A value on a cut stays in the lower interval. Use the
# full values in the calculations.
#
# | Factor | Unit | P20 | P40 | P60 | P80 | Scores in order |
# |:---|:---|---:|---:|---:|---:|:---|
# | Wind | m/s | 3.701 | 3.942 | 4.174 | 4.660 | 1, 2, 3, 4, 5 |
# | Distance to a line | km | 1.897 | 4.805 | 9.026 | 16.227 | 5, 4, 3, 2, 1 |
# | Slope | % | 1.320 | 2.795 | 4.767 | 8.053 | 5, 4, 3, 2, 1 |
# | Distance to urban land | km | 1.140 | 1.903 | 2.884 | 4.604 | 1, 2, 3, 4, 5 |
#
# The 9,751 wind cells each count once. Repeating a wind cell for every eligible 100 m cell
# would give more weight to places with more eligible land. The other three factors use
# eligible cells. These are relative ranks, not legal limits. Step 52b gives a worked
# example.


# %% 45a. Read six comparisons from Maklad et al. (2026)
# Six comparisons from Table 3 (Maklad et al., 2026, p. 12).
# https://link.springer.com/content/pdf/10.1186/s44147-026-01283-1.pdf#page=12
# The authors combined six expert matrices using the geometric mean.
# One source covers all six pairs. These are preferences for Egypt, not a UK survey.
# Recalculate four weights. The published weights cover eight factors.
# Table 1, p. 10 gives score directions. Use the UK score breaks from step 44.
# C1 = wind speed. C2 = slope. C3 = distance to lines. C6 = distance to cities.
# Use distance to mapped urban areas as the UK measure for C6.
# Each key gives the row and column in the upper half of Table 3.
maklad_codes = {"Wind": "C1", "Grid": "C3", "Slope": "C2", "Settlement": "C6"}
maklad_input = {
    ("C1", "C2"): 2,     # Wind / slope
    ("C1", "C3"): 2,     # Wind / grid
    ("C1", "C6"): 6,     # Wind / settlement
    ("C2", "C3"): 1/3,   # Slope / grid. The UK order needs grid / slope.
    ("C2", "C6"): 4,     # Slope / settlement
    ("C3", "C6"): 4      # Grid / settlement
}
n_factors = len(factors)
n_pairs = n_factors * (n_factors - 1) // 2
print("Number of factors:", n_factors)
print("Pairs needed:", n_factors, "x", n_factors - 1, "/ 2 =", n_pairs)
assert len(maklad_input) == n_pairs


# %% 45b. Put the entries in UK order and build the matrix
# The two papers list the factors in different orders.
# If the paper gives B / A, take its reciprocal to get A / B.
from fractions import Fraction

def read_pairs(codes, inputs):
    assert len(inputs) == n_pairs
    assert len(set(codes.values())) == len(factors)
    values = {}
    for i, row in enumerate(factors):
        for col in factors[i + 1:]:
            a, b = codes[row], codes[col]
            if (a, b) in inputs:
                value = inputs[(a, b)]
                source = f"{a}/{b} = {Fraction(value).limit_denominator()}"
            else:
                back = inputs[(b, a)]
                value = 1 / back
                shown = Fraction(back).limit_denominator()
                source = f"{b}/{a} = {shown}, take 1 / ({shown})"
            values[(row, col)] = value
            print(f"{row} / {col}: {source} -> {value:g}")
    return values

def make_matrix(values):
    table = pd.DataFrame(1.0, index=factors, columns=factors)
    for (row, col), value in values.items():
        table.loc[row, col] = value
        table.loc[col, row] = 1 / value
    assert len(values) == n_pairs and (table > 0).all().all()
    assert np.allclose(table * table.T, 1)
    return table

print("Maklad et al. (2026, p. 12), Table 3")
comparisons = read_pairs(maklad_codes, maklad_input)
pairs = make_matrix(comparisons)
column_totals = pairs.sum(axis=0)
pair_table = pairs.copy()
pair_table.loc["Total"] = column_totals
print(pair_table.round(6).to_string())


# %% 45c. Divide each entry by its column total
# Divide by the original totals. Round only for printing.
normalised = pairs.div(column_totals, axis="columns")
assert np.allclose(normalised.sum(axis=0), 1)
print("Normalised matrix")
print(normalised.round(6).to_string())
print("Column totals after division")
print(normalised.sum(axis=0).round(6).to_string())


# %% 45d. Take the mean of each row to calculate the four weights
# The first row shows the full calculation for Wind.
weights = normalised.mean(axis=1)
print("Maklad et al. (2026), four factors. Wind row")
for name in factors:
    entry = pairs.loc["Wind", name]
    total = column_totals[name]
    print(f"{name}: {entry:g} / {total:.6f} = {entry / total:.6f}")
wind_sum = normalised.loc["Wind"].sum()
print(f"Wind weight: {wind_sum:.6f} / {n_factors} = {weights['Wind']:.6f}")
weight_table = pd.DataFrame({"Row sum": normalised.sum(axis=1),
                             "Row mean": weights, "Weight (%)": weights * 100})
print(weight_table.round(5).to_string())
print(f"Total weight: {weights.sum():.2%}")
assert np.isclose(weights.sum(), 1)


# %% 45e. Check how consistent the six judgements are
# Use the largest eigenvalue of the original comparison matrix for this check.
# The four-factor random index is 0.90 (Navarro et al., 2023, p. 594).
# RI reference: https://victoryepes.blogs.upv.es/wp-content/uploads/2023/06/Navarro-et-al-2023.pdf#page=3
# Use the 0.10 limit (UCL, 2026a, slide 21, PDF p. 22).
assert n_factors == 4
largest = np.linalg.eigvals(pairs.to_numpy()).real.max()
ci = (largest - n_factors) / (n_factors - 1)
ri = 0.90
cr = ci / ri
print(f"Largest eigenvalue: {largest:.6f}")
print(f"Consistency index: ({largest:.6f} - {n_factors}) / {n_factors - 1} = {ci:.6f}")
print(f"Consistency ratio: {ci:.6f} / {ri:.2f} = {cr:.6f}")
if not 0 <= cr <= 0.10:
    raise ValueError("Review the comparisons. The consistency ratio exceeds 0.10.")
print("The comparisons meet the course consistency test.")


# What the weight test means · Table 3
# Maklad uses an Egyptian panel of six experts. Tunalı uses comparisons from the literature
# for Şarköy in Türkiye. Compare wind and grid first. The two judgements are 2 and 5. The
# main case gives line access more weight, which matters for a 500 MW project. The second
# case tests a stronger preference for wind.
#
# Keep four common criteria. Rebuild the two small matrices from the six pairs in steps 45a
# and 54c. The consistency test checks how the pairs fit together. It cannot show that these
# preferences hold in the UK.


# %% 45f. Check the weights with a second calculation
# Use step 45d for the main map and main sites. Test the other paper separately.
# AHPy uses the principal eigenvector. NumPy can also calculate this vector.
eigenvalues, eigenvectors = np.linalg.eig(pairs.to_numpy())
main_vector = eigenvectors[:, eigenvalues.real.argmax()].real
eigen_weights = pd.Series(main_vector / main_vector.sum(), index=factors)
check_weights = pd.DataFrame({"Row_mean_pct": 100 * weights,
                              "Eigenvector_pct": 100 * eigen_weights})
check_weights["Difference_pp"] = 100 * (eigen_weights - weights)
print(check_weights.round(5).to_string())
print("Largest absolute difference in percentage points:",
      round(check_weights.Difference_pp.abs().max(), 5))


# %% 45g. Check the same six inputs with the package on PDF page 23
# No package installation is needed to calculate the main results.
# AHPy 2.1 is used only for this cross-check. https://pypi.org/project/ahpy/
try:
    import ahpy
except ModuleNotFoundError:
    print("The optional package check is skipped. Step 45f checks the eigenvector with NumPy.")
else:
    # More decimal places than the lecture example make small differences visible.
    result = ahpy.Compare(name="onshore_wind", comparisons=comparisons,
                          precision=8, random_index="saaty")
    package_weights = pd.Series(result.target_weights).reindex(factors)
    print("AHPy weights (%)")
    print((100 * package_weights).round(5).to_string())
    print("AHPy consistency ratio:", result.consistency_ratio)
    # AHPy 2.1 uses RI = 0.89 for four factors with the Saaty option.
    print("Same consistency index divided by 0.89:", round(ci / 0.89, 8))
    assert np.allclose(package_weights, eigen_weights, rtol=0, atol=0.000001)


# %% 46. Combine the scores without using existing project density
def combine(w):
    score = np.zeros(shape, dtype="float32")
    for weight, layer in zip(w.loc[factors], [wind_score, grid_score, slope_score, home_score]):
        score += np.float32(weight) * layer
    score[~eligible] = np.nan
    return score

print("Four weights recalculated from Table 3 (Maklad et al., 2026, p. 12)")
print(" + ".join(f"{weights[name]:.6f} x {name}" for name in factors))
score = combine(weights)
assert np.nanmin(score) >= 0.999 and np.nanmax(score) <= 5.001
print("Mean score over eligible land:", round(float(np.nanmean(score)), 2))


# %% 46b. Measure the top class on the national suitability map
# Each share uses eligible land in the same country, before reserving project areas.
# A score of 4 starts the top map class. It is not a minimum for selecting a site.
def map_summary(name, region):
    keep = eligible & region
    area = keep.sum() * cell_area
    high = (keep & (score >= 4)).sum() * cell_area
    return [name, area, high, 100 * high / area, score[keep].mean(dtype="float64")]

rows_by_country = []
for region in countries.itertuples():
    mask_country = burn([region.geometry]).astype(bool)
    rows_by_country.append(map_summary(region.CTRY25NM, mask_country))
rows_by_country.append(map_summary("UK", land))
score_table = pd.DataFrame(rows_by_country, columns=[
    "Country", "Eligible km2", "Score 4-5 km2", "Share (%)", "Mean score"])
print(score_table.round(2).to_string(index=False))
del mask_country


# %% 47. Reserve space around the mapped projects
# REPD gives project points. Circle area in km² = installed MW divided by MW per km².
# This screen is independent of the four scores and uses no project density bonus.
# The brief sets the project size. Use the land density in Elsner et al. (2026, p. 21).
capacity = 500           # MW at each new site
density_mw = 5           # MW per km² of wind farm area
known_sites = onshore_gdf.to_crs(crs).copy()
capacity_col = "Installed Capacity (MWelec)"
median_mw = known_sites[capacity_col].median()
old_mw = known_sites[capacity_col].fillna(median_mw)
radius_m = np.sqrt(old_mw / density_mw / np.pi) * 1000
reserve = burn(known_sites.buffer(radius_m), touch=True).astype(bool)
available = eligible & inland & ~reserve
print("Projects with no MW:", known_sites[capacity_col].isna().sum(), "  Median used:", median_mw)
min_area_km2 = capacity / density_mw
print("Area per new site:", min_area_km2, "km²")
print("Land left for the search:", round(available.sum() * cell_area, 1), "km²")


# %% 47b. Check the area calculation for an existing project
# The size of a circle is an estimate. When circles overlap, count the land once.
project_example = known_sites[capacity_col].dropna().index[0]
old_example = known_sites.loc[project_example, capacity_col]
print("Example REPD reference:", known_sites.loc[project_example, "Ref ID"])
print(f"Area estimate: {old_example:g} MW / {density_mw} MW per km² = {old_example/density_mw:.2f} km²")
print(f"Circle radius: sqrt(area / pi) x 1,000 = {radius_m.loc[project_example]:.0f} m")
print(f"Area needed per new farm: {capacity} / {density_mw} = {capacity/density_mw:.0f} km²")
on_network = (eligible & inland).sum() * cell_area
reserved_area = (eligible & inland & reserve).sum() * cell_area
print(f"Eligible land on a land mass with a line: {on_network:,.2f} km²")
print(f"Reserved part of this land: {reserved_area:,.2f} km²")
assert np.isclose(on_network - reserved_area, available.sum() * cell_area)


# %% 48. Find connected areas inside each search window
# Move a 15 km square in 5 km steps. A shared corner does not join two areas.
# Windows at the edge can only count cells inside the UK.
# A 10 km square could only pass if every cell qualified. A 15 km square
# allows exclusions and bounds the spread of one site. Use one wind cell per step.
# The extra 5 km is a search choice. The shifted grids test the starting point only.
window_km = 15
stride_km = 5
window = int(window_km * 1000 / step)
stride = int(stride_km * 1000 / step)
print(f"Window: {window} cells per side. Move by {stride} cells.")
print("Maximum land in one window:", window_km ** 2, "km²")
print("Minimum share in a single patch:", f"{min_area_km2 / window_km ** 2:.1%}")

def find_areas(mask, size=window, start_row=0, start_col=0):
    records = []
    minimum = int(np.ceil(capacity / density_mw / cell_area))
    for row in range(start_row, shape[0], stride):
        for col in range(start_col, shape[1], stride):
            loc = np.s_[row:row + size, col:col + size]
            if np.count_nonzero(mask[loc]) < minimum:
                continue
            labels, n = ndimage.label(mask[loc])  # shared edges only
            counts = np.bincount(labels.ravel())
            for group in np.where(counts[1:] >= minimum)[0] + 1:
                inside = labels == group
                key = f"{row}-{col}-{group}"
                def avg(grid):
                    return grid[loc][inside].mean(dtype="float64")
                records.append([key, row, col, group, round(counts[group] * cell_area, 2), avg(score),
                                avg(speed), np.median(grid_km[loc][inside]),
                                avg(wind_score), avg(grid_score), avg(slope_score), avg(home_score)])
    return pd.DataFrame(records, columns=["area_id", "row", "col", "group", "area_km2",
                        "score", "wind_ms", "grid_km", "wind_s", "grid_s", "slope_s", "home_s"])


# %% 49. Rank areas and skip any land already selected
def area_cells(area, mask, size=window):
    r, c = int(area.row), int(area.col)
    loc = np.s_[r:r + size, c:c + size]
    labels, n = ndimage.label(mask[loc])
    return loc, labels == area.group

def choose_areas(table, mask, by="score", power_density=density_mw, size=window):
    table = table[table.area_km2 * power_density >= capacity]
    # Break ties by shorter grid distance, then fixed window and patch order.
    ordered = table.sort_values([by, "grid_km", "row", "col", "group"],
                                ascending=[False, True, True, True, True])
    picked = np.zeros(shape, dtype="uint8")
    keep = []
    for index, area in ordered.iterrows():
        loc, inside = area_cells(area, mask, size)
        if np.any(picked[loc][inside]):
            continue
        keep.append(index)
        picked[loc][inside] = len(keep)
        if len(keep) == 20:
            break
    result = table.loc[keep].reset_index(drop=True)
    result.insert(0, "site", np.arange(1, len(result) + 1))
    return result, picked


# %% 50. Check the 20 areas and the total capacity
candidates = find_areas(available)
candidates["equal"] = candidates[["wind_s", "grid_s", "slope_s", "home_s"]].mean(axis=1)
chosen, chosen_id = choose_areas(candidates, available)
chosen["capacity_MW"] = capacity
assert len(chosen) == 20 and chosen.capacity_MW.sum() == 10000
assert np.allclose(np.bincount(chosen_id.ravel())[1:] * cell_area, chosen.area_km2)
assert not ((chosen_id > 0) & ~available).any()
print("Qualifying areas before overlap checks:", len(candidates))
print("Selected area (km²):", round(chosen.area_km2.sum(), 2))
print("Total capacity (GW):", chosen.capacity_MW.sum() / 1000)


# %% 50b. Check the ranking and explain why some higher rows are skipped
# Start in the same order as step 49. A later patch may share cells with an earlier one.
ranked = candidates.sort_values(["score", "grid_km", "row", "col", "group"],
                                ascending=[False, True, True, True, True]).reset_index(drop=True)
ranked["rank_before_overlap"] = ranked.index + 1
site_order = chosen[["site", "area_id"]].merge(
    ranked[["area_id", "rank_before_overlap"]], on="area_id", validate="one_to_one")
assert site_order.rank_before_overlap.is_monotonic_increasing
last_checked = int(site_order.rank_before_overlap.max())
print(f"Checked {last_checked} patches and skipped {last_checked - len(chosen)} overlaps.")
print(f"Lowest selected mean score: {chosen.score.min():.4f}")
seen = set()
rank_log = []
for area in ranked.head(last_checked).itertuples():
    loc, inside = area_cells(area, available)
    matches = set(np.unique(chosen_id[loc][inside])) & seen
    if matches:
        decision = "Overlaps site " + str(min(matches))
    else:
        site_number = len(seen) + 1
        assert chosen.loc[site_number - 1, "area_id"] == area.area_id
        seen.add(site_number)
        decision = "Keep as site " + str(site_number)
    rank_log.append([area.rank_before_overlap, area.area_id, area.score, decision])
rank_log = pd.DataFrame(rank_log, columns=["Rank", "Patch", "Mean", "Decision"])
# Keep all decisions in rank_log. Show the start and the end of the search.
print(pd.concat([rank_log.head(8), rank_log.tail(3)]).round(4).to_string(index=False))
print("Ranks kept after the overlap check:", site_order.rank_before_overlap.tolist())


# Why the search went past rank 20
# A 500 MW site at 5 MW/km² needs 100 km² in one connected area. A 15 km square has 225 km².
# The required share is 100 / 225 = 44.4%. A 10 km square would need every cell. A 5 km step
# moves the window by one wind cell.
#
# Rank 4 shares land with Site 1. Rank 11 becomes Site 4. After 45 overlaps the search
# reaches rank 65 for Site 20. This is a fixed ordering rule. It does not find the best
# possible combination of 20 sites.


# %% 51. Locate each site and measure its remaining characteristics
# Use the cell closest to the centre of the area that is still inside the area.
def locate_sites(sites):
    sites = sites.copy()
    points, details = [], []
    for area in sites.itertuples():
        loc, inside = area_cells(area, available)
        rr, cc = np.where(inside)
        centre = np.argmin((rr - rr.mean()) ** 2 + (cc - cc.mean()) ** 2)
        x, y = transform * (area.col + cc[centre] + 0.5, area.row + rr[centre] + 0.5)
        points.append((x, y))
        details.append([slope[loc][inside].mean(), np.median(homes_km[loc][inside]),
                        homes_km[loc][inside].min(), slope[loc][inside].max()])

    sites[["slope_pct", "homes_km", "min_home_km", "max_slope_pct"]] = details
    sites = gpd.GeoDataFrame(sites, geometry=gpd.points_from_xy(*zip(*points)), crs=crs)
    positions = sites.to_crs(4326)
    sites["longitude"] = positions.geometry.x
    sites["latitude"] = positions.geometry.y
    return sites

chosen = locate_sites(chosen)


# %% 52. Give each representative point a district and country
# December 2025 districts (ONS, 2026b). An area can cross a boundary.
# https://www.data.gov.uk/dataset/e2f256dc-9313-487b-8190-46b0da8c2798/local-authority-districts-december-2025-boundaries-uk-bgc
districts = gpd.read_file(data / "UK_districts_Dec_2025_BGC.geojson").to_crs(crs)
def name_sites(sites):
    sites = sites.copy()
    sites = gpd.sjoin(sites, districts[["LAD25NM", "geometry"]], how="left", predicate="within")
    sites = sites.drop(columns="index_right").rename(columns={"LAD25NM": "district"})
    sites = gpd.sjoin(sites, countries[["CTRY25NM", "geometry"]], how="left", predicate="within")
    sites = sites.drop(columns="index_right").rename(columns={"CTRY25NM": "country"})
    assert sites.site.is_unique and sites[["country", "district"]].notna().all().all()
    return sites

chosen = name_sites(chosen)
print(chosen.groupby("country")["capacity_MW"].agg(["size", "sum"]).to_string())
show_cols = ["site", "district", "area_km2", "wind_ms", "grid_km", "slope_pct", "homes_km", "score"]
print(chosen[show_cols].round(2).to_string(index=False))


# %% 52b. Trace the score of one actual cell in Site 1
# Coordinates refer to the representative point. A whole patch contains many cells.
first = chosen.iloc[0]
r0, c0 = rasterio.transform.rowcol(transform, first.geometry.x, first.geometry.y)
assert chosen_id[r0, c0] == first.site
one_cell = pd.DataFrame(index=factors)
one_cell["Value"] = [speed[r0, c0], grid_km[r0, c0], slope[r0, c0], homes_km[r0, c0]]
one_cell["Unit"] = ["m/s", "km", "%", "km"]
one_cell["Score"] = [wind_score[r0, c0], grid_score[r0, c0],
                     slope_score[r0, c0], home_score[r0, c0]]
one_cell["Weight"] = weights
one_cell["Points"] = one_cell["Score"] * one_cell["Weight"]
print(f"Site {first.site}, {first.district}. Cell at row {r0}, column {c0}.")
# Check how the raw value gives the class. The cut points belong to step 44.
# Count boundaries strictly below the value. Reverse the order for grid and slope.
one_cell["Breaks below"] = cuts.lt(one_cell.Value, axis="index").sum(axis=1)
check_class = 1 + one_cell["Breaks below"]
for name in ["Grid", "Slope"]:
    check_class.loc[name] = 6 - check_class.loc[name]
assert np.array_equal(check_class, one_cell.Score)
print(one_cell[["Value", "Unit", "Breaks below", "Score", "Weight", "Points"]].round(5).to_string())
print("Score of this cell:", round(one_cell.Points.sum(), 5))
assert np.isclose(one_cell.Points.sum(), score[r0, c0])


# %% 52c. Rebuild the mean suitability of every selected patch
# Compute each contribution from all cells. Do not use the marker as a site average.
factor_means = chosen[["wind_s", "grid_s", "slope_s", "home_s"]].copy()
factor_means.columns = factors
contributions = factor_means.mul(weights, axis="columns")
check_site = pd.DataFrame({"Mean cell score": factor_means.iloc[0], "Weight": weights,
                           "Points": contributions.iloc[0]})
print(f"Site {first.site}: mean over {round(first.area_km2 / cell_area):,} cells")
print(check_site.round(5).to_string())
recalculated = contributions.sum(axis=1)
assert np.allclose(recalculated, chosen.score, rtol=0, atol=0.000001)
print(f"Sum of the four contributions: {recalculated.iloc[0]:.5f}")
print(f"Mean from the suitability map: {first.score:.5f}")
site_breakdown = pd.concat([chosen[["site", "district"]], contributions, chosen["score"]], axis=1)
print(site_breakdown.round(3).to_string(index=False))


# From a cell to a whole site · Figures 3 to 5
# At the marker in Site 1 the slope is 4.472%. It lies above 2.795% and below 4.767%, so it
# scores 3. Urban land is 4.272 km away. This gives 4 points. With 5 for wind and 5 for grid
# access, the cell scores 4.561. The mean of all 10,101 cells is 4.260.
#
# The map class starting at 4 describes individual cells. It is not a pass mark for sites.


# %% F1. Count sites with a mean score below 4
# Use the map class boundary from step 46b.
top_band = 4

# Group the selected sites by their mean score.
below_class = chosen[chosen["score"] < top_band]
above_or_equal = chosen[chosen["score"] >= top_band]
print("Sites below", top_band, ":", len(below_class), "of", len(chosen))
print("Site IDs below the boundary:", below_class["site"].tolist())
print("Sites at or above", top_band, ":", len(above_or_equal), "of", len(chosen))


# %% 53. Compare the two peak cells in Figure 2
# Keep the original British National Grid origin. Use the exact peak of each grid.
peaks = []
for size_km in [50, 25]:
    width = size_km * 1000
    x = (onshore_gdf.geometry.x // width) * width
    y = (onshore_gdf.geometry.y // width) * width
    counts = pd.DataFrame({"x": x, "y": y}).value_counts()
    x0, y0 = counts.idxmax()
    # Add vertices before reprojection to preserve the original grid edges.
    square = box(x0, y0, x0 + width, y0 + width).segmentize(500)
    peaks.append([size_km, counts.max(), square])
peaks = gpd.GeoDataFrame(peaks, columns=["side_km", "projects", "geometry"], crs=27700)
peaks = peaks.to_crs(crs)
for i, cell in peaks.iterrows():
    in_cell = burn([cell.geometry]).astype(bool)
    before = eligible & inland & in_cell
    left = available & in_cell
    # Count only a single connected area inside this cell.
    r, c = ndimage.find_objects(in_cell.astype("uint8"))[0]
    old_labels, _ = ndimage.label(before[r, c])
    old_largest = np.bincount(old_labels.ravel())[1:].max(initial=0)
    peaks.loc[i, "mean_score"] = score[eligible & in_cell].mean()
    peaks.loc[i, "largest_before"] = round(old_largest * cell_area, 2)
    labels, n = ndimage.label(left[r, c])
    largest_count = np.bincount(labels.ravel())[1:].max(initial=0)
    peaks.loc[i, "eligible_km2"] = round((eligible & in_cell).sum() * cell_area, 2)
    peaks.loc[i, "left_km2"] = round(left.sum() * cell_area, 2)
    peaks.loc[i, "largest_km2"] = round(largest_count * cell_area, 2)
    peaks.loc[i, "selected_km2"] = round(((chosen_id > 0) & in_cell).sum() * cell_area, 2)
    peaks.loc[i, "selected_points"] = chosen.within(cell.geometry).sum()
print(peaks.drop(columns="geometry").round(2).to_string(index=False))


# %% 53b. Compare complete candidate patches with the two peak cells
# The 15 km windows can cross the original density grid. Count a patch as fully
# inside only if every one of its cells belongs to that peak.
peak_results = []
for i, cell in peaks.iterrows():
    peak_mask = burn([cell.geometry]).astype(bool)
    rr, cc = ndimage.find_objects(peak_mask.astype("uint8"))[0]
    # Skip windows outside the bounding box, then check the actual land cells.
    near = candidates[candidates.row.between(rr.start - window, rr.stop) &
                      candidates.col.between(cc.start - window, cc.stop)]
    for area in near.itertuples():
        loc, inside = area_cells(area, available)
        overlap_count = (inside & peak_mask[loc]).sum()
        if overlap_count > 0:
            peak_results.append([cell.side_km, area.area_id, area.score, area.area_km2,
                                 overlap_count * cell_area, overlap_count == inside.sum()])
peak_test = pd.DataFrame(peak_results, columns=[
    "Peak_km", "Patch", "Score", "Area_km2", "Inside_km2", "Fully_inside"])
del peak_mask


# %% 53c. Separate a shortage of space from a lower suitability score
# Candidate windows overlap. The counts below do not represent independent farms.
for cell in peaks.itertuples():
    hit = peak_test[peak_test.Peak_km == cell.side_km].sort_values("Score", ascending=False)
    full = hit[hit.Fully_inside]
    print(f"{cell.side_km} km peak. Largest connected share of remaining land: "
          f"{cell.largest_km2/cell.left_km2:.1%}")
    print("Patches sharing land:", len(hit), "  Fully inside:", len(full))
    if len(hit):
        print(f"Highest score among all overlapping patches: {hit.Score.max():.4f}")
    if len(full):
        print(full.round(4).to_string(index=False))
print(f"Lowest score selected across the UK: {chosen.score.min():.4f}")


# %% 53d. Explain the gap between the best patch touching the 50 km peak and the last site
# Use a whole patch for both scores. Part of the first patch may lie outside the peak.
overlap_50 = peak_test[peak_test.Peak_km == 50]
best_hit = overlap_50.loc[overlap_50.Score.idxmax()]
peak_area = candidates.set_index("area_id").loc[best_hit.Patch]
last_site = chosen.loc[chosen.score.idxmin()]
grade_names = ["wind_s", "grid_s", "slope_s", "home_s"]
gap = pd.DataFrame(index=factors)
gap["Peak points"] = peak_area[grade_names].to_numpy(dtype=float) * weights
gap["Last site points"] = last_site[grade_names].to_numpy(dtype=float) * weights
gap["Peak minus last"] = gap["Peak points"] - gap["Last site points"]
gap.loc["Total"] = gap.sum(axis=0)
print("Peak patch:", best_hit.Patch, "Area within the peak (km²):", round(best_hit.Inside_km2, 2))
print("Last site:", last_site.site, last_site.district)
print(gap.round(4).to_string())
assert np.isclose(gap.loc["Total", "Peak minus last"], best_hit.Score - last_site.score, atol=1e-6)
other_three = gap.loc[["Wind", "Slope", "Settlement"], "Peak minus last"].sum()
print(f"Grid {gap.loc['Grid', 'Peak minus last']:+.3f}, other three {other_three:+.3f}, "
      f"total {gap.loc['Total', 'Peak minus last']:+.3f}")


# Space and competition · Figure 4
# In the 25 km peak, 235.92 km² remain. The largest patch inside is just 89.84 km². Eleven
# patches cross the edge but none fits fully inside. The best crossing patch scores 3.7983.
#
# In the 50 km peak, the largest patch is 508.21 km². Two candidates lie fully inside.
# Forty-one touch the peak, including those two. Compare their best whole patch with Site
# 20. The grid gap is −0.0578. Wind, slope and settlement together add about 0.023. The net
# gap is about −0.0352 using full precision. No national selection touches either peak. This
# does not rule out other parts of Scotland.


# %% 54. Change one assumption at a time
# Test equal weights, a wind-only ranking, and a lower capacity per km².
def overlap(other):
    same = chosen.area_id.isin(other.area_id)
    return int(same.sum())

for column in ["equal", "wind_ms"]:
    trial, _ = choose_areas(candidates, available, by=column)
    print(column, "same areas:", overlap(trial), "of", len(chosen))
low_density = 4  # Keep the site size at 500 MW but allow more land per MW.
large_minimum = capacity / low_density
larger, larger_id = choose_areas(candidates, available, power_density=low_density)
print(f"At {low_density} MW/km² the minimum is {large_minimum:g} km². Original patches meeting it:",
      (chosen.area_km2 >= large_minimum).sum())
print("After ranking again:", len(larger), "areas,", overlap(larger), "unchanged")


# %% 54b. Test whether the weight calculation changes the final choices
# Use the same six entries. Only the way we calculate the weights changes.
average_grades = candidates[["wind_s", "grid_s", "slope_s", "home_s"]].copy()
average_grades.columns = factors
check_main = average_grades.mul(weights, axis=1).sum(axis=1)
assert np.allclose(check_main, candidates.score, rtol=0, atol=0.000001)
check_candidates = candidates.copy()
check_candidates["eigen_score"] = average_grades.mul(eigen_weights, axis=1).sum(axis=1)
eigen_sites, eigen_ids = choose_areas(check_candidates, available, by="eigen_score")
print("Same patches:", overlap(eigen_sites), "of", len(chosen))
print("Same order:", chosen.area_id.tolist() == eigen_sites.area_id.tolist())
print("Largest absolute change across candidate scores:",
      round((check_candidates.eigen_score - check_candidates.score).abs().max(), 6))
del eigen_ids


# %% 54c. Read the six comparisons in Tunalı (2025)
# Six comparisons from Table 4 (Tunalı, 2025, p. 65). This is PDF page 11.
# https://doi.org/10.29329/fvj.2025.1322.5
# https://www.futurevisionsjournal.com/makale_indir/8201#page=11
# The letters in Table 4 differ from the order in Table 2.
# A = wind speed. C = slope. D = distance to lines. G = distance to settlements.
# The author adapted published views to the local geography of Şarköy.
# Use the upper half of Table 4. Hold all UK exclusions and score breaks fixed.
tunali_codes = {"Wind": "A", "Grid": "D", "Slope": "C", "Settlement": "G"}
tunali_input = {
    ("A", "C"): 6,    # Wind / slope
    ("A", "D"): 5,    # Wind / grid
    ("A", "G"): 6,    # Wind / settlement
    ("C", "D"): 1,    # Slope / grid. Its reverse also equals 1.
    ("C", "G"): 4,    # Slope / settlement
    ("D", "G"): 3     # Grid / settlement
}
print("Tunalı (2025, p. 65), Table 4")
t_comparisons = read_pairs(tunali_codes, tunali_input)
t_pairs = make_matrix(t_comparisons)
t_totals = t_pairs.sum(axis=0)
t_table = t_pairs.copy()
t_table.loc["Total"] = t_totals
print(t_table.round(6).to_string())


# %% 54d. Calculate the new weights and check consistency
# Repeat steps 45c to 45e with the second matrix.
t_normalised = t_pairs.div(t_totals, axis="columns")
t_weights = t_normalised.mean(axis=1)
t_largest = np.linalg.eigvals(t_pairs.to_numpy()).real.max()
t_ci = (t_largest - n_factors) / (n_factors - 1)
t_cr = t_ci / ri
assert np.allclose(t_normalised.sum(axis=0), 1)
assert np.isclose(t_weights.sum(), 1) and 0 <= t_cr <= 0.10
print("Tunalı: each entry divided by its column total")
print(t_normalised.round(6).to_string())
print("Row sum divided by", n_factors, "gives the weight")
print(pd.DataFrame({"Row sum": t_normalised.sum(axis=1), "Row mean": t_weights}).round(6))
print(f"CI = ({t_largest:.6f} - {n_factors}) / {n_factors - 1} = {t_ci:.6f}")
print(f"CR = {t_ci:.6f} / {ri:.2f} = {t_cr:.6f}")

# Compare the values in the same direction. Keep each paper separate.
rows = []
for a, b in comparisons:
    rows.append([a + " / " + b, comparisons[(a, b)], t_comparisons[(a, b)]])
source_pairs = pd.DataFrame(rows, columns=["Pair", "Maklad Table 3", "Tunalı Table 4"])
print(source_pairs.to_string(index=False))
weight_change = pd.DataFrame({"Maklad (%)": weights * 100, "Tunalı (%)": t_weights * 100,
                              "Change (percentage points)": (t_weights - weights) * 100})
print(weight_change.round(4).to_string())


# %% 54e. Score every patch again and repeat the full search
# The new weights change scores. All land rules stay the same.
t_score = combine(t_weights)
t_candidates = candidates.copy()
t_means = []
for area in t_candidates.itertuples():
    loc, inside = area_cells(area, available)
    t_means.append(t_score[loc][inside].mean(dtype="float64"))
t_candidates["score"] = t_means

# Check all scores from the four mean grades. Remove overlaps as in step 49.
t_check = average_grades.mul(t_weights, axis=1).sum(axis=1)
assert np.allclose(t_candidates.score, t_check, rtol=0, atol=0.000001)
t_chosen, t_id = choose_areas(t_candidates, available)
t_chosen["capacity_MW"] = capacity
t_chosen = name_sites(locate_sites(t_chosen))
assert t_chosen.score.is_monotonic_decreasing
assert len(t_chosen) == 20 and t_chosen.capacity_MW.sum() == 10000
assert np.allclose(np.bincount(t_id.ravel())[1:] * cell_area, t_chosen.area_km2)
assert not ((t_id > 0) & ~available).any()
print("Areas scored again:", len(t_candidates))
print(t_chosen.groupby("country")["capacity_MW"].agg(["size", "sum"]).to_string())
print(t_chosen[show_cols].round(3).to_string(index=False))
del t_score


# %% 54f. Match exact patches and measure shared land
# A district can have several sites. Use the patch ID from step 48.
# UK land and windows stay fixed, so each ID refers to the same cells.
assert chosen.area_id.is_unique and t_chosen.area_id.is_unique
chosen["tunali_rank"] = chosen.area_id.map(t_chosen.set_index("area_id").site).astype("Int64")
t_chosen["maklad_rank"] = t_chosen.area_id.map(chosen.set_index("area_id").site).astype("Int64")
same = chosen.tunali_rank.notna()
assert same.sum() == t_chosen.maklad_rank.notna().sum() == overlap(t_chosen)
for site in chosen[same].itertuples():
    loc, inside = area_cells(site, available)
    assert (t_id[loc][inside] == site.tunali_rank).all()
print("Same patches:", same.sum(), "of", len(chosen))
print(chosen[["site", "area_id", "district", "tunali_rank"]].to_string(index=False))

# Two windows may still cover some of the same land. Count the cells in both lists.
shared_km2 = np.count_nonzero((chosen_id > 0) & (t_id > 0)) * cell_area
main_km2 = chosen.area_km2.sum()
test_km2 = t_chosen.area_km2.sum()
assert chosen.loc[same, "area_km2"].sum() <= shared_km2 <= min(main_km2, test_km2)
print(f"Shared land: {shared_km2:,.2f} km² of {main_km2:,.2f} km² in the main list")
print(f"Share of main land also in the test: {100 * shared_km2 / main_km2:.2f}%")
print(f"Share of test land also in the main list: {100 * shared_km2 / test_km2:.2f}%")


# %% H1. Find the share of sites selected with both sets of weights
# Step 54f uses area_id to match the two lists.
same_count = same.sum()
same_pct = same_count / len(chosen) * 100
print("Same sites under both weights:", same_count, "of", len(chosen))
print("Share of the main sites (%):", round(same_pct, 2))


# %% 55. Test a stricter definition of grid access
# Keep the original score breaks. Only allow lines of 275 kV or higher here.
main = network[network.voltage >= 275]
strong_gb = burn(main.loc[main.network == "GB", "geometry"], touch=True).astype(bool)
strong_ni = burn(main.loc[main.network == "NI", "geometry"], touch=True).astype(bool)
strong_km = distance_km(strong_gb)
r, c = ndimage.find_objects(ni.astype("uint8"))[0]
strong_km[ni] = distance_km(strong_ni[r, c])[ni[r, c]]
strong_s = rate(strong_km, grid_cuts, False)
strict = candidates.copy()
new_grid = []
for area in strict.itertuples():
    loc, inside = area_cells(area, available)
    new_grid.append([strong_s[loc][inside].mean(), np.median(strong_km[loc][inside])])
strict[["new_grid", "grid_km"]] = new_grid
# Subtract the old grid contribution and add the new one. No other score changes.
strict["score"] += weights["Grid"] * (strict.new_grid - strict.grid_s)
strong_sites, _ = choose_areas(strict, available)
chosen["also_275kV"] = chosen.area_id.isin(strong_sites.area_id)
print("Same areas with 275 kV and above:", overlap(strong_sites))
print(chosen.groupby("country")["also_275kV"].sum().to_string())
del strong_gb, strong_ni, strong_km, strong_s


# %% 55b. Show which of the same 20 areas survive each change
# A changed boundary has a different area ID. Count only exact matches.
tests = chosen[["site", "district"]].copy()
for column in ["equal", "wind_ms"]:
    other, trial_ids = choose_areas(candidates, available, by=column)
    tests[column] = chosen.area_id.isin(other.area_id)
tests["tunali"] = chosen.tunali_rank.notna()
tests["eigenvector"] = chosen.area_id.isin(eigen_sites.area_id)
tests["at_least_275kV"] = chosen["also_275kV"]
tests["at_4MW_km2"] = chosen.area_id.isin(larger.area_id)
print(tests.to_string(index=False))
print("Same areas after ranking again")
print(tests.iloc[:, 2:].sum().to_string())
del trial_ids


# How to read a change in rank
# Each test starts with the same main list for comparison. The grid test changes the
# distances used in the score and reranks all candidates. A patch that leaves the top 20 may
# still be possible to connect. A patch that stays still needs a grid study.
#
# The reserve around existing projects stays fixed.


# %% H2. Compare the land test and the new selection at 4 MW/km²
# Check the original sites against the new area limit from step 54.
area_ok = chosen["area_km2"] >= large_minimum
eligible_for_more_land = chosen[area_ok]
area_pct = len(eligible_for_more_land) / len(chosen) * 100

# Match the old area IDs to the new list and keep the original site numbers.
still_in = chosen["area_id"].isin(larger["area_id"])
kept_after_ranking = chosen[still_in]
kept_pct = len(kept_after_ranking) / len(chosen) * 100

print("Minimum area (km²):", large_minimum)
print("Large enough:", len(eligible_for_more_land), "of", len(chosen))
print("Share with enough land (%):", round(area_pct, 2))
print("Selected again:", len(kept_after_ranking), "of", len(chosen))
print("Share selected again (%):", round(kept_pct, 2))

# Show the original sites that met the area limit but left the list.
missed_sites = chosen[area_ok & ~still_in]
print(missed_sites[["site", "district", "area_km2", "score"]].round(2).to_string(index=False))


# %% H2b. Check the first overlap for sites that pass the land test
# Use the order from step 50b. The lower density only changes the area limit.
rank_by_id = ranked.set_index("area_id")["rank_before_overlap"]
for _, old_site in missed_sites.iterrows():
    loc, inside = area_cells(old_site, available)
    new_ids = larger_id[loc][inside]

    # Only sites picked earlier can block this site.
    for _, new_site in larger.iterrows():
        if rank_by_id[new_site.area_id] >= rank_by_id[old_site.area_id]:
            break
        shared_cells = (new_ids == new_site.site).sum()
        if shared_cells > 0:
            overlap_km2 = shared_cells * cell_area
            print("Original site:", old_site.site, "Score:", round(old_site.score, 2))
            print("Earlier pick in the new list:", new_site.site, "Score:", round(new_site.score, 2))
            print("Shared area (km²):", round(overlap_km2, 2))
            break


# %% 56. Use the course wind curve for each season and site
# The four medians give a screening estimate. They are not an hourly wind record.
# https://benvyz.github.io/benv0093/coursework.html#from-speed-to-power
# Each season uses the same hub height, exponent and 2,500 kW curve from the brief.
def calc_turbine_speed(speed, turbine_height=70, data_height=10, hellman_exponent=1/7):
    return speed * (turbine_height / data_height) ** hellman_exponent

power_curve = np.array([0, 0, 0, 102, 257, 471, 750, 1194, 1713, 2227, 2465, 2500,
                        2500, 2500, 2500, 2500, 2500, 2500, 2500, 2500, 2500, 2500, 2500, 2400, 2250])

def speed_to_power(speed):
    return np.interp(np.clip(speed, 0, 24), np.arange(25), power_curve)

hub_speed = calc_turbine_speed(seasons.values)
power_kw = speed_to_power(hub_speed)
# Area-weighted output. Each fine cell uses the value of its parent wind cell.
power_lookup = np.r_[np.nan, power_kw.mean(axis=0).ravel()]
def add_power(sites):
    sites = sites.copy()
    factors_by_site = []
    for area in sites.itertuples():
        loc, inside = area_cells(area, available)
        parent_ids = wind_id[loc][inside]
        factors_by_site.append(power_lookup[parent_ids].mean() / 2500)
    sites["curve_factor"] = factors_by_site
    sites["MWh_year"] = sites.capacity_MW * 8760 * sites.curve_factor
    assert sites.curve_factor.between(0, 1).all()
    return sites

chosen = add_power(chosen)
t_chosen = add_power(t_chosen)
print("Maklad annual generation (TWh):", round(chosen.MWh_year.sum() / 1e6, 3))
print("Tunalı annual generation (TWh):", round(t_chosen.MWh_year.sum() / 1e6, 3))


# %% 56b. Trace Site 1 from the original 5 km wind cells to annual generation
# Each 100 m cell represents the same area. Count how much comes from each parent.
loc, in_first = area_cells(first, available)
parent, counts = np.unique(wind_id[loc][in_first], return_counts=True)
assert (parent > 0).all()
parent_table = pd.DataFrame({"Wind_cell": parent, "Area_km2": counts * cell_area,
                             "Area_share": counts / counts.sum(), "Mean_kW": power_lookup[parent]})
parent_table["Contribution_kW"] = parent_table.Area_share * parent_table.Mean_kW
print(parent_table.round(4).to_string(index=False))
mean_kw = parent_table.Contribution_kW.sum()
site_cf = mean_kw / power_curve.max()
print(f"Capacity factor: {mean_kw:.2f} kW / {power_curve.max()} kW = {site_cf:.3%}")
print(f"Annual output: {capacity} MW x 8,760 h x {site_cf:.6f} = {chosen.MWh_year.iloc[0]:,.0f} MWh")
assert np.isclose(site_cf, chosen.curve_factor.iloc[0])


# %% 56c. Check the four seasonal inputs for the largest wind cell share
# The flat wind IDs start at 1. Array positions start at 0.
parent_example = int(parent[counts.argmax()])
iy, ix = np.unravel_index(parent_example - 1, annual.shape)
season_table = pd.DataFrame({
    "Season": seasons.season.values,
    "Wind_10m_ms": seasons.values[:, iy, ix],
    "Wind_70m_ms": hub_speed[:, iy, ix],
    "Power_kW": power_kw[:, iy, ix]
})
print("Original 5 km wind cell:", parent_example)
print(season_table.round(3).to_string(index=False))
print("Mean seasonal power (kW):", round(season_table.Power_kW.mean(), 3))
assert np.isclose(season_table.Power_kW.mean(), power_lookup[parent_example])


# %% 57. Scale the DESNZ cost assumptions to 500 MW
# Electricity Generation Costs 2025, Annex A, Technical and Cost Assumptions.
# Use 2030 onshore wind, medium costs, 2024 pounds (DESNZ, 2026c, Annex A, column I).
# https://www.gov.uk/government/publications/electricity-generation-costs-2025
plant_mw = 51.6                      # I3, reference plant size
reference_cf = 0.36                  # I4, net load factor for a separate test
life = 35                            # I6, years
development_kw = 80                  # I8, pounds per kW
construction_kw = 1300               # I20, pounds per kW
infrastructure = 16300 * 1000        # I32, thousands of pounds per reference plant
maintenance = 18400                  # I34, pounds per MW per year
insurance = 3800                     # I36, pounds per MW per year
network_charges = 17700              # I37, pounds per MW per year
discount = 0.076                     # I39, real annual rate
end_per_mw = 31900                   # I43, pounds per MW in the last year

# Infrastructure includes connection. Do not add the same cost a second time.
capex_per_mw = (development_kw + construction_kw) * 1000 + infrastructure / plant_mw
opex_per_mw = maintenance + insurance + network_charges
def add_costs(sites):
    sites = sites.copy()
    sites["capex_GBP"] = sites.capacity_MW * capex_per_mw
    sites["opex_GBP_year"] = sites.capacity_MW * opex_per_mw
    sites["end_GBP"] = sites.capacity_MW * end_per_mw
    return sites

chosen = add_costs(chosen)
t_chosen = add_costs(t_chosen)
print(f"CAPEX per MW: £{capex_per_mw:,.2f}")
print(f"CAPEX per site: £{chosen.capex_GBP.iloc[0]:,.2f}")
print(f"Annual OPEX per site: £{chosen.opex_GBP_year.iloc[0]:,.0f}")
print(f"Final cost per site: £{chosen.end_GBP.iloc[0]:,.0f}")


# %% 57b. Convert the market price into annual revenue
# GB average spot price (Statkraft Markets GmbH, 2025, p. 8).
# https://www.statkraft.de/globalassets/0/.de/geschaftsberichte/2024-stk-markets_geschaeftsbericht2024_englisch.pdf#page=8
# GB onshore wind capture rate for 2024 (KYOS, 2026).
# https://power.kyos.com/capture-rates/GB
spot_price = 73          # GBP per MWh
capture_rate = 0.855     # Wind tends to generate when the price is below average.
price = spot_price * capture_rate
# Apply the GB benchmark to all sites for comparison. It is not an NI price forecast.
for sites in [chosen, t_chosen]:
    sites["revenue_GBP_year"] = sites.MWh_year * price
print(f"Wind price: £{spot_price} x {capture_rate:.1%} = £{price:.3f}/MWh")
print(f"Site 1: {chosen.MWh_year.iloc[0]:,.2f} MWh x £{price:.3f}/MWh "
      f"= £{chosen.revenue_GBP_year.iloc[0]:,.2f} per year")


# %% 58. Discount the costs, revenue and energy of both lists
# Pay CAPEX at year 0. Annual costs, revenue and energy stay the same from year 1 to 35.
years = np.arange(1, life + 1)
discount_factors = 1 / (1 + discount) ** years
annuity = discount_factors.sum()
print(f"Sum of discount factors for years 1 to {life}: {annuity:.8f}")
print(f"Final year discount factor: {discount_factors[-1]:.8f}")

def value_sites(sites):
    sites = sites.copy()
    sites["PV_cost_GBP"] = (sites.capex_GBP + sites.opex_GBP_year * annuity
                             + sites.end_GBP * discount_factors[-1])
    sites["PV_energy_MWh"] = sites.MWh_year * annuity
    sites["PV_revenue_GBP"] = sites.revenue_GBP_year * annuity
    sites["NPV_GBP"] = sites.PV_revenue_GBP - sites.PV_cost_GBP
    sites["LCOE_GBP_MWh"] = sites.PV_cost_GBP / sites.PV_energy_MWh
    sites["gap_GBP_MWh"] = (sites.LCOE_GBP_MWh - price).clip(lower=0)
    check_npv = (price - sites.LCOE_GBP_MWh) * sites.PV_energy_MWh
    assert np.allclose(sites.NPV_GBP, check_npv, atol=0.01, rtol=0)
    return sites

chosen = value_sites(chosen)
t_chosen = value_sites(t_chosen)
pv_cost, pv_energy = chosen.PV_cost_GBP, chosen.PV_energy_MWh
main_lcoe = pv_cost.sum() / pv_energy.sum()
break_even_change = (main_lcoe / price - 1) * 100
print(f"Main portfolio NPV: £{chosen.NPV_GBP.sum():,.2f}")
print(f"Main LCOE: £{main_lcoe:.5f}/MWh. Price less LCOE: £{price - main_lcoe:.5f}/MWh")
print(f"Generation change at zero portfolio NPV: {break_even_change:.5f}%")


# %% 58b. Rebuild Site 1 from cash flows in years 0 to 35
# Show the first and last years. Keep all years in the calculation.
farm = chosen.iloc[0]
cash = pd.DataFrame({"Year": np.arange(life + 1)})
cash["MWh"] = np.where(cash.Year == 0, 0, farm.MWh_year)
cash["Revenue"] = cash.MWh * price
cash["Cost"] = np.where(cash.Year == 0, farm.capex_GBP, farm.opex_GBP_year)
cash.loc[cash.Year == life, "Cost"] += farm.end_GBP
cash["Factor"] = 1 / (1 + discount) ** cash.Year
cash["PV_cash"] = (cash.Revenue - cash.Cost) * cash.Factor
cash["PV_cost"] = cash.Cost * cash.Factor
cash["PV_MWh"] = cash.MWh * cash.Factor
print(cash.iloc[[0, 1, 2, life - 1, life]].round(3).to_string(index=False))
cash_npv = cash.PV_cash.sum()
cash_lcoe = cash.PV_cost.sum() / cash.PV_MWh.sum()
print(f"Site 1 NPV: £{cash_npv:,.2f}")
print(f"Site 1 LCOE: £{cash.PV_cost.sum():,.2f} / {cash.PV_MWh.sum():,.2f} MWh = £{cash_lcoe:.2f}/MWh")
assert np.isclose(cash_npv, farm.NPV_GBP, atol=0.01, rtol=0)
assert np.isclose(cash_lcoe, farm.LCOE_GBP_MWh)


# %% 59. Compare two separate changes with the base case
# Change the load factor alone using DESNZ Annex A, cell I4.
benchmark_mwh = chosen.capacity_MW * 8760 * reference_cf
chosen["NPV_36pct_GBP"] = benchmark_mwh * price * discount_factors.sum() - pv_cost
print(f"Portfolio NPV with {reference_cf:.0%} at every site: £{chosen.NPV_36pct_GBP.sum()/1e9:.2f}bn")
# Test the GB clearing price (DESNZ, 2026a, p. 16) for 20 years (DESNZ, 2025a, p. 12).
# https://assets.publishing.service.gov.uk/media/698a0dc06da2dee8230a9c3a/contracts-for-difference-AR7a.pdf#page=16
# https://assets.publishing.service.gov.uk/media/6880d6f8f47abf78ca1d3550/cfd-ar7-administrative-strike-prices-methodology-note.pdf#page=12
support_years = 20
strike_price = 72.24
gb = chosen.country != "Northern Ireland"
extra = (strike_price - price) * chosen.MWh_year * discount_factors[:support_years].sum()
chosen["NPV_GB_price_test_GBP"] = (chosen.NPV_GBP + extra).where(gb)
before = chosen.NPV_GBP >= 0
after = chosen.NPV_GB_price_test_GBP >= 0
print("GB sites:", gb.sum(), "Non-negative NPV before:", (gb & before).sum(),
      "After:", (gb & after).sum())
print("Turn non-negative:", chosen.loc[gb & ~before & after, "site"].tolist())
print("Still negative:", chosen.loc[gb & ~after, "site"].tolist())
assert chosen.loc[~gb, "NPV_GB_price_test_GBP"].isna().all()


# %% 60. Save separate site tables for the two studies
# A blank rank means the patch is absent from the other top 20.
# The 36% and GB price tests are separate checks on the main 20 only.
cols20 = ["site", "country", "district", "longitude", "latitude", "area_id",
          "capacity_MW", "area_km2", "score", "wind_ms", "grid_km", "slope_pct",
          "homes_km", "wind_s", "grid_s", "slope_s", "home_s", "min_home_km", "max_slope_pct",
          "curve_factor", "MWh_year", "capex_GBP", "opex_GBP_year", "end_GBP",
          "revenue_GBP_year", "PV_cost_GBP", "PV_revenue_GBP", "PV_energy_MWh",
          "NPV_GBP", "LCOE_GBP_MWh", "gap_GBP_MWh"]
main_checks = ["tunali_rank", "also_275kV", "NPV_36pct_GBP", "NPV_GB_price_test_GBP"]
main_file = output / "Baseline_20_onshore_sites.csv"
test_file = output / "Sensitivity_20_onshore_sites.csv"
chosen[cols20 + main_checks].to_csv(main_file, index=False)
t_chosen[cols20 + ["maklad_rank"]].to_csv(test_file, index=False)
for path in [main_file, test_file]:
    print("Saved:", path.relative_to(folder))


# %% 60b. Show the figures in the financial table
# Use baseline B numbers in this cell. Leave non-GB support results blank.
finance = pd.DataFrame({
    "ID": chosen.site,
    "CF_pct": chosen.curve_factor * 100,
    "GWh_year": chosen.MWh_year / 1000,
    "CAPEX_m": chosen.capex_GBP / 1e6,
    "Revenue_m": chosen.revenue_GBP_year / 1e6,
    "NPV_m": chosen.NPV_GBP / 1e6,
    "LCOE": chosen.LCOE_GBP_MWh,
    "GB_test_NPV_m": chosen.NPV_GB_price_test_GBP / 1e6
})
print("Costs, annual revenue and NPV in £ million. LCOE in £/MWh.")
print(finance.round(2).to_string(index=False, na_rep="N/A"))
print(f"Annual portfolio OPEX: £{chosen.opex_GBP_year.sum()/1e6:,.1f}m")
print(f"Mean capacity factor: {finance.CF_pct.mean():.2f}%")
print(f"Break-even price: £{pv_cost.sum()/pv_energy.sum():.2f}/MWh")
print(f"Break-even annual generation: {pv_cost.sum()/price/discount_factors.sum()/1e6:.2f} TWh")
print(f"Portfolio revenue less annual OPEX: £{(chosen.revenue_GBP_year-chosen.opex_GBP_year).sum()/1e9:.3f}bn")


# %% I1. Compare annual generation with UK electricity demand in 2050
# UK demand in TWh per year, from the CCC 2050 Balanced Pathway.
# Demand scenario (Climate Change Committee, 2025, section 7.5.2).
demand_twh = 692

# Add the annual output of the main sites. One TWh is one million MWh.
annual_mwh = chosen["MWh_year"].sum()
annual_twh = annual_mwh / 1e6

# Compare two annual totals in TWh. Round only for display.
demand_pct = annual_twh / demand_twh * 100
print("Number of sites:", len(chosen))
print("Annual generation (MWh):", round(annual_mwh, 2))
print("Annual generation (TWh):", round(annual_twh, 5))
print("UK demand in the 2050 scenario (TWh):", demand_twh)
print("Share of annual demand (%):", round(demand_pct, 2))


# %% 60c. Compare the grid test with the financial result
# Retaining a place in the ranking is different from having spare grid capacity.
# Use IDs so that different sites in the same district remain separate.
positive = chosen.NPV_GBP > 0
retained = chosen.also_275kV
priority = retained & positive
cross = pd.crosstab(retained, positive, margins=True,
                    rownames=["Kept at 275 kV"], colnames=["Positive NPV"])
print(cross.to_string())
print("Positive NPV and retained:", chosen.loc[priority, "site"].tolist())
print("Retained with negative NPV:", chosen.loc[retained & ~positive, "site"].tolist())
print("Positive NPV but not retained:", chosen.loc[~retained & positive, "site"].tolist())
print("Neither condition:", chosen.loc[~retained & ~positive, "site"].tolist())
print(f"Joint capacity: {chosen.loc[priority, 'capacity_MW'].sum()/1000:.1f} GW")
print(f"Joint NPV: £{chosen.loc[priority, 'NPV_GBP'].sum()/1e9:.3f}bn")
print(f"Joint generation: {chosen.loc[priority, 'MWh_year'].sum()/1e6:.2f} TWh")
other_npv = chosen.loc[~priority, "NPV_GBP"].sum()
print(f"NPV for the other sites (£m): {other_npv/1e6:,.2f}")
print("Also retained with 4 MW/km²:", chosen.loc[priority & tests.at_4MW_km2, "site"].tolist())
print("Newly non-negative and retained at 275 kV:", chosen.loc[gb & ~before & after & retained, "site"].tolist())
# These tests are run separately. Look for patches that pass more than one test.
priority_in_test = priority & tests.tunali
print("Positive, kept at 275 kV and also in Tunalı:", chosen.loc[priority_in_test, "site"].tolist())
check_all = priority_in_test & tests.at_4MW_km2
print("Also kept at lower density:", chosen.loc[check_all, "site"].tolist())
print("Kept by both papers with positive NPV:", chosen.loc[positive & tests.tunali, "site"].tolist())


# %% J1. Compare sites in Aberdeenshire by distance to a power line
target_district = "Aberdeenshire"
# Keep all sites in the same district. Start with the shortest median distance.
district_sites = chosen[chosen["district"] == target_district]
district_sites = district_sites.sort_values(by="grid_km", ascending=True)

print("District:", target_district)
print("Number of sites:", len(district_sites))
# Show the main site IDs and the two sensitivity tests.
site_columns = ["site", "grid_km", "wind_ms", "score", "also_275kV", "tunali_rank"]
print(district_sites[site_columns].round(3).to_string(index=False, na_rep="N/A"))


# %% J2. Does the nearest site have the highest NPV?
# J1 put the nearest site first. Read its site ID.
closest_id = district_sites["site"].iloc[0]

# Sort by annual output to find the site that generates the least electricity.
by_output = district_sites.sort_values(by="MWh_year", ascending=True)
lowest_output_id = by_output["site"].iloc[0]

# Put the highest base NPV first.
by_npv = district_sites.sort_values(by="NPV_GBP", ascending=False)
highest_npv_id = by_npv["site"].iloc[0]

print("Closest site:", closest_id)
print("Site with the lowest annual output:", lowest_output_id)
print("Site with the highest base NPV:", highest_npv_id)
print("Does the closest site have the highest base NPV?", closest_id == highest_npv_id)

# Keep the distance order. Convert units only for this table.
district_view = pd.DataFrame({
    "Site": district_sites["site"],
    "Grid_km": district_sites["grid_km"],
    "GWh_year": district_sites["MWh_year"] / 1000,
    "Base_NPV_m": district_sites["NPV_GBP"] / 1e6,
    "GB_test_NPV_m": district_sites["NPV_GB_price_test_GBP"] / 1e6
})
print("NPV in £ million. The GB price test uses the assumptions in step 59.")
print(district_view.round(2).to_string(index=False, na_rep="N/A"))


# %% 60d. Identify the locations behind the portfolio totals
# A positive total may hide losses at some sites.
for name, group in chosen.groupby("country"):
    good = group.NPV_GBP > 0
    print(f"{name}: {len(group)} sites, {good.sum()} positive, "
          f"£{group.NPV_GBP.sum()/1e6:,.1f}m total NPV")
high_npv = chosen.nlargest(2, "NPV_GBP")
print("Two highest NPVs:", high_npv.site.tolist())
print("New sites with the smallest and largest LCOE:",
      chosen.loc[chosen.LCOE_GBP_MWh.idxmin(), "site"], chosen.loc[chosen.LCOE_GBP_MWh.idxmax(), "site"])
print(f"Combined NPV: £{high_npv.NPV_GBP.sum()/1e6:.2f}m")
positive_total = chosen.loc[positive, "NPV_GBP"].sum()
print(f"Share of positive NPV: {high_npv.NPV_GBP.sum()/positive_total:.1%}")
print(f"Sum of positive NPVs: £{chosen.loc[positive, 'NPV_GBP'].sum()/1e9:.3f}bn")
print(f"Sum of negative NPVs (£bn): {chosen.loc[~positive, 'NPV_GBP'].sum()/1e9:.3f}")
print("Capacity by country (GW)")
print((chosen.groupby("country").capacity_MW.sum()/1000).to_string())
print(f"Capacity in Scotland and Northern Ireland: {chosen.loc[chosen.country.isin(['Scotland','Northern Ireland']), 'capacity_MW'].sum()/1000:g} GW")


# %% K1. Split the main sites into Great Britain and Northern Ireland
# Step 59 set gb to True for England, Scotland and Wales.
# Check the country labels before using the opposite condition.
countries_uk = ["England", "Scotland", "Wales", "Northern Ireland"]
assert chosen["country"].isin(countries_uk).all()

gb_rows = chosen[gb]
ni_rows = chosen[~gb]

# Check that each site belongs to one group only.
assert len(gb_rows) + len(ni_rows) == len(chosen)
assert not gb_rows["area_id"].isin(ni_rows["area_id"]).any()
print("Great Britain:", len(gb_rows), "sites", gb_rows["site"].tolist())
print("Northern Ireland:", len(ni_rows), "sites", ni_rows["site"].tolist())


# %% K2. Add up base NPV and discounted generation for each group
# Add the base NPV in pounds. Use all main sites for the UK total.
gb_value = gb_rows["NPV_GBP"].sum()
ni_value = ni_rows["NPV_GBP"].sum()
uk_value = chosen["NPV_GBP"].sum()

# Step 58 already discounted the electricity output over the project life.
gb_energy = gb_rows["PV_energy_MWh"].sum()
ni_energy = ni_rows["PV_energy_MWh"].sum()
uk_energy = chosen["PV_energy_MWh"].sum()

# Check both totals before rounding.
assert np.isclose(gb_value + ni_value, uk_value, rtol=0, atol=0.01)
assert np.isclose(gb_energy + ni_energy, uk_energy, rtol=0, atol=1e-6)

# Change units only for display. One TWh is one million MWh.
market_totals = pd.DataFrame({
    "Area": ["Great Britain", "Northern Ireland", "UK total"],
    "Sites": [len(gb_rows), len(ni_rows), len(chosen)],
    "Base_NPV_GBP_m": [gb_value, ni_value, uk_value],
    "Discounted_TWh": [gb_energy, ni_energy, uk_energy]
})
market_totals["Base_NPV_GBP_m"] = market_totals["Base_NPV_GBP_m"] / 1e6
market_totals["Discounted_TWh"] = market_totals["Discounted_TWh"] / 1e6
print(market_totals.round(3).to_string(index=False))


# %% K3. Find the fall in the Northern Ireland price that makes UK NPV zero
# Only the Northern Ireland price changes. Keep output and costs fixed.
# Use the base UK NPV in pounds and discounted NI output in MWh from K2.
assert uk_value > 0 and ni_energy > 0
critical_drop = uk_value / ni_energy
critical_price = price - critical_drop

# Check the UK NPV at the exact break-even point.
critical_npv = uk_value - critical_drop * ni_energy
assert np.isclose(critical_npv, 0, atol=0.01, rtol=0)

print("Base price (£/MWh):", round(price, 3))
print("Break-even price cut (£/MWh):", round(critical_drop, 6))
print("NI price at break-even (£/MWh):", round(critical_price, 6))
print("UK NPV at break-even (£):", round(critical_npv, 2))


# %% K4. Test the two price cuts one penny apart
# Convert the positive price cut to pence and keep the whole pence.
lower_pence = int(critical_drop * 100)

# An exact penny such as 0.29 can be stored just below 29 after multiplication.
if (lower_pence + 1) / 100 <= critical_drop:
    lower_pence = lower_pence + 1

# Convert the two adjacent cuts back to pounds per MWh.
lower_drop = lower_pence / 100
higher_drop = (lower_pence + 1) / 100

# Subtract the lost NI revenue from the base UK NPV.
lower_npv = uk_value - lower_drop * ni_energy
higher_npv = uk_value - higher_drop * ni_energy
assert lower_drop <= critical_drop < higher_drop
assert lower_npv >= -0.01 and higher_npv < 0

# Show the base case and the two cuts. Keep the original price unchanged.
penny_test = pd.DataFrame({
    "Case": ["Base", "Lower cut", "Higher cut"],
    "Cut_GBP_MWh": [0, lower_drop, higher_drop],
    "NI_price_GBP_MWh": [price, price - lower_drop, price - higher_drop],
    "UK_NPV_GBP_m": [uk_value / 1e6, lower_npv / 1e6, higher_npv / 1e6]
})
print(penny_test.round(3).to_string(index=False))
print(f"First whole-penny cut with a negative UK NPV: £{higher_drop:.2f}/MWh")


# %% 60e. Compare the two portfolios at the same costs and prices
def summary(sites, w, ratio, labels):
    same_cells = np.count_nonzero((chosen_id > 0) & (labels > 0))
    main_cells = np.count_nonzero(chosen_id)
    return {
        "wind_pct": 100 * w["Wind"], "grid_pct": 100 * w["Grid"],
        "slope_pct": 100 * w["Slope"], "settlement_pct": 100 * w["Settlement"],
        "CR": ratio, "sites": len(sites), "capacity_MW": sites.capacity_MW.sum(),
        "same_as_main": overlap(sites), "land_km2": sites.area_km2.sum(),
        "land_in_both_km2": same_cells * cell_area,
        "share_main_land_pct": 100 * same_cells / main_cells,
        "mean_wind_ms": sites.wind_ms.mean(), "mean_grid_km": sites.grid_km.mean(),
        "mean_CF_pct": 100 * sites.curve_factor.mean(), "TWh_year": sites.MWh_year.sum() / 1e6,
        "price_GBP_MWh": price, "CAPEX_GBP_m": sites.capex_GBP.sum() / 1e6,
        "revenue_GBP_m_year": sites.revenue_GBP_year.sum() / 1e6,
        "positive_NPV": (sites.NPV_GBP > 0).sum(), "NPV_GBP_m": sites.NPV_GBP.sum() / 1e6,
        "LCOE_GBP_MWh": sites.PV_cost_GBP.sum() / sites.PV_energy_MWh.sum()
    }

scenarios = pd.DataFrame([summary(chosen, weights, cr, chosen_id),
                          summary(t_chosen, t_weights, t_cr, t_id)],
                         index=["Maklad", "Tunali"])
scenarios.index.name = "Study"
assert np.isclose(scenarios.loc["Tunali", "share_main_land_pct"], 100 * shared_km2 / main_km2)
scenarios.to_csv(output / "AHP_scenarios.csv")
comparison = scenarios.T.copy()
comparison["Test minus main"] = comparison.Tunali - comparison.Maklad
print(comparison.round(5).to_string())


# %% 60f. Check how the change in sites affects NPV
# Match the same locations even if they have different ranks.
match = chosen.merge(t_chosen, on="area_id", suffixes=("_main", "_test"), validate="one_to_one")
assert len(match) == overlap(t_chosen)
for key in ["MWh_year", "NPV_GBP", "LCOE_GBP_MWh"]:
    assert np.allclose(match[key + "_main"], match[key + "_test"], atol=0.000001, rtol=0)

# Compare the sites that leave with the sites that enter.
left_sites = chosen[chosen.tunali_rank.isna()]
new_sites = t_chosen[t_chosen.maklad_rank.isna()]
for name, sites in [("Leave", left_sites), ("Enter", new_sites)]:
    print(name, len(sites), "sites")
    print(f"Annual energy: {sites.MWh_year.sum()/1e6:.4f} TWh")
    print(f"Total NPV (£m): {sites.NPV_GBP.sum()/1e6:,.2f}")
change = t_chosen.NPV_GBP.sum() - chosen.NPV_GBP.sum()
change_from_sites = new_sites.NPV_GBP.sum() - left_sites.NPV_GBP.sum()
change_from_power = (new_sites.MWh_year.sum() - left_sites.MWh_year.sum()) * price * annuity
assert np.isclose(change, change_from_sites, atol=0.01, rtol=0)
assert np.isclose(change, change_from_power, atol=0.01, rtol=0)
print(f"Change in portfolio NPV from the change in generation: £{change_from_power:,.2f}")


# %% 60g. Check every site from year 0 to the last year
# Rebuild each cash flow one year at a time. Compare it with step 58.
for study, sites in [("Maklad", chosen), ("Tunali", t_chosen)]:
    npvs, costs, energy = [], [], []
    for farm_check in sites.itertuples():
        cost = farm_check.capex_GBP
        output_pv = 0
        npv = -cost
        for year in range(1, life + 1):
            payment = farm_check.opex_GBP_year
            if year == life:
                payment += farm_check.end_GBP
            factor = (1 + discount) ** (-year)
            cost += payment * factor
            output_pv += farm_check.MWh_year * factor
            npv += (farm_check.MWh_year * price - payment) * factor
        assert abs(npv - farm_check.NPV_GBP) < 0.01
        assert abs(cost / output_pv - farm_check.LCOE_GBP_MWh) < 0.000001
        npvs.append(npv)
        costs.append(cost)
        energy.append(output_pv)
    assert abs(sum(npvs) - scenarios.loc[study, "NPV_GBP_m"] * 1e6) < 0.01
    assert abs(sum(costs) / sum(energy) - scenarios.loc[study, "LCOE_GBP_MWh"]) < 0.000001
    print(study, "sites checked:", len(npvs))
    print(f"NPV: £{sum(npvs):,.2f}. LCOE: £{sum(costs)/sum(energy):.5f}/MWh")


# %% 60h. Identify which locations need further checks
# Keep the 20 main sites. This smaller group is for surveys only.
survey = chosen[priority_in_test]
print("Positive NPV, retained at 275 kV, and selected with both sets of weights")
print(survey[["site", "district", "area_km2", "tunali_rank"]].round(2).to_string(index=False))
print(f"Capacity: {survey.capacity_MW.sum()/1000:.1f} GW")
print(f"Annual generation: {survey.MWh_year.sum()/1e6:.3f} TWh")
print(f"Total NPV: £{survey.NPV_GBP.sum()/1e6:,.2f} million")
print(f"Largest patch in this group: {survey.area_km2.max():.2f} km²")
also_large = survey.area_id.isin(larger.area_id)
print("Kept at 4 MW/km² and in the survey group:", survey.loc[also_large, "site"].tolist())
print(f"Area needed at {low_density} MW/km²: {large_minimum:g} km²")
print("Cost and annual revenue of the sites that cross zero in the GB test")
gb_check = ["site", "district", "LCOE_GBP_MWh", "revenue_GBP_year", "NPV_GBP", "NPV_GB_price_test_GBP"]
print(chosen.loc[gb & ~before & after, gb_check].round(2).to_string(index=False))

# Check the main and test locations with the longest distance to a line.
for study, sites in [("Maklad", chosen), ("Tunalı", t_chosen)]:
    far = sites.loc[sites.grid_km.idxmax()]
    print(f"{study} {far.site}, {far.district}: {far.grid_km:.2f} km, £{far.LCOE_GBP_MWh:.2f}/MWh")


# %% L1. Check land for the priority survey sites at the lower power density
# Follow the original site IDs through the three checks from step 60c.
print("Main sites:", len(chosen))
print("Positive base NPV:", positive.sum())
print("Also kept in the grid test:", priority.sum())
print("Also selected under both sets of weights:", len(survey))
print("Priority site IDs:", survey["site"].tolist())

# Check the current area of each priority site against the limit from step 54.
fits_limit = survey["area_km2"] >= large_minimum
fits_now = survey[fits_limit]

# Match the original patch IDs to the new list. A site's rank can change.
in_new_list = survey["area_id"].isin(larger["area_id"])
still_selected = survey[in_new_list]

print("Power density (MW/km²):", low_density)
print("Area needed for one site (km²):", large_minimum)
print("Large enough now:", len(fits_now), "of", len(survey))
print("Selected again:", len(still_selected), "of", len(survey))

# Show the extra land needed. A site with enough land has no shortfall.
survey_view = survey[["site", "district", "area_km2"]].copy()
survey_view["shortfall_km2"] = (large_minimum - survey_view["area_km2"]).clip(lower=0)
survey_view["enough_land"] = fits_limit
survey_view["selected_again"] = in_new_list
print(survey_view.round(2).to_string(index=False))


# %% M1. Count the land selected in both lists
# Each row is one 100 m cell from the main sites.
main_mask = chosen_id > 0
main_cells = chosen_id[main_mask]
land_tests = [("Tunalı weights", t_chosen, t_id),
              (f"{low_density} MW/km²", larger, larger_id)]

land_rows = []
for test, new_sites, new_id in land_tests:
    same_patches = chosen["area_id"].isin(new_sites["area_id"]).sum()
    shared_cells = np.count_nonzero(new_id[main_mask])
    land_rows.append([test, same_patches, len(chosen), round(shared_cells * cell_area, 2), main_km2])

land_check = pd.DataFrame(land_rows, columns=[
    "test", "same_patches", "main_sites", "shared_km2", "main_km2"])
land_check["same_pct"] = 100 * land_check["same_patches"] / land_check["main_sites"]
land_check["land_pct"] = 100 * land_check["shared_km2"] / land_check["main_km2"]
assert np.isclose(land_check.loc[0, "shared_km2"], shared_km2)
print(land_check.round(2).to_string(index=False))


# %% M2. Match the old and new sites at the lower power density
cells_4 = pd.DataFrame({"site": main_cells, "new_site": larger_id[main_mask]})
cells_4 = cells_4[cells_4["new_site"] > 0]
pairs_4 = cells_4.groupby(["site", "new_site"]).size().reset_index(name="cells")
pairs_4["shared_km2"] = (pairs_4["cells"] * cell_area).round(2)
new_keys = larger[["site", "area_id"]].rename(columns={"site": "new_site", "area_id": "new_area_id"})
pairs_4 = pairs_4.merge(new_keys, on="new_site", how="left")

by_site = pairs_4.groupby("site")["shared_km2"].sum().reset_index()
land_4 = chosen[["site", "district", "area_id", "area_km2"]].copy()
land_4 = land_4.merge(by_site, on="site", how="left")
land_4["shared_km2"] = land_4["shared_km2"].fillna(0).round(2)
land_4["land_pct"] = land_4["shared_km2"] / land_4["area_km2"] * 100
land_4["same_patch"] = land_4["area_id"].isin(larger["area_id"])
land_4["priority"] = land_4["site"].isin(survey["site"])
assert np.isclose(land_4["shared_km2"].sum(), land_check.loc[1, "shared_km2"])
assert np.allclose(land_4.loc[land_4["same_patch"], "land_pct"], 100)
print(land_4.drop(columns="area_id").round(2).to_string(index=False))
print("Sites with no shared land:", land_4.loc[land_4["shared_km2"] == 0, "site"].tolist())


# %% M3. Check the survey group and follow one site
survey_4 = land_4[land_4["priority"]]
survey_area = survey_4["area_km2"].sum()
survey_shared = survey_4["shared_km2"].sum()
print("Same survey patches:", survey_4["same_patch"].sum(), "of", len(survey_4))
print(f"Shared land: {survey_shared:.2f} of {survey_area:.2f} km² ({100 * survey_shared / survey_area:.2f}%)")

example_site = 6
example_4 = land_4[land_4["site"] == example_site].iloc[0]
parts_4 = pairs_4[pairs_4["site"] == example_site]
print(parts_4.round(2).to_string(index=False))
print(f"Site {example_site}: {example_4.shared_km2:.2f} of {example_4.area_km2:.2f} km² ({example_4.land_pct:.2f}%)")
print(f"Outside the new sites: {example_4.area_km2 - example_4.shared_km2:.2f} km²")


# %% M4. Map the cells inside the original site
from matplotlib.colors import ListedColormap
check_dir = output / "Sensitivity"
check_dir.mkdir(exist_ok=True)

old_site = chosen[chosen["site"] == example_site].iloc[0]
cut, old_cells = area_cells(old_site, available)
new_cells = larger_id[cut]
land_view = old_cells.astype(int)
land_view[old_cells & (new_cells > 0)] = 2
assert np.isclose((land_view == 2).sum() * cell_area, example_4.shared_km2)

fig, axes = plt.subplots(1, 2, figsize=(10, 4.6), layout="constrained")
land_colours = ["#F0F3F5", "#CB623C", "#167A77"]
axes[0].imshow(land_view, cmap=ListedColormap(land_colours), vmin=0, vmax=2, interpolation="nearest")
axes[0].set_title(f"At 4 MW/km², {example_4.land_pct:.2f}% of Site {example_site} is reselected", pad=10)
axes[0].set_axis_off()
axes[0].legend(handles=[Patch(color=land_colours[2], label=f"Shared {example_4.shared_km2:.2f} km²"),
                        Patch(color=land_colours[1], label=f"Left out {example_4.area_km2 - example_4.shared_km2:.2f} km²")],
               loc="upper center", bbox_to_anchor=(0.5, 0), ncol=2, frameon=False)

bar_data = land_check.set_index("test")[["same_pct", "land_pct"]]
bar_data.columns = ["Identical sites", "Shared area"]
bar_data = bar_data.rename(index={"Tunalı weights": "New weights"})
bar_data.plot.bar(ax=axes[1], rot=0, color=["#496288", land_colours[2]], width=0.7)
for bars in axes[1].containers:
    axes[1].bar_label(bars, fmt="%.2f%%", padding=3)
axes[1].spines[["top", "right"]].set_visible(False)
axes[1].set(title="All 20 baseline sites", ylabel="Share of baseline (%)",
            xlabel="", ylim=(0, 105))
axes[1].legend(frameon=False, ncol=2, loc="upper center")
fig.supxlabel("Site overlap calculated in M1–M4. New weights use six comparisons (Tunalı, 2025, p. 65).", fontsize=9, color="#415A65")
fig.savefig(check_dir / "Land_overlap.png", dpi=200, facecolor="white")
if "__file__" not in globals():
    plt.show()
plt.close(fig)


# %% M5. Check how much of each candidate lies inside a peak
hits = peak_test.copy()
hits["inside_pct"] = 100 * hits["Inside_km2"] / hits["Area_km2"]
hits["half_or_more"] = 2 * hits["Inside_km2"].round(2) >= hits["Area_km2"]
peak_counts = hits.groupby("Peak_km")[["half_or_more", "Fully_inside"]].sum()
peak_counts["any_land"] = hits.groupby("Peak_km").size()
peak_counts = peak_counts[["any_land", "half_or_more", "Fully_inside"]]
best_hits = hits.loc[hits.groupby("Peak_km")["Score"].idxmax()]
print(peak_counts.to_string())
print("Highest score among the patches with any land inside each peak")
print(best_hits.drop(columns=["half_or_more", "Fully_inside"]).round(4).to_string(index=False))


# %% N1. Move the first search window by half a step
half_step = stride // 2
assert not available[:half_step, :].any()
assert not available[:, :half_step].any()
shift_km = half_step * step / 1000
starts = pd.DataFrame({"start": ["Original", "East", "South", "Both"],
                       "start_row": [0, 0, half_step, half_step],
                       "start_col": [0, half_step, 0, half_step]})
starts["east_km"] = starts["start_col"] * step / 1000
starts["south_km"] = starts["start_row"] * step / 1000
print(f"Window: {window_km} km. Step: {stride_km} km. Shift on each chosen axis: {shift_km:g} km.")
print(starts.to_string(index=False))

# The two density peaks stay in the same place.
peak_cells = {}
for peak in peaks.itertuples():
    peak_cells[peak.side_km] = np.where(burn([peak.geometry]) > 0)


# %% N2. Select and value the sites for one start
def run_search(row, col):
    areas = find_areas(available, start_row=row, start_col=col)
    farms, farm_id = choose_areas(areas, available)
    farms["capacity_MW"] = capacity
    farms = name_sites(locate_sites(farms))
    farms = add_power(farms)
    farms = add_costs(farms)
    farms["revenue_GBP_year"] = farms["MWh_year"] * price
    farms = value_sites(farms)

    assert len(farms) == len(chosen)
    assert farms["capacity_MW"].sum() == chosen["capacity_MW"].sum()
    assert np.allclose(np.bincount(farm_id.ravel())[1:] * cell_area, farms["area_km2"])
    return farms, farm_id, len(areas)


# %% N3. Run all four searches and measure the land in each site
window_runs = []
for start in starts.itertuples():
    farms, farm_id, n_areas = run_search(start.start_row, start.start_col)
    if start.start_row == 0 and start.start_col == 0:
        assert np.array_equal(farm_id, chosen_id)
        assert np.allclose(farms["NPV_GBP"], chosen["NPV_GBP"], rtol=0, atol=0.01)

    run = farms[cols20].copy()
    run.insert(0, "start", start.start)
    run["candidates"] = n_areas
    n_labels = len(farms) + 1
    shared = np.bincount(farm_id[main_mask], minlength=n_labels)
    run["shared_km2"] = (shared[run["site"]] * cell_area).round(2)
    for width, cells in peak_cells.items():
        inside = np.bincount(farm_id[cells], minlength=n_labels)
        run[f"peak_{width}_km2"] = (inside[run["site"]] * cell_area).round(2)

    window_runs.append(run)
    print(f"{start.start}: {n_areas} candidates, {len(run)} sites")
    del farm_id

window_sites = pd.concat(window_runs, ignore_index=True)


# %% N4. Compare the selected land and the two peaks
window_sites["positive_NPV"] = window_sites["NPV_GBP"] > 0
groups = window_sites.groupby("start", sort=False)
window_check = starts.set_index("start")[["east_km", "south_km"]].copy()
window_check["candidates"] = groups["candidates"].first()
window_check["sites"] = groups.size()
window_check["capacity_MW"] = groups["capacity_MW"].sum()
window_check["land_km2"] = groups["area_km2"].sum().round(2)
window_check["shared_km2"] = groups["shared_km2"].sum().round(2)
window_check["land_pct"] = window_check["shared_km2"] / main_km2 * 100
window_check["peak_25_km2"] = groups["peak_25_km2"].sum()
window_check["peak_50_km2"] = groups["peak_50_km2"].sum()
print(window_check[["sites", "capacity_MW", "land_km2", "shared_km2", "land_pct",
                    "peak_25_km2", "peak_50_km2"]].round(2).to_string())


# %% N5. Calculate the portfolio results for each start
window_check["TWh_year"] = groups["MWh_year"].sum() / 1e6
window_check["positive_NPV"] = groups["positive_NPV"].sum()
window_check["NPV_GBP_m"] = groups["NPV_GBP"].sum() / 1e6
window_check["LCOE_GBP_MWh"] = groups["PV_cost_GBP"].sum() / groups["PV_energy_MWh"].sum()
money_cols = ["TWh_year", "positive_NPV", "NPV_GBP_m", "LCOE_GBP_MWh"]
assert np.allclose(window_check.loc["Original", money_cols], scenarios.loc["Maklad", money_cols])
print(f"Power price: £{price:.3f}/MWh")
print(window_check[money_cols].round(3).to_string())

in_peak = (window_sites["peak_25_km2"] > 0) | (window_sites["peak_50_km2"] > 0)
peak_cols = ["start", "site", "district", "area_km2", "peak_25_km2", "peak_50_km2"]
print("Selected sites with land inside a peak")
print(window_sites.loc[in_peak, peak_cols].round(2).to_string(index=False))


# %% N5b. Find how much power is needed to break even
total_cost = groups["PV_cost_GBP"].sum()
assert np.allclose(total_cost, total_cost.loc["Original"])
window_check["break_even_TWh"] = total_cost / (price * annuity) / 1e6
window_check["above_break_even_GWh"] = (window_check["TWh_year"] - window_check["break_even_TWh"]) * 1000
npv_check = window_check["above_break_even_GWh"] * 1000 * price * annuity
assert np.allclose(npv_check, window_check["NPV_GBP_m"] * 1e6, atol=0.01, rtol=0)
energy_cols = ["TWh_year", "break_even_TWh", "above_break_even_GWh", "NPV_GBP_m"]
print(window_check[energy_cols].round(4).to_string())


# %% N6. Plot land and NPV for the four starts
fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.7), layout="constrained")
fig.suptitle(f"{window_km} km windows, {stride_km} km steps, {shift_km:g} km shift on each chosen axis")
bars = axes[0].bar(window_check.index, window_check["land_pct"], color="#167A77", width=0.62)
axes[0].bar_label(bars, fmt="%.2f%%", padding=4)
axes[0].set(title="Original land selected again", ylabel="Share of original land (%)", ylim=(0, 115))

npv_m = window_check["NPV_GBP_m"]
bar_colours = np.where(npv_m >= 0, "#496288", "#CB623C")
bars = axes[1].bar(window_check.index, npv_m, color=bar_colours, width=0.62)
axes[1].axhline(0, color="#233845", linewidth=1)
axes[1].bar_label(bars, fmt="%.2f", padding=4)
axes[1].set(title="Portfolio NPV", ylabel="NPV (£ million)")
axes[1].margins(y=0.15)
for ax in axes:
    ax.set_xlabel("Search start")
    ax.spines[["top", "right"]].set_visible(False)
fig.supxlabel("Price inputs (Statkraft Markets GmbH, 2025, p. 8; KYOS, 2026)    •    Costs (DESNZ, 2026c, Annex A)", fontsize=9, color="#415A65")
fig.savefig(check_dir / "Search_window.png", dpi=200, facecolor="white")
if "__file__" not in globals():
    plt.show()
plt.close(fig)


# %% N7. Save the two sets of checks
land_check.round(6).to_csv(check_dir / "Land_overlap.csv", index=False)
land_4.round(6).to_csv(check_dir / "Land_overlap_by_site.csv", index=False)
pairs_4.to_csv(check_dir / "Land_overlap_pairs.csv", index=False)
peak_counts.to_csv(check_dir / "Peak_overlap.csv")
window_check.round(9).to_csv(check_dir / "Search_window_summary.csv")
window_sites.to_csv(check_dir / "Search_window_sites.csv", index=False)
print("Saved tables and plots in", check_dir.relative_to(folder))


# %% O1. Check offshore project coordinates in Figure 2
# Keep the REPD type in the main map. Remove inland markers only for this test.
at_sea = sea[~sea["Ref ID"].isin(on_land["Ref ID"])]
sea_rows = []
for case, points in [("REPD", sea), ("Outside land", at_sea)]:
    counts = points.groupby("cell_id").size()
    peaks_at_sea = counts[counts == counts.max()]
    for cell in peaks_at_sea.index:
        square = grid.loc[grid.cell_id == cell, "geometry"].iloc[0]
        x0, y0, x1, y1 = square.bounds
        sea_rows.append([case, len(points), len(counts), cell, counts.max(), x0, y0, x1, y1])

sea_cols = ["case", "projects", "occupied_cells", "cell_id", "peak_count",
            "west_m", "south_m", "east_m", "north_m"]
sea_test = pd.DataFrame(sea_rows, columns=sea_cols)
print(sea_test.to_string(index=False))
print("Same peak cells:", set(sea_test.cell_id[sea_test.case == "REPD"]) ==
      set(sea_test.cell_id[sea_test.case == "Outside land"]))
sea_test.to_csv(check_dir / "Offshore_peak_check.csv", index=False)


# %% O2. How much extra cost would remove the gain from changing weights?
# All costs are in 2024 pounds. I32 already covers connection and I37 covers network charges.
leaving_sites = chosen[~chosen.area_id.isin(t_chosen.area_id)]
entering_sites = t_chosen[~t_chosen.area_id.isin(chosen.area_id)]
swaps = pd.DataFrame(index=["Leaving", "Entering"])
for case, farms in [("Leaving", leaving_sites), ("Entering", entering_sites)]:
    swaps.loc[case, "sites"] = len(farms)
    swaps.loc[case, "TWh_year"] = farms.MWh_year.sum() / 1e6
    swaps.loc[case, "PV_cost_m"] = farms.PV_cost_GBP.sum() / 1e6
    swaps.loc[case, "PV_revenue_m"] = farms.PV_revenue_GBP.sum() / 1e6
    swaps.loc[case, "NPV_m"] = farms.NPV_GBP.sum() / 1e6
swaps.loc["Change"] = swaps.loc["Entering"] - swaps.loc["Leaving"]
gain_m = swaps.loc["Change", "NPV_m"]
energy_gain = swaps.loc["Change", "TWh_year"]
assert np.isclose(swaps.loc["Change", "PV_cost_m"], 0)
assert np.isclose(gain_m, energy_gain * price * annuity)
assert np.isclose(scenarios.loc["Tunali", "NPV_GBP_m"] - gain_m,
                  scenarios.loc["Maklad", "NPV_GBP_m"])
swaps.loc["Change", "extra_PV_cost_per_switch_m"] = gain_m / len(entering_sites)
print(swaps.round(4).to_string())
print(f"Extra discounted cost at equal NPV: £{gain_m:,.2f}m across {len(entering_sites)} changes")
print(f"Average per change: £{gain_m / len(entering_sites):,.2f}m")
swaps.to_csv(check_dir / "Weight_change_value.csv", index_label="group")


# %% O3. Group the baseline sites before checking alternatives
plan = chosen[["site", "area_id", "district", "country", "capacity_MW", "MWh_year",
               "NPV_GBP", "also_275kV", "tunali_rank", "NPV_GB_price_test_GBP"]].copy()
positive = plan.NPV_GBP > 0
stable = plan.also_275kV & plan.tunali_rank.notna()
price_case = (plan.NPV_GBP < 0) & (plan.NPV_GB_price_test_GBP >= 0)
plan["action"] = "Compare alternatives"
plan.loc[price_case, "action"] = "Check price"
plan.loc[positive, "action"] = "Review access or rank"
plan.loc[positive & stable, "action"] = "Survey first"
first_mask = plan.action == "Survey first"
assert set(plan.loc[first_mask, "site"]) == set(survey.site)
assert plan.site.is_unique and len(plan) == len(chosen)
print(plan[["site", "district", "action"]].to_string(index=False))


# %% O4. Check the value of the first group and the remaining sites
order = ["Survey first", "Review access or rank", "Check price", "Compare alternatives"]
def total_by_group(sites, column):
    group = sites.groupby(column)
    totals = group.size().to_frame("sites")
    totals["site_ids"] = group["site"].apply(lambda numbers: ", ".join(numbers.astype(str)))
    totals["GW"] = group["capacity_MW"].sum() / 1000
    totals["TWh_year"] = group["MWh_year"].sum() / 1e6
    totals["NPV_GBP_m"] = group["NPV_GBP"].sum() / 1e6
    return totals

actions = total_by_group(plan, "action").loc[order]
plan["stage"] = np.where(first_mask, "First group", "Remaining")
stages = total_by_group(plan, "stage")
for totals in [actions, stages]:
    assert np.isclose(totals.GW.sum() * 1000, chosen.capacity_MW.sum())
    assert np.isclose(totals.NPV_GBP_m.sum(), scenarios.loc["Maklad", "NPV_GBP_m"])
    print(totals.round(3).to_string())
actions.to_csv(check_dir / "Site_actions.csv")
stages.to_csv(check_dir / "Survey_groups.csv")


# %% O5. Find the initial price that brings NPV to zero in Great Britain
# Revert to the base price after year 20. Leave Northern Ireland out of this price test.
gb_rows = plan.country != "Northern Ireland"
first_years = discount_factors[:support_years].sum()
early_mwh = plan.MWh_year * first_years
plan["break_even_first_20_GBP_MWh"] = (price - plan.NPV_GBP / early_mwh).where(gb_rows)
new_rate = plan["break_even_first_20_GBP_MWh"]
check_npv = plan.NPV_GBP + (new_rate - price) * early_mwh
assert np.allclose(check_npv[gb_rows], 0, atol=0.01)
assert new_rate[~gb_rows].isna().all()
print(plan.loc[price_case, ["site", "district", "break_even_first_20_GBP_MWh"]].round(2).to_string(index=False))
print("GB sites still below zero:", (plan.NPV_GB_price_test_GBP < 0).sum())
print("NI sites below zero at the base price:", ((~gb_rows) & (plan.NPV_GBP < 0)).sum())
plan.to_csv(check_dir / "Site_decisions.csv", index=False)


# %% P1. Price every candidate before filling any gaps
port = output / "Portfolios"
port.mkdir(exist_ok=True)
pool = t_candidates.copy()
pool["capacity_MW"] = capacity
pool = add_costs(add_power(pool))
pool["revenue_GBP_year"] = pool.MWh_year * price
pool = value_sites(pool)
pool["score_M"] = pool.area_id.map(candidates.set_index("area_id").score)
pool["base_id"] = pool.area_id.map(chosen.set_index("area_id").site).astype("Int64")
pool["test_id"] = pool.area_id.map(t_chosen.set_index("area_id").site).astype("Int64")
pool = pool.sort_values(["score", "grid_km", "row", "col", "group"],
                        ascending=[False, True, True, True, True]).reset_index(drop=True)
pool["rank_T"] = pool.index + 1
order_m = pool.sort_values(["score_M", "grid_km", "row", "col", "group"],
                           ascending=[False, True, True, True, True])
pool["rank_M"] = pool.index.map(pd.Series(np.arange(1, len(pool) + 1), index=order_m.index))
assert len(pool) == len(candidates) and pool.area_id.is_unique
assert pool.NPV_GBP.notna().all()
print("All candidate patches:", len(pool))
print("Minimum patch area (km²):", pool.area_km2.min())


# %% P2. Check the two original lists against the full ranking
for group in [chosen, t_chosen]:
    check = pool.set_index("area_id").loc[group.area_id]
    assert np.allclose(check.MWh_year, group.MWh_year, rtol=0, atol=0.001)
    assert np.allclose(check.NPV_GBP, group.NPV_GBP, rtol=0, atol=0.01)

pool_export = pool.rename(columns={"score": "score_T"})
print(pool.loc[pool.test_id.notna(), ["rank_T", "test_id", "area_id"]].to_string(index=False))
print("The full rank comes before the land check. T IDs come after it.")


# %% P3. Set the two retention rules
# Only the first rule considers the GB price test. Both lists use the same market price.
profit = plan.NPV_GBP > 0
support = (plan.NPV_GBP < 0) & (plan.NPV_GB_price_test_GBP >= 0)
keep_p = plan.loc[profit | support, "area_id"].tolist()
keep_l = plan.loc[profit, "area_id"].tolist()
assert set(keep_l).issubset(keep_p)
assert not (support & (plan.country == "Northern Ireland")).any()
for label, keys in [("Price check", keep_p), ("Positive NPV", keep_l)]:
    print(label, "keep", len(keys), "replace", len(chosen) - len(keys))
    print("Baseline IDs:", plan.loc[plan.area_id.isin(keys), "site"].tolist())


# %% P4. Reserve the cells of each retained patch
def reserve_kept(keys, source):
    taken = np.zeros(shape, dtype="uint8")
    for number, key in enumerate(keys, start=1):
        area = source.loc[source.area_id == key].iloc[0]
        loc, inside = area_cells(area, available)
        assert not taken[loc][inside].any()
        taken[loc][inside] = number
    return taken

def check_land(taken, sites, allow_short=False):
    areas = np.bincount(taken.ravel())[1:] * cell_area
    assert len(areas) == len(sites)
    if allow_short:
        assert 0 < len(sites) <= len(chosen)
    else:
        assert len(sites) == len(chosen)
    assert np.allclose(areas, sites.area_km2, atol=0.001, rtol=0)
    assert not ((taken > 0) & ~available).any()
    assert sites.area_id.is_unique and (sites.area_km2 >= min_area_km2).all()
    assert sites.capacity_MW.sum() == len(sites) * capacity


# %% P5. Scan candidates in order and record each decision
def fill_gaps(keys, ranking, require_profit, source=pool, allow_short=False):
    taken = reserve_kept(keys, source)
    picks = keys.copy()
    rows = []
    for area in ranking.itertuples():
        if len(picks) == len(chosen):
            break
        if area.area_id in keys:
            rows.append([area.rank_T, area.area_id, area.NPV_GBP / 1e6, 0.0, "", "Already kept"])
            continue
        loc, inside = area_cells(area, available)
        hits = taken[loc][inside]
        overlap_km2 = np.count_nonzero(hits) * cell_area
        blocks = [picks[i-1] for i in np.unique(hits) if i > 0]
        if blocks:
            result = "Land in use"
        elif require_profit and area.NPV_GBP <= 0:
            result = "NPV not positive"
        else:
            result = "Add"
            picks.append(area.area_id)
            taken[loc][inside] = len(picks)
        rows.append([area.rank_T, area.area_id, area.NPV_GBP / 1e6,
                     round(overlap_km2, 2), ", ".join(blocks), result])
    if len(picks) < len(chosen) and not allow_short:
        raise ValueError("Too few eligible sites to fill the shortlist.")
    log = pd.DataFrame(rows, columns=["rank_T", "area_id", "NPV_m", "overlap_km2", "blocked_by", "decision"])
    log.insert(0, "scan_order", np.arange(1, len(log) + 1))
    return picks, taken, log


# %% P6. Give each selected patch a unique label
def describe_sites(keys, retained, prefix, labels):
    sites = pool.set_index("area_id").loc[keys].reset_index()
    sites["site"] = np.arange(1, len(sites) + 1)
    sites["ID"] = [prefix + str(i).zfill(2) for i in sites.site]
    sites["origin"] = np.where(sites.area_id.isin(retained), "Retained", "Added")
    if not retained:
        sites["origin"] = np.where(sites.base_id.notna(), "Also in B", "Outside B")
    sites = name_sites(locate_sites(sites))
    check_land(labels, sites)
    return sites

def store_sites(sites, filename):
    fields = ["ID", "origin", "base_id", "test_id", "rank_T", "rank_M", "score_M"] + cols20
    table = sites[fields].rename(columns={"score": "score_T"})
    table.to_csv(filename, index=False)
    print(table[["ID", "base_id", "rank_T", "district", "area_km2", "grid_km"]].round(2).to_string(index=False))


# %% P7. Keep the price-check sites and refill from every candidate
p_keys, p_mask, p_log = fill_gaps(keep_p, pool, False)
partial = describe_sites(p_keys, keep_p, "P", p_mask)
p_log.to_csv(port / "P_search.csv", index=False)
store_sites(partial, port / "P_retention.csv")
print(p_log.decision.value_counts().to_string())
print("P NPV at the market price (£m):", round(partial.NPV_GBP.sum() / 1e6, 2))


# %% P8. Retain profitable sites and test new sites without a guarantee
l_keys, l_mask, l_log = fill_gaps(keep_l, pool, True)
locked = describe_sites(l_keys, keep_l, "L", l_mask)
store_sites(locked, port / "L_no_support.csv")
assert (locked.NPV_GBP > 0).all()
l_log.to_csv(port / "L_search.csv", index=False)
print(locked[["ID", "origin", "rank_T", "district", "NPV_GBP"]].round(2).to_string(index=False))
print(l_log.decision.value_counts().to_string())
print("L NPV at the market price (£m):", round(locked.NPV_GBP.sum() / 1e6, 2))


# %% P9. Check the old restriction on the replacement list
restricted = pool[pool.test_id.notna() & pool.base_id.isna()]
old_keys, old_mask, old_log = fill_gaps(keep_p, restricted, False)
old_list = describe_sites(old_keys, keep_p, "R", old_mask)
old_log.to_csv(port / "Restricted_search.csv", index=False)
changed = set(p_keys).symmetric_difference(old_keys)
swap = pool.loc[pool.area_id.isin(changed), ["area_id", "rank_T", "test_id", "area_km2", "grid_km",
                                          "score", "MWh_year", "NPV_GBP"]].copy()
swap["search"] = np.where(swap.area_id.isin(p_keys), "Full", "Restricted")
swap = swap.rename(columns={"score": "score_T"})
swap.to_csv(port / "Changed_patch.csv", index=False)
print(swap.round(3).to_string(index=False))
print("NPV gained by reopening the search (£m):",
      round((partial.NPV_GBP.sum() - old_list.NPV_GBP.sum()) / 1e6, 2))
del old_mask


# %% P10. Find which earlier sites blocked a replacement
def shared_area(key, labels, reference, group):
    area = pool[pool.area_id == key].iloc[0]
    loc, inside = area_cells(area, available)
    cells = labels[loc][inside]
    counts = np.bincount(cells)
    rows = []
    for number in np.where(counts[1:] > 0)[0] + 1:
        other = reference.loc[reference.site == number].iloc[0]
        rows.append([key, int(area.rank_T), group, int(number), other.area_id,
                     round(counts[number] * cell_area, 2)])
    return rows

hits = []
for key in sorted(set(p_keys) - set(old_keys)):
    hits += shared_area(key, t_id, t_chosen, "T")
for key in t_chosen.loc[t_chosen.maklad_rank.isna(), "area_id"]:
    hits += shared_area(key, chosen_id, chosen, "B")
conflicts = pd.DataFrame(hits, columns=["area_id", "rank_T", "compared_with", "other_site",
                                        "other_area_id", "overlap_km2"])
conflicts["other_kept_in_P"] = conflicts.other_area_id.isin(keep_p)
conflicts.to_csv(port / "Overlap_trace.csv", index=False)
print(conflicts.to_string(index=False))


# %% P11. Check that every new choice in P also clears the market price
assert set(partial.area_id) & set(chosen.area_id) == set(keep_p)
assert set(locked.area_id) & set(chosen.area_id) == set(keep_l)
strict_p, strict_mask, strict_log = fill_gaps(keep_p, pool, True)
print("Same P list if new sites need positive NPV:", strict_p == p_keys)
assert strict_p == p_keys
print("Added P sites meeting the test:", (partial.loc[partial.origin == "Added", "NPV_GBP"] > 0).sum())
del strict_mask


# %% P12. Apply the same commercial test without reserving any baseline site
# Scan the full list separately under each set of weights.
m_keys, m_mask, m_log = fill_gaps([], pool.sort_values("rank_M"), True)
grid_case = describe_sites(m_keys, [], "G", m_mask)
m_log.to_csv(port / "G_search.csv", index=False)
store_sites(grid_case, port / "G_screen.csv")
del m_mask

f_keys, f_mask, f_log = fill_gaps([], pool, True)
final = describe_sites(f_keys, [], "F", f_mask)
f_log.to_csv(port / "F_search.csv", index=False)
assert (final.NPV_GBP > 0).all() and (grid_case.NPV_GBP > 0).all()
print("Maklad scan:", m_log.decision.value_counts().to_dict())
print("Tunalı scan:", f_log.decision.value_counts().to_dict())
print("Of the final 20, also in L:", final.area_id.isin(l_keys).sum())
print("Of the final 20, also in T:", final.test_id.notna().sum())
print("Shared land with L (km²):", round(((l_mask > 0) & (f_mask > 0)).sum() * cell_area, 2))


# %% Q1. Compare all lists on the same terms
lists = {"Baseline": chosen, "Wind-led": t_chosen, "13+7": partial,
         "11+9": locked, "Maklad screen": grid_case, "Wind screen": final}
checks = []
for name, sites in lists.items():
    checks.append([name, len(sites), sites.capacity_MW.sum(), sites.area_id.isin(chosen.area_id).sum(),
                   (sites.NPV_GBP > 0).sum(), sites.MWh_year.sum() / 1e6, sites.grid_km.mean(),
                   sites.capex_GBP.sum() / 1e6, sites.revenue_GBP_year.sum() / 1e6,
                   sites.NPV_GBP.sum() / 1e6, sites.PV_cost_GBP.sum() / sites.PV_energy_MWh.sum(),
                   sites.area_km2.sum(), sites.curve_factor.mean() * 100,
                   sites.area_id.isin(strong_sites.area_id).sum(), (sites.grid_km > 10).sum()])
headings = ["case", "sites", "MW", "same_B", "positive", "TWh_year", "mean_grid_km",
            "CAPEX_m", "revenue_m_year", "NPV_m", "LCOE_GBP_MWh", "land_km2", "CF_pct", "also_275_B", "beyond_10km"]
options = pd.DataFrame(checks, columns=headings).set_index("case")
assert options.MW.nunique() == 1 and options.CAPEX_m.nunique() == 1
options.to_csv(port / "Portfolio_options.csv")
print(options.round(4).to_string())
# Compare the six original lists at 7.6%. V11 compares the survey and investment choices.
passing = options[options.positive == options.sites]
preferred = passing.NPV_m.idxmax()
print("Highest NPV among the six base rules with every site profitable:", preferred)
# F is the specified open search with Tunalı weights. Its name does not set the winner.
f_rule = "Wind screen"
print("Does F lead this six-list comparison?", preferred == f_rule)


# %% Q2. What could extra connection costs change?
# Compare any additional present costs above the connection costs already included.
differences = []
for first, second in [("Wind screen", "11+9"), ("Wind screen", "13+7"),
                      ("Wind screen", "Wind-led"), ("Wind screen", "Maklad screen"),
                      ("Wind screen", "Baseline"), ("11+9", "Wind-led"), ("11+9", "13+7"), ("11+9", "Baseline"),
                      ("Wind-led", "13+7"), ("13+7", "Baseline")]:
    a, b = lists[first], lists[second]
    extra = a[~a.area_id.isin(b.area_id)]
    remove = b[~b.area_id.isin(a.area_id)]
    diff = options.loc[first] - options.loc[second]
    gain = (extra.NPV_GBP.sum() - remove.NPV_GBP.sum()) / 1e6
    assert np.isclose(gain, diff.NPV_m) and len(extra) == len(remove)
    assert np.isclose(gain, price * annuity * diff.TWh_year)
    differences.append([first, second, len(extra), diff.TWh_year * 1000, diff.mean_grid_km,
                        gain, 100 * diff.TWh_year / options.loc[first, "TWh_year"]])

gaps = pd.DataFrame(differences, columns=["first", "second", "changes", "extra_GWh",
                                         "mean_grid_change_km", "cost_limit_m", "yield_loss_pct"])
gaps.to_csv(port / "Cost_limits.csv", index=False)
print(gaps.round(4).to_string(index=False))


# %% Q3. Identify the two changes between the new lists
changes = []
for code, sites, other in [("13+7", partial, locked), ("11+9", locked, partial)]:
    unique = sites[~sites.area_id.isin(other.area_id)].copy()
    unique["case"] = code
    changes.append(unique)
moved = pd.concat(changes, ignore_index=True)
show_moves = ["case", "ID", "district", "area_id", "base_id", "rank_T", "grid_km", "MWh_year", "NPV_GBP"]
moved[show_moves].to_csv(port / "P_to_L.csv", index=False)
print(moved[show_moves].round(3).to_string(index=False))
print("Sum for sites unique to each list (£m):")
print((moved.groupby("case").NPV_GBP.sum() / 1e6).round(2).to_string())


# %% Q4. Test hurdle rates without moving any site
# DESNZ (2026c), Electricity Generation Costs 2025, Annex A.
# 'Technical and Cost Assumptions', column I, onshore wind for 2030.
# https://www.gov.uk/government/publications/electricity-generation-costs-2025
rates = {"Low": 0.065, "Medium": discount, "High": 0.089}  # I38, I39, I40
def rate_test(sites, rate):
    pv_years = (1 / (1 + rate) ** np.arange(1, life + 1)).sum()
    pv_cost = sites.capex_GBP + sites.opex_GBP_year * pv_years + sites.end_GBP / (1 + rate) ** life
    pv_energy = sites.MWh_year * pv_years
    table = sites[["site", "area_id", "district"]].copy()
    table["NPV_m"] = (price * pv_energy - pv_cost) / 1e6
    table["LCOE_GBP_MWh"] = pv_cost / pv_energy
    table["PV_cost"] = pv_cost
    table["PV_energy"] = pv_energy
    return table


# %% Q5. Check the same six portfolios at each rate
stress = []
rate_rows = []
for name, sites in lists.items():
    for band, rate in rates.items():
        test = rate_test(sites, rate)
        test["case"] = name
        test["rate_pct"] = rate * 100
        if rate == discount:
            assert np.allclose(test.NPV_m * 1e6, sites.NPV_GBP, atol=0.01, rtol=0)
        rate_rows.append(test)
        stress.append([name, band, rate * 100, (test.NPV_m > 0).sum(), test.NPV_m.sum(),
                       test.PV_cost.sum() / test.PV_energy.sum()])
rate_details = pd.concat(rate_rows, ignore_index=True)
rate_table = pd.DataFrame(stress, columns=["case", "band", "rate_pct", "positive", "NPV_m", "LCOE_GBP_MWh"])
rate_table.to_csv(port / "Rate_test.csv", index=False)
rate_details.to_csv(port / "Rate_by_site.csv", index=False)
print(rate_table.round(2).to_string(index=False))


# %% Q6. Check the sites with the smallest margins
high = rate_details[(rate_details.case == f_rule) & (rate_details.rate_pct == 100 * rates["High"])]
final["NPV_high_m"] = final.area_id.map(high.set_index("area_id").NPV_m)
final["margin_pct"] = 100 * final.NPV_GBP / final.PV_revenue_GBP
final["survey"] = final.area_id.isin(survey.area_id)
final["line_275"] = final.area_id.isin(strong_sites.area_id)
final["first_checks"] = final.survey & (final.NPV_high_m > 0)
final["land_4MW"] = final.area_km2 >= capacity / low_density
assert final.NPV_high_m.notna().all()
assert np.allclose(final.margin_pct, 100 * (1 - final.LCOE_GBP_MWh / price))
print(final[["ID", "margin_pct", "NPV_high_m", "land_4MW", "survey"]].round(3).to_string(index=False))
print("Negative at the high rate:", final.loc[final.NPV_high_m < 0, "ID"].tolist())
print("Retained survey priorities:", final.loc[final.survey, "ID"].tolist())
print("Check first at both rates:", final.loc[final.first_checks, "ID"].tolist())
print("Area meets the lower density test:", final.land_4MW.sum(), "of", len(final))


# %% Q7. Compare the countries represented in each list
# Use the centre cell for the country label. One patch can cross a district boundary.
locations = pool.copy()
locations["site"] = locations.rank_T
locations = name_sites(locate_sites(locations))
region_counts = pd.DataFrame(index=sorted(countries.CTRY25NM))
region_counts.index.name = "country"
region_counts["patches"] = locations.groupby("country").size()
good = locations[locations.NPV_GBP > 0]
region_counts["positive"] = good.groupby("country").size()
region_counts["first_positive_rank"] = good.groupby("country").rank_T.min()
for name, sites in lists.items():
    region_counts[name] = sites.groupby("country").size().reindex(region_counts.index, fill_value=0)
assert region_counts.patches.sum() == len(pool)
assert (region_counts[list(lists)].sum() == len(final)).all()
region_counts.to_csv(port / "Country_comparison.csv")
geo_cols = ["area_id", "country", "district", "longitude", "latitude"]
pool_export.merge(locations[geo_cols], on="area_id", validate="one_to_one").to_csv(
    port / "All_candidates.csv", index=False)
print(region_counts.to_string())


# %% Q8. Why did no English patch enter the final list?
last_rank = f_log.rank_T.max()
english = locations[locations.country == "England"].copy()
first_good = english[english.NPV_GBP > 0].head(1)
last_pick = locations[locations.rank_T == last_rank]
edge = pd.concat([last_pick, first_good])
edge_cols = ["rank_T", "area_id", "district", "grid_km", "score", "MWh_year", "NPV_GBP"]
edge[edge_cols].rename(columns={"score": "score_T"}).to_csv(port / "Cutoff_check.csv", index=False)
print("English candidates up to the last rank:", (english.rank_T <= last_rank).sum())
print("Positive among them:", ((english.rank_T <= last_rank) & (english.NPV_GBP > 0)).sum())
print(edge[edge_cols].round(4).to_string(index=False))
print("First positive English patch by rank:", first_good.rank_T.tolist())


# %% Q9. Compare the shortlist with the baseline and the two density peaks
joint = []
for case, sites, mask in [("13+7", partial, p_mask), ("11+9", locked, l_mask), (f_rule, final, f_mask)]:
    same = sites.area_id.isin(chosen.area_id).sum()
    shared = ((mask > 0) & (chosen_id > 0)).sum() * cell_area
    for size, position in peak_cells.items():
        common = np.count_nonzero(mask[position]) * cell_area
        joint.append([case, same, shared, 100 * shared / main_km2, size, common])
overlays = pd.DataFrame(joint, columns=["case", "same_B", "shared_km2", "land_pct", "peak_km", "inside_km2"])
overlays.to_csv(port / "Revised_land.csv", index=False)
print(overlays.round(3).to_string(index=False))
print("UK demand in 2050 (%):", round(100 * options.loc[f_rule, "TWh_year"] / demand_twh, 3))
print("Operating costs (£m/year):", final.opex_GBP_year.sum() / 1e6)
print("Portfolio loss of generation at break-even (%):",
      round(100 * final.NPV_GBP.sum() / final.PV_revenue_GBP.sum(), 3))


# %% Q10. Save one crosswalk for the maps and tables
key = pool[["area_id", "base_id", "test_id", "rank_T", "rank_M"]].copy()
for field, group in [("P_ID", partial), ("L_ID", locked), ("G_ID", grid_case), ("F_ID", final)]:
    key[field] = key.area_id.map(group.set_index("area_id").ID)
key = key.dropna(subset=["base_id", "test_id", "P_ID", "L_ID", "G_ID", "F_ID"], how="all")
key.to_csv(port / "ID_crosswalk.csv", index=False)
fields_final = ["ID", "origin", "base_id", "test_id", "rank_T", "rank_M", "score_M"] + cols20
fields_final += ["NPV_high_m", "margin_pct", "line_275", "land_4MW", "survey", "first_checks"]
final[fields_final].rename(columns={"score": "score_T"}).to_csv(output / "Selected_20_onshore_sites.csv", index=False)
print("Final list for Figure 5 and Table 5")
print(final[["ID", "district", "origin", "area_km2", "MWh_year", "NPV_GBP"]].round(2).to_string(index=False))
print("Total capacity (GW):", final.capacity_MW.sum() / 1000)


# %% Q11. Identify the cost of fixing the original profitable sites
pairs = []
for label, a, b in [("L", locked, final), ("F", final, locked)]:
    subset = a[~a.area_id.isin(b.area_id)].copy()
    subset["list"] = label
    pairs.append(subset)
diff_sites = pd.concat(pairs, ignore_index=True)
change_cols = ["list", "ID", "area_id", "base_id", "rank_T", "district",
               "grid_km", "NPV_GBP", "MWh_year", "score_M", "score"]
diff_sites[change_cols].rename(columns={"score": "score_T"}).to_csv(port / "L_to_F.csv", index=False)
print(diff_sites[change_cols].round(3).to_string(index=False))
print("Mean line distance for sites that change (km):")
print(diff_sites.groupby("list").grid_km.mean().round(3).to_string())
print("Extra cost per change at equal NPV (£m):")
print((gaps.set_index(["first", "second"]).cost_limit_m / gaps.set_index(["first", "second"]).changes).round(2))


# %% Q12. Vary only the price received in Northern Ireland
ni_tests = []
for name, sites in lists.items():
    ni = sites[sites.country == "Northern Ireland"]
    pv_ni = ni.PV_energy_MWh.sum()
    uk = sites.NPV_GBP.sum()
    # This is a change in price per MWh over all 35 years.
    cut = uk / pv_ni
    site_cut = price - ni.LCOE_GBP_MWh.max()
    assert np.isclose(uk - pv_ni * cut, 0, atol=0.01)
    ni_tests.append([name, len(ni), ni.NPV_GBP.sum() / 1e6, pv_ni / 1e6, site_cut, cut, price - cut])

ni_columns = ["case", "NI_sites", "NI_NPV_m", "NI_PV_TWh", "weakest_NI_margin",
              "cut_to_zero_UK", "NI_price_at_zero_UK"]
ni_data = pd.DataFrame(ni_tests, columns=ni_columns).set_index("case")
ni_data.to_csv(port / "NI_price_test.csv")
print(ni_data.round(5).to_string())


# %% Q13. Check whether the decision changes when the hurdle rate rises
# Keep the 20 sites in each list fixed. The hurdle rates cover more than borrowing costs.
ranking_check = rate_table.pivot(index="case", columns="band", values="NPV_m")
print(ranking_check[["Low", "Medium", "High"]].round(2).to_string())
print("Largest NPV in each column:", ranking_check.idxmax().to_dict())
print("Positive sites at the higher rate:")
print(rate_table[rate_table.band == "High"][["case", "positive"]].to_string(index=False))
print("F relative to L in £m:")
print((ranking_check.loc[f_rule] - ranking_check.loc["11+9"]).round(3).to_string())
print("F energy as a share of annual UK demand in 2050 (%):",
      round(100 * final.MWh_year.sum() / 1e6 / demand_twh, 4))
print("F land needed at 4 MW/km² (km² per project):", capacity / low_density)
print("F mean score using the two matrices:", round(final.score_M.mean(), 4), round(final.score.mean(), 4))
print("F meeting score 4 under each matrix:", (final.score_M >= 4).sum(), (final.score >= 4).sum())



# %% Q14. Separate two changes to the decision rule
# Identify the patches that differ before comparing the money.
def patch_change(left, right):
    a, b = set(left.area_id), set(right.area_id)
    return sorted(a - b), sorted(b - a)

assert patch_change(partial, locked) == patch_change(t_chosen, final)
assert patch_change(partial, t_chosen) == patch_change(locked, final)
changes_2x2 = []
for a, b in [("13+7", "11+9"), ("Wind-led", f_rule), ("13+7", "Wind-led"), ("11+9", f_rule)]:
    gone, new = patch_change(lists[a], lists[b])
    delta = options.loc[b] - options.loc[a]
    changes_2x2.append([a, b, len(new), ", ".join(gone), ", ".join(new),
                        delta.TWh_year * 1000, delta.NPV_m])
changes_2x2 = pd.DataFrame(changes_2x2, columns=["from", "to", "switches", "out", "in", "GWh_gain", "NPV_gain_m"])
changes_2x2.to_csv(port / "Decision_steps.csv", index=False)
print(changes_2x2.drop(columns=["out", "in"]).round(3).to_string(index=False))
assert np.isclose(changes_2x2.NPV_gain_m.iloc[[0, 3]].sum(), options.loc[f_rule, "NPV_m"] - options.loc["13+7", "NPV_m"])


# %% Q15. Verify the recommended cash flows from year zero
years_f = np.arange(life + 1)
pv_factor_f = (1 + discount) ** (-years_f)
cash = []
for site in final.itertuples():
    energy = np.where(years_f > 0, site.MWh_year, 0)
    costs = np.where(years_f == 0, site.capex_GBP, site.opex_GBP_year)
    costs[-1] += site.end_GBP
    revenue = energy * price
    present = (revenue - costs) * pv_factor_f
    level = (costs * pv_factor_f).sum() / (energy * pv_factor_f).sum()
    assert np.isclose(present.sum(), site.NPV_GBP, atol=0.01, rtol=0)
    assert np.isclose(level, site.LCOE_GBP_MWh, atol=1e-8, rtol=0)
    cash.append(pd.DataFrame({"ID": site.ID, "year": years_f, "MWh": energy, "revenue_GBP": revenue,
                              "cost_GBP": costs, "discount_factor": pv_factor_f, "net_PV_GBP": present}))
flows_f = pd.concat(cash, ignore_index=True)
flows_f.to_csv(port / "F_cash_flows.csv", index=False)
print("Discounted cash flows checked:", len(flows_f))
print("F total NPV (£m):", round(flows_f.net_PV_GBP.sum() / 1e6, 3))
print("Price and energy limits for each project")
print(final[["ID", "LCOE_GBP_MWh", "margin_pct"]].round(3).to_string(index=False))


# %% Q16. Compare the two peak squares with the final cut-off
link_fields = ["area_id", "rank_T", "score", "NPV_GBP", "grid_km", "MWh_year"]
peak_review = peak_test.merge(pool[link_fields], left_on="Patch", right_on="area_id", validate="many_to_one")
peak_review = peak_review.rename(columns={"Score": "score_M", "score": "score_T"})
peak_review["positive"] = peak_review.NPV_GBP > 0
peak_review["at_least_half"] = peak_review.Inside_km2 >= peak_review.Area_km2 / 2
peak_review["before_stop"] = peak_review.rank_T <= last_rank
peak_review["chosen_F"] = peak_review.area_id.isin(final.area_id)
peak_review = peak_review.sort_values(["Peak_km", "rank_T"])
peak_review.to_csv(port / "Peak_finance.csv", index=False)
peak_results_f = peak_review.groupby("Peak_km").agg(
    patches=("Patch", "size"), half=("at_least_half", "sum"), first_rank=("rank_T", "min"),
    profitable=("positive", "sum"), before_stop=("before_stop", "sum"), selected=("chosen_F", "sum"),
    best_NPV=("NPV_GBP", "max"))
print(peak_results_f.to_string())
print("Best NPV among the patches touching each peak (£m):")
print((peak_results_f.best_NPV / 1e6).round(2).to_string())
print("Profitable among the patches with at least half their land inside")
print((peak_review.positive & peak_review.at_least_half).groupby(peak_review.Peak_km).sum().to_string())


# %% Q17. Summarise the two replacement decisions
audit_rows = []
for name, sites in [("Restricted P", old_list), ("P", partial), ("L", locked), ("F", final)]:
    original = sites.area_id.isin(chosen.area_id)
    audit_rows.append([name, len(sites), original.sum(), (~original).sum(), (sites.NPV_GBP > 0).sum(),
                       sites.NPV_GBP.sum()/1e6, sites.MWh_year.sum()/1e6, sites.area_km2.sum()])
audit_table = pd.DataFrame(audit_rows, columns=["case", "sites", "also_in_B", "outside_B",
                                               "profitable", "NPV_m", "TWh_year", "land_km2"])
audit_table.to_csv(port / "Replacement_check.csv", index=False)
print(audit_table.round(3).to_string(index=False))
print("B sites profitable only at the GB test price:", plan.loc[support, "site"].tolist())
print("F sites that meet the stricter survey screen:")
print(final.loc[final.first_checks, ["ID", "base_id", "test_id", "district", "NPV_high_m"]].round(2).to_string(index=False))
print("Profitable under both hurdle rates:", (final.NPV_high_m > 0).sum())
print("Highest NPV among the original lists passing the market test:", preferred)



# %% Q18. Distinguish the total cost limit from each project's margin
switched_f = final[~final.area_id.isin(locked.area_id)]
smallest_change = switched_f.nsmallest(1, "NPV_GBP").iloc[0]
gap_f_l = gaps[(gaps["first"] == f_rule) & (gaps["second"] == "11+9")].iloc[0]
print("First new site to reach zero if the same extra cost applies to each change:",
      smallest_change.ID, "at £m", round(smallest_change.NPV_GBP/1e6, 2))
print("Cost per change at equal portfolio NPV (£m):", round(gap_f_l.cost_limit_m / gap_f_l.changes, 2))
print("Loss of output that would bring F down to L (% of F):", round(gap_f_l.yield_loss_pct, 3))
print("Least room for extra cost in the whole list:")
print(final.nsmallest(1, "NPV_GBP")[["ID", "district", "NPV_GBP", "margin_pct"]].round(2).to_string(index=False))


case_guide = pd.DataFrame({
    "case": options.index, "code": ["B", "T", "P", "L", "G", "F"],
    "score_order": ["Maklad", "Tunalı", "Tunalı", "Tunalı", "Maklad", "Tunalı"],
    "reserved_from_B": [0, 0, len(keep_p), len(keep_l), 0, 0],
    "positive_NPV_required_for_additions": [False, False, False, True, True, True]
})
case_guide["recommended"] = case_guide["case"] == preferred
case_guide.to_csv(port / "Case_guide.csv", index=False)
print(case_guide.to_string(index=False))


# %% R1. Repeat the final decision rule under a new land assumption
def repeat_rule(areas, density):
    base, base_grid = choose_areas(areas, available, power_density=density)
    del base_grid
    ranked = areas[areas.area_km2 * density >= capacity].copy()
    ranked["capacity_MW"] = capacity
    ranked = add_costs(add_power(ranked))
    ranked["revenue_GBP_year"] = ranked.MWh_year * price
    ranked = value_sites(ranked)
    ranked["score_M"] = ranked.score
    grades = ranked[["wind_s", "grid_s", "slope_s", "home_s"]].copy()
    grades.columns = factors
    ranked["score"] = grades.mul(t_weights, axis=1).sum(axis=1)
    ranked = ranked.sort_values(["score", "grid_km", "row", "col", "group"],
                                ascending=[False, True, True, True, True])
    ranked["rank_T"] = np.arange(1, len(ranked) + 1)
    positive_keys = ranked.loc[ranked.NPV_GBP > 0, "area_id"]
    held = base.loc[base.area_id.isin(positive_keys), "area_id"].tolist()
    # Also check the retention policy under this layout.
    local_keys, local_mask, _ = fill_gaps(held, ranked, True, source=ranked)
    local = ranked.set_index("area_id").loc[local_keys].reset_index()
    check_land(local_mask, local)
    same_l = local.area_id.isin(locked.area_id).sum()
    shared_l = np.count_nonzero((l_mask > 0) & (local_mask > 0)) * cell_area
    detail_l = [len(held), same_l, shared_l, 100 * shared_l / locked.area_km2.sum(),
                local.MWh_year.sum() / 1e6, local.NPV_GBP.sum()/1e6, local.grid_km.mean()]
    del local_mask
    ids, image, log = fill_gaps([], ranked, True, source=ranked)
    result = ranked.set_index("area_id").loc[ids].reset_index()
    result["site"] = np.arange(1, len(result) + 1)
    result["also_in_local_B"] = result.area_id.isin(held)
    result = name_sites(locate_sites(result))
    check_land(image, result)
    assert (result.NPV_GBP > 0).all() and (result.area_km2 * density >= capacity).all()
    return result, image, len(ranked), detail_l, local_keys


# %% R2. Measure the land retained after a change
def compare_layout(name, density, result, image, n_patches):
    shared = np.bincount(f_mask[image > 0], minlength=len(final)+1)[1:] * cell_area
    retained_area = 100 * shared.sum() / final.area_km2.sum()
    reuse = pd.DataFrame({"case": name, "ID": final.ID, "area_km2": final.area_km2,
                          "shared_km2": shared, "share_pct": 100 * shared / final.area_km2})
    same = result.area_id.isin(final.area_id).sum()
    peaks_in_use = [np.count_nonzero(image[peak_cells[k]]) * cell_area for k in [25, 50]]
    row = [name, density, n_patches, result.also_in_local_B.sum(), len(result), same, shared.sum(),
           retained_area, result.MWh_year.sum() / 1e6, result.NPV_GBP.sum() / 1e6,
           result.PV_cost_GBP.sum() / result.PV_energy_MWh.sum(), result.grid_km.mean()] + peaks_in_use
    return row, reuse


# %% R3. Shift the start, then test a lower power density separately
reruns = []
reruns_l = []
land_rows = []
new_lists = []
for label in starts.start.tolist() + ["4 MW/km2"]:
    density = low_density if label == "4 MW/km2" else density_mw
    if label in ["Original", "4 MW/km2"]:
        areas = candidates
    else:
        start = starts[starts.start == label].iloc[0]
        areas = find_areas(available, start_row=int(start.start_row), start_col=int(start.start_col))
    result, trial, count, detail_l, local_keys = repeat_rule(areas, density)
    reruns_l.append([label] + detail_l + [", ".join(local_keys)])
    if label == "Original":
        assert local_keys == l_keys
        assert result.area_id.tolist() == final.area_id.tolist()
        assert np.array_equal(trial, f_mask)
    row, reuse = compare_layout(label, density, result, trial, count)
    reruns.append(row)
    land_rows.append(reuse)
    detail = result[cols20 + ["score_M", "rank_T", "also_in_local_B"]].rename(columns={"score": "score_T"})
    detail.insert(0, "case", label)
    new_lists.append(detail)
    del trial
    print(label, "also in local B", int(result.also_in_local_B.sum()), "outside local B", int((~result.also_in_local_B).sum()))


# %% R4. Save the new lists and check the geographical trade-off
test_cols = ["case", "MW_km2", "candidates", "also_in_local_B", "sites", "same_F", "land_in_both_km2",
             "land_F_pct", "TWh_year", "NPV_m", "LCOE_GBP_MWh", "mean_grid_km", "peak25_km2", "peak50_km2"]
revised_tests = pd.DataFrame(reruns, columns=test_cols).set_index("case")
land_f = pd.concat(land_rows, ignore_index=True)
tests_f = pd.concat(new_lists, ignore_index=True)
cols_l = ["case", "kept_from_local_B", "same_L", "shared_L_km2", "land_L_pct",
          "TWh_year", "NPV_m", "mean_grid_km", "area_ids"]
retention_runs = pd.DataFrame(reruns_l, columns=cols_l).set_index("case")
retention_runs["F_minus_L_m"] = revised_tests.NPV_m - retention_runs.NPV_m
retention_runs.to_csv(port / "L_redesign.csv")
print(retention_runs.drop(columns="area_ids").round(3).to_string())
assert (tests_f.groupby("case").capacity_MW.sum() == final.capacity_MW.sum()).all()
assert np.isclose(revised_tests.loc["Original", "NPV_m"], options.loc[f_rule, "NPV_m"])
revised_tests.to_csv(port / "F_redesign.csv")
tests_f.to_csv(port / "F_redesign_sites.csv", index=False)
land_f.to_csv(port / "F_land_by_site.csv", index=False)
print(revised_tests.round(3).to_string())
print(land_f[land_f.ID.isin(final.loc[final.first_checks, "ID"])].round(2).to_string(index=False))


# %% R5. Trace the figures used to describe the recommendation
group_f = final.groupby("origin")
summary_f = group_f.agg(sites=("ID", "size"), NPV_m=("NPV_GBP", "sum"),
                        mean_grid_km=("grid_km", "mean"), GWh_year=("MWh_year", "sum"))
summary_f["NPV_m"] /= 1e6
summary_f["GWh_year"] /= 1000
summary_f.to_csv(port / "F_groups.csv")
print(summary_f.round(3).to_string())
print("Priority for surveys:", final.loc[final.first_checks, "ID"].tolist())
print("Priority capacity in GW:", final.loc[final.first_checks, "capacity_MW"].sum()/1000)
print("Thresholds for the final list in 2024 pounds")
print("Minimum project NPV (£m):", round(final.NPV_GBP.min() / 1e6, 3))
print("Maximum break-even price (£/MWh):", round(final.LCOE_GBP_MWh.max(), 3))
print("Baseline NPV for England (£m):", round(chosen.loc[chosen.country == "England", "NPV_GBP"].sum()/1e6, 2))
print("Final grid distance range in km:", round(float(final.grid_km.min()), 3), round(float(final.grid_km.max()), 3))


# %% S1. Hold the search rule fixed and change one condition at a time
core = case_guide[case_guide.code.isin(["B", "T", "G", "F"])].copy()
core["rule"] = np.where(core.positive_NPV_required_for_additions, "Positive NPV", "Spatial only")
core = core.merge(options.reset_index(), on="case", validate="one_to_one")
core = core[["code", "rule", "score_order", "positive", "sites", "TWh_year", "NPV_m", "LCOE_GBP_MWh"]]
core.to_csv(port / "Core_comparison.csv", index=False)
print(core.round(3).to_string(index=False))
print("\nTotal NPV in £m")
print(core.pivot(index="score_order", columns="rule", values="NPV_m").round(2))

# %% S2. Match whole patches by area_id and land by the 100 m cells
matches = locked[["area_id", "ID", "area_km2"]].merge(
    final[["area_id", "ID"]], on="area_id", suffixes=("_L", "_F"), validate="one_to_one")
occupied = (l_mask > 0) | (f_mask > 0)
cells_lf = pd.DataFrame({"L": l_mask[occupied], "F": f_mask[occupied]})
del occupied
areas_lf = cells_lf.groupby(["L", "F"]).size().reset_index(name="cells")
areas_lf["km2"] = (areas_lf.cells * cell_area).round(2)
areas_lf["L_ID"] = areas_lf.L.map(locked.set_index("site").ID).fillna("Outside")
areas_lf["F_ID"] = areas_lf.F.map(final.set_index("site").ID).fillna("Outside")
areas_lf.to_csv(port / "LF_cell_pairs.csv", index=False)
inside_both = areas_lf[(areas_lf.L > 0) & (areas_lf.F > 0)]
shared_km2 = inside_both.km2.sum()
same_km2 = matches.area_km2.sum()
print("Same patches:", len(matches))
print("Area in unchanged patches (km²):", round(same_km2, 2))
print("Shared cells:", inside_both.cells.sum(), "   Shared km²:", round(shared_km2, 2))

# %% S3. Check both denominators and keep the two sets of five separate
land_rows = []
for label, sites in [("L", locked), ("F", final)]:
    total = sites.area_km2.sum()
    changed = total - same_km2
    reused = shared_km2 - same_km2
    assert np.isclose(areas_lf.loc[areas_lf[label] > 0, "km2"].sum(), total)
    land_rows.append([label, len(sites), len(matches), total, shared_km2, 100 * shared_km2 / total,
                      total - shared_km2, changed, reused, 100 * reused / changed, sites.score.mean()])
land_lf = pd.DataFrame(land_rows, columns=[
    "list", "sites", "same_sites", "total_km2", "shared_km2", "shared_pct", "only_km2",
    "changed_km2", "changed_shared_km2", "changed_shared_pct", "mean_T_score"]).set_index("list")
assert np.isclose(areas_lf.km2.sum(), land_lf.total_km2.sum() - shared_km2)
land_lf.to_csv(port / "LF_land.csv")
print(land_lf.T.round(5).to_string())
print("Exact matches as % of L sites:", 100 * len(matches) / len(locked))

# %% S4. Group the changed sites by the district of the marker
# A patch can cross a district boundary. Use the whole patch in its marker group.
different_l = locked[~locked.area_id.isin(matches.area_id)].copy()
different_f = final[~final.area_id.isin(matches.area_id)].copy()
def district_totals(sites):
    result = sites.groupby("district").agg(
        IDs=("ID", ", ".join), count=("site", "size"), km2=("area_km2", "sum"),
        score=("score", "mean"), line_km=("grid_km", "mean"),
        GWh=("MWh_year", "sum"), NPV_m=("NPV_GBP", "sum"))
    result["GWh"] /= 1000
    result["NPV_m"] /= 1e6
    return result

local_lf = district_totals(different_l).join(district_totals(different_f), lsuffix="_L", rsuffix="_F")
assert local_lf.count_L.equals(local_lf.count_F)
assert local_lf.count_F.sum() == len(different_f) == len(different_l)
changed_pairs = inside_both[inside_both.L_ID.isin(different_l.ID)].copy()
changed_pairs["district"] = changed_pairs.L_ID.map(different_l.set_index("ID").district)
assert changed_pairs.district.equals(changed_pairs.F_ID.map(different_f.set_index("ID").district))
local_lf["shared_km2"] = changed_pairs.groupby("district").km2.sum().reindex(local_lf.index, fill_value=0)
local_lf["extra_GWh"] = local_lf.GWh_F - local_lf.GWh_L
local_lf["gain_m"] = local_lf.NPV_m_F - local_lf.NPV_m_L
local_lf["shared_pct_L"] = 100 * local_lf.shared_km2 / local_lf.km2_L
assert np.isclose(local_lf.shared_km2.sum(), reused)
local_lf = local_lf.sort_values("gain_m", ascending=False)
local_lf.to_csv(port / "LF_districts.csv")
print(local_lf[["IDs_L", "IDs_F", "shared_km2", "shared_pct_L", "extra_GWh", "gain_m"]].round(3).to_string())

# %% S5. Explain the NPV change using annual output
# Both lists pay the same costs for the same 10 GW.
extra_mwh = final.MWh_year.sum() - locked.MWh_year.sum()
gain_gbp = final.NPV_GBP.sum() - locked.NPV_GBP.sum()
extra_revenue = extra_mwh * price
extra_km = different_f.grid_km.astype(float).sum() - different_l.grid_km.astype(float).sum()
changed_mw = different_f.capacity_MW.sum()
assert changed_mw == different_l.capacity_MW.sum()
assert np.isclose(gain_gbp, local_lf.gain_m.sum() * 1e6, atol=0.01, rtol=0)
assert np.isclose(gain_gbp, extra_revenue * annuity, atol=0.01, rtol=0)
assert np.isclose(extra_mwh, local_lf.extra_GWh.sum() * 1000)
change_lf = pd.Series({
    "extra_GWh_year": extra_mwh / 1000, "output_gain_pct_L": 100 * extra_mwh / locked.MWh_year.sum(),
    "extra_revenue_m_year": extra_revenue / 1e6, "discount_factor_sum": annuity,
    "gain_m": gain_gbp / 1e6, "NPV_gain_pct_L": 100 * gain_gbp / locked.NPV_GBP.sum(),
    "LCOE_drop_GBP_MWh": options.loc["11+9", "LCOE_GBP_MWh"] - options.loc["Wind screen", "LCOE_GBP_MWh"],
    "F_changed_loss_pct_at_tie": 100 * extra_mwh / different_f.MWh_year.sum(),
    "L_changed_mean_km": different_l.grid_km.mean(), "F_changed_mean_km": different_f.grid_km.mean(),
    "extra_sum_median_km": extra_km, "changed_MW": changed_mw})
change_lf.to_csv(port / "LF_return.csv", header=["value"])
print(change_lf.round(5).to_string())

# %% S6. Check the source units before changing a cost
# DESNZ (2026c), Annex A, onshore wind 2030. See I3, I32, I33 and I37.
# https://www.gov.uk/government/publications/electricity-generation-costs-2025
# Arup (2025), pp. 38–40, Tables 17 and 20. Only Table 20 is an annual charge.
# https://assets.publishing.service.gov.uk/media/68ba91f411b4ded2da19fe92/onshore-wind-and-solar-pv-cost-electricity-report-update-2024.pdf#page=45
inputs_lf = pd.read_csv(folder / "datasets" / "Network_inputs.csv").set_index("item")
source_cost = inputs_lf.value
assert source_cost.reference_MW == plant_mw
assert source_cost.capital_medium * 1000 == infrastructure
assert source_cost.charge_base == network_charges
assert not diff_sites.country.eq("Northern Ireland").any()
print(inputs_lf[["value", "unit", "price_year"]].to_string())

# %% S7. Put the annual charge and line benchmark in 2024 pounds
# HM Treasury (2026), C76 for 2023/24, I76 and I77 for calendar years.
# https://www.gov.uk/government/statistics/gdp-deflators-at-market-prices-and-money-gdp-september-2026-quarterly-national-accounts
to_2024 = source_cost.GDP_2024 / source_cost.GDP_2023
fy_to_2024 = source_cost.GDP_2024 / source_cost.GDP_FY
charge_high = source_cost.charge_high * 1000 * to_2024
charge_medium = source_cost.charge_medium * 1000 * to_2024
capital_high_mw = source_cost.capital_high * 1000 / plant_mw
capital_base_mw = infrastructure / plant_mw
print("2023 to 2024:", round(to_2024, 6), "   2023/24 to 2024:", round(fy_to_2024, 6))
print("Infrastructure per MW, medium and high (£):", round(capital_base_mw), round(capital_high_mw))
print("Annual charge per MW, Arup medium and high (£):", round(charge_medium), round(charge_high))
print("Annual charge per MW in the DESNZ base (£):", network_charges)

# %% S8. Replace one allowance at a time on the five different sites
# Keep the other 15 sites and all of L at the base cost for the one-sided tests.
# Apply the same change on both sides as a separate check.
site_costs = []
for label, sites in [("L", locked), ("F", final)]:
    changed_sites = ~sites.area_id.isin(matches.area_id)
    for test in ["Base", "F capital", "F annual", "Both capital", "Both annual"]:
        stress = changed_sites & ((label == "F") | test.startswith("Both"))
        cap_diff = capital_high_mw - capital_base_mw if test.endswith("capital") else 0
        annual_diff = charge_high - network_charges if test.endswith("annual") else 0
        row_cost = sites[["ID", "area_id", "capacity_MW", "NPV_GBP", "PV_cost_GBP", "PV_energy_MWh"]].copy()
        row_cost["test"] = test
        row_cost["list"] = label
        row_cost["extra_capital_GBP"] = sites.capacity_MW * stress * cap_diff
        row_cost["extra_annual_GBP"] = sites.capacity_MW * stress * annual_diff
        row_cost["extra_PV_GBP"] = row_cost.extra_capital_GBP + row_cost.extra_annual_GBP * annuity
        row_cost["new_NPV_GBP"] = row_cost.NPV_GBP - row_cost.extra_PV_GBP
        row_cost["new_LCOE"] = (row_cost.PV_cost_GBP + row_cost.extra_PV_GBP) / row_cost.PV_energy_MWh
        row_cost["positive"] = row_cost.new_NPV_GBP > 0
        assert np.allclose(row_cost.new_NPV_GBP, (price - row_cost.new_LCOE) * row_cost.PV_energy_MWh,
                           atol=0.01, rtol=0)
        site_costs.append(row_cost)
fixed_costs = pd.concat(site_costs, ignore_index=True)
fixed_costs.to_csv(port / "LF_network_by_site.csv", index=False)
print(fixed_costs.loc[~fixed_costs.positive, ["test", "ID", "new_NPV_GBP"]].round(2).to_string(index=False))

# %% S9. Compare like with like and keep the 20 sites fixed
network_test = fixed_costs.groupby(["test", "list"], sort=False).agg(
    positive=("positive", "sum"), NPV_m=("new_NPV_GBP", "sum"), extra_cost_m=("extra_PV_GBP", "sum"),
    base_cost=("PV_cost_GBP", "sum"), energy=("PV_energy_MWh", "sum"))
network_test["LCOE"] = (network_test.base_cost + network_test.extra_cost_m) / network_test.energy
network_test[["NPV_m", "extra_cost_m"]] /= 1e6
network_lf = network_test[["positive", "NPV_m", "extra_cost_m", "LCOE"]].unstack("list")
network_lf.columns = [key + "_" + label for key, label in network_lf.columns]
network_lf["F_minus_L_m"] = network_lf.NPV_m_F - network_lf.NPV_m_L
equal_cost_change = network_lf.loc[["Base", "Both capital", "Both annual"], "F_minus_L_m"]
assert np.allclose(equal_cost_change, gain_gbp / 1e6)
network_lf.to_csv(port / "LF_network.csv")
print(network_lf.round(3).to_string())

# %% S10. Find the extra annual cost that would change the choice
# A portfolio tie and the first loss at a single site are different tests.
per_mw_limit = gain_gbp / (annuity * changed_mw)
weak_change = different_f.nsmallest(1, "NPV_GBP").iloc[0]
site_limit = weak_change.NPV_GBP / (annuity * weak_change.capacity_MW)
limits_lf = pd.Series({
    "extra_capital_per_MW_at_tie": gain_gbp / changed_mw,
    "extra_annual_per_MW_at_tie": per_mw_limit,
    "total_annual_per_MW_at_tie": network_charges + per_mw_limit,
    "first_changed_site_extra_per_MW_year": site_limit,
    "first_changed_site_total_per_MW_year": network_charges + site_limit,
    "Arup_high_per_MW_year_2024": charge_high, "Arup_medium_per_MW_year_2024": charge_medium,
    "DESNZ_medium_per_MW_2024": capital_base_mw, "DESNZ_high_per_MW_2024": capital_high_mw})
limits_lf.to_csv(port / "LF_thresholds.csv", header=["GBP_2024"])
print("First changed site to lose its margin:", weak_change.ID)
print(limits_lf.round(2).to_string())

# %% S11. Test line distance separately from the two cost replacements
# ESO (2024), East Anglia Network Study, pp. 15 and 17. Use the GB onshore AC sample.
# https://www.neso.energy/document/304501/download#page=17
# Median distance is not a cable route. These are network benchmarks, not quotes.
line_rows = []
for level in ["minimum", "mean", "maximum"]:
    source_rate = source_cost["line_" + level]
    real_rate = source_rate * fy_to_2024
    exposure = real_rate * capacity * extra_km
    line_rows.append([level, source_rate, real_rate, extra_km, exposure / 1e6,
                      (gain_gbp - exposure) / 1e6])
lines_lf = pd.DataFrame(line_rows, columns=["GB_sample", "GBP_MW_km_2023_24", "GBP_MW_km_2024",
                                         "extra_sum_km", "extra_capital_m", "remaining_gain_m"])
lines_lf.to_csv(port / "LF_line_proxy.csv", index=False)
print(lines_lf.round(4).to_string(index=False))
print("Only the difference in distance is priced. Do not add these three tests together.")


# %% U1. Read the loss estimates and check the units
# Arup (2025), section 5.8.4, p. 49. Nine estimates for onshore wind.
# https://assets.publishing.service.gov.uk/media/68ba91f411b4ded2da19fe92/onshore-wind-and-solar-pv-cost-electricity-report-update-2024.pdf#page=54
# DESNZ (2026c), p. 20 and Annex A, I39–I40. Each entry has a source link.
evidence = pd.read_csv(data / "Yield_inputs.csv").set_index("item")
inputs_u = evidence.value
assert inputs_u.rate_base / 100 == discount
assert np.isclose(inputs_u.rate_high / 100, rates["High"])
print(evidence[["value", "unit", "locator"]].to_string())

# %% U2. Change one input at a time
# The two extra values, 5% and 10%, are my checks inside the reported range.
tests_u = [["Base", discount, 0, 0, "Course curve"],
           ["High rate", rates["High"], 0, 0, "DESNZ I40"]]
for name, loss in [("Low", inputs_u.wake_low), ("Check", 5), ("Mean", inputs_u.wake_mean),
                   ("Check", 10), ("High", inputs_u.wake_high)]:
    source_u = "Own check" if name == "Check" else "Arup " + name.lower()
    tests_u.append([f"Loss {loss:g}%", discount, loss, 0, source_u])

# These wider losses use points of capacity factor. Keep them separate.
for points in [inputs_u.cf_low, inputs_u.cf_high]:
    tests_u.append([f"CF minus {points:g} pp", discount, 0, points, "DESNZ p. 20"])
cases_u = pd.DataFrame(tests_u, columns=["test", "rate", "loss_pct", "cf_points", "source"])
cases_u.to_csv(port / "Yield_cases.csv", index=False)
print(cases_u.to_string(index=False))


# %% U3. Change annual generation and discount each cash flow
def new_terms(sites, test):
    table = sites.copy()
    table["before_MWh"] = sites.MWh_year
    factor = sites.curve_factor * (1 - test.loss_pct / 100)
    table["net_factor"] = (factor - test.cf_points / 100).clip(lower=0)
    table["MWh_year"] = table.capacity_MW * 8760 * table.net_factor
    table["revenue_GBP_year"] = price * table.MWh_year

    weights_u = 1 / (1 + test.rate) ** np.arange(1, life + 1)
    table["PV_energy_MWh"] = table.MWh_year * weights_u.sum()
    table["PV_revenue_GBP"] = price * table.PV_energy_MWh
    table["PV_cost_GBP"] = (table.capex_GBP + table.opex_GBP_year * weights_u.sum()
                            + table.end_GBP * weights_u[-1])
    table["NPV_GBP"] = table.PV_revenue_GBP - table.PV_cost_GBP
    table["LCOE_GBP_MWh"] = table.PV_cost_GBP / table.PV_energy_MWh.where(table.PV_energy_MWh > 0)
    table["positive"] = table.NPV_GBP > 0
    table["test"] = test.test
    table["rate_pct"] = 100 * test.rate
    return table


# %% U4. Count profitable sites and calculate the cost per MWh
def totals_u(sites, rule):
    return {"test": sites.test.iloc[0], "rule": rule, "rate_pct": sites.rate_pct.iloc[0],
            "sites": len(sites), "positive": int(sites.positive.sum()),
            "MW": sites.capacity_MW.sum(), "TWh_year": sites.MWh_year.sum() / 1e6,
            "CF_pct": 100 * sites.MWh_year.sum() / (sites.capacity_MW.sum() * 8760),
            "revenue_m_year": sites.revenue_GBP_year.sum() / 1e6,
            "NPV_m": sites.NPV_GBP.sum() / 1e6,
            "LCOE_GBP_MWh": sites.PV_cost_GBP.sum() / sites.PV_energy_MWh.sum(),
            "mean_grid_km": sites.grid_km.astype(float).mean()}

fields_u = ["test", "rule", "rate_pct", "ID", "area_id", "country", "district", "longitude",
            "latitude", "rank_T", "score", "grid_km", "area_km2", "capacity_MW", "before_MWh",
            "net_factor", "MWh_year", "revenue_GBP_year", "capex_GBP", "opex_GBP_year", "end_GBP",
            "PV_energy_MWh", "PV_cost_GBP", "PV_revenue_GBP", "NPV_GBP", "LCOE_GBP_MWh", "positive"]


# %% U5. Keep the original sites in L and F
fixed_u, detail_u = [], []
for test in cases_u.itertuples():
    for rule, sites in [("L", locked), ("F", final)]:
        priced = new_terms(sites, test)
        priced["rule"] = rule
        if test.test == "Base":
            assert np.allclose(priced.NPV_GBP, sites.NPV_GBP, rtol=0, atol=0.01)
        if test.test == "High rate" and rule == "F":
            assert np.allclose(priced.NPV_GBP / 1e6, final.NPV_high_m, rtol=0, atol=1e-8)
        fixed_u.append(totals_u(priced, rule))
        detail_u.append(priced[fields_u])

fixed_u = pd.DataFrame(fixed_u)
detail_u = pd.concat(detail_u, ignore_index=True).rename(columns={"score": "score_T"})
fixed_u.to_csv(port / "Yield_fixed.csv", index=False)
detail_u.to_csv(port / "Yield_fixed_sites.csv", index=False)
view_u = ["test", "rule", "positive", "TWh_year", "NPV_m", "LCOE_GBP_MWh"]
print(fixed_u[view_u].round(3).to_string(index=False))


# %% U6. Find three different loss limits
# One site, the complete list and the five sites that differ give different answers.
loss_limits = []
for rule, sites in [("L", locked), ("F", final)]:
    margins = 100 * sites.NPV_GBP / sites.PV_revenue_GBP
    site_u = sites.loc[margins.idxmin(), "ID"]
    loss_u = 100 * sites.NPV_GBP.sum() / sites.PV_revenue_GBP.sum()
    pp_u = loss_u * sites.curve_factor.mean()
    loss_limits.append([rule, site_u, margins.min(), loss_u, pp_u])
limits_u = pd.DataFrame(loss_limits, columns=["rule", "first_ID", "first_loss_pct",
                                             "whole_loss_pct", "whole_CF_points"])
limits_u.to_csv(port / "Yield_limits.csv", index=False)
print(limits_u.round(4).to_string(index=False))

# Hold L and all common sites constant. Reduce output on F's five other sites only.
changed_pv = different_f.PV_revenue_GBP.sum()
tie_u = 100 * gain_gbp / changed_pv
one_side_u = cases_u[cases_u.loss_pct > 0][["test", "loss_pct"]].copy()
one_side_u["tie_pct"] = tie_u
one_side_u["F_minus_L_m"] = (gain_gbp - changed_pv * one_side_u.loss_pct / 100) / 1e6
one_side_u.to_csv(port / "Yield_five_only.csv", index=False)
print(one_side_u.round(3).to_string(index=False))



# %% U7. Reprice all candidates before looking for sites again
# Keep the full Tunalı order. L protects only B sites that still make a profit.
def run_again(test, rule, old, old_map, priced):
    keep = []
    if rule == "L":
        passed = priced.loc[priced.positive, "area_id"]
        keep = chosen.loc[chosen.area_id.isin(passed), "area_id"].tolist()

    keys, land, log = fill_gaps(keep, priced, True, source=priced, allow_short=True)
    sites = priced.set_index("area_id").loc[keys].reset_index()
    sites["site"] = np.arange(1, len(sites) + 1)
    sites["rule"] = rule
    prefix_u = "R" + rule
    if test.test == "High rate" and rule == "F":
        prefix_u = "H"
    sites["ID"] = [prefix_u + str(i).zfill(2) for i in sites.site]
    sites["old_ID"] = sites.area_id.map(old.set_index("area_id").ID)
    sites["reserved_B"] = sites.area_id.isin(keep)
    sites["origin"] = np.where(sites.old_ID.notna(), "Same patch", "New patch")
    check_land(land, sites, allow_short=True)
    if len(sites) < len(old):
        assert len(log) == len(priced)
    assert sites.positive.all()
    if test.test == "Base":
        assert keys == old.area_id.tolist()

    log["test"] = test.test
    log["rule"] = rule
    result = totals_u(sites, rule)
    result["reserved_B"] = len(keep)
    result["same_sites"] = sites.old_ID.notna().sum()
    result["shared_km2"] = np.count_nonzero(old_map[land > 0]) * cell_area
    result["old_land_pct"] = 100 * result["shared_km2"] / old.area_km2.sum()
    result["land_km2"] = sites.area_km2.sum()
    result["last_rank_checked"] = log.rank_T.max()
    result["pool_positive"] = priced.positive.sum()
    result["positive_blocked"] = ((log.NPV_m > 0) & (log.decision == "Land in use")).sum()
    result["positive_unselected"] = result["pool_positive"] - len(sites)
    if len(sites) < len(old):
        assert result["positive_unselected"] == result["positive_blocked"]
    return sites, land, log, result


# %% U8. Compare the two rules on the same land
# Do not reuse any reservations from the earlier search.
trials_u, scans_u, sites_u, pairs_u, pool_u = [], [], [], [], []
for test in cases_u.itertuples():
    priced = new_terms(locations.sort_values("rank_T"), test)
    pool_u.append(priced[["test", "area_id", "rank_T", "MWh_year", "NPV_GBP", "positive"]])
    a, land_a, log_a, row_a = run_again(test, "L", locked, l_mask, priced)
    b, land_b, log_b, row_b = run_again(test, "F", final, f_mask, priced)
    trials_u.extend([row_a, row_b])
    scans_u.extend([log_a, log_b])
    for result_u in [a, b]:
        sites_u.append(result_u[fields_u + ["old_ID", "origin", "reserved_B"]])

    same = b.area_id.isin(a.area_id).sum()
    common = np.count_nonzero(land_a[land_b > 0]) * cell_area
    delta = row_b["NPV_m"] - row_a["NPV_m"]
    if len(a) != len(final) or len(b) != len(final):
        delta = np.nan
    pairs_u.append([test.test, same, common, 100 * common / a.area_km2.sum(),
                    100 * common / b.area_km2.sum(), delta])
    if test.test == "High rate":
        high_f = b.copy()
        high_l = a.copy()
        high_map = land_b
    del land_a, land_b
    if np.isnan(delta):
        print(test.test, "  Fewer than 20 sites. Skip the 10 GW comparison.")
    else:
        print(test.test, "  Same sites in the new L and F:", same, "  NPV difference (£m):", round(delta, 2))


# %% U9. Save the search decisions and match each site by its land ID
trials_u = pd.DataFrame(trials_u)
compare_u = fixed_u[["test", "rule", "positive", "NPV_m"]].rename(
    columns={"positive": "old_positive", "NPV_m": "old_NPV_m"})
trials_u = trials_u.merge(compare_u, on=["test", "rule"], validate="one_to_one")
trials_u["NPV_change_m"] = (trials_u.NPV_m - trials_u.old_NPV_m).where(trials_u.sites == len(final))
pairs_u = pd.DataFrame(pairs_u, columns=["test", "same_sites", "shared_km2", "pct_L", "pct_F", "F_minus_L_m"])
sites_u = pd.concat(sites_u, ignore_index=True).rename(columns={"score": "score_T"})
trials_u.to_csv(port / "Reselection.csv", index=False)
sites_u.to_csv(port / "Reselection_sites.csv", index=False)
pairs_u.to_csv(port / "Reselection_LF.csv", index=False)
pd.concat(scans_u, ignore_index=True).to_csv(port / "Reselection_log.csv", index=False)
pd.concat(pool_u, ignore_index=True).to_csv(port / "Reselection_pool.csv", index=False)
print(trials_u[["test", "rule", "old_positive", "sites", "same_sites", "old_land_pct",
                "NPV_m", "mean_grid_km"]].round(2).to_string(index=False))


# %% U10. Identify the sites that enter or leave at the higher rate
# H marks the new order at 8.9%. Keep the original F numbers in a separate column.
fields_h = fields_u + ["old_ID", "origin"]
high_f[fields_h].rename(columns={"score": "score_T"}).to_csv(port / "High_rate_F.csv", index=False)
original_u = detail_u[(detail_u.test == "High rate") & (detail_u.rule == "F")]
old_h = original_u[["area_id", "ID", "NPV_GBP"]].rename(columns={"ID": "F_ID"})
new_h = high_f[["area_id", "ID", "NPV_GBP"]].rename(columns={"ID": "H_ID"})
changes_h = old_h.merge(new_h, on="area_id", how="outer", validate="one_to_one")
changes_h["status"] = np.where(changes_h.F_ID.isna(), "Added",
                                np.where(changes_h.H_ID.isna(), "Left", "Kept"))
changes_h["NPV_high_m"] = changes_h.NPV_GBP_x.fillna(changes_h.NPV_GBP_y) / 1e6
changes_h = changes_h.drop(columns=["NPV_GBP_x", "NPV_GBP_y"])
changes_h = changes_h.merge(locations[geo_cols + ["rank_T", "grid_km"]], on="area_id", validate="one_to_one")
changes_h = changes_h.sort_values("rank_T")
changes_h.to_csv(port / "High_rate_changes.csv", index=False)
print(changes_h[["F_ID", "H_ID", "status", "district", "rank_T", "NPV_high_m"]].round(2).to_string(index=False))
print(high_f.groupby("country").size().to_string())
print("Earlier survey priorities still selected:",
      final.loc[final.first_checks & final.area_id.isin(high_f.area_id), "ID"].tolist())


# %% U11. Rebuild the high-rate NPV from years 0 to 35
cash_h = []
for area in high_f.itertuples():
    for year in range(life + 1):
        revenue = area.revenue_GBP_year if year > 0 else 0
        cost = area.capex_GBP if year == 0 else area.opex_GBP_year
        if year == life:
            cost += area.end_GBP
        pv = (revenue - cost) / (1 + rates["High"]) ** year
        cash_h.append([area.ID, area.area_id, year, revenue, cost, pv])
cash_h = pd.DataFrame(cash_h, columns=["H_ID", "area_id", "year", "revenue_GBP", "cost_GBP", "PV_net_GBP"])
by_site_h = cash_h.groupby("H_ID").PV_net_GBP.sum()
assert np.allclose(by_site_h, high_f.set_index("ID").NPV_GBP, rtol=0, atol=0.01)
cash_h.to_csv(port / "High_rate_cash_flows.csv", index=False)
print("NPV from all high-rate cash flows (£m):", round(by_site_h.sum() / 1e6, 3))


# %% U12. Check a possible swap at the last rank
# Test the first profitable English patch against the full land mask before making a swap.
last_u = final.iloc[-1]
next_u = first_good.iloc[0]
where_u, patch_u = area_cells(next_u, available)
overlap_u = np.count_nonzero(f_mask[where_u][patch_u]) * cell_area
swap_u = final.area_id.tolist()[:-1] + [next_u.area_id]
new_land_u = reserve_kept(swap_u, pool)
swap_sites = pool.set_index("area_id").loc[swap_u].reset_index()
check_land(new_land_u, swap_sites)
del new_land_u
swap_gain = (swap_sites.NPV_GBP.sum() - final.NPV_GBP.sum()) / 1e6
assert np.isclose(swap_gain, (next_u.NPV_GBP - last_u.NPV_GBP) / 1e6)
boundary_u = pd.Series({
    "last_rank": last_u.rank_T, "alternative_rank": next_u.rank_T, "overlap_all_F_km2": overlap_u,
    "score_change": next_u.score - last_u.score, "extra_grid_km": next_u.grid_km - last_u.grid_km,
    "extra_NPV_m": swap_gain, "alternative_in_high_F": int(next_u.area_id in high_f.area_id.values),
    "alternative_in_high_L": int(next_u.area_id in high_l.area_id.values)})
boundary_u.to_csv(port / "Cutoff_swap.csv", header=["value"])
print(boundary_u.round(5).to_string())
print("The search stops by score. It does not maximise total NPV.")



# %% U13. Compare the two tests that each keep some of the original sites
# Use the original annual MWh needed for zero NPV before each loss.
cut_u = []
for test in cases_u.itertuples():
    weights_u = 1 / (1 + test.rate) ** np.arange(1, life + 1)
    cost_u = (final.capex_GBP + final.opex_GBP_year * weights_u.sum()
              + final.end_GBP * weights_u[-1])
    assert np.allclose(cost_u, cost_u.iloc[0])
    sold_u = cost_u.iloc[0] / (price * weights_u.sum())
    before_u = (sold_u + capacity * 8760 * test.cf_points / 100) / (1 - test.loss_pct / 100)
    high_match = sites_u[(sites_u.test == test.test) & (sites_u.rule == "F")]
    n_match = high_match.area_id.isin(high_f.area_id).sum()
    n_pass = (locations.MWh_year > before_u).sum()
    cut_u.append([test.test, sold_u, before_u, n_pass, len(high_match), n_match])
thresholds_u = pd.DataFrame(cut_u, columns=["test", "break_even_net_MWh", "break_even_original_MWh",
                                           "profitable_in_pool", "selected", "same_as_high_rate"])
assert thresholds_u.profitable_in_pool.tolist() == trials_u[trials_u.rule == "F"].pool_positive.tolist()
thresholds_u.to_csv(port / "Yield_cutoffs.csv", index=False)
print(thresholds_u.round(1).to_string(index=False))


# %% U14. Check why a search can finish with less than 10 GW
short_u = trials_u[trials_u.sites < len(final)].copy()
short_u["missing_MW"] = final.capacity_MW.sum() - short_u.MW
short_cols = ["test", "rule", "last_rank_checked", "pool_positive", "positive_blocked",
              "sites", "MW", "missing_MW"]
short_u[short_cols].to_csv(port / "Unfilled_capacity.csv", index=False)
print(short_u[short_cols].to_string(index=False))
print("The count applies to this search order and these patches.")



# %% U15. Check why the mean loss and the higher rate pick the same land
mean_label = f"Loss {inputs_u.wake_mean:g}%"
all_u = pd.concat(pool_u, ignore_index=True)
both_u = all_u[all_u.test.isin(["High rate", mean_label])]
wide_u = both_u.pivot(index="area_id", columns="test", values="NPV_GBP")
only_mean = wide_u[(wide_u[mean_label] > 0) & (wide_u["High rate"] <= 0)].reset_index()
all_scans = pd.concat(scans_u, ignore_index=True)
mean_log = all_scans[(all_scans.rule == "F") & (all_scans.test == mean_label)]
lost_u = only_mean.merge(mean_log[["area_id", "rank_T", "blocked_by", "decision"]],
                         on="area_id", how="left", validate="one_to_one")
lost_u = lost_u.rename(columns={mean_label: "NPV_mean_loss_GBP", "High rate": "NPV_high_rate_GBP"})
lost_u.to_csv(port / "Mean_loss_overlap.csv", index=False)
print(lost_u[["rank_T", "area_id", "decision", "blocked_by"]].to_string(index=False))

# %% U16. Compare country counts and the eight new sites
shift_u = pd.crosstab(changes_h.country, changes_h.status)
shift_u["Base_F"] = shift_u.Kept + shift_u.Left
shift_u["High_F"] = shift_u.Kept + shift_u.Added
shift_u.to_csv(port / "High_rate_countries.csv")
print(shift_u.to_string())
print("High-rate sites with the smallest margins")
print(high_f.nsmallest(3, "NPV_GBP")[["ID", "district", "grid_km", "NPV_GBP"]].round(2).to_string(index=False))



# %% U17. Use the same rate to compare the two sets of land
# Keep each list fixed. This separates the effect of location from the effect of the rate.
same_terms = []
for test in cases_u[cases_u.test.isin(["Base", "High rate"])].itertuples():
    for label, keys in [("F", final.area_id), ("H", high_f.area_id)]:
        original = locations[locations.area_id.isin(keys)]
        assert len(original) == len(final)
        values_u = new_terms(original, test)
        row_u = totals_u(values_u, label)
        row_u["mean_T_score"] = original.score.mean()
        row_u["beyond_10km"] = (original.grid_km > 10).sum()
        same_terms.append(row_u)
same_terms = pd.DataFrame(same_terms)
f_at_rate = same_terms[same_terms.rule == "F"].set_index("test").NPV_m
same_terms["gain_over_F_m"] = same_terms.NPV_m - same_terms.test.map(f_at_rate)
same_terms.to_csv(port / "Same_rate_FH.csv", index=False)
print(same_terms[["rate_pct", "rule", "positive", "mean_T_score", "beyond_10km",
                  "mean_grid_km", "NPV_m", "gain_over_F_m"]].round(3).to_string(index=False))


# %% V1. Match F and H by land before comparing them
fh_pool = pd.read_csv(port / "All_candidates.csv")
fh_changes = pd.read_csv(port / "High_rate_changes.csv")
fh_sites = []
for rule in ["F", "H"]:
    code = rule + "_ID"
    ids = fh_changes.loc[fh_changes[code].notna(), ["area_id", code, "status"]]
    sites = ids.rename(columns={code: "ID"}).merge(fh_pool, on="area_id", validate="one_to_one")
    sites["list"] = rule
    sites["unique_site"] = sites.status != "Kept"
    fh_sites.append(sites)

fh = pd.concat(fh_sites, ignore_index=True)
assert fh.groupby("list").capacity_MW.sum().nunique() == 1
assert fh[fh.unique_site].groupby("list").capacity_MW.sum().nunique() == 1
assert not fh[(fh["list"] == "H") & fh.unique_site].country.eq("Northern Ireland").any()
fh["first_survey"] = fh.area_id.isin(final.loc[final.first_checks, "area_id"])
first_fh = fh_changes[fh_changes.area_id.isin(fh.loc[fh.first_survey, "area_id"])].copy()
assert first_fh.status.eq("Kept").all()
first_fh.to_csv(port / "FH_first_surveys.csv", index=False)
print(fh.groupby(["list", "status"]).grid_km.agg(["size", "mean"]).round(2))
print(first_fh[["F_ID", "H_ID", "district", "NPV_high_m"]].round(2).to_string(index=False))


# %% V2. Explain the score difference without counting grid distance twice
grades_fh = fh.groupby("list")[["wind_s", "grid_s", "slope_s", "home_s"]].mean().T
grades_fh.index = ["Wind", "Grid", "Slope", "Settlement"]
grades_fh.index.name = "factor"
grades_fh["weight"] = t_weights
grades_fh["F_minus_H"] = (grades_fh.F - grades_fh.H) * grades_fh.weight
means_fh = fh.groupby("list").score_T.mean()
assert np.isclose(grades_fh.F_minus_H.sum(), means_fh.F - means_fh.H)
grades_fh.to_csv(port / "FH_score_parts.csv")
print(grades_fh.round(4).to_string())
print("Difference in mean score:", round(grades_fh.F_minus_H.sum(), 4))


# %% V3. Check where the search stopped in England
f_scan = pd.read_csv(port / "F_search.csv")
stop_f = f_scan.rank_T.max()
england = fh_pool[fh_pool.country == "England"].sort_values("rank_T")
first_eng = england[england.NPV_GBP > 0].iloc[0]
england_check = england[england.rank_T <= first_eng.rank_T].copy()
england_check["reached_by_F"] = england_check.area_id.isin(f_scan.area_id)
england_check["positive"] = england_check.NPV_GBP > 0
england_check = england_check.merge(fh_changes[["area_id", "H_ID"]], on="area_id", how="left")
england_check.to_csv(port / "FH_England_check.csv", index=False)
print("Last rank checked by F:", stop_f)
print(england_check[["rank_T", "district", "positive", "reached_by_F", "H_ID"]].to_string(index=False))
print("Minimum side (km):", np.sqrt(min_area_km2))
print("Search side and step (km):", window_km, stride_km)
print("Minimum connected share:", f"{min_area_km2 / window_km**2:.1%}")


# %% V4. Change an annual charge or an upfront allowance, one at a time
# S6 and S7 read DESNZ Annex A and Arup Table 20 and put both in 2024 pounds.
extra_fee = charge_high - network_charges
extra_build = capital_high_mw - capital_base_mw
fh_tests = pd.DataFrame([
    ["Base", "Neither", 0, 0],
    ["H annual", "H", extra_fee, 0],
    ["Both annual", "Both", extra_fee, 0],
    ["H capital", "H", 0, extra_build],
    ["Both capital", "Both", 0, extra_build]],
    columns=["case", "apply_to", "annual_GBP_MW", "capital_GBP_MW"])
assert (fh_tests.annual_GBP_MW * fh_tests.capital_GBP_MW == 0).all()
fh_tests.to_csv(port / "FH_assumptions.csv", index=False)
print("Base and high annual charge (£/MW/year):", network_charges, round(charge_high, 2))
print(fh_tests.round(2).to_string(index=False))


# %% V5. Reprice the same sites at both discount rates
def test_grid(sites, rate, case):
    x = sites.copy()
    changed = x.unique_site & ((case.apply_to == "Both") | (x["list"] == case.apply_to))
    x["case"] = case.case
    x["rate_pct"] = rate * 100
    x["annual_charge_GBP_MW"] = network_charges + changed * case.annual_GBP_MW
    x["added_capex_GBP"] = x.capacity_MW * changed * case.capital_GBP_MW
    x["added_opex_GBP_year"] = x.capacity_MW * (x.annual_charge_GBP_MW - network_charges)
    pv_years = (1 / (1 + rate) ** np.arange(1, life + 1)).sum()
    x["extra_PV_m"] = (x.added_capex_GBP + x.added_opex_GBP_year * pv_years) / 1e6
    x["cost_m"] = (x.capex_GBP + x.opex_GBP_year * pv_years + x.end_GBP / (1 + rate)**life) / 1e6
    x["cost_m"] = x.cost_m + x.extra_PV_m
    x["discounted_MWh"] = x.MWh_year * pv_years
    x["NPV_m"] = x.revenue_GBP_year * pv_years / 1e6 - x.cost_m
    x["LCOE"] = x.cost_m * 1e6 / x.discounted_MWh
    x["positive"] = x.NPV_m > 0
    assert np.allclose(x.NPV_m * 1e6, (price - x.LCOE) * x.discounted_MWh, atol=0.01, rtol=0)
    return x


# %% V6. Check each project and add up each list
fh_rows = []
for rate in [discount, rates["High"]]:
    for case in fh_tests.itertuples():
        fh_rows.append(test_grid(fh, rate, case))

fh_cols = ["rate_pct", "case", "list", "ID", "area_id", "country", "district", "unique_site",
           "capacity_MW", "grid_km", "first_survey", "annual_charge_GBP_MW", "added_capex_GBP",
           "added_opex_GBP_year", "extra_PV_m", "cost_m", "discounted_MWh", "NPV_m", "LCOE", "positive"]
fh_detail = pd.concat(fh_rows, ignore_index=True)[fh_cols]
assert fh_detail.loc[~fh_detail.unique_site, "extra_PV_m"].eq(0).all()
fh_detail.to_csv(port / "FH_grid_by_site.csv", index=False)
fh_keys = ["rate_pct", "case", "list"]
fh_sum = fh_detail.groupby(fh_keys, sort=False).agg(
    sites=("ID", "size"), MW=("capacity_MW", "sum"), positive=("positive", "sum"),
    extra_PV_m=("extra_PV_m", "sum"), NPV_m=("NPV_m", "sum"), cost_m=("cost_m", "sum"),
    energy_MWh=("discounted_MWh", "sum")).reset_index()
fh_sum["LCOE"] = fh_sum.cost_m * 1e6 / fh_sum.energy_MWh
fh_sum["all_pass"] = fh_sum.positive == fh_sum.sites
fh_sum.to_csv(port / "FH_grid_totals.csv", index=False)
print(fh_sum[fh_keys + ["positive", "NPV_m", "LCOE"]].round(2).to_string(index=False))


# %% V7. Compare a charge on H alone with equal changes on both lists
spread_fh = fh_sum.pivot(index=["rate_pct", "case"], columns="list", values="NPV_m").reset_index()
spread_fh["H_minus_F_m"] = spread_fh.H - spread_fh.F
check_fh = fh_sum[fh_sum.case == "Base"].merge(
    same_terms, left_on=["rate_pct", "list"], right_on=["rate_pct", "rule"], validate="one_to_one")
assert len(check_fh) == len(same_terms)
assert np.allclose(check_fh.NPV_m_x, check_fh.NPV_m_y)
assert np.allclose(check_fh.LCOE, check_fh.LCOE_GBP_MWh)
assert check_fh.positive_x.eq(check_fh.positive_y).all()
for rate, rows in spread_fh.groupby("rate_pct"):
    equal = rows[rows.case.isin(["Base", "Both annual", "Both capital"])]
    assert np.allclose(equal.H_minus_F_m, equal.H_minus_F_m.iloc[0])
spread_fh.to_csv(port / "FH_grid_gap.csv", index=False)
print(spread_fh.round(2).to_string(index=False))
failed_h = fh_detail[(fh_detail.rate_pct == discount * 100) & (fh_detail.case == "H annual") &
                     (fh_detail["list"] == "H") & ~fh_detail.positive]
print("H sites below the test at the base rate")
print(failed_h[["ID", "district", "NPV_m"]].round(2).to_string(index=False))


# %% V8. Find the charge that removes each new H site's profit
h_only = fh_detail[(fh_detail["list"] == "H") & fh_detail.unique_site]
limits_h = h_only[h_only.case == "Base"].copy()
limits_h["PV_years"] = (1 - (1 + limits_h.rate_pct / 100)**(-life)) / (limits_h.rate_pct / 100)
limits_h["margin_GBP_MW_year"] = limits_h.NPV_m * 1e6 / (limits_h.capacity_MW * limits_h.PV_years)
limits_h["zero_charge"] = network_charges + limits_h.margin_GBP_MW_year
after_h = h_only[h_only.case == "H annual"][["rate_pct", "ID", "NPV_m"]]
limits_h = limits_h.merge(after_h, on=["rate_pct", "ID"], suffixes=("_base", "_high"), validate="one_to_one")
assert (limits_h.zero_charge > charge_high).eq(limits_h.NPV_m_high > 0).all()
limits_h = limits_h[["rate_pct", "ID", "district", "grid_km", "capacity_MW", "PV_years", "NPV_m_base",
                     "NPV_m_high", "margin_GBP_MW_year", "zero_charge"]].sort_values(["rate_pct", "ID"])
limits_h.to_csv(port / "FH_site_limits.csv", index=False)
print(limits_h[limits_h.rate_pct == discount * 100].round(2).to_string(index=False))


# %% V9. Find when the two lists have the same total NPV
fh_limits = []
for rate_pct, group in limits_h.groupby("rate_pct"):
    first = group.loc[group.zero_charge.idxmin()]
    gap = spread_fh[spread_fh.rate_pct == rate_pct].set_index("case").H_minus_F_m
    discounted_mw = (group.capacity_MW * group.PV_years).sum()
    tie_fee = network_charges + gap["Base"] * 1e6 / discounted_mw
    assert np.isclose(gap["H annual"], gap["Base"] - extra_fee * discounted_mw / 1e6)
    fh_limits.append([rate_pct, len(group), group.capacity_MW.sum(), network_charges, first.ID,
                      first.zero_charge, charge_high, tie_fee, gap["Base"], gap["H annual"]])

fh_limits = pd.DataFrame(fh_limits, columns=["rate_pct", "new_sites", "new_MW", "base_charge",
                         "first_ID", "first_zero_charge", "high_charge", "tie_charge", "base_gap_m", "high_gap_m"])
fh_limits.to_csv(port / "FH_charge_limits.csv", index=False)
print(fh_limits.round(2).to_string(index=False))
print("Charges include the base allowance in 2024 pounds per MW per year.")


# %% V10. Plotting data for the eight new sites in H
line_rows = []
for row in fh_limits.itertuples():
    checks = [row.base_charge, row.first_zero_charge, row.high_charge, row.tie_charge]
    group = limits_h[limits_h.rate_pct == row.rate_pct]
    grid_fees = np.linspace(row.base_charge, max(checks) * 1.05, 151)
    for fee in np.unique(np.r_[grid_fees, checks]):
        extra_pv = (fee - row.base_charge) * group.capacity_MW * group.PV_years / 1e6
        gap = row.base_gap_m - extra_pv.sum()
        passing = len(high_f) - len(group) + (group.zero_charge > fee).sum()
        line_rows.append([row.rate_pct, fee, gap, passing])
fh_curve = pd.DataFrame(line_rows, columns=["rate_pct", "charge", "H_minus_F_m", "positive_H"])
fh_curve.to_csv(port / "FH_charge_curve.csv", index=False)
print("At the high charge")
print(fh_curve[fh_curve.charge == charge_high].round(2).to_string(index=False))


# %% V11. Separate the survey question from the return question
# For the two fixed lists, require a positive NPV at every site before making a shortlist.
decision_fh = []
for (rate_pct, case), results in fh_sum.groupby(["rate_pct", "case"], sort=False):
    group = results.set_index("list")
    passed = group[group.all_pass]
    survey_first = "Review sites"
    if not passed.empty:
        survey_first = means_fh.loc[passed.index].idxmax()
    higher = group.NPV_m.idxmax()
    decision_fh.append([rate_pct, case, survey_first, higher, group.loc[higher, "all_pass"],
                        group.loc["H", "NPV_m"] - group.loc["F", "NPV_m"]])
decisions_v = pd.DataFrame(decision_fh, columns=["rate_pct", "case", "survey_by_score", "higher_NPV",
                                                "higher_NPV_all_pass", "H_minus_F_m"])
decisions_v.to_csv(port / "FH_decision.csv", index=False)
print(decisions_v.round(2).to_string(index=False))
print("Before investing, check the route, available capacity, energy losses and actual charges.")


# %% 61. Use the same UK map view as Figures 1 and 2
# Use British National Grid for display only. The calculations use the 100 m area grid.
from matplotlib.colors import ListedColormap
from matplotlib.patches import Rectangle

ink, muted, accent = "#133A44", "#385C68", "#BE4B17"
pale, missing = "#E2E6E6", "#AB8EAD"
shades = ["#F4CD86", "#B8D6AE", "#64B9AD", "#218288", "#103E5B"]
map_extent = (-40000, 700000, 0, 1240000)

def map_layer(ax, values, colours):
    # Map colours are sampled every 400 m so the notebook uses less memory.
    view = np.zeros((3100, 1850), dtype="uint8")
    reproject(values, view, src_transform=transform, src_crs=crs,
              dst_transform=from_origin(-40000, 1240000, 400, 400), dst_crs=27700,
              resampling=Resampling.nearest)
    ax.imshow(view, extent=map_extent, cmap=ListedColormap(colours),
              vmin=0, vmax=len(colours) - 1, interpolation="nearest")
    uk_rep.boundary.plot(ax=ax, color="#788F95", linewidth=0.27)
    ax.set(xlim=map_extent[:2], ylim=map_extent[2:])
    ax.set_axis_off()

def north_scale(ax, fs=9):
    ax.annotate("", xy=(56000, 1135000), xytext=(56000, 1030000),
                arrowprops=dict(arrowstyle="-|>", color=ink, lw=1.3))
    ax.text(56000, 1150000, "N", fontsize=fs, weight="bold", ha="center", color=ink)
    ax.plot([20000, 120000], [53000, 53000], color=ink, lw=1.3, marker="|", ms=6)
    ax.text(70000, 75000, "100 km", ha="center", color=ink, fontsize=fs)


# %% 62. Draw the four inputs to the suitability score
def save_map(fig, name):
    fig.savefig(report / name, dpi=300, facecolor="white")
    plt.close(fig)
    if "__file__" not in globals():
        from IPython.display import display
        display(fig)

def credit(fig, size, boundaries=True):
    inputs = "Wind (Met Office, 2026)    •    Terrain (Copernicus, n.d.)    •    Grid (OpenStreetMap contributors, 2026)    •    See Table 1"
    if boundaries:
        inputs = "Boundaries (ONS, 2026a)    •    Wind (Met Office, 2026)    •    Grid (OpenStreetMap contributors, 2026)    •    See Table 1"
    fig.text(0.035, 0.037, inputs, fontsize=size, color=muted)
    fig.text(0.035, 0.017, "Contains data supplied by UK Centre for Ecology & Hydrology. Contains OS data © Crown copyright and database right 2026.",
             fontsize=size, color=muted)

fig3, panels = plt.subplots(2, 2, figsize=(9.0, 12.2))
fig3.subplots_adjust(left=0.025, right=0.975, top=0.87, bottom=0.107, hspace=0.24, wspace=0.02)
fig3.text(0.035, 0.953, "Four criteria for onshore wind", fontsize=22, weight="bold", color=ink)
fig3.text(0.035, 0.924, "Scores run from 1 to 5. Each panel gives the Maklad weight first and the Tunalı weight second.", fontsize=10.3, color=muted)
names = ["Wind resource", "Grid access", "Terrain slope", "Settlement distance"]
directions = [f"5 points above {wind_cuts[-1]:.3f} m/s", f"5 points at or below {grid_cuts[0]:.3f} km",
              f"5 points at or below {slope_cuts[0]:.3f}%", f"5 points beyond {home_cuts[-1]:.3f} km"]
for i, layer in enumerate([wind_score, grid_score, slope_score, home_score]):
    ax = panels.flat[i]
    view = layer.copy()
    view[land & ~eligible] = 6
    view[land & ~observed] = 7
    map_layer(ax, view, ["white"] + shades + [pale, missing])
    ax.set_title(f"{'ABCD'[i]}    {names[i]}   {weights.iloc[i]:.1%} / {t_weights.iloc[i]:.1%}",
                 fontsize=11.1, weight="bold", color=ink, pad=22)
    ax.text(0.5, 1.013, directions[i],
            ha="center", transform=ax.transAxes, fontsize=10, color=muted)
    north_scale(ax)
key = [Patch(color=c, label=t) for c, t in zip(shades + [pale, missing],
       ["1  Low", "2", "3", "4", "5  High", "Excluded", "No data"])]
fig3.legend(handles=key, loc="lower center", bbox_to_anchor=(0.5, 0.056), ncol=7,
            frameon=False, fontsize=11, columnspacing=1.2, handlelength=1.3, handletextpad=0.4)
credit(fig3, 7.5, boundaries=False)
save_map(fig3, "Figure_3_Siting_criteria.png")


# %% 63. Compare the two suitability maps with the same scale
bands = ["#F3C57D", "#DCE2A3", "#95CEAC", "#4BAFA8", "#177782", "#0B3A5B"]
peak_bng = peaks.to_crs(27700)
fig4 = plt.figure(figsize=(11.1, 11.9))
fig4.text(0.035, 0.953, "Suitability under two sets of priorities", fontsize=21, weight="bold", color=ink)
fig4.text(0.035, 0.918, "Both maps score the same land before reserving space for existing projects. A and B mark the density peaks.",
          fontsize=11.2, color=muted)

for j, (title, w) in enumerate([("Maklad", weights), ("Tunalı", t_weights)]):
    ax = fig4.add_axes([0.016 + j * 0.492, 0.403, 0.476, 0.454])
    index_map = combine(w)
    view = np.zeros(shape, dtype="uint8")
    view[eligible] = 1 + np.digitize(index_map[eligible], [2, 2.5, 3, 3.5, 4])
    view[land & ~eligible] = 7
    view[land & ~observed] = 8
    map_layer(ax, view, ["white"] + bands + [pale, missing])
    north_scale(ax, 11)
    for i, cell in peak_bng.iterrows():
        x1, y1, x2, y2 = np.round(cell.geometry.bounds, -1)
        ax.add_patch(Rectangle((x1, y1), x2-x1, y2-y1, edgecolor=accent,
                               facecolor="none", lw=1.45, zorder=4))
        ax.annotate("AB"[i], xy=(x2, (y1+y2)/2), xytext=(520000, 580000 + i*140000),
                    ha="center", va="center", weight="bold", color=accent, fontsize=13,
                    arrowprops=dict(arrowstyle="-", color=accent, lw=1.05))
    subtitle = f"{title}     /     Wind {w['Wind']:.1%}    Grid {w['Grid']:.1%}"
    ax.set_title(subtitle, fontsize=13.5, weight="bold", color=ink, pad=10)
    del index_map
score_key = [Patch(color=c, label=t) for c, t in zip(bands + [pale, missing],
             ["1–<2", "2–<2.5", "2.5–<3", "3–<3.5", "3.5–<4", "4–5", "Excluded", "No data"])]
fig4.legend(handles=score_key, loc="lower center", bbox_to_anchor=(0.5, 0.360), ncol=8,
            frameon=False, handlelength=1.3, handletextpad=0.4, columnspacing=1.13, fontsize=11.5)
plt.close(fig4)


# %% 64. Compare total land with the largest connected patch
detail_colours = ["#E5ECEB", "#89C5BD", "#0F5969"]
for i, cell in peaks.iterrows():
    left = available & burn([cell.geometry]).astype(bool)
    r, c = ndimage.find_objects(left.astype("uint8"))[0]
    groups, n = ndimage.label(left[r, c])
    big = 1 + np.argmax(np.bincount(groups.ravel())[1:])
    detail = (groups > 0).astype("uint8") + (groups == big).astype("uint8")
    x1, y1, x2, y2 = np.round(peak_bng.loc[i].geometry.bounds, -1)
    inset = np.zeros((500, 500), dtype="uint8")
    src_map = rasterio.windows.transform(rasterio.windows.Window.from_slices(r, c), transform)
    resolution = cell.side_km * 1000 / 500
    reproject(detail, inset, src_transform=src_map, src_crs=crs, dst_crs=27700,
              dst_transform=from_origin(x1, y2, resolution, resolution))
    xleft = 0.034 + i * 0.492
    zoom = fig4.add_axes([xleft, 0.124, 0.205, 0.191])
    zoom.imshow(inset, cmap=ListedColormap(detail_colours), vmin=0, vmax=2, interpolation="nearest")
    zoom.set_axis_off()
    title = f"{'AB'[i]}    {cell.side_km} km square    /    {cell.projects} projects"
    fig4.text(xleft, 0.329, title, fontsize=13.2, weight="bold", color=ink)
    values = [("Land left", cell.left_km2), ("Largest before", cell.largest_before),
              ("Largest after", cell.largest_km2)]
    for j, (label, value) in enumerate(values):
        fig4.text(xleft + 0.225, 0.287 - j*0.066, label, fontsize=11, color=muted)
        fig4.text(xleft + 0.225, 0.262 - j*0.066, f"{value:,.1f} km²", fontsize=13, weight="bold", color=ink)
detail_key = [Patch(color=c, label=t) for c, t in zip(detail_colours, ["Unavailable", "Other patches", "Largest patch"])]
fig4.legend(handles=detail_key, loc="lower center", bbox_to_anchor=(0.5, 0.080), ncol=3,
            frameon=False, handlelength=1.4, handletextpad=0.4, columnspacing=1.8, fontsize=11.7)
fig4.text(0.035, 0.063, "Largest connected area before and after reservations. Each square is shown at its own scale (DESNZ, 2026d).",
          fontsize=9.8, color=muted)
credit(fig4, 8.3)
save_map(fig4, "Figure_4_UK_suitability.png")


# %% 65. Trace the selected cells and check the final site boundaries
from rasterio.features import shapes
from shapely.geometry import shape as make_shape

def patch_layer(labels, sites):
    outlines = []
    for geom, number in shapes(labels, mask=labels > 0, connectivity=4, transform=transform):
        outlines.append({"site": int(number), "geometry": make_shape(geom)})
    land_areas = gpd.GeoDataFrame(outlines, crs=crs)
    land_areas["geometry"] = land_areas.geometry.make_valid()
    land_areas = land_areas.dissolve(by="site", as_index=False)
    fields = ["site", "ID", "origin", "area_id", "district", "country", "area_km2", "capacity_MW",
              "score_M", "score", "rank_T", "grid_km", "MWh_year", "NPV_GBP", "LCOE_GBP_MWh"]
    land_areas = land_areas.merge(sites[fields], on="site", validate="one_to_one")
    assert len(land_areas) == len(sites) and land_areas.geometry.is_valid.all()
    assert np.allclose(land_areas.geometry.area / 1e6, land_areas.area_km2, atol=0.0001, rtol=0)
    assert np.isclose(land_areas.geometry.union_all().area / 1e6, land_areas.area_km2.sum(),
                      atol=0.0001, rtol=0)
    return land_areas.rename(columns={"score": "score_T"})


# %% 65a. Save exactly the sites used in Table 5
final["group"] = final.origin
final.loc[final.first_checks, "group"] = "Survey first"
patches = patch_layer(f_mask, final)
patches = patches.merge(final[["site", "group", "NPV_high_m"]], on="site", validate="one_to_one")
assert patches.ID.tolist() == final.ID.tolist()
print("Sites on the survey shortlist:", len(patches), "  Modelled land (km²):", round(patches.area_km2.sum(), 2))
patches.to_crs(4326).to_file(report / "Selected_site_boundaries.geojson", driver="GeoJSON", index=False)
patch_layer(p_mask, partial).to_crs(4326).to_file(port / "P_boundaries.geojson", driver="GeoJSON", index=False)
patch_layer(l_mask, locked).to_crs(4326).to_file(port / "L_boundaries.geojson", driver="GeoJSON", index=False)
point_fields = ["ID", "district", "area_id", "capacity_MW", "NPV_GBP", "group", "geometry"]
final[point_fields].to_crs(4326).to_file(port / "F_points.geojson", driver="GeoJSON", index=False)


# %% 65b. Label the UK map and the two enlarged areas
points5 = final.to_crs(27700)
areas5 = patches.to_crs(27700)
lines5 = network.to_crs(27700)
colours5 = {"Survey first": "#006654", "Also in B": "#3C5E95", "Outside B": "#B04A1B"}
marks5 = {"Survey first": "o", "Also in B": "s", "Outside B": "^"}
boxes5 = [("A", "Aberdeenshire", 340, 824, 90, 55),
          ("B", "Northern Ireland", 42, 518, 139.5, 85.25)]
# Only text positions are manual. The site coordinates come from the selected cells.
labels5 = {
    1: (462, 651), 2: (488, 850), 3: (208, 466), 4: (318, 418), 5: (222, 1034),
    6: (184, 653), 7: (118, 449), 8: (370, 588), 9: (5, 629), 10: (11, 491),
    11: (333, 302), 12: (145, 277), 13: (445, 748), 14: (260, 624), 15: (92, 686),
    16: (406, 942), 17: (5, 554), 18: (285, 927), 19: (296, 504), 20: (132, 369)
}
detail5 = {18: (351, 873), 16: (374, 842), 2: (416, 846),
           3: (171, 536), 7: (116, 527), 15: (116, 595), 10: (68, 546),
           6: (165, 581), 9: (54, 592), 17: (114, 562)}
assert set(labels5) == set(points5.site)


# %% 65c. Draw the same F code in both views
def site_label(ax, site, label, detail=False):
    x, y = site.geometry.coords[0]
    colour = colours5[site.group]
    text_x, text_y = label
    if not detail:
        ax.plot(x, y, marker=marks5[site.group], ms=7.1, color=colour, mec="white",
                mew=0.65, zorder=6)
    ax.annotate(site.ID, (x, y), xytext=(text_x * 1000, text_y * 1000),
                ha="center", va="center", weight="bold", fontsize=11.9, zorder=7,
                color="white" if detail else colour,
                bbox=dict(boxstyle="round,pad=0.20", fc=colour if detail else "white",
                          ec="white" if detail else colour, lw=0.95),
                arrowprops=dict(arrowstyle="-", color=colour, lw=1.15, shrinkA=1, shrinkB=1))


# %% 65d. Locate all twenty sites across the UK
fig5 = plt.figure(figsize=(11, 10.85))
fig5.text(0.029, 0.949, "Twenty sites for further investigation", fontsize=22, weight="bold", color=ink)
fig5.text(0.029, 0.916, "Each label links a 500 MW site to Table 5. The two insets show the selected land and nearby lines.",
          fontsize=11.8, color=muted)
main5 = fig5.add_axes([0.008, 0.164, 0.455, 0.722])
uk_rep.plot(ax=main5, facecolor="#E4EEEB", edgecolor="#799797", linewidth=0.48)
main5.set(xlim=map_extent[:2], ylim=map_extent[2:])
main5.set_axis_off()
north_scale(main5, 11)
for code, region, x, y, w, h in boxes5:
    main5.add_patch(Rectangle((x * 1000, y * 1000), w * 1000, h * 1000,
                              lw=1.2, edgecolor=ink, facecolor="none", zorder=3))
    main5.text((x + 0.39*w) * 1000, (y - 25) * 1000, code, ha="center", va="center",
               weight="bold", color=ink, fontsize=13, zorder=7)
for site in points5.itertuples():
    site_label(main5, site, labels5[site.site])
plt.close(fig5)


# %% 66. Show the land and the lines in the two enlarged views
def detail_map(fig, spec, bottom):
    code, region, x, y, w, h = spec
    xmin, xmax = x * 1000, (x + w) * 1000
    ymin, ymax = y * 1000, (y + h) * 1000
    frame = box(xmin, ymin, xmax, ymax)
    ax = fig.add_axes([0.48, bottom, 0.494, 0.3061])
    ax.set_facecolor("#F0F7FA")
    uk_rep.plot(ax=ax, color="#E0EAE6", edgecolor="#9DAFAF", linewidth=0.65)
    subset = areas5[areas5.intersects(frame)]
    assert subset.within(frame).all()
    subset.plot(ax=ax, color=subset.group.map(colours5), edgecolor="white", linewidth=0.27, zorder=2)
    local_lines = lines5.iloc[lines5.sindex.query(frame)]
    local_lines.plot(ax=ax, color="white", linewidth=1.32, alpha=0.85, zorder=3)
    local_lines.plot(ax=ax, color="#483C55", linewidth=0.77, zorder=4)
    for site in points5[points5.site.isin(subset.site)].itertuples():
        site_label(ax, site, detail5[site.site], detail=True)
    ax.set(xlim=(xmin, xmax), ylim=(ymin, ymax), xticks=[], yticks=[])
    for spine in ax.spines.values():
        spine.set_color("#ACC0C0")
    ax.set_title(code + "    " + region, loc="left", fontsize=14, color=ink, weight="bold", pad=9)
    dx, dy = 0.04 * w * 1000, 0.06 * h * 1000
    ax.add_patch(Rectangle((xmin + 0.11 * dx, ymin + 0.37 * dy), 10000 + 1.78 * dx,
                           2.26 * dy, fc="white", ec="none", alpha=0.94, zorder=6))
    ax.plot([xmin + dx, xmin + dx + 10000], [ymin + dy] * 2, color=ink, lw=1.6, marker="|", ms=6, zorder=7)
    ax.text(xmin + dx + 5000, ymin + 1.58 * dy, "10 km", color=ink, ha="center", fontsize=10, zorder=7)
    return subset.site.tolist()



# %% 66a. Distinguish early surveys and shared sites
shown = detail_map(fig5, boxes5[0], 0.545) + detail_map(fig5, boxes5[1], 0.169)
assert sorted(shown) == sorted(detail5)
key5 = []
names5 = {"Survey first": "Survey first", "Also in B": "Others also in B", "Outside B": "Outside baseline B"}
for name in colours5:
    count = (final.group == name).sum()
    key5.append(Line2D([], [], color=colours5[name], marker=marks5[name], markersize=9,
                       linestyle="none", label=f"{names5[name]} ({count})"))
fig5.legend(handles=key5, loc="lower center", bbox_to_anchor=(0.5, 0.114), ncol=3,
            handlelength=1.1, handletextpad=0.4, columnspacing=1.6, frameon=False, fontsize=12.3)
fig5.add_artist(Line2D([0.032, 0.077], [0.099, 0.099], transform=fig5.transFigure, lw=1.6, color="#483C55"))
fig5.text(0.088, 0.094, "Transmission lines used for scoring", fontsize=11.1, color=ink)
fig5.text(0.485, 0.094, "Coloured areas trace selected 100 m cells.", fontsize=11.1, color=ink)
fig5.text(0.032, 0.064, "The outlines show modelled sites. A nearby line may lack capacity for a new connection.",
          fontsize=10.7, color=muted)
credit(fig5, 8.3)
save_map(fig5, "Figure_5_Selected_20_sites.png")


# %% 67. Follow the newly available Aberdeenshire patch
# Find the added patch by its area ID, then trace the earlier land conflict.
reopened = partial[partial.area_id.isin(set(p_keys) - set(old_keys))]
focus = reopened.iloc[0]
early = conflicts[(conflicts.area_id == focus.area_id) & (conflicts.compared_with == "T")]
blocked = early.sort_values("other_site").iloc[0]
stop = conflicts[(conflicts.area_id == blocked.other_area_id) &
                 (conflicts.compared_with == "B") & conflicts.other_kept_in_P].iloc[0]
other_label = locked.loc[locked.area_id == focus.area_id, "ID"].iloc[0]
assert focus.area_id not in f_keys and blocked.other_area_id in f_keys
print("Candidate rank", focus.rank_T, "is now", focus.ID, "or", other_label)
print("Blocked by T", blocked.other_site, "with overlap (km²):", blocked.overlap_km2)
print("That site overlaps B", stop.other_site, "by", stop.overlap_km2, "km²")

def patch_shape(key):
    area = pool[pool.area_id == key].iloc[0]
    loc, inside = area_cells(area, available)
    tile = rasterio.windows.Window.from_slices(*loc)
    local = rasterio.windows.transform(tile, transform)
    parts = shapes(inside.astype("uint8"), mask=inside, connectivity=4, transform=local)
    polygons = gpd.GeoSeries([make_shape(g) for g, number in parts], crs=crs)
    return polygons.make_valid().union_all()

found = patch_shape(focus.area_id)
first = patch_shape(blocked.other_area_id)
kept = patch_shape(stop.other_area_id)
assert found.is_valid and kept.is_valid and first.is_valid
with np.errstate(invalid="ignore"):
    first_part = first.intersection(found)
    kept_part = kept.intersection(found)
    common_part = kept.intersection(first)
area_first = first_part.area / 1e6
area_kept = kept_part.area / 1e6
assert np.isclose(area_first, blocked.overlap_km2) and area_kept == 0
assert np.isclose(common_part.area / 1e6, stop.overlap_km2)


# %% 68. Compare two decisions on the same map
fig6 = plt.figure(figsize=(11.1, 6.0))
fig6.text(0.035, 0.922, "A second look at Aberdeenshire", fontsize=21, weight="bold", color=ink)
fig6.text(0.035, 0.858, f"The same candidate ranked {focus.rank_T} before the overlap check. Both retained lists reserve B{int(stop.other_site):02d} first.",
          fontsize=12.1, color=muted)
earlier_colour, new_colour, overlap_colour = "#315E94", "#E19B49", "#5E2249"
test_name = f"T{int(blocked.other_site):02d}"
base_name = f"B{int(stop.other_site):02d}"
views = [(first, test_name, area_first, "Wind-led search"), (kept, base_name, area_kept, "Reopened search")]
for i, (before, code, square_km, title) in enumerate(views):
    left = 0.035 + i * 0.485
    ax = fig6.add_axes([left, 0.246, 0.445, 0.493])
    ax.set_facecolor("#EBF4F7")
    uk_rep.plot(ax=ax, color="#E1E9E6", edgecolor="#93ABAA", linewidth=0.6)
    for polygon, colour in [(found, new_colour), (before, earlier_colour),
                            ([first_part, kept_part][i], overlap_colour)]:
        if polygon.area > 0:
            gpd.GeoSeries([polygon], crs=crs).to_crs(27700).plot(ax=ax, color=colour, edgecolor="none")
    ax.set(xlim=(374000, 421000), ylim=(846000, 874100), xticks=[], yticks=[])
    ax.set_title(f"{'AB'[i]}    {title} with {code}", loc="left", weight="bold", color=ink, fontsize=13, pad=10)
    ax.plot([377000, 382000], [848000, 848000], color=ink, lw=1.5, marker="|", ms=5)
    ax.text(379500, 849000, "5 km", color=ink, ha="center", fontsize=10.2)
    ax.annotate("", xy=(418300, 870900), xytext=(418300, 867300),
                arrowprops=dict(arrowstyle="-|>", lw=1.2, color=ink))
    ax.text(418300, 871700, "N", ha="center", color=ink, fontsize=10.2)
    for spine in ax.spines.values():
        spine.set_color("#ABC3C1")
    choice = "Skip" if square_km > 0 else f"Keep as {focus.ID} or {other_label}"
    fig6.text(left, 0.190, f"{square_km:.2f} km² shared    /    {choice}", fontsize=12.8, color=ink, weight="bold")
guide = [Patch(color=earlier_colour, label="Already selected"), Patch(color=new_colour, label="Candidate"),
         Patch(color=overlap_colour, label="Shared land")]
fig6.legend(handles=guide, loc="lower center", bbox_to_anchor=(0.5, 0.086), ncol=3, frameon=False,
            handlelength=1.3, handletextpad=0.6, fontsize=11.7)
fig6.text(0.035, 0.035, "Modelled patches on a 100 m grid. Boundaries (ONS, 2026a). Contains OS data © Crown copyright and database right 2026.",
          fontsize=9.1, color=muted)
save_map(fig6, "Figure_B1_Reopened_search.png")


# %% 69. Show how the higher hurdle rate affects each recommended site
fig7 = plt.figure(figsize=(11, 5.5))
fig7.text(0.033, 0.915, "Which sites still cover their costs?", fontsize=21, weight="bold", color=ink)
count_high = (final.NPV_high_m > 0).sum()
fig7.text(0.034, 0.844, f"NPV in £ million per site. At {rates['High']:.1%}, {count_high} of the {len(final)} fixed sites remain above zero.",
          fontsize=12.4, color=muted)
base_colour, high_colour = "#00685B", "#BA501C"
for i, batch in enumerate([final.iloc[:10], final.iloc[10:]]):
    ax = fig7.add_axes([0.084 + i * 0.495, 0.199, 0.388, 0.597])
    y = np.arange(len(batch))
    base_npv = batch.NPV_GBP / 1e6
    ax.hlines(y, batch.NPV_high_m, base_npv, color="#B2C5C8", lw=2.6)
    ax.scatter(base_npv, y, s=55, color=base_colour, zorder=3)
    ax.scatter(batch.NPV_high_m, y, s=46, color=high_colour, marker="s", zorder=3)
    ax.set_xlim(-130, 505)
    ax.set_ylim(9.55, -0.55)
    ax.set_yticks(y, labels=batch.ID)
    ax.set_xticks([-100, 0, 100, 200, 300, 400, 500])
    ax.tick_params(axis="both", length=0, labelsize=11, colors=ink, pad=6)
    ax.set_axisbelow(True)
    ax.grid(axis="x", color="#DCE7E7", lw=0.8)
    ax.axvline(0, color=ink, lw=1.1)
    ax.spines[:].set_visible(False)
symbols = [Line2D([], [], color=c, marker=m, ms=8, linestyle="none", label=s)
           for c, m, s in [(base_colour, "o", f"Base rate  {discount:.1%}"),
                           (high_colour, "s", f"Higher rate  {rates['High']:.1%}")]]
fig7.legend(handles=symbols, loc="lower left", bbox_to_anchor=(0.021, 0.018), ncol=2,
            frameon=False, handlelength=1.1, handletextpad=0.4, fontsize=11.3)
fig7.text(0.51, 0.049, "Rates from DESNZ (2026c, Annex A, I39–I40). Price held fixed.", fontsize=10.2, color=muted)
save_map(fig7, "Figure_E1_Rate_sensitivity.png")


# %% 70. Compare shared land across four new searches
fig8 = plt.figure(figsize=(11, 4.75))
fig8.text(0.033, 0.9, "How much of the selected land stays in use?", fontsize=20.5, weight="bold", color=ink)
fig8.text(0.034, 0.816, "Each test selects 20 sites again. Shares use the original area of F or of the site named above each column.",
          fontsize=11.5, color=muted)
cases8 = ["East", "South", "Both", "4 MW/km2"]
focus8 = final.loc[final.first_checks, "ID"].tolist()
kept8 = land_f.pivot(index="case", columns="ID", values="share_pct").loc[cases8, focus8]
kept8.insert(0, "All F", revised_tests.loc[cases8, "land_F_pct"])
from matplotlib.colors import LinearSegmentedColormap
colours8 = LinearSegmentedColormap.from_list("share", ["#FBF0D6", "#99D5C7", "#0A5264"])
ax = fig8.add_axes([0.242, 0.176, 0.413, 0.507])
ax.imshow(kept8, cmap=colours8, vmin=0, vmax=100, aspect="auto")
ax.set_xticks(range(4), labels=kept8.columns)
ax.set_yticks(range(4), labels=["2.5 km east", "2.5 km south", "Both shifts", "4 MW/km²"])
ax.tick_params(top=True, labeltop=True, bottom=False, labelbottom=False, length=0, labelsize=12.3, colors=ink, pad=7)
ax.spines[:].set_visible(False)
for edge in [0.5, 1.5, 2.5]:
    ax.axvline(edge, color="white", lw=2)
    ax.axhline(edge, color="white", lw=2)
for i, (case, values) in enumerate(kept8.iterrows()):
    for j, v in enumerate(values):
        ax.text(j, i, f"{v:.1f}%", ha="center", va="center", color="white" if v > 58 else ink,
                fontsize=12.4, weight="bold")
    row = revised_tests.loc[case]
    for x, label in [(0.74, f"{row.same_F:.0f} / {len(final)}"), (0.901, f"£{row.NPV_m/1000:.3f}bn")]:
        fig8.text(x, 0.683 - (i+0.5) * 0.507/4, label, color=ink, size=12.4, ha="center", va="center")
for x, label in [(0.74, "Exact sites"), (0.901, "Total NPV")]:
    fig8.text(x, 0.711, label, ha="center", color=ink, weight="bold", size=11.8)
fig8.text(0.033, 0.066, "Darker cells indicate more shared land. The last row uses the original starting point and a lower capacity density.",
          fontsize=10.7, color=muted)
save_map(fig8, "Figure_8_Redesign.png")


# %% 71. Map common and different sites at the same scale
# The same symbol means the same thing on both maps.
country_test = pd.DataFrame({"Maklad": chosen.groupby("country").size(),
                             "Tunali": t_chosen.groupby("country").size()}).fillna(0).astype(int)
country_test["Change"] = country_test.Tunali - country_test.Maklad
print(country_test.to_string())
assert country_test.Change.sum() == 0

# Use the B and T overlap from step 60e and check it against M1.
bt_land_pct = scenarios.loc["Tunali", "share_main_land_pct"]
assert np.isclose(bt_land_pct, land_check.set_index("test").loc["Tunalı weights", "land_pct"])

figB = plt.figure(figsize=(11, 7.4))
figB.text(0.032, 0.934, "How the weights change the 20 locations", fontsize=20, weight="bold", color=ink)
figB.text(0.032, 0.878, f"The two lists share {overlap(t_chosen)} exact patches and "
          f"{bt_land_pct:.1f}% of the baseline area. Each list totals 10 GW.", fontsize=12, color=muted)
both_colour = "#005966"
one_colour = "#BF5125"
for i, (label, sites, rank) in enumerate([("B   Maklad", chosen, "tunali_rank"),
                                         ("T   Tunalı", t_chosen, "maklad_rank")]):
    ax = figB.add_axes([0.012 + i * 0.298, 0.151, 0.299, 0.634])
    uk_rep.plot(ax=ax, color="#E3EEEB", edgecolor="#7E979D", linewidth=0.35)
    points = sites.to_crs(27700)
    shared = points[rank].notna()
    points[~shared].plot(ax=ax, marker="^", color=one_colour, edgecolor="white",
                         linewidth=0.38, markersize=20, zorder=3)
    points[shared].plot(ax=ax, marker="o", color=both_colour, edgecolor="white",
                        linewidth=0.38, markersize=17, zorder=4)
    ax.set(xlim=map_extent[:2], ylim=map_extent[2:])
    ax.set_axis_off()
    ax.set_title(label, color=ink, fontsize=13, weight="bold", pad=6)
    north_scale(ax, 9)
plt.close(figB)


# %% 72. Add the country counts and financial comparison
def compare_line(y, label, a, b, bold=False):
    weight = "bold" if bold else "normal"
    for x, text, align in [(0.615, label, "left"), (0.876, a, "right"), (0.972, b, "right")]:
        figB.text(x, y, text, fontsize=11.1, weight=weight, color=ink, ha=align)

compare_line(0.798, "Site count", "B", "T", True)
for i, row in enumerate(country_test.itertuples()):
    compare_line(0.742 - i * 0.052, row.Index, str(row.Maklad), str(row.Tunali))
compare_line(0.534, "Positive NPV", str(scenarios.loc["Maklad", "positive_NPV"]),
             str(scenarios.loc["Tunali", "positive_NPV"]), True)
compare_line(0.472, "Portfolio", "B", "T", True)
metrics = [("Wind weight (%)", "wind_pct"), ("Grid distance (km)", "mean_grid_km"),
           ("Energy (TWh/yr)", "TWh_year"), ("NPV (£m)", "NPV_GBP_m"),
           ("LCOE (£/MWh)", "LCOE_GBP_MWh")]
for i, (label, key) in enumerate(metrics):
    a, b = scenarios.loc["Maklad", key], scenarios.loc["Tunali", key]
    compare_line(0.423 - i * 0.049, label, f"{a:,.2f}", f"{b:,.2f}")
for y in [0.778, 0.45, 0.208]:
    figB.add_artist(Line2D([0.615, 0.972], [y, y], transform=figB.transFigure,
                           color="#C9D9D9", lw=0.8))
figB.text(0.615, 0.166, "Distance is the mean of site medians.", fontsize=10.1, color=muted)
figB.text(0.035, 0.108, "●  Selected in both lists", fontsize=11.5, weight="bold", color=both_colour)
figB.text(0.359, 0.108, "▲  Selected in one list only", fontsize=11.5, weight="bold", color=one_colour)
figB.text(0.035, 0.067, "Four weights recalculated for each matrix (Maklad et al., 2026, p. 12; Tunalı, 2025, p. 65). Costs per site are fixed.",
          fontsize=9.7, color=muted)
credit(figB, 8.1)
save_map(figB, "Figure_C1_Weight_sensitivity.png")


# %% 73. Trace the 100 m cells in each of the four marker districts
# The first mask contributes 1 and the second contributes 2. Their sum gives 3 on shared land.
from scipy.ndimage import find_objects
bounds_l = find_objects(l_mask)
bounds_f = find_objects(f_mask)
overlays = []
for name in local_lf.index:
    numbers_l = different_l.loc[different_l.district == name, "site"].tolist()
    numbers_f = different_f.loc[different_f.district == name, "site"].tolist()
    windows = [bounds_l[i - 1] for i in numbers_l] + [bounds_f[i - 1] for i in numbers_f]
    rows = slice(min(w[0].start for w in windows), max(w[0].stop for w in windows))
    cols = slice(min(w[1].start for w in windows), max(w[1].stop for w in windows))
    here_l = np.isin(l_mask[rows, cols], numbers_l)
    here_f = np.isin(f_mask[rows, cols], numbers_f)
    land_code = (here_l.astype(int) + 2 * here_f).astype("uint8")
    lf_window = rasterio.windows.Window.from_slices(rows, cols)
    local_grid = rasterio.windows.transform(lf_window, transform)
    for geom, number in shapes(land_code, mask=land_code > 0, transform=local_grid):
        overlays.append([name, int(number), make_shape(geom)])

# %% 73a. Check the polygons against the cell count
layer_lf = gpd.GeoDataFrame(overlays, columns=["marker_group", "number", "geometry"], crs=crs)
layer_lf["geometry"] = layer_lf.geometry.make_valid()
layer_lf = layer_lf.dissolve(by=["marker_group", "number"], as_index=False)
layer_lf["land"] = layer_lf.number.map({1: "L only", 2: "F only", 3: "Shared"})
layer_lf["km2"] = layer_lf.area / 1e6
assert layer_lf.geometry.is_valid.all()
map_totals = layer_lf.pivot(index="marker_group", columns="land", values="km2").reindex(local_lf.index)
assert np.allclose(map_totals.Shared, local_lf.shared_km2)
assert np.allclose(map_totals.Shared + map_totals["L only"], local_lf.km2_L)
assert np.allclose(map_totals.Shared + map_totals["F only"], local_lf.km2_F)
layer_lf.to_crs(4326).to_file(port / "LF_changed_land.geojson", driver="GeoJSON", index=False)
view_lf = layer_lf.to_crs(27700)
print(map_totals.round(2).to_string())

# %% 74. Put each local difference beside its map
from matplotlib.patches import Patch
col_lf = {"L only": "#CB622E", "Shared": "#24566B", "F only": "#009E83"}
fig_lf = plt.figure(figsize=(12.0, 7.6))
fig_lf.text(0.023, 0.93, "How much land would change under F?", fontsize=22, color=ink, weight="bold")
fig_lf.text(0.024, 0.872, f"{len(matches)} identical sites   •   {shared_km2:,.2f} km² shared   •   "
            f"{land_lf.loc['L', 'shared_pct']:.2f}% of L   •   {land_lf.loc['F', 'shared_pct']:.2f}% of F",
            fontsize=14, color=muted)
legend_lf = [Patch(color=colour, label=label) for label, colour in col_lf.items()]
fig_lf.legend(handles=legend_lf, loc="upper right", bbox_to_anchor=(0.983, 0.98), ncol=3,
              handlelength=1.05, columnspacing=1.2, handletextpad=0.45, frameon=False, fontsize=12.4)

for i, (name, row) in enumerate(local_lf.iterrows()):
    x = 0.024 + (i % 2) * 0.493
    y = 0.511 - (i // 2) * 0.346
    land_view = view_lf[view_lf.marker_group == name]
    xmin, ymin, xmax, ymax = land_view.total_bounds
    cx, cy = (xmin + xmax) / 2, (ymin + ymax) / 2
    ax = fig_lf.add_axes([x, y, 0.267, 0.289])
    ax.set_facecolor("#E2EFF4")
    uk_rep.plot(ax=ax, color="#EFF0EB", edgecolor="#A9BDB9", linewidth=0.45)
    for key, colour in col_lf.items():
        land_view[land_view.land == key].plot(ax=ax, color=colour, edgecolor="none")
    ax.set(xlim=(cx - 23000, cx + 23000), ylim=(cy - 16400, cy + 15100), xticks=[], yticks=[])
    ax.plot([cx - 20600, cx - 15600], [cy - 13800] * 2, color=ink, marker="|", lw=1.5)
    ax.text(cx - 14300, cy - 13800, "5 km", fontsize=10.7, va="center", color=ink)
    ax.annotate("", xy=(cx + 19900, cy + 11100), xytext=(cx + 19900, cy + 5300),
                arrowprops=dict(arrowstyle="-|>", color=ink, lw=1.35))
    ax.text(cx + 19900, cy + 11800, "N", fontsize=10.7, color=ink, ha="center")
    for edge in ax.spines.values():
        edge.set_color("#B6CCC9")
    tx = x + 0.28
    fig_lf.text(tx, y + 0.256, name, fontsize=14.3, weight="bold", color=ink)
    fig_lf.text(tx, y + 0.200, row.IDs_L + "  →", color=col_lf["L only"], fontsize=12.4, weight="bold")
    fig_lf.text(tx, y + 0.158, row.IDs_F, color="#007867", fontsize=12.4, weight="bold")
    fig_lf.text(tx, y + 0.100, f"{row.shared_km2:.2f} km² shared", fontsize=12, color=muted)
    fig_lf.text(tx, y + 0.056, f"+{row.extra_GWh:.1f} GWh/yr", fontsize=12, color=muted)
    fig_lf.text(tx, y + 0.005, f"+£{row.gain_m:.2f}m NPV", color=ink, fontsize=14.3, weight="bold")

fig_lf.text(0.024, 0.094, "Maps show only the changed sites. Districts refer to markers. Gains compare whole groups at the base price.",
            color=muted, fontsize=11.1)
fig_lf.text(0.024, 0.042, "100 m cells   •   British National Grid   •   Boundaries (ONS, 2026a). Contains OS data © Crown copyright and database right 2026.",
            color=muted, fontsize=9.5)
save_map(fig_lf, "Figure_6_LF_land_and_returns.png")

# %% 75. Draw the main steps of the siting method
steps_lf = [("Map projects", "Locate and count", "onshore and offshore sites"),
            ("Exclude land", "Apply limits and", "reserve existing sites"),
            ("Rank patches", "Score four factors", "and skip overlaps"),
            ("Check returns", "Test losses and costs,", "then repeat the search")]
flow = plt.figure(figsize=(13.4, 1.62))
for i, (heading, line1, line2) in enumerate(steps_lf):
    x = 0.003 + 0.256 * i
    flow.add_artist(Rectangle((x, 0.043), 0.225, 0.913, facecolor="#EAF3F1" if i < 3 else ink,
                               edgecolor="none", transform=flow.transFigure))
    colour = ink if i < 3 else "white"
    flow.text(x + 0.1125, 0.70, str(i + 1) + "    " + heading, ha="center", va="center",
              fontsize=16, color=colour, weight="bold")
    flow.text(x + 0.1125, 0.343, line1 + "\n" + line2, ha="center", va="center",
              fontsize=13.8, color=colour, linespacing=1.22)
    if i < 3:
        flow.text(x + 0.2405, 0.52, "→", fontsize=21, color=muted, ha="center", va="center")
save_map(flow, "Methods_workflow.png")

# %% 76. Plot the annual charge at which L and F have the same NPV
tie_charge = network_charges + per_mw_limit
charge_axis = np.unique(np.r_[np.linspace(network_charges, charge_high, 151), tie_charge])
advantage = (gain_gbp - changed_mw * (charge_axis - network_charges) * annuity) / 1e6
curve_lf = pd.DataFrame({"annual_GBP_per_MW": charge_axis, "F_minus_L_m": advantage})
curve_lf.to_csv(port / "LF_charge_curve.csv", index=False)
assert np.isclose(advantage[-1], network_lf.loc["F annual", "F_minus_L_m"])
cross = curve_lf.iloc[curve_lf.F_minus_L_m.abs().argmin()]
assert abs(cross.F_minus_L_m) < 0.00001

fig_cost = plt.figure(figsize=(11.8, 5.5))
fig_cost.text(0.045, 0.91, "When does the choice switch to L?", color=ink, fontsize=20, weight="bold")
fig_cost.text(0.045, 0.835, "Only the five different F sites face the higher annual charge. All capital costs stay fixed.",
              fontsize=13.1, color=muted)
ax = fig_cost.add_axes([0.125, 0.245, 0.825, 0.514])
ax.axhline(0, linewidth=0.9, color=muted)
ax.plot(charge_axis / 1000, advantage, color=ink, linewidth=2.5)
ax.fill_between(charge_axis / 1000, 0, advantage, where=advantage >= 0, color="#D8EDE6", interpolate=True)
ax.fill_between(charge_axis / 1000, 0, advantage, where=advantage <= 0, color="#F9E3D4", interpolate=True)
ax.set(xlim=(15, 50), ylim=(-530, 615), yticks=[-400, -200, 0, 200, 400, 600])
ax.set_ylabel("F minus L, NPV (£m)", color=ink, fontsize=12.3)
ax.set_xlabel("Total connection and use-of-system charge (£ thousand per MW per year)", fontsize=12.2, color=ink, labelpad=8)
ax.tick_params(labelsize=11.2, colors=muted, length=3.2)
ax.spines[["top", "right"]].set_visible(False)
ax.spines[["left", "bottom"]].set_color("#AAC0C0")
points_cost = [(network_charges, advantage[0], "Base", "#087164", 12, 1, "left"),
               (tie_charge, 0, "Equal NPV", ink, 10, 29, "left"),
               (charge_high, advantage[-1], "Arup high", accent, -13, -4, "right")]
for cost, value, label, colour, dx, dy, align in points_cost:
    ax.scatter(cost / 1000, value, s=70, color=colour, zorder=4, edgecolors="white", linewidth=1.5)
    ax.annotate(f"{label}   £{cost:,.0f}/MW/yr", (cost / 1000, value), xytext=(dx, dy),
                textcoords="offset points", va="center", ha=align, fontsize=12.2, color=colour, weight="bold")
fig_cost.text(0.045, 0.038, "2024 pounds. DESNZ (2026c, Annex A, I37), Arup (2025, p. 40) and HM Treasury (2026, I76–I77). Fixed sites over 35 years.",
              fontsize=10.6, color=muted)
save_map(fig_cost, "Figure_D1_Annual_charges.png")


# %% 77. Show two separate tests of the same decision
col_u = {"F": "#006A60", "L": "#A4471E"}
curve_u = fixed_u.merge(cases_u[["test", "loss_pct", "cf_points"]], on="test")
curve_u = curve_u[(curve_u.cf_points == 0) & (curve_u.test != "High rate")]
fig_u = plt.figure(figsize=(11.8, 6.45))
fig_u.text(0.025, 0.916, "A    Lower annual output", color=ink, weight="bold", fontsize=18)
fig_u.text(0.541, 0.916, "B    Higher cost of capital", color=ink, weight="bold", fontsize=18)
fig_u.text(0.025, 0.854, f"Fixed sites at {discount:.1%}    /    NPV in £ billion", color=muted, fontsize=14)
fig_u.text(0.541, 0.854, f"No yield loss at {rates['High']:.1%}    /    NPV in £ billion", color=muted, fontsize=14)
left_u = fig_u.add_axes([0.059, 0.290, 0.410, 0.50])
for rule, symbol in [("F", "o"), ("L", "s")]:
    line_u = curve_u[curve_u.rule == rule].sort_values("loss_pct")
    left_u.plot(line_u.loss_pct, line_u.NPV_m / 1000, lw=2.6, color=col_u[rule], marker=symbol,
                ms=8, mec="white", mew=1, label=rule, zorder=3)
    at_mean = line_u[line_u.test == mean_label].iloc[0]
    offset = 0.68 if rule == "F" else -0.70
    left_u.text(at_mean.loss_pct, at_mean.NPV_m / 1000 + offset,
                f"{rule}  {at_mean.NPV_m/1000:.2f}", color=col_u[rule], ha="center",
                va="center", fontsize=13.5, weight="bold", backgroundcolor="white")
left_u.set(xlim=(-0.6, 14.6), ylim=(-0.22, 4.4), xticks=[0, 2, 5, 9, 10, 14], yticks=range(5))
left_u.axvline(inputs_u.wake_mean, color=muted, lw=1.2, ls="--")
left_u.axhline(0, color=ink, lw=1)
left_u.grid(axis="y", color="#DCE7E7")
left_u.set_xlabel("Annual generation lost (%)", fontsize=14, color=ink, labelpad=8)
left_u.spines[:].set_visible(False)
left_u.tick_params(length=0, pad=6, labelsize=13, colors=ink)
left_u.legend(ncol=2, frameon=False, loc="upper right", fontsize=13, handlelength=1.4, columnspacing=1.2)


# %% 78. Separate the old locations from the new search
right_u = fig_u.add_axes([0.578, 0.266, 0.353, 0.551])
for j, (label, dataset) in enumerate([("Keep the original sites", fixed_u), ("Search again at 8.9%", trials_u)]):
    y = 4.7 - j * 2.68
    right_u.text(-0.30, y, label, fontsize=14, weight="bold", color=ink)
    for k, rule in enumerate(["F", "L"]):
        item = dataset[(dataset.test == "High rate") & (dataset.rule == rule)].iloc[0]
        ybar = y - 0.66 - 0.79 * k
        value = item.NPV_m / 1000
        right_u.barh(ybar, value, height=0.6, color=col_u[rule])
        right_u.text(-0.12, ybar, ("H" if j == 1 and rule == "F" else rule), color=col_u[rule], va="center", ha="right", weight="bold", fontsize=14)
        right_u.text(value + 0.08, ybar, f"{value:.2f}", fontsize=14, color=ink, va="center", weight="bold")
        right_u.text(4.40, ybar, f"{item.positive}/{item.sites}", color=muted, ha="right", va="center", fontsize=13.8)
right_u.text(4.40, 4.7, "Profitable", ha="right", color=muted, fontsize=13.5)
right_u.set(xlim=(0, 4.0), ylim=(0, 5.2))
right_u.set_axis_off()
fig_u.add_artist(Line2D([0.5, 0.5], [0.17, 0.96], transform=fig_u.transFigure, color="#C4D6D6"))
fig_u.text(0.025, 0.082, "A    Dashed line at the survey mean (Arup, 2025, p. 49). The additional 5% and 10% tests lie inside its range.",
           fontsize=12.05, color=muted)
fig_u.text(0.025, 0.029, "B    Rates from DESNZ (2026c, Annex A, I39–I40). Both lists keep the same power price and cost assumptions.",
           fontsize=12.05, color=muted)
save_map(fig_u, "Figure_7_Yield_and_reselection.png")


# %% 79. Save the higher-rate locations separately from F01 to F20
h_layer = patch_layer(high_map, high_f)
h_layer = h_layer.merge(high_f[["site", "old_ID", "rate_pct"]], on="site", validate="one_to_one")
h_layer.to_crs(4326).to_file(port / "High_rate_boundaries.geojson", driver="GeoJSON", index=False)
h_points = gpd.GeoDataFrame(changes_h, geometry=gpd.points_from_xy(changes_h.longitude, changes_h.latitude),
                            crs=4326)
h_points.to_file(port / "High_rate_changes.geojson", driver="GeoJSON", index=False)
added_h = h_points[h_points.status == "Added"].to_crs(27700)
print("Sites in the new search:", len(h_layer), "  Added:", len(added_h))


# %% 80. Map the additions and show where the country totals change
fig_h = plt.figure(figsize=(11.3, 7.68))
ax_h = fig_h.add_axes([0.013, 0.104, 0.415, 0.844])
uk_rep.plot(ax=ax_h, facecolor="#E2ECEA", edgecolor="#749392", linewidth=0.62)
ax_h.set(xlim=map_extent[:2], ylim=map_extent[2:])
ax_h.set_axis_off()
ax_h.annotate("", xy=(63000, 1135000), xytext=(63000, 1030000),
              arrowprops=dict(arrowstyle="-|>", color=ink, lw=1.6))
ax_h.text(63000, 1150000, "N", fontsize=12, weight="bold", ha="center", color=ink)
ax_h.plot([13000, 113000], [946000, 946000], color=ink, lw=1.5, marker="|", ms=7)
ax_h.text(63000, 967000, "100 km", ha="center", color=ink, fontsize=12)
added_h.plot(ax=ax_h, color="#006A60", edgecolor="white", linewidth=1.2, markersize=90, zorder=5)
for point in added_h.itertuples():
    x, y = point.geometry.x, point.geometry.y
    side = -1 if point.H_ID in ["H13", "H16", "H17", "H18"] else 1
    ax_h.annotate(point.H_ID, (x, y), (x + side * 54000, y + 8000),
                  ha="left" if side == 1 else "right", va="center", color=ink,
                  bbox=dict(facecolor="white", edgecolor="none", alpha=0.93, pad=1.2),
                  fontsize=13, weight="bold", arrowprops=dict(arrowstyle="-", color=muted, shrinkB=5))
fig_h.text(0.447, 0.914, f"H additions at {rates['High']:.1%}", color=ink, weight="bold", fontsize=21)
fig_h.text(0.447, 0.852, "Only additions are marked. Each represents 500 MW.", fontsize=13.5, color=muted)
for x, label in zip([0.447, 0.693, 0.787, 0.870, 0.967], ["Country", "F", "Left", "Added", "H"]):
    fig_h.text(x, 0.758, label, color=muted, ha="left" if x < 0.6 else "right", fontsize=13)
for j, (label, row_h) in enumerate(shift_u.iterrows()):
    y = 0.679 - j * 0.075
    fig_h.text(0.447, y, label, fontsize=14.1, color=ink)
    for x, key in zip([0.693, 0.787, 0.870, 0.967], ["Base_F", "Left", "Added", "High_F"]):
        fig_h.text(x, y, str(row_h[key]), ha="right", fontsize=14.1, color=ink,
                   weight="bold" if key == "High_F" else "normal")
fig_h.add_artist(Line2D([0.447, 0.968], [0.401, 0.401], color="#BCD2D1", transform=fig_h.transFigure))
fig_h.text(0.447, 0.330, "Mean distance to a mapped line", color=ink, weight="bold", fontsize=15.5)
for j, (label, sites) in enumerate([("Original F", final), ("Alternative H", high_f)]):
    avg = sites.grid_km.mean()
    y = 0.253 - j * 0.078
    fig_h.text(0.447, y, label, fontsize=13.8, color=ink, va="center")
    fig_h.add_artist(Rectangle((0.608, y - 0.018), avg * 0.017, 0.036, facecolor=["#75918F", "#006A60"][j],
                               transform=fig_h.transFigure))
    fig_h.text(0.968, y, f"{avg:.2f} km", fontsize=13.8, color=ink, weight="bold", ha="right", va="center")
fig_h.text(0.025, 0.064, "Site markers fall inside each patch. Distances use patch medians. Boundaries (ONS, 2026a). Grid (OpenStreetMap contributors, 2026).",
           color=muted, fontsize=10.5)
fig_h.text(0.025, 0.024, "Contains data supplied by UK Centre for Ecology & Hydrology. Contains OS data © Crown copyright and database right 2026.",
           color=muted, fontsize=10.5)
save_map(fig_h, "Figure_E2_High_rate_changes.png")


# %% 81. Show where one project loses money and where the lists tie
v_rate = discount * 100
limit_v = fh_limits[fh_limits.rate_pct == v_rate].iloc[0]
plot_v = fh_curve[fh_curve.rate_pct == v_rate]
fig_v = plt.figure(figsize=(12, 5.45), facecolor="white")
ax_v = fig_v.add_axes([0.085, 0.235, 0.403, 0.56])
teal_v = "#006B61"
fig_v.text(0.025, 0.912, "A    H’s advantage over F", fontsize=18, color=ink, weight="bold")
fig_v.text(0.025, 0.839, "Extra NPV (£m) when only H’s eight additions pay more", fontsize=12.7, color=muted)
ax_v.plot(plot_v.charge / 1000, plot_v.H_minus_F_m, color=teal_v, lw=3.3)
ax_v.set(xlim=(15, 57), ylim=(-230, 1920), xticks=[20, 30, 40, 50], yticks=[0, 500, 1000, 1500])
ax_v.grid(axis="y", color="#DBE6E6", lw=0.9)
ax_v.axhline(0, color=ink, lw=1.15)
ax_v.set_axisbelow(True)
ax_v.tick_params(colors=muted, length=0, pad=6, labelsize=12)
ax_v.set_xlabel("Total charge (£ thousand per MW per year)", fontsize=12.8, labelpad=8, color=ink)
ax_v.spines[:].set_visible(False)
marks_v = [(limit_v.base_charge, f"Base   +£{limit_v.base_gap_m:,.0f}m", 8, -1, "left"),
           (limit_v.first_zero_charge, f"{limit_v.first_ID} breaks even", -8, 27, "left"),
           (limit_v.high_charge, f"High   +£{limit_v.high_gap_m:,.0f}m", -12, -5, "right"),
           (limit_v.tie_charge, "Tie", 0, 17, "center")]
for fee, label, dx, dy, ha in marks_v:
    delta = plot_v.loc[plot_v.charge == fee, "H_minus_F_m"].iloc[0]
    colour = accent if fee in (limit_v.first_zero_charge, limit_v.high_charge) else ink
    ax_v.scatter(fee / 1000, delta, s=112, color=colour, edgecolor="white", linewidth=1.6, zorder=4)
    ax_v.annotate(label, xy=(fee / 1000, delta), xytext=(dx, dy), textcoords="offset points",
                  fontsize=12.5, color=colour, weight="bold", va="center", ha=ha)


# %% 82. Count profitable sites under the same and different charges
fig_v.add_artist(Line2D([0.515, 0.515], [0.143, 0.957], transform=fig_v.transFigure, color="#C4D6D6"))
fig_v.text(0.542, 0.912, "B    Projects with positive NPV", fontsize=18, color=ink, weight="bold")
fig_v.text(0.542, 0.839, f"Each list holds 20 sites at a {v_rate:g}% discount rate", fontsize=12.7, color=muted)
for idx, (case, label) in enumerate([("Base", "Base charge"), ("H annual", "High charge on H’s eight additions"),
                                     ("Both annual", "High charge on each list’s eight distinct sites")]):
    part = fh_sum[(fh_sum.rate_pct == v_rate) & (fh_sum.case == case)].set_index("list")
    top = 0.743 - idx * 0.222
    fig_v.text(0.542, top, label, color=ink, weight="bold", fontsize=13.3)
    for j, rule in enumerate(["F", "H"]):
        y = top - 0.058 - j * 0.062
        count = int(part.loc[rule, "positive"])
        n = int(part.loc[rule, "sites"])
        colour = [muted, teal_v][j]
        fig_v.text(0.543, y, rule, weight="bold", va="center", color=colour, fontsize=13.5)
        for i in range(n):
            fig_v.add_artist(Rectangle((0.574 + 0.0163 * i, y - 0.016), 0.013, 0.032,
                             transform=fig_v.transFigure, facecolor=colour if i < count else "#E0E5E6"))
        fig_v.text(0.972, y, f"{count}/{n}", color=colour, weight="bold", va="center", ha="right", fontsize=13.2)

fig_v.text(0.025, 0.043, "Annual charges in 2024 pounds. The 12 shared sites stay at base cost. See Arup (2025, p. 40) and DESNZ (2026c, Annex A).",
           color=muted, fontsize=11.9)
save_map(fig_v, "Figure_E3_FH_network_charges.png")
