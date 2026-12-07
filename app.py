import streamlit as st
import geopandas as gpd
import pandas as pd
import plotly.express as px
from streamlit.components.v1 import html
from pathlib import Path

st.set_page_config(page_title="Boston Heat & Tree Canopy", page_icon="🌳", layout="wide", initial_sidebar_state="expanded")
st.markdown('\n<style>\n/* Keep map tooltip text readable */\n.leaflet-tooltip,\n.leaflet-tooltip *,\n.leaflet-popup-content,\n.leaflet-popup-content * {\n    font-size: 14px !important;\n    line-height: 1.5 !important;\n}\n\n/* Compact page spacing */\n.block-container {\n    padding-top: 1rem !important;\n    padding-bottom: 1rem !important;\n}\n\ndiv[data-testid="stVerticalBlock"] {\n    gap: 0.65rem;\n}\n</style>\n', unsafe_allow_html=True)

BASE = Path(__file__).resolve().parent

st.markdown("""<style>
:root {--ink:#18243a;--muted:#64748b;--green:#20866b;--line:#e6ebf0}
.stApp, [data-testid="stAppViewContainer"] {background:#f5f7fa;color:#18243a}
[data-testid="stSidebar"] {background:#14243b}
[data-testid="stSidebar"] * {color:#e9f0f7 !important}
[data-testid="stSidebar"] [role="radiogroup"] label {padding:8px 10px;border-radius:8px}
[data-testid="stSidebar"] [role="radiogroup"] label:hover {background:#253e5b}
.block-container {max-width:1450px;padding-top:1rem;padding-bottom:2rem}
h1,h2,h3 {color:#18243a !important;letter-spacing:-.025em}
[data-testid="stMetric"] {background:white;border:1px solid #e5eaf0;border-radius:13px;padding:18px 20px;box-shadow:0 3px 12px rgba(18,36,59,.04)}
[data-testid="stMetricLabel"] {color:#65758b}
[data-testid="stMetricValue"] {color:#17243a;font-weight:750}
[data-testid="stVerticalBlockBorderWrapper"]>div {border-color:#e6ebf0 !important}
[data-testid="stDataFrame"], [data-testid="stPlotlyChart"] {background:white;border-radius:12px}
.stButton>button {border-radius:9px}
.hero {background:linear-gradient(110deg,#14243b,#205b61);border-radius:14px;padding:15px 24px;color:#fff;margin-bottom:12px}
.hero .eyebrow {font-size:12px;letter-spacing:.16em;color:#b9e0d7;font-weight:700}
.hero h1 {color:white !important;margin:3px 0;font-size:27px}
.hero p {color:#e1ecef;margin:0}
.section-note {color:#617286;font-size:14px}
/* polish-global */
header[data-testid="stHeader"] {background:transparent !important;height:0 !important;min-height:0 !important}
[data-testid="stDecoration"] {display:none !important}

[data-testid="stTabs"] [data-baseweb="tab-list"] {gap:8px}
[data-testid="stTabs"] button[data-baseweb="tab"] {background:#ffffff;border:1px solid #d5dde6;border-radius:10px;padding:8px 20px;height:auto}
[data-testid="stTabs"] button[data-baseweb="tab"] p {color:#475569 !important;font-weight:600}
[data-testid="stTabs"] button[data-baseweb="tab"]:hover {border-color:#20866b;background:#f3f9f6}
[data-testid="stTabs"] button[data-baseweb="tab"][aria-selected="true"] {background:#e3f2ec;border-color:#20866b}
[data-testid="stTabs"] button[data-baseweb="tab"][aria-selected="true"] p {color:#14634f !important}
[data-testid="stTabs"] [data-baseweb="tab-highlight"] {background:#20866b !important;height:3px}
[data-testid="stTabs"] [data-baseweb="tab-border"] {background:#e3e9ef !important}
[data-testid="stAlert"] [data-baseweb="notification"], [data-testid="stAlertContainer"] {background:#eaf4f1 !important;border:1px solid #cfe5dd !important;border-left:4px solid #20866b !important;border-radius:12px !important}
[data-testid="stAlert"] [data-baseweb="notification"][kind="warning"], [data-testid="stAlertContainer"][kind="warning"] {background:#fff6ec !important;border:1px solid #f6dcc3 !important;border-left:4px solid #e47d45 !important}
[data-testid="stAlert"] *, [data-testid="stAlertContainer"] * {color:#18243a !important}
[data-testid="stSelectbox"] label p {color:#18243a !important;font-weight:600;font-size:14px}
[data-testid="stSelectbox"] div[data-baseweb="select"]>div {background:#ffffff !important;border:1px solid #d5dde6 !important;border-radius:10px !important;min-height:46px}
[data-testid="stSelectbox"] div[data-baseweb="select"] * {color:#18243a !important}
</style>""", unsafe_allow_html=True)

@st.cache_data
def load_data():
    return gpd.read_file(BASE / 'data' / 'processed' / 'dashboard_master.geojson')

df = load_data()


# --- Neighborhood display helpers ---
@st.cache_data
def load_neighborhood_lookup():
    path = BASE / "data" / "processed" / "hexagon_neighborhood_lookup.csv"
    if not path.exists():
        st.error("Missing neighborhood lookup: data/processed/hexagon_neighborhood_lookup.csv. Upload this CSV to your GitHub repository.")
        st.stop()
    lookup = pd.read_csv(path, dtype={"hex_id": str})

    required = {"hex_id", "neighborhood", "location_label"}
    if not required.issubset(lookup.columns):
        raise ValueError("Neighborhood lookup CSV is missing columns.")

    if lookup["hex_id"].duplicated().any():
        raise ValueError("Duplicate hex_id in Neighborhood lookup.")

    lookup["hex_id"] = lookup["hex_id"].astype(str).str.strip()
    lookup["neighborhood"] = lookup["neighborhood"].fillna("Unknown neighborhood").astype(str).str.strip()
    # Derive the label from the verified neighborhood column, not an unverified label.
    lookup["location_label"] = lookup["neighborhood"] + " · " + lookup["hex_id"]
    return lookup

neighborhood_lookup = load_neighborhood_lookup()

location_names = dict(
    zip(
        neighborhood_lookup["hex_id"],
        neighborhood_lookup["location_label"]
    )
)

def location_format(value):
    return location_names.get(str(value), str(value))

def with_location(data, id_col="hex_id"):
    output = data.copy()
    if id_col in output.columns:
        output["location_label"] = output[id_col].astype(str).map(location_format)
    return output

def add_location_labels(data):
    output = data.copy()
    if "hex_id" in output.columns:
        output["location_label"] = (
            output["hex_id"].astype(str).map(location_format)
        )
    return output

def display_location_table(data, **kwargs):
    output = add_location_labels(data)
    if "location_label" in output.columns:
        order = ["location_label"] + [
            c for c in output.columns if c != "location_label"
        ]
        output = output[order].rename(
            columns={"location_label": "Location"}
        )
    return st.dataframe(output, **kwargs)

# --- End Neighborhood display helpers ---

df['hex_id'] = df['hex_id'].astype(str)
df['location_label'] = df['hex_id'].map(location_format)
for c in ['Mean_p2_T_', 'canopy_pct_2019', 'canopy_pct_2024']:
    df[c] = pd.to_numeric(df[c], errors='coerce')
zero = df['heat_all_zero'].fillna(False).astype(bool)
df['heat_display'] = df['Mean_p2_T_'].where(~zero)
df['canopy_change_display'] = df['canopy_pct_2024'] - df['canopy_pct_2019']
valid_heat = df.dropna(subset=['heat_display']).copy()
valid_canopy = df.dropna(subset=['canopy_pct_2019', 'canopy_pct_2024']).copy()

@st.cache_data
def load_final_results():
    path = BASE / 'data' / 'processed' / 'hexagon_results_final.csv'
    if not path.exists():
        return None
    result = pd.read_csv(path)
    result['GRID_ID'] = result['GRID_ID'].astype(str)
    if result['GRID_ID'].duplicated().any():
        st.error('Duplicate GRID_ID values in final hexagon results.')
        st.stop()
    for col in ['low_canopy_high_heat_flag', 'has_residents']:
        result[col] = result[col].astype(str).str.lower().eq('true')
    return result

@st.cache_data
def load_model_summary():
    path = BASE / 'data' / 'processed' / 'model_performance_summary.csv'
    return pd.read_csv(path) if path.exists() else None

final_results = load_final_results()
model_summary = load_model_summary()
if final_results is not None:
    final_ids = set(final_results['GRID_ID'])
    unmatched = final_ids.difference(set(df['hex_id']))
    if unmatched:
        st.error(f'{len(unmatched)} final result IDs are not in the geographic data.')
        st.stop()
    df = df.merge(final_results.rename(columns={'GRID_ID': 'hex_id'}),
                  on='hex_id', how='left', validate='one_to_one')
    df['in_final_sample'] = df['hex_id'].isin(final_ids)
else:
    df['in_final_sample'] = False


st.sidebar.markdown('## 🌿 Boston Climate Lab')
st.sidebar.caption('Spatial Decision Support')
PAGES = ['Overview', 'Heat Exposure', 'Canopy Change', 'Area Comparison', 'Screening & Decision Support', 'Model Results']
page = st.sidebar.radio('Navigation', PAGES)
st.sidebar.divider()
st.sidebar.caption('Academic research prototype · Boston, MA')
st.sidebar.caption('2019 modeled heat · 2019–2024 canopy')

st.markdown('<div class="hero"><div class="eyebrow">URBAN ENVIRONMENT ANALYTICS</div><h1>Boston Urban Heat & Tree Canopy</h1><p>Interactive Spatial Decision Support Dashboard</p></div>', unsafe_allow_html=True)

def map_view(filename, height=610):
    p = BASE / filename
    if p.exists():
        html(p.read_text(encoding='utf-8'), height=height, scrolling=False)
    else:
        st.warning(f'Map unavailable: {filename}')



# All embedded Folium maps use their own document; parent CSS does not cross iframe boundaries.
def folium_html(m):
    from branca.element import Element
    m.get_root().header.add_child(Element("""<style>
    .leaflet-tooltip, .leaflet-tooltip *, .leaflet-popup-content,
    .leaflet-popup-content * {font-size:14px !important;line-height:1.5 !important;}
    </style>"""))
    return m.get_root().render()

@st.cache_data(show_spinner=False)
def make_inspection_map(kind, chosen):
    import folium
    from branca.colormap import LinearColormap
    from branca.element import Element
    data = df.to_crs(epsg=4326) if df.crs else df.copy()
    if kind == 'heat':
        data = data.copy()
        vals = pd.to_numeric(data['heat_display'],errors='coerce')
        nonzero = vals.dropna()
        vmin, vmax = float(nonzero.min()), float(nonzero.max())
        palette = ['#f7dfbf','#f1bd93','#e78e70','#d35c4c']
        legend = 'Modeled Afternoon Temperature (°F)'
        tooltip_fields = ['location_label','hex_id','heat_display']
        tooltip_aliases = ['Neighborhood · Hexagon ID','Hexagon ID','Modeled Afternoon Temperature (°F)']
        column = 'heat_display'
    else:
        data = data.copy()
        vals = pd.to_numeric(data['canopy_change_display'],errors='coerce')
        extent = max(abs(float(vals.min())),abs(float(vals.max())),0.01)
        vmin, vmax = -extent, extent
        palette = ['#bc5b56','#f4d7d2','#f5f5f5','#c5e3d3','#238460']
        legend = 'Canopy Change 2019–2024 (percentage points)'
        tooltip_fields = ['location_label','hex_id','canopy_pct_2019','canopy_pct_2024','canopy_change_display']
        tooltip_aliases = ['Neighborhood · Hexagon ID','Hexagon ID','Canopy 2019 (%)','Canopy 2024 (%)','Change (pp)']
        column = 'canopy_change_display'
    cmap = LinearColormap(palette,vmin=vmin,vmax=vmax,caption=legend)
    bounds=data.total_bounds
    center=[(bounds[1]+bounds[3])/2,(bounds[0]+bounds[2])/2]
    m=folium.Map(location=center,tiles=None,zoom_start=11,control_scale=True,prefer_canvas=True)
    def style(f):
        v=f['properties'].get(column)
        return {'fillColor':cmap(float(v)) if v is not None and pd.notna(v) else '#a8b0b9',
                'color':'#ffffff','weight':0.55,'fillOpacity':0.85}
    folium.GeoJson(data[tooltip_fields+['geometry']].to_json(),
        style_function=style,
        tooltip=folium.GeoJsonTooltip(fields=tooltip_fields,aliases=tooltip_aliases,localize=True,sticky=True)).add_to(m)
    selected=data.loc[data['hex_id'].eq(chosen)]
    if not selected.empty:
        folium.GeoJson(selected[['hex_id','geometry']].to_json(),
            style_function=lambda f:{'fillColor':'#ffe45c','color':'#d21f35','weight':4,'fillOpacity':0.8},
            tooltip=f'Selected: {location_format(chosen)}').add_to(m)
        # Keep the overall geographic context; selected polygon remains clearly outlined.
    m.fit_bounds([[bounds[1],bounds[0]],[bounds[3],bounds[2]]])
    cmap.add_to(m)
    return folium_html(m)

@st.cache_data(show_spinner=False)
def make_overview_map():
    import folium
    data = df.to_crs(epsg=4326) if df.crs else df.copy()
    bounds = data.total_bounds
    m = folium.Map(location=[(bounds[1]+bounds[3])/2, (bounds[0]+bounds[2])/2],
                   tiles=None, zoom_start=11, control_scale=True)
    folium.GeoJson(
        data[['location_label', 'hex_id', 'canopy_pct_2019', 'canopy_pct_2024', 'geometry']].to_json(),
        style_function=lambda f: {'fillColor':'#238460', 'color':'#ffffff',
                                  'weight':0.55, 'fillOpacity':0.7},
        tooltip=folium.GeoJsonTooltip(
            fields=['location_label','hex_id','canopy_pct_2019','canopy_pct_2024'],
            aliases=['Neighborhood · Hexagon ID','Hexagon ID','Canopy 2019 (%)','Canopy 2024 (%)'],
            localize=True, sticky=True)
    ).add_to(m)
    m.fit_bounds([[bounds[1],bounds[0]],[bounds[3],bounds[2]]])
    return folium_html(m)

def inspected_map(kind, chosen, height=540):
    html(make_inspection_map(kind,chosen),height=height,scrolling=False)

def chart_style(fig, height=350):

    fig.update_layout(
        template="plotly_white",
        height=height,
        autosize=True,

        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",

        font=dict(
            family="Arial, sans-serif",
            size=15,
            color="#18243A"
        ),

        margin=dict(
            l=65,
            r=30,
            t=45,
            b=65
        ),

        xaxis=dict(
            showticklabels=True,
            tickfont=dict(
                color="#18243A",
                size=14
            ),
            title_font=dict(
                color="#18243A",
                size=15
            ),
            showline=True,
            linecolor="#667085",
            ticks="outside",
            tickcolor="#667085",
            showgrid=False,
            zeroline=False
        ),

        yaxis=dict(
            showticklabels=True,
            tickfont=dict(
                color="#18243A",
                size=14
            ),
            title_font=dict(
                color="#18243A",
                size=15
            ),
            showgrid=True,
            gridcolor="#E5E7EB",
            zeroline=False
        ),

        legend=dict(
            font=dict(
                color="#18243A",
                size=13
            )
        ),

        legend_title_text=""
    )

    return fig

def section(title, caption=None):
    st.subheader(title)
    if caption:
        st.caption(caption)

def fmt(v, suffix='', digits=2):
    return 'N/A' if pd.isna(v) else f'{v:,.{digits}f}{suffix}'

if page == 'Overview':
    st.header('Project Overview')
    st.write('Explore modeled heat exposure, tree canopy coverage, and spatial variation across Boston hexagons.')
    a,b,c,d = st.columns(4)
    a.metric('Geographic Hexagons', f'{len(df):,}')
    b.metric('Final Analysis Sample', f'{len(final_results):,}' if final_results is not None else 'Pending')
    c.metric('Team-Reported Net Canopy', '+151 acres')
    d.metric('Priority-Flagged Hexagons', f"{int(final_results['low_canopy_high_heat_flag'].sum()):,}" if final_results is not None else 'Pending')
    st.caption('The final sample and priority counts come from the team CSV. +151 acres is team-reported and not independently recalculated. The complete geographic layer has 682 hexagons.')
    left,right = st.columns([1.7,1], gap='large')
    with left:
        section('Geographic Coverage', 'Interactive hexagon map; hover over a hexagon to inspect attributes.')
        overview_map = make_overview_map()
        html(overview_map, height=560, scrolling=False)
    with right:
        section('Research Snapshot')
        st.markdown('**Heat Exposure**  \n2019 modeled afternoon temperature across geographic hexagons.')
        st.markdown('**Tree Canopy**  \n2019 and 2024 canopy coverage (Can_A / Total_A × 100), used for exploratory comparisons.')
        st.markdown('**Decision Support**  \nTeam-provided priority flags and model outputs are now integrated for the final sample.')
        st.info('Modeled heat values are not direct thermometer readings. Changes in canopy alone do not establish causal cooling.')
    section('Explore the Analysis')
    x,y,z = st.columns(3)
    x.markdown('**🌡️ Heat Exposure**  \nMap, distribution, hottest hexagons, and search.')
    y.markdown('**🌳 Canopy Change**  \nCoverage comparison, distribution, and change ranking.')
    z.markdown('**⚖️ Area Comparison**  \nCompare two selected hexagons side by side.')

elif page == "Heat Exposure":

    import html as _h

    st.markdown("""<style>
    [data-testid="stSelectbox"] label p {color:#18243a !important;font-weight:600;font-size:14px}
    [data-testid="stSelectbox"] div[data-baseweb="select"]>div {background:#ffffff !important;border:1px solid #d5dde6 !important;border-radius:10px !important;min-height:46px;box-shadow:0 1px 3px rgba(18,36,59,.05)}
    [data-testid="stSelectbox"] div[data-baseweb="select"]>div:hover {border-color:#e47d45 !important}
    [data-testid="stSelectbox"] div[data-baseweb="select"]>div:focus-within {border-color:#e47d45 !important;box-shadow:0 0 0 3px rgba(228,125,69,.18) !important}
    [data-testid="stSelectbox"] div[data-baseweb="select"] * {color:#18243a !important}
    [data-testid="stSelectbox"] svg {fill:#64748b !important}
    div[data-baseweb="popover"] ul {background:#ffffff !important;border-radius:10px}
    div[data-baseweb="popover"] li {color:#18243a !important;background:#ffffff !important}
    div[data-baseweb="popover"] li:hover, div[data-baseweb="popover"] li[aria-selected="true"] {background:#fdf0e8 !important}
    .heat-card {background:#fff;border:1px solid #e3e9ef;border-radius:14px;padding:16px 18px;box-shadow:0 3px 14px rgba(18,36,59,.05)}
    .cmp-wrap {background:#fff;border:1px solid #e3e9ef;border-radius:14px;overflow:hidden;box-shadow:0 3px 14px rgba(18,36,59,.05);margin:6px 0 10px}
    table.cmp {width:100%;border-collapse:collapse;font-size:15px}
    table.cmp thead th {background:linear-gradient(110deg,#14243b,#205b61);color:#fff;text-align:left;padding:12px 18px;font-weight:650}
    table.cmp tbody td {padding:11px 18px;color:#18243a;border-top:1px solid #edf1f5;font-variant-numeric:tabular-nums}
    table.cmp tbody tr:nth-child(even) {background:#f8fafc}
    table.cmp tbody tr:hover {background:#fdf6f0}
    table.cmp td.rk {width:56px;color:#64748b;font-weight:700}
    table.cmp td.id {font-weight:600}
    table.cmp td.bar {width:48%}
    .bar-track {display:flex;align-items:center;gap:10px}
    .bar-fill {height:10px;border-radius:6px;background:linear-gradient(90deg,#f2b27f,#d9582b)}
    .bar-val {font-weight:700;min-width:70px;text-align:right;color:#18243a}
    </style>""", unsafe_allow_html=True)

    st.header("Heat Exposure")

    heat_vals = valid_heat["heat_display"]
    heat_mean = heat_vals.mean()

    a, b, c, d = st.columns(4)
    a.metric("Geographic Hexagons", f"{len(df):,}")
    b.metric("Nonzero Heat Records", f"{len(valid_heat):,}")
    c.metric("All-Zero Heat Records", f"{int(zero.sum()):,}")
    d.metric("Mean Modeled Heat", fmt(heat_mean, " °F"))

    left, right = st.columns([1.5, 1], gap="large")
    with left:
        section("Spatial Heat Map", "Hover over a hexagon to inspect its attributes.")
        inspected_map('heat', st.session_state.get('heat_select',
            valid_heat.loc[valid_heat['heat_display'].idxmax(),'hex_id']), 540)
    with right:
        section("Temperature Distribution", "Dashed line marks the mean.")
        fig = px.histogram(
            valid_heat, x="heat_display", nbins=28,
            color_discrete_sequence=["#e47d45"],
            labels={"heat_display": "Modeled Temperature (°F)"}
        )
        fig.update_traces(marker_line_color="#ffffff", marker_line_width=1)
        fig.add_vline(
            x=heat_mean, line_dash="dash", line_color="#18243A", line_width=1.5,
            annotation_text=f"Mean {heat_mean:.1f}°F",
            annotation_position="top right",
            annotation_font=dict(color="#18243A", size=12)
        )
        fig.update_layout(yaxis_title="Hexagons", bargap=0.04)
        st.plotly_chart(chart_style(fig, 470), use_container_width=True)

    st.divider()

    section("Inspect a Hexagon")
    ids = sorted(df["hex_id"].unique())
    hottest = valid_heat.loc[valid_heat["heat_display"].idxmax(), "hex_id"]
    selected = st.selectbox(
        "Neighborhood · Hexagon ID", ids,
        format_func=location_format,
        index=ids.index(hottest) if hottest in ids else 0,
        key="heat_select"
    )
    r = df.loc[df["hex_id"].eq(selected)].iloc[0]

    if pd.isna(r["heat_display"]):
        st.warning("No valid heat value for this hexagon (all-zero record or missing field).")
    else:
        v = float(r["heat_display"])
        pct = (heat_vals < v).mean() * 100
        rank = int((heat_vals > v).sum()) + 1
        m1, m2, m3 = st.columns(3)
        m1.metric("Modeled Afternoon Temperature", fmt(v, " °F"))
        m2.metric("Difference from Mean", f"{v - heat_mean:+.2f} °F",
                  delta=f"{'above' if v >= heat_mean else 'below'} average",
                  delta_color="inverse")
        m3.metric("Heat Rank", f"#{rank} of {len(heat_vals):,}",
                  delta=f"hotter than {pct:.0f}% of hexagons", delta_color="off")

    section("Top 10 Modeled Temperatures", "Descriptive ranking only; not a screening priority list.")
    top = valid_heat.nlargest(10, "heat_display")[["hex_id", "heat_display"]].reset_index(drop=True)
    lo = float(valid_heat["heat_display"].min())
    hi = float(top["heat_display"].max())
    span = max(hi - lo, 1e-9)

    rows_html = ""
    for i, row in top.iterrows():
        t = float(row["heat_display"])
        width = 25 + 75 * (t - lo) / span
        rows_html += (
            f'<tr><td class="rk">{i + 1}</td>'
            f'<td class="id">{_h.escape(location_format(row["hex_id"]).rsplit(" · ", 1)[0])}</td>'
            f'<td class="bar"><div class="bar-track">'
            f'<div class="bar-fill" style="width:{width:.1f}%"></div>'
            f'<span class="bar-val">{t:.2f}°F</span></div></td></tr>'
        )

    st.markdown(
        '<div class="cmp-wrap"><table class="cmp"><thead><tr>'
        '<th>#</th><th>Neighborhood</th><th>Modeled Temperature</th>'
        f'</tr></thead><tbody>{rows_html}</tbody></table></div>',
        unsafe_allow_html=True
    )
    st.caption('Descriptive geographic data: original 2019 modeled afternoon temperature, not the final all-day heat-index outcome. Counts and rankings use valid original heat records, not the 617-model sample.')

elif page == "Canopy Change":

    import html as _h

    st.markdown("""<style>
    [data-testid="stSelectbox"] label p {color:#18243a !important;font-weight:600;font-size:14px}
    [data-testid="stSelectbox"] div[data-baseweb="select"]>div {background:#ffffff !important;border:1px solid #d5dde6 !important;border-radius:10px !important;min-height:46px;box-shadow:0 1px 3px rgba(18,36,59,.05)}
    [data-testid="stSelectbox"] div[data-baseweb="select"]>div:hover {border-color:#20866b !important}
    [data-testid="stSelectbox"] div[data-baseweb="select"]>div:focus-within {border-color:#20866b !important;box-shadow:0 0 0 3px rgba(32,134,107,.15) !important}
    [data-testid="stSelectbox"] div[data-baseweb="select"] * {color:#18243a !important}
    [data-testid="stSelectbox"] svg {fill:#64748b !important}
    div[data-baseweb="popover"] ul {background:#ffffff !important;border-radius:10px}
    div[data-baseweb="popover"] li {color:#18243a !important;background:#ffffff !important}
    div[data-baseweb="popover"] li:hover, div[data-baseweb="popover"] li[aria-selected="true"] {background:#e8f3ef !important}
    [data-testid="stTabs"] button p {color:#18243a;font-weight:600}
    .cmp-wrap {background:#fff;border:1px solid #e3e9ef;border-radius:14px;overflow:hidden;box-shadow:0 3px 14px rgba(18,36,59,.05);margin:6px 0 10px}
    table.cmp {width:100%;border-collapse:collapse;font-size:15px}
    table.cmp thead th {background:linear-gradient(110deg,#14243b,#205b61);color:#fff;text-align:left;padding:12px 18px;font-weight:650}
    table.cmp thead th.r {text-align:right}
    table.cmp tbody td {padding:11px 18px;color:#18243a;border-top:1px solid #edf1f5;font-variant-numeric:tabular-nums}
    table.cmp tbody tr:nth-child(even) {background:#f8fafc}
    table.cmp tbody tr:hover {background:#eef6f3}
    table.cmp td.rk {width:50px;color:#64748b;font-weight:700}
    table.cmp td.id {font-weight:600}
    table.cmp td.num {text-align:right;color:#475569}
    table.cmp td.bar {width:34%}
    .bar-track {display:flex;align-items:center;gap:10px}
    .bar-fill {height:10px;border-radius:6px}
    .bar-up {background:linear-gradient(90deg,#9fd3bd,#1f8a6b)}
    .bar-down {background:linear-gradient(90deg,#f2b27f,#d9582b)}
    .bar-val {font-weight:700;min-width:78px;text-align:right;color:#18243a}
    </style>""", unsafe_allow_html=True)

    st.header("Tree Canopy Change · 2019–2024")
    st.caption("Exploratory percentage-point comparison using Can_A / Total_A × 100 for both years. The values are descriptive, not causal effects.")

    chg = valid_canopy["canopy_change_display"]
    chg_mean = chg.mean()

    a, b, c, d = st.columns(4)
    a.metric("Hexagons with Both Years", f"{len(valid_canopy):,}")
    b.metric("Mean 2019 Coverage", fmt(valid_canopy["canopy_pct_2019"].mean(), "%"))
    c.metric("Mean 2024 Coverage", fmt(valid_canopy["canopy_pct_2024"].mean(), "%"))
    d.metric("Mean Change", fmt(chg_mean, " pp"))
    st.caption("These are unweighted hexagon averages, not Boston-wide area-weighted canopy coverage.")

    left, right = st.columns([1.5, 1], gap="large")
    with left:
        section("Canopy Change Map", "Hover over a hexagon to inspect its attributes.")
        inspected_map('canopy', st.session_state.get('canopy_select',
            valid_canopy.loc[valid_canopy['canopy_change_display'].idxmax(),'hex_id']), 540)
    with right:
        section("Change Distribution", "Solid line = no change; dashed line = mean.")
        fig = px.histogram(
            valid_canopy, x="canopy_change_display", nbins=30,
            color_discrete_sequence=["#24866a"],
            labels={"canopy_change_display": "Canopy Change (pp)"}
        )
        fig.update_traces(marker_line_color="#ffffff", marker_line_width=1)
        fig.add_vline(x=0, line_color="#94a3b8", line_width=1.5)
        fig.add_vline(
            x=chg_mean, line_dash="dash", line_color="#18243A", line_width=1.5,
            annotation_text=f"Mean {chg_mean:+.2f} pp",
            annotation_position="top right",
            annotation_font=dict(color="#18243A", size=12)
        )
        fig.update_layout(yaxis_title="Hexagons", bargap=0.04)
        st.plotly_chart(chart_style(fig, 470), use_container_width=True)

    st.divider()

    section("Inspect a Hexagon")
    ids = sorted(df["hex_id"].unique())
    best = valid_canopy.loc[valid_canopy["canopy_change_display"].idxmax(), "hex_id"]
    selected = st.selectbox(
        "Neighborhood · Hexagon ID", ids,
        format_func=location_format,
        index=ids.index(best) if best in ids else 0,
        key="canopy_select"
    )
    r = df.loc[df["hex_id"].eq(selected)].iloc[0]

    if pd.isna(r["canopy_pct_2019"]) or pd.isna(r["canopy_pct_2024"]):
        st.warning("Canopy values are missing for this hexagon.")
    else:
        v = float(r["canopy_change_display"])
        rank = int((chg > v).sum()) + 1
        pct = (chg < v).mean() * 100
        m1, m2, m3 = st.columns(3)
        m1.metric("Canopy 2019", fmt(r["canopy_pct_2019"], "%"))
        m2.metric("Canopy 2024", fmt(r["canopy_pct_2024"], "%"), delta=f"{v:+.2f} pp")
        m3.metric("Change Rank", f"#{rank} of {len(chg):,}",
                  delta=f"greater gain than {pct:.0f}% of hexagons", delta_color="off")

    def canopy_table(rows, kind):
        if rows.empty:
            st.info("No hexagons in this category.")
            return
        peak = max(float(rows["canopy_change_display"].abs().max()), 1e-9)
        body = ""
        for i, (_, row) in enumerate(rows.iterrows(), start=1):
            val = float(row["canopy_change_display"])
            width = 20 + 80 * abs(val) / peak
            body += (
                f'<tr><td class="rk">{i}</td>'
                f'<td class="id">{_h.escape(location_format(row["hex_id"]).rsplit(" · ", 1)[0])}</td>'
                f'<td class="num">{row["canopy_pct_2019"]:.2f}%</td>'
                f'<td class="num">{row["canopy_pct_2024"]:.2f}%</td>'
                f'<td class="bar"><div class="bar-track">'
                f'<div class="bar-fill bar-{kind}" style="width:{width:.1f}%"></div>'
                f'<span class="bar-val">{val:+.2f} pp</span></div></td></tr>'
            )
        st.markdown(
            '<div class="cmp-wrap"><table class="cmp"><thead><tr>'
            '<th>#</th><th>Neighborhood</th><th class="r">2019</th><th class="r">2024</th>'
            '<th>Change</th></tr></thead>'
            f'<tbody>{body}</tbody></table></div>',
            unsafe_allow_html=True
        )

    section("Top 10 Canopy Changes", "Descriptive ranking only; not a screening priority list.")
    tab1, tab2 = st.tabs(["Largest Increases", "Largest Decreases"])
    with tab1:
        inc = valid_canopy[valid_canopy["canopy_change_display"] > 0].nlargest(10, "canopy_change_display")
        canopy_table(inc, "up")
    with tab2:
        dec = valid_canopy[valid_canopy["canopy_change_display"] < 0].nsmallest(10, "canopy_change_display")
        canopy_table(dec, "down")

    st.caption("The team-reported +151 acres is not calculated from these percentage-point values.")

elif page == "Area Comparison":

    import html as _h
    import plotly.graph_objects as go

    # ---- Styling for this page (selectbox + comparison table) ----
    st.markdown("""<style>
    [data-testid="stSelectbox"] label p {color:#18243a !important;font-weight:600;font-size:14px}
    [data-testid="stSelectbox"] div[data-baseweb="select"]>div {background:#ffffff !important;border:1px solid #d5dde6 !important;border-radius:10px !important;min-height:46px;box-shadow:0 1px 3px rgba(18,36,59,.05);transition:all .15s ease}
    [data-testid="stSelectbox"] div[data-baseweb="select"]>div:hover {border-color:#20866b !important}
    [data-testid="stSelectbox"] div[data-baseweb="select"]>div:focus-within {border-color:#20866b !important;box-shadow:0 0 0 3px rgba(32,134,107,.15) !important}
    [data-testid="stSelectbox"] div[data-baseweb="select"] * {color:#18243a !important}
    [data-testid="stSelectbox"] svg {fill:#64748b !important}
    div[data-baseweb="popover"] ul {background:#ffffff !important;border-radius:10px}
    div[data-baseweb="popover"] li {color:#18243a !important;background:#ffffff !important}
    div[data-baseweb="popover"] li:hover, div[data-baseweb="popover"] li[aria-selected="true"] {background:#e8f3ef !important}

    .cmp-wrap {background:#fff;border:1px solid #e3e9ef;border-radius:14px;overflow:hidden;box-shadow:0 3px 14px rgba(18,36,59,.05);margin:6px 0 10px}
    table.cmp {width:100%;border-collapse:collapse;font-size:15px}
    table.cmp thead th {background:linear-gradient(110deg,#14243b,#205b61);color:#fff;text-align:left;padding:13px 18px;font-weight:650;letter-spacing:.02em}
    table.cmp thead th:not(:first-child) {text-align:right}
    table.cmp tbody td {padding:13px 18px;color:#18243a;border-top:1px solid #edf1f5}
    table.cmp tbody td:first-child {color:#475569;font-weight:600}
    table.cmp tbody td:not(:first-child) {text-align:right;font-variant-numeric:tabular-nums;font-weight:600}
    table.cmp tbody tr:nth-child(even) {background:#f8fafc}
    table.cmp tbody tr:hover {background:#eef6f3}
    table.cmp .na {color:#94a3b8;font-weight:500}
    table.cmp .pos {color:#1b7a5f}
    table.cmp .neg {color:#c2410c}
    </style>""", unsafe_allow_html=True)

    st.header("Area Comparison")

    ids = sorted(df["hex_id"].dropna().astype(str).unique())

    if len(ids) < 2:
        st.warning("At least two hexagons are required.")
    else:
        col_a, col_b = st.columns(2)

        hex_a = col_a.selectbox(
            "Hexagon A", ids, index=0, key="compact_hex_a", format_func=location_format
        )
        hex_b = col_b.selectbox(
            "Hexagon B", ids, index=1, key="compact_hex_b", format_func=location_format
        )

        if hex_a == hex_b:
            st.warning("Select two different hexagons.")
        else:
            ra = df.loc[df["hex_id"].eq(hex_a)].iloc[0]
            rb = df.loc[df["hex_id"].eq(hex_b)].iloc[0]

            def fmt(value, suffix="", signed=False):
                v = pd.to_numeric(value, errors="coerce")
                if pd.isna(v):
                    return "N/A"
                return (
                    f"{v:+.2f}{suffix}"
                    if signed else f"{v:.2f}{suffix}"
                )

            # Compact metrics: all information in one table
            metrics = pd.DataFrame({
                "Metric": [
                    "Modeled Afternoon Heat",
                    "Canopy 2019",
                    "Canopy 2024",
                    "Canopy Change",
                    "Final Observed Heat Index",
                    "Final Predicted Heat Index",
                    "Estimated Population",
                    "Priority Flag"
                ],
                location_format(hex_a): [
                    fmt(ra["heat_display"], "°F"),
                    fmt(ra["canopy_pct_2019"], "%"),
                    fmt(ra["canopy_pct_2024"], "%"),
                    fmt(ra["canopy_change_display"], " pp", True),
                    fmt(ra.get("Mean_HeatIndex_AllDayAvg"), " °F"),
                    fmt(ra.get("predicted_heat"), " °F"),
                    fmt(ra.get("estimated_population"), "", False) if pd.notna(ra.get("estimated_population")) else "N/A",
                    ("Yes" if ra.get("low_canopy_high_heat_flag") == True else "No") if bool(ra.get("in_final_sample")) else "N/A"
                ],
                location_format(hex_b): [
                    fmt(rb["heat_display"], "°F"),
                    fmt(rb["canopy_pct_2019"], "%"),
                    fmt(rb["canopy_pct_2024"], "%"),
                    fmt(rb["canopy_change_display"], " pp", True),
                    fmt(rb.get("Mean_HeatIndex_AllDayAvg"), " °F"),
                    fmt(rb.get("predicted_heat"), " °F"),
                    fmt(rb.get("estimated_population"), "", False) if pd.notna(rb.get("estimated_population")) else "N/A",
                    ("Yes" if rb.get("low_canopy_high_heat_flag") == True else "No") if bool(rb.get("in_final_sample")) else "N/A"
                ]
            })

            def cell(v):
                v = str(v)
                if v == "N/A":
                    return '<span class="na">N/A</span>'
                cls = ""
                if v.endswith("pp"):
                    cls = "pos" if v.startswith("+") else ("neg" if v.startswith("-") else "")
                return f'<span class="{cls}">{_h.escape(v)}</span>'

            head = "".join(f"<th>{_h.escape(str(c))}</th>" for c in metrics.columns)
            body = "".join(
                "<tr>" + f"<td>{_h.escape(str(r.iloc[0]))}</td>"
                + "".join(f"<td>{cell(x)}</td>" for x in r.iloc[1:]) + "</tr>"
                for _, r in metrics.iterrows()
            )
            st.markdown(
                f'<div class="cmp-wrap"><table class="cmp"><thead><tr>{head}</tr></thead>'
                f'<tbody>{body}</tbody></table></div>',
                unsafe_allow_html=True
            )

            # Small grouped bar chart
            st.markdown("#### Canopy Coverage Comparison")

            fig = go.Figure()

            for year, field, color in [
                ("2019", "canopy_pct_2019", "#A6CEBC"),
                ("2024", "canopy_pct_2024", "#278267")
            ]:
                vals = [
                    pd.to_numeric(ra[field], errors="coerce"),
                    pd.to_numeric(rb[field], errors="coerce")
                ]

                fig.add_bar(
                    name=year,
                    x=[location_format(hex_a), location_format(hex_b)],
                    y=vals,
                    marker_color=color,
                    text=[
                        f"{v:.2f}%" if pd.notna(v) else "N/A"
                        for v in vals
                    ],
                    textposition="outside"
                )

            values = [
                pd.to_numeric(row[field], errors="coerce")
                for row in [ra, rb]
                for field in [
                    "canopy_pct_2019",
                    "canopy_pct_2024"
                ]
            ]
            valid = [float(v) for v in values if pd.notna(v)]
            ymax = max(valid, default=0)

            fig.update_layout(
                template="plotly_white",
                barmode="group",
                height=230,
                margin=dict(l=40, r=15, t=35, b=25),
                paper_bgcolor="#FFFFFF",
                plot_bgcolor="#FFFFFF",
                font=dict(color="#18243A", size=12),
                legend=dict(
                    orientation="h",
                    x=1,
                    y=1.2,
                    xanchor="right",
                    title=None,
                    font=dict(color="#18243A", size=13)
                ),
                xaxis=dict(
                    title=None,
                    tickfont=dict(color="#18243A")
                ),
                yaxis=dict(
                    title=dict(text="Coverage (%)", font=dict(color="#18243A", size=13)),
                    tickfont=dict(color="#18243A"),
                    range=[0, max(ymax * 1.3, 0.1)],
                    gridcolor="#E8EDF2"
                )
            )

            fig.update_traces(
                marker_line_width=0,
                textfont=dict(color="#18243A", size=12),
                cliponaxis=False
            )

            st.plotly_chart(
                fig,
                use_container_width=True,
                config={"displayModeBar": False}
            )

            st.caption(
                "2019 afternoon temperature is a different measure from the final all-day heat index. "
                "Final predictions and flags apply only to matched final-sample hexagons. "
                "2019–2024 canopy comparisons use Can_A / Total_A × 100 for both years."
            )
elif page == 'Screening & Decision Support':
    st.header('Screening & Decision Support')
    if final_results is None:
        st.warning('Missing data/processed/hexagon_results_final.csv')
    else:
        import folium
        from branca.colormap import LinearColormap
        screen = df[df['in_final_sample']].copy()
        flagged = screen['low_canopy_high_heat_flag'].fillna(False).astype(bool)
        residents = screen['has_residents'].fillna(False).astype(bool)
        a, b, c, d = st.columns(4)
        a.metric('Final Sample', f'{len(screen):,}')
        b.metric('Priority Flagged', f'{int(flagged.sum()):,}')
        c.metric('Flagged with Residents', f'{int((flagged & residents).sum()):,}')
        d.metric('Not Flagged', f'{int((~flagged).sum()):,}')
        st.caption('Priority flag is supplied by the team; it is not a three-level stability or sensitivity classification.')

        left, right = st.columns([1.55, 1], gap='large')
        with right:
            section('Filter Hexagons')
            choice = st.selectbox('Priority category', ['All final hexagons', 'Flagged', 'Not flagged'], key='screen_filter')
            resident_only = st.checkbox('With residents only', value=False)
            # Filter data based on the selected priority category
            filtered = screen.copy()

            if choice == 'Flagged':
                filtered = filtered[
                    filtered['low_canopy_high_heat_flag'].fillna(False).astype(bool)
                ]
            elif choice == 'Not flagged':
                filtered = filtered[
                    ~filtered['low_canopy_high_heat_flag'].fillna(False).astype(bool)
                ]

            if resident_only:
                filtered = filtered[
                    filtered['has_residents'].fillna(False).astype(bool)
                ]

            st.metric('Matching Hexagons', f'{len(filtered):,}')

            # Only IDs from the filtered data appear in the dropdown
            ids = sorted(filtered['hex_id'].astype(str).unique().tolist())

            # Reset selection when either filter changes
            filter_key = f"{choice}_{resident_only}"

            if st.session_state.get('previous_screen_filter') != filter_key:
                st.session_state['previous_screen_filter'] = filter_key
                st.session_state.pop('screen_selected_hex', None)

            chosen = st.selectbox(
                'Inspect Neighborhood · Hexagon ID',
                options=ids,
                format_func=location_format,
                index=0 if ids else None,
                key='screen_selected_hex',
                placeholder='Select an area'
            )

            if chosen:
                r = filtered.loc[filtered['hex_id'].eq(chosen)].iloc[0]
                st.markdown(f'**{location_format(chosen)} · {"Priority flagged" if r["low_canopy_high_heat_flag"] else "Not flagged"}**')
                x, y = st.columns(2)
                x.metric('Observed Heat Index', fmt(r['Mean_HeatIndex_AllDayAvg'], ' °F'))
                y.metric('Predicted Heat Index', fmt(r['predicted_heat'], ' °F'))
                x.metric('Team Canopy', fmt(r['can_p'], '%'))
                y.metric('Estimated Population', fmt(r['estimated_population'], '', 0))
                st.caption('Population is an estimate. A priority flag is a screening result, not a confirmed intervention site.')
        with left:
            section('Priority Screening Map', 'Green = flagged; light gray = not flagged. Non-sample hexagons are not included.')
            map_data = filtered if not filtered.empty else screen.iloc[0:0]
            if map_data.empty:
                st.info('No hexagons match the selected filters.')
            else:
                map_gdf = map_data.to_crs(epsg=4326) if map_data.crs else map_data
                center = map_gdf.geometry.unary_union.centroid
                m = folium.Map(location=[center.y, center.x], zoom_start=11, tiles=None, control_scale=True)
                folium.GeoJson(
                    map_gdf[['location_label', 'hex_id', 'low_canopy_high_heat_flag', 'can_p', 'Mean_HeatIndex_AllDayAvg', 'estimated_population', 'geometry']].to_json(),
                    style_function=lambda f: {'fillColor': '#21846b' if f['properties']['low_canopy_high_heat_flag'] else '#cbd5e1',
                                              'color': '#ffffff', 'weight': 0.5, 'fillOpacity': 0.78},
                    tooltip=folium.GeoJsonTooltip(
                        fields=['location_label', 'hex_id', 'low_canopy_high_heat_flag', 'can_p', 'Mean_HeatIndex_AllDayAvg', 'estimated_population'],
                        aliases=['Neighborhood · Hexagon ID', 'Hexagon ID', 'Priority flag', 'Canopy (%)', 'Observed heat index (°F)', 'Estimated population'],
                        localize=True, sticky=True
                    )
                ).add_to(m)

                # HEXAGON_SELECTION_HIGHLIGHT
                if chosen is not None:
                    selected_area = map_gdf[
                        map_gdf['hex_id'].astype(str).eq(str(chosen))
                    ]
                    if not selected_area.empty:
                        folium.GeoJson(
                            selected_area[['hex_id', 'geometry']].to_json(),
                            style_function=lambda feature: {
                                'fillColor': '#ffe45c',
                                'color': '#e63946',
                                'weight': 5,
                                'fillOpacity': 0.95
                            },
                            tooltip=f'Selected: {location_format(chosen)}'
                        ).add_to(m)

                bounds = map_gdf.total_bounds
                m.fit_bounds([[bounds[1], bounds[0]], [bounds[3], bounds[2]]])
                html(folium_html(m), height=445, scrolling=False)
        section('Flagged Hexagons · Explore and Export')
        ranked = filtered.sort_values(['low_canopy_high_heat_flag', 'Mean_HeatIndex_AllDayAvg'], ascending=[False, False])
        shown = ranked[['location_label', 'hex_id', 'low_canopy_high_heat_flag', 'can_p', 'Mean_HeatIndex_AllDayAvg', 'predicted_heat', 'estimated_population', 'has_residents']].rename(columns={
            'location_label':'Neighborhood · Hexagon ID', 'hex_id':'Hexagon ID', 'low_canopy_high_heat_flag':'Priority Flag', 'can_p':'Canopy (%)',
            'Mean_HeatIndex_AllDayAvg':'Modeled Heat Index (°F)', 'predicted_heat':'Predicted Heat Level (°F)',
            'estimated_population':'Estimated Population', 'has_residents':'Has Residents'})
        # Clean presentation: keep underlying data and CSV unchanged.
        from html import escape as html_escape
        visible = shown.copy()
        visible['Neighborhood · Hexagon ID'] = (
            visible['Neighborhood · Hexagon ID'].astype(str).str.rsplit(' · ', n=1).str[0]
        )
        visible = visible.rename(columns={'Neighborhood · Hexagon ID': 'Neighborhood'})
        visible['Priority Flag'] = visible['Priority Flag'].map({True: '● Flagged', False: 'Not flagged'})
        visible['Has Residents'] = visible['Has Residents'].map({True: 'Yes', False: 'No'})
        for column in ['Canopy (%)', 'Modeled Heat Index (°F)', 'Predicted Heat Level (°F)']:
            visible[column] = pd.to_numeric(visible[column], errors='coerce').map(
                lambda v: f'{v:,.2f}' if pd.notna(v) else '—')
        visible['Estimated Population'] = pd.to_numeric(visible['Estimated Population'], errors='coerce').map(
            lambda v: f'{v:,.0f}' if pd.notna(v) else '—')
        st.markdown('''<style>
        .clean-table-wrap {background:white;border:1px solid #dce5eb;border-radius:13px;
            overflow:auto;box-shadow:0 3px 14px rgba(20,36,59,.05);max-height:365px}
        .clean-table {width:100%;border-collapse:collapse;font-size:13px;color:#17243a}
        .clean-table th {background:#eaf2f0;color:#203f47;text-align:left;font-weight:700;
            padding:11px 12px;position:sticky;top:0;white-space:nowrap}
        .clean-table td {padding:10px 12px;border-top:1px solid #e8edf1;white-space:nowrap}
        .clean-table tbody tr:nth-child(even) {background:#f7f9fb}
        .clean-table tbody tr:hover {background:#eaf5f1}
        .clean-table .status-yes {color:#16725a;font-weight:700}
        .clean-table .status-no {color:#64748b}
        </style>''', unsafe_allow_html=True)
        headers = ''.join(f'<th>{html_escape(str(c))}</th>' for c in visible.columns)
        body_rows = []
        for row in visible.itertuples(index=False, name=None):
            cells = []
            for col_name, val in zip(visible.columns, row):
                value = html_escape(str(val))
                cls = ('status-yes' if val == '● Flagged' else 'status-no') if col_name == 'Priority Flag' else ''
                cells.append(f'<td class="{cls}">{value}</td>')
            body_rows.append('<tr>' + ''.join(cells) + '</tr>')
        st.markdown('<div class="clean-table-wrap"><table class="clean-table"><thead><tr>'
                    + headers + '</tr></thead><tbody>' + ''.join(body_rows)
                    + '</tbody></table></div>', unsafe_allow_html=True)
        with st.expander('Interactive data table · sort and inspect exact values'):
            st.dataframe(visible, hide_index=True, use_container_width=True, height=290)
        st.download_button('Download filtered results (CSV)', shown.to_csv(index=False).encode('utf-8'),
                           file_name='screening_filtered.csv', mime='text/csv')
        st.caption('Sorted by priority flag and observed heat index for exploration only. The CSV does not provide an official ranking score or weight-sensitivity categories.')

elif page == 'Model Results':
    st.header('Heat Prediction Results')
    if final_results is None or model_summary is None:
        st.warning('Final hexagon results and model performance CSV files are required.')
    else:
        import plotly.graph_objects as go
        res = with_location(final_results, 'GRID_ID')
        observed = pd.to_numeric(res['Mean_HeatIndex_AllDayAvg'], errors='coerce')
        predicted = pd.to_numeric(res['predicted_heat'], errors='coerce')
        ok = observed.notna() & predicted.notna()
        a, b, c, d = st.columns(4)
        a.metric('Areas Analyzed', f'{int(ok.sum()):,}')
        b.metric('Average Modeled Heat Index', fmt(observed[ok].mean(), ' °F'))
        c.metric('Average Predicted Heat Level', fmt(predicted[ok].mean(), ' °F'))
        d.metric('Average Prediction Difference', fmt((observed[ok]-predicted[ok]).abs().mean(), ' °F'))
        st.caption('The average prediction difference describes the matched final-sample areas only. It does not tell us how accurate predictions will be in new places.')
        st.warning('Predictions may be less reliable in East Boston, according to the research team. Please use extra care when interpreting results for this area.')
        left, right = st.columns([1.3, 1], gap='large')
        with left:
            section('Modeled vs. Predicted Heat Index', 'Each dot represents one final-sample area. Dots closer to the dashed line indicate a closer prediction.')
            plot = px.scatter(res.loc[ok], x='Mean_HeatIndex_AllDayAvg', y='predicted_heat',
                              hover_name='location_label', hover_data={'GRID_ID': True}, color_discrete_sequence=['#20866b'], opacity=.68,
                              labels={'Mean_HeatIndex_AllDayAvg':'Modeled Heat Index (°F)', 'predicted_heat':'Predicted Heat Level (°F)'})
            lower = float(min(observed[ok].min(), predicted[ok].min()))
            upper = float(max(observed[ok].max(), predicted[ok].max()))
            plot.add_trace(go.Scatter(x=[lower, upper], y=[lower, upper], mode='lines',
                                      line=dict(color='#e47d45', dash='dash'), name='Perfect match', hoverinfo='skip'))
            st.plotly_chart(chart_style(plot, 390), use_container_width=True)
        with right:
            section('How Well Do Models Predict New Data?', 'Higher scores are better; negative held-out R² indicates weaker performance than a mean-only baseline.')
            perf = model_summary.sort_values('mean_held_out_R2', ascending=True)
            fig = px.bar(perf, x='mean_held_out_R2', y='model', orientation='h',
                         color_discrete_sequence=['#e47d45'], text='mean_held_out_R2',
                         labels={'mean_held_out_R2':'Prediction Score (R²)', 'model':''})
            fig.update_traces(texttemplate='%{text:.3f}', textposition='inside')
            fig.update_layout(margin=dict(l=10,r=20,t=20,b=35), yaxis=dict(automargin=True))
            st.plotly_chart(chart_style(fig, 390), use_container_width=True)
        section('How the Prediction Methods Compare', 'These scores come directly from the team’s model results; they have not been changed.')
        display_perf = model_summary.rename(columns={'model':'Model', 'in_sample_R2':'Fit to Original Data (R²)',
            'residual_morans_i':'Geographic Error Pattern (Moran’s I)', 'mean_held_out_R2':'New-Data Prediction Score (R²)'})
        # White, readable model diagnostics. Values are sourced directly from team CSV.
        from html import escape as html_escape
        diagnostics = display_perf.copy()
        headers = ''.join(f'<th>{html_escape(str(c))}</th>' for c in diagnostics.columns)
        rows = []
        for vals in diagnostics.itertuples(index=False, name=None):
            cells = []
            for col, val in zip(diagnostics.columns, vals):
                if pd.isna(val):
                    label = '—'
                elif isinstance(val, (int, float)) or hasattr(val, 'item') and isinstance(val.item(), (int, float)):
                    label = f'{float(val):.4f}'.rstrip('0').rstrip('.')
                else:
                    label = str(val)
                cls = 'model-name' if col == 'Model' else ('negative-score' if col == 'New-Data Prediction Score (R²)' and pd.notna(val) and float(val) < 0 else '')
                cells.append(f'<td class="{cls}">{html_escape(label)}</td>')
            rows.append('<tr>' + ''.join(cells) + '</tr>')
        st.markdown('''<style>
        .diagnostics-wrap {background:#fff;border:1px solid #dce5eb;border-radius:13px;
            overflow-x:auto;box-shadow:0 3px 14px rgba(20,36,59,.05)}
        .diagnostics-table {width:100%;border-collapse:collapse;color:#18243a;font-size:14px}
        .diagnostics-table th {background:#eaf2f0;color:#203f47;text-align:left;padding:13px 15px;white-space:nowrap}
        .diagnostics-table td {padding:13px 15px;border-top:1px solid #e8edf1}
        .diagnostics-table tbody tr:nth-child(even) {background:#f7f9fb}
        .diagnostics-table .model-name {font-weight:700}
        .diagnostics-table .negative-score {color:#b84c2e;font-weight:750}
        </style>''', unsafe_allow_html=True)
        st.markdown('<div class="diagnostics-wrap"><table class="diagnostics-table"><thead><tr>'
                    + headers + '</tr></thead><tbody>' + ''.join(rows)
                    + '</tbody></table></div>', unsafe_allow_html=True)
        xgb = model_summary.loc[model_summary['model'].astype(str).str.contains('xgboost',case=False,na=False)]
        if not xgb.empty:
            x = xgb.iloc[0]
            st.info(f"Important finding: XGBoost fit to the original data (R² = {float(x['in_sample_R2']):.3f}) versus held-out prediction (R² = {float(x['mean_held_out_R2']):.3f}). Strong in-sample fit does not guarantee reliable predictions elsewhere.")
        st.caption('How to read the table: Fit to Original Data shows how closely a method matched the data used to build it. Geographic Error Pattern indicates whether prediction errors cluster geographically (values nearer zero generally mean less clustering). New-Data Prediction Score shows performance on separate test data; negative scores indicate worse performance than a simple average-based prediction. A dash means the team did not provide that result. The final CSV does not identify which individual model produced its area-level predictions.')

st.divider()
st.caption('Academic research prototype · Final screening/model outputs: team CSV files. Original 2019 temperature and exploratory 2019–2024 canopy comparisons are separate indicators. East Boston model reliability is lower.')
