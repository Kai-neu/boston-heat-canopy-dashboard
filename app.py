import streamlit as st
import geopandas as gpd
import pandas as pd
import plotly.express as px
from streamlit.components.v1 import html
from pathlib import Path

st.set_page_config(page_title="Final Capstone Dashboard", page_icon="🌳", layout="wide", initial_sidebar_state="expanded")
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

[data-testid="stAlert"] [data-baseweb="notification"], [data-testid="stAlertContainer"] {background:#eaf4f1 !important;border:1px solid #cfe5dd !important;border-left:4px solid #20866b !important;border-radius:12px !important}
[data-testid="stAlert"] [data-baseweb="notification"][kind="warning"], [data-testid="stAlertContainer"][kind="warning"] {background:#fff6ec !important;border:1px solid #f6dcc3 !important;border-left:4px solid #e47d45 !important}
[data-testid="stAlert"] *, [data-testid="stAlertContainer"] * {color:#18243a !important}
[data-testid="stSelectbox"] label p {color:#18243a !important;font-weight:600;font-size:14px}
[data-testid="stSelectbox"] div[data-baseweb="select"]>div {background:#ffffff !important;border:1px solid #d5dde6 !important;border-radius:10px !important;min-height:46px}
[data-testid="stSelectbox"] div[data-baseweb="select"] * {color:#18243a !important}
</style>""", unsafe_allow_html=True)


# Single authoritative CSS override for interactive controls.
st.markdown("""<style>
/* Streamlit/BaseWeb select chevrons: target svg AND path, regardless of version. */
.stApp [data-testid="stSelectbox"] [data-baseweb="select"] svg,
.stApp [data-testid="stSelectbox"] [data-baseweb="select"] svg path,
.stApp [data-testid="stSelectbox"] [data-baseweb="select"] [data-baseweb="icon"] svg,
.stApp [data-testid="stSelectbox"] [data-baseweb="select"] [data-baseweb="icon"] svg path {
  color: #ffffff !important;
  fill: #ffffff !important;
  stroke: #ffffff !important;
  opacity: 1 !important;
}
/* Tabs: style the actual role=tab element and all nested text, including inactive. */
</style>""", unsafe_allow_html=True)


# High-contrast controls: injected before widgets are created.
st.markdown("""<style>
/* Inspector selectboxes: keep the dark field and make its arrow white. */
[data-testid="stMain"] [data-testid="stSelectbox"] [data-baseweb="select"] > div {
    background-color: #2b2926 !important;
}
[data-testid="stMain"] [data-testid="stSelectbox"] [data-baseweb="select"] > div,
[data-testid="stMain"] [data-testid="stSelectbox"] [data-baseweb="select"] > div *:not(svg):not(path) {
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
}
[data-testid="stMain"] [data-testid="stSelectbox"] [data-baseweb="select"] svg,
[data-testid="stMain"] [data-testid="stSelectbox"] [data-baseweb="select"] svg path,
[data-testid="stMain"] [data-testid="stSelectbox"] [data-baseweb="select"] [data-baseweb="icon"] {
    color: #ffffff !important;
    stroke: #ffffff !important;
    fill: #ffffff !important;
    opacity: 1 !important;
}
/* Canopy change tabs: both choices must remain legible. */
/* Screening filter: radio label and options, regardless of selected state. */
[data-testid="stMain"] [data-testid="stRadio"] label,
[data-testid="stMain"] [data-testid="stRadio"] label p,
[data-testid="stMain"] [data-testid="stRadio"] [role="radiogroup"] p,
[data-testid="stMain"] [data-testid="stRadio"] [role="radiogroup"] span {
    color: #26384a !important;
    -webkit-text-fill-color: #26384a !important;
    opacity: 1 !important;
}
[data-testid="stMain"] [data-testid="stRadio"] [role="radio"] {
    border-color: #526579 !important;
    opacity: 1 !important;
}
[data-testid="stMain"] [data-testid="stRadio"] [role="radio"][aria-checked="true"] {
    border-color: #20866b !important;
    background: #20866b !important;
}
</style>""", unsafe_allow_html=True)

# One consistent style for the header spacing and the two canopy tabs.
st.markdown("""<style>
/* The banner and first heading are adjacent Streamlit blocks on every page. */
.stApp .hero { margin: 0 !important; }
.stApp [data-testid="stElementContainer"]:has(.hero) { margin: 0 !important; }
.stApp [data-testid="stElementContainer"]:has(.page-first-heading) { margin: 0 !important; padding-top: 16px !important; }
.stApp .page-first-heading {
  margin: 0 0 8px !important; padding: 0 !important;
  color: #18243a !important; font-size: 2rem !important;
  line-height: 1.25 !important; font-weight: 700 !important;
  letter-spacing: -.025em !important;
}
/* Match the heading-to-green-note spacing on Heat Exposure and Canopy Change.
   Streamlit places the heading and st.info in separate vertical-block children.
   Apply the extra gap only on Overview, Screening, and Model Results. */
.stApp [data-testid="stVerticalBlock"] > [data-testid="stElementContainer"]:has(.page-first-heading.page-gap-match) {
  padding-bottom: 12px !important;
}

/* Use a selected tab's own underline, independent of BaseWeb's moving indicator. */
.stApp [data-testid="stTabs"] [data-baseweb="tab-list"] { position: relative !important; }
.stApp [data-testid="stTabs"] [role="tab"],
.stApp [data-testid="stTabs"] [data-baseweb="tab"] {
  position: relative !important; background: transparent !important;
  background-color: transparent !important; box-shadow: none !important;
  border: none !important; border-radius: 0 !important;
  color: #18243a !important; -webkit-text-fill-color: #18243a !important;
  font-weight: 700 !important; opacity: 1 !important;
}
.stApp [data-testid="stTabs"] [role="tab"] *,
.stApp [data-testid="stTabs"] [data-baseweb="tab"] * {
  color: #18243a !important; -webkit-text-fill-color: #18243a !important;
  font-weight: 700 !important; opacity: 1 !important;
  background: transparent !important;
}
/* Selected tabs can have aria-selected on the tab itself or an inner element. */
.stApp [data-testid="stTabs"] [role="tab"]::after,
.stApp [data-testid="stTabs"] [data-baseweb="tab"]::after {
  content: "" !important; position: absolute !important;
  left: 0 !important; right: 0 !important; bottom: -2px !important;
  height: 3px !important; background: transparent !important;
  z-index: 10 !important; pointer-events: none !important;
}
.stApp [data-testid="stTabs"] [role="tab"][aria-selected="true"]::after,
.stApp [data-testid="stTabs"] [data-baseweb="tab"][aria-selected="true"]::after,
.stApp [data-testid="stTabs"] [role="tab"]:has([aria-selected="true"])::after {
  background: #d34f59 !important;
}
.stApp [data-testid="stTabs"] [data-baseweb="tab-highlight"] {
  background-color: #d34f59 !important; height: 3px !important;
  opacity: 1 !important;
}
.stApp [data-testid="stTabs"] [data-baseweb="tab-border"] {
  background-color: #a3a3a3 !important;
}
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
df['neighborhood'] = df['hex_id'].map(dict(zip(neighborhood_lookup['hex_id'], neighborhood_lookup['neighborhood']))).fillna('Unknown neighborhood')
for c in ['Mean_p2_T_', 'canopy_pct_2019', 'canopy_pct_2024']:
    df[c] = pd.to_numeric(df[c], errors='coerce')
zero = df['heat_all_zero'].fillna(False).astype(bool)
df['heat_display'] = df['Mean_p2_T_'].where(~zero)
df['canopy_change_display'] = df['canopy_pct_2024'] - df['canopy_pct_2019']
valid_heat = df.dropna(subset=['heat_display']).copy()
valid_canopy = df.dropna(subset=['canopy_pct_2019', 'canopy_pct_2024']).copy()

@st.cache_data
def load_final_results():
    path = BASE / 'data' / 'processed' / 'hexagon_results.csv'
    if not path.exists():
        return None
    result = pd.read_csv(path)
    result['GRID_ID'] = result['GRID_ID'].astype(str)
    if result['GRID_ID'].duplicated().any():
        st.error('Duplicate GRID_ID values in final hexagon results.')
        st.stop()
    for col in ['flag_published_heat', 'flag_model_based', 'has_residents']:
        result[col] = result[col].astype(str).str.lower().eq('true')
    return result

@st.cache_data
def load_model_summary():
    path = BASE / 'data' / 'processed' / 'model_performance_summary.csv'
    return pd.read_csv(path) if path.exists() else None

final_results = load_final_results()
model_summary = load_model_summary()

# Primary screening uses 2024 canopy and the derived full-day July 2019 heat-index average.
# This simple quartile rule is distinct from the 11-scenario weighted sensitivity screen.
# The Part B output explicitly supplies both screening flags; never recompute them here.
if final_results is not None:
    final_results['ppt_priority_flag'] = final_results['flag_published_heat']

    flagged = final_results.loc[final_results['ppt_priority_flag']].copy()
    # Stop rather than show a misleading map if source data no longer reproduces the PPT.
    if not (
        len(flagged) == 93
        and round(flagged['estimated_population'].sum()) == 68849
        and int(flagged['estimated_population'].ge(50).sum()) == 63
        and round(flagged.loc[flagged['estimated_population'].ge(50), 'estimated_population'].sum()) == 68637
        and int((final_results['ppt_priority_flag'] & final_results['flag_model_based']).sum()) == 81
    ):
        st.error('The results file does not reproduce the expected screening counts. Please verify the source data.')
        st.stop()
else:
    flagged = None
if final_results is not None:
    final_ids = set(final_results['GRID_ID'])
    unmatched = final_ids.difference(set(df['hex_id']))
    if unmatched:
        st.error(f'{len(unmatched)} final result IDs are not in the geographic data.')
        st.stop()
    # The 682-row geographic lookup supplies the canonical neighborhood label.
    # Part B also has a 'neighborhood' column; merging both would create
    # neighborhood_x/neighborhood_y and break every Folium map tooltip.
    analysis_results = final_results.drop(columns=['neighborhood'], errors='ignore')
    df = df.merge(analysis_results.rename(columns={'GRID_ID': 'hex_id'}),
                  on='hex_id', how='left', validate='one_to_one')
    df['in_final_sample'] = df['hex_id'].isin(final_ids)
else:
    df['in_final_sample'] = False


st.sidebar.markdown('## Final Capstone Dashboard')
st.sidebar.caption('Spatial Decision Support')
PAGES = ['Overview', 'Heat Exposure', 'Canopy Change', 'Screening & Decision Support', 'Model Results']
page = st.sidebar.radio('Navigation', PAGES)
st.sidebar.divider()
st.sidebar.caption('NORTHEASTERN UNIVERSITY / ALY6980')
st.sidebar.caption('Group 1 · December 2026')
st.sidebar.caption('Andre Shirevani Harandi, Abhijit Bajrang More, Kai-Hsiang Lin, and Sayuja Appasaheb Kute')

st.markdown('<div class="hero"><div class="eyebrow">NORTHEASTERN UNIVERSITY / ALY6980</div><h1>Urban Heat Exposure and Tree Canopy in Boston</h1><p>A Spatial Decision-Support Framework for Urban Forestry Planning</p></div>', unsafe_allow_html=True)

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
        tooltip_fields = ['neighborhood','hex_id','heat_display']
        tooltip_aliases = ['Neighborhood','Hexagon ID','Modeled Afternoon Temperature (°F)']
        column = 'heat_display'
    else:
        data = data.copy()
        vals = pd.to_numeric(data['canopy_change_display'],errors='coerce')
        extent = max(abs(float(vals.min())),abs(float(vals.max())),0.01)
        vmin, vmax = -extent, extent
        palette = ['#bc5b56','#f4d7d2','#f5f5f5','#c5e3d3','#238460']
        legend = 'Canopy Change 2019–2024 (percentage points)'
        tooltip_fields = ['neighborhood','hex_id','canopy_pct_2019','canopy_pct_2024','canopy_change_display']
        tooltip_aliases = ['Neighborhood','Hexagon ID','Canopy 2019 (%)','Canopy 2024 (%)','Change (pp)']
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
        data[['neighborhood', 'hex_id', 'canopy_pct_2019', 'canopy_pct_2024', 'geometry']].to_json(),
        style_function=lambda f: {'fillColor':'#238460', 'color':'#ffffff',
                                  'weight':0.55, 'fillOpacity':0.7},
        tooltip=folium.GeoJsonTooltip(
            fields=['neighborhood','hex_id','canopy_pct_2019','canopy_pct_2024'],
            aliases=['Neighborhood','Hexagon ID','Canopy 2019 (%)','Canopy 2024 (%)'],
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


# Match the left map caption's exact Streamlit height without showing text.
st.markdown("""<style>
.st-key-heat_chart_caption_spacer [data-testid="stCaptionContainer"],
.st-key-canopy_chart_caption_spacer [data-testid="stCaptionContainer"] {visibility: hidden;}
</style>""", unsafe_allow_html=True)

def section(title, caption=None):
    st.subheader(title)
    if caption:
        st.caption(caption)

def fmt(v, suffix='', digits=2):
    return 'N/A' if pd.isna(v) else f'{v:,.{digits}f}{suffix}'

# Render the first section heading directly after the hero on every page.
# In particular, Heat Exposure and Canopy Change previously injected a CSS
# block between the hero and heading, creating a visibly larger gap.
FIRST_SECTION_HEADINGS = {
    'Overview': 'Why This Matters for Boston',
    'Heat Exposure': 'Heat and Canopy Patterns · Heat Exposure',
    'Canopy Change': 'Persistent Canopy Loss &amp; Tree Canopy Change',
    'Screening & Decision Support': 'How Priority Areas Are Identified',
    'Model Results': 'The Model Explains the Pattern; Priorities Come From the Published Data',
}
st.markdown(f'<h2 class="page-first-heading{" page-gap-match" if page in ("Overview", "Screening & Decision Support", "Model Results") else ""}">{FIRST_SECTION_HEADINGS[page]}</h2>', unsafe_allow_html=True)

if page == 'Overview':
    st.info('A spatial decision-support framework for urban forestry planning in Boston. Priority areas are candidates for further assessment, not confirmed planting locations.')
    a,b,c,d = st.columns(4)
    a.metric('Matched Hexagons', '682')
    b.metric('Valid Heat Screening', '645')
    c.metric('Missing Heat Records', '37')
    d.metric('Published-Data Priority Areas', '93')
    st.caption('Each geographic hexagon represents 25 hectares.')
    left,right = st.columns([1.7,1],gap='large')
    with left:
        section('Geographic Coverage','Interactive location lookup using the original 682 matched hexagons.')
        html(make_overview_map(),height=510,scrolling=False)
    with right:
        section('Research Snapshot')
        # Match the caption row under the left-hand map title.
        st.markdown('<div style="height:27px" aria-hidden="true"></div>', unsafe_allow_html=True)
        st.markdown('**2019 heat** — Modeled temperature and heat index estimates.')
        st.markdown('**2019 land cover** — Tree canopy coverage and land-cover characteristics.')
        st.markdown('**Historical canopy change** — 2014–2019 and 2019–2024 assessment periods.')
        st.markdown('**Decision support** — Published heat and canopy conditions guide the primary screening; model results explain spatial patterns.')
        st.info('Nine hexagons have discrepancies exceeding 10 percentage points in reported 2019 canopy coverage between assessments. These maps support further assessment, not direct planting decisions.')
    st.subheader('Key Research Findings')
    p,q,r=st.columns(3)
    p.metric('Persistent Canopy Loss', '108 of 682')
    q.metric('Estimated Residents in Flagged Areas', '68,849')
    r.metric('Flagged Areas with ≥50 Residents', '63')
    

elif page == "Heat Exposure":

    import html as _h

    st.markdown("""<style>
    [data-testid="stSelectbox"] label p {color:#18243a !important;font-weight:600;font-size:14px}
    [data-testid="stSelectbox"] div[data-baseweb="select"]>div {background:#ffffff !important;border:1px solid #d5dde6 !important;border-radius:10px !important;min-height:46px;box-shadow:0 1px 3px rgba(18,36,59,.05)}
    [data-testid="stSelectbox"] div[data-baseweb="select"]>div:hover {border-color:#e47d45 !important}
    [data-testid="stSelectbox"] div[data-baseweb="select"]>div:focus-within {border-color:#e47d45 !important;box-shadow:0 0 0 3px rgba(228,125,69,.18) !important}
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

    st.info("Modeled afternoon temperatures reveal geographic heat patterns across Boston, not direct site measurements.")

    heat_vals = valid_heat["heat_display"]
    heat_mean = heat_vals.mean()

    with st.container(key="citywide_heat_metrics"):
        a, b, c, d = st.columns(4)
        a.metric("Geographic Hexagons", f"{len(df):,}")
        b.metric("Nonzero Heat Records", f"{len(valid_heat):,}")
        c.metric("All-Zero Heat Records", f"{int(zero.sum()):,}")
        d.metric("Mean Modeled Heat", fmt(heat_mean, " °F"))

    st.info("The citywide mean summarizes the 645 hexagons with valid heat records; 37 all-zero records are excluded from temperature statistics and rankings.")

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


    left, right = st.columns([1.5, 1], gap="large")
    with left:
        section("Spatial Heat Map", "Hover over a hexagon to inspect its attributes.")
        inspected_map('heat', st.session_state.get('heat_select',
            valid_heat.loc[valid_heat['heat_display'].idxmax(),'hex_id']), 540)
    with right:
        section("Temperature Distribution")
        with st.container(key="heat_chart_caption_spacer"):
            st.caption("Hover over a hexagon to inspect its attributes.")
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

    st.markdown('<style>\n.cmp-wrap table.cmp {table-layout:fixed !important;width:100% !important}\n.cmp-wrap table.cmp td.rk,.cmp-wrap table.cmp td.bar {width:auto !important}\n.cmp-wrap table.cmp td.hex {font-weight:600;white-space:nowrap}\n.cmp-wrap table.cmp th,.cmp-wrap table.cmp td {box-sizing:border-box}\n.cmp-wrap table.cmp td.id {overflow-wrap:anywhere}\n.cmp-wrap table.cmp td.bar .bar-track {min-width:0}\n</style>', unsafe_allow_html=True)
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
            f'<td class="hex">{_h.escape(str(row["hex_id"]))}</td>'
            f'<td class="bar"><div class="bar-track">'
            f'<div class="bar-fill" style="width:{width:.1f}%"></div>'
            f'<span class="bar-val">{t:.2f}°F</span></div></td></tr>'
        )

    st.markdown(
        '<div class="cmp-wrap"><table class="cmp cmp-heat">'
        '<colgroup><col style="width:5%"><col style="width:28%"><col style="width:12%"><col style="width:55%"></colgroup><thead><tr>'
        '<th>#</th><th>Neighborhood</th><th>Hexagon ID</th><th>Modeled Temperature</th>'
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
    div[data-baseweb="popover"] ul {background:#ffffff !important;border-radius:10px}
    div[data-baseweb="popover"] li {color:#18243a !important;background:#ffffff !important}
    div[data-baseweb="popover"] li:hover, div[data-baseweb="popover"] li[aria-selected="true"] {background:#e8f3ef !important}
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

    st.info("Comparing tree canopy coverage in 2019 and 2024 reveals where vegetation has increased or decreased, helping identify areas that warrant closer investigation.")

    chg = valid_canopy["canopy_change_display"]
    chg_mean = chg.mean()

    with st.container(key="citywide_canopy_metrics"):
        a, b, c, d = st.columns(4)
        a.metric("Hexagons with Both Years", f"{len(valid_canopy):,}")
        b.metric("Mean 2019 Coverage", fmt(valid_canopy["canopy_pct_2019"].mean(), "%"))
        c.metric("Mean 2024 Coverage", fmt(valid_canopy["canopy_pct_2024"].mean(), "%"))
        d.metric("Mean Change", fmt(chg_mean, " pp"))

    st.info("Coverage and change are summarized as unweighted averages across hexagons. They describe local patterns and should not be interpreted as Boston-wide area-weighted canopy coverage.")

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


    left, right = st.columns([1.5, 1], gap="large")
    with left:
        section("Canopy Change Map", "Hover over a hexagon to inspect its attributes.")
        inspected_map('canopy', st.session_state.get('canopy_select',
            valid_canopy.loc[valid_canopy['canopy_change_display'].idxmax(),'hex_id']), 540)
    with right:
        section("Change Distribution")
        with st.container(key="canopy_chart_caption_spacer"):
            st.caption("Hover over a hexagon to inspect its attributes.")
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
                f'<td class="hex">{_h.escape(str(row["hex_id"]))}</td>'
                f'<td class="num">{row["canopy_pct_2019"]:.2f}%</td>'
                f'<td class="num">{row["canopy_pct_2024"]:.2f}%</td>'
                f'<td class="bar"><div class="bar-track">'
                f'<div class="bar-fill bar-{kind}" style="width:{width:.1f}%"></div>'
                f'<span class="bar-val">{val:+.2f} pp</span></div></td></tr>'
            )
        st.markdown(
            '<div class="cmp-wrap"><table class="cmp cmp-canopy">'
            '<colgroup><col style="width:5%"><col style="width:26%"><col style="width:12%"><col style="width:11%"><col style="width:11%"><col style="width:35%"></colgroup><thead><tr>'
            '<th>#</th><th>Neighborhood</th><th>Hexagon ID</th><th class="r">2019</th><th class="r">2024</th>'
            '<th>Change</th></tr></thead>'
            f'<tbody>{body}</tbody></table></div>',
            unsafe_allow_html=True
        )

    st.markdown('<style>\n.cmp-wrap table.cmp {table-layout:fixed !important;width:100% !important}\n.cmp-wrap table.cmp td.rk,.cmp-wrap table.cmp td.bar {width:auto !important}\n.cmp-wrap table.cmp td.hex {font-weight:600;white-space:nowrap}\n.cmp-wrap table.cmp th,.cmp-wrap table.cmp td {box-sizing:border-box}\n.cmp-wrap table.cmp td.id {overflow-wrap:anywhere}\n.cmp-wrap table.cmp td.bar .bar-track {min-width:0}\n</style>', unsafe_allow_html=True)
    section("Top 10 Canopy Changes", "Descriptive ranking only; not a screening priority list.")
    tab1, tab2 = st.tabs(["Largest Increases", "Largest Decreases"])
    with tab1:
        inc = valid_canopy[valid_canopy["canopy_change_display"] > 0].nlargest(10, "canopy_change_display")
        canopy_table(inc, "up")
    with tab2:
        dec = valid_canopy[valid_canopy["canopy_change_display"] < 0].nsmallest(10, "canopy_change_display")
        canopy_table(dec, "down")

    st.caption("The team-reported +151 acres is not calculated from these percentage-point values.")

elif page == 'Screening & Decision Support':
    import folium
    from branca.element import Element

    st.info('Screening rule: lowest quarter for 2024 canopy and highest quarter for full-day July 2019 heat. Flagged areas require further assessment; they are not confirmed planting sites.')
    a,b,c,d=st.columns(4)
    a.metric('Areas Analyzed', '617')
    b.metric('Priority Flagged Areas', '93')
    c.metric('Estimated Flagged Residents', '68,849')
    d.metric('Flagged Areas with ≥50 Residents', '63')
    st.caption('645 have valid heat; 28 small or water-dominated areas excluded.')

    if flagged is None:
        st.warning('The hexagon results file is required to display the interactive priority map.')
    else:
        flagged_ids=set(flagged['GRID_ID'].astype(str))
        geography=df[['hex_id','neighborhood','geometry']].copy()
        geography['ppt_priority_flag']=geography['hex_id'].isin(flagged_ids)
        geography['assessment_status']=geography['ppt_priority_flag'].map({True: 'Yes', False: 'No'})
        # Selected row stays identified by original ID even though labels show Neighborhood.
        l,r=st.columns([1.55,1],gap='large')
        with r:
            section('Explore Priority Areas')
            mode=st.radio('Show', ['All areas','Flagged only'], horizontal=True, key='ppt_screen_filter')
            options=sorted(flagged_ids) if mode=='Flagged only' else sorted(geography['hex_id'].tolist())
            selected=st.selectbox('Select Neighborhood · Hexagon ID', options, format_func=location_format, key='ppt_priority_inspect')
            selected_flagged=selected in flagged_ids
            st.markdown('**'+location_format(selected)+'**')
            if selected_flagged:
                st.success('Flagged for further assessment')
            else:
                st.info('Not in the high-heat / low-canopy priority list')
            # Show values using standard Streamlit elements; avoid rendering
            # exception/debug objects inside the details panel.
            if final_results is not None:
                record = final_results.loc[final_results['GRID_ID'].astype(str).eq(str(selected))]
            else:
                record = pd.DataFrame()
            if not record.empty:
                area_record = record.iloc[0]
                canopy_value = fmt(pd.to_numeric(area_record.get('can_p'), errors='coerce'), '%')
                heat_value = fmt(pd.to_numeric(area_record.get('Mean_HeatIndex_AllDayAvg'), errors='coerce'), ' °F')
                population_value = pd.to_numeric(area_record.get('estimated_population'), errors='coerce')
                population_label = 'N/A' if pd.isna(population_value) else f'{population_value:,.0f}'
                st.markdown('**Area-level indicators**')
                st.write(f'**Canopy Coverage (2024):** {canopy_value}')
                st.write(f'**Heat Index (July 2019, full-day average):** {heat_value}')
                st.write(f'**Estimated Residents:** {population_label}')
                st.caption('Flagged areas use a simple quartile screen, separate from the weighted score on slide 11.')
            else:
                st.caption('No area-level CSV record is available for this hexagon; no values have been inferred.')
        with l:
            section('High-Heat / Low-Canopy Priority Map','93 flagged areas shown in green; selected area highlighted in yellow with a red outline.')
            geo=geography.to_crs(epsg=4326)
            bounds=geo.total_bounds
            m=folium.Map(location=[(bounds[1]+bounds[3])/2,(bounds[0]+bounds[2])/2],tiles=None,zoom_start=11,control_scale=True)
            folium.GeoJson(
                geo[['neighborhood','hex_id','ppt_priority_flag','assessment_status','geometry']].to_json(),
                style_function=lambda f:{'fillColor':'#20866b' if f['properties']['ppt_priority_flag'] else '#dce5e9',
                                         'color':'#ffffff','weight':0.7,'fillOpacity':0.85},
                tooltip=folium.GeoJsonTooltip(fields=['neighborhood','hex_id','assessment_status'], aliases=['Neighborhood','Hexagon ID','Flagged for assessment'],sticky=True)
            ).add_to(m)
            chosen_poly=geo.loc[geo['hex_id'].eq(selected)]
            if not chosen_poly.empty:
                folium.GeoJson(chosen_poly[['geometry']].to_json(),style_function=lambda f:{'fillColor':'#ffe45c','color':'#d21f35','weight':4,'fillOpacity':0.92},tooltip=location_format(selected)).add_to(m)
            m.fit_bounds([[bounds[1],bounds[0]],[bounds[3],bounds[2]]])
            html(folium_html(m),height=490,scrolling=False)
        section('Flagged Neighborhoods and Residents')
        st.write('Six flagged areas contain approximately 23,600 residents (34% of the flagged total): two in the North End, two in Chinatown, one in South Boston and one in East Boston. About two-thirds of flagged residents live in South Boston, East Boston, the North End, Chinatown and Downtown.')
        p,q,z=st.columns(3)
        p.metric('Residents in 63 Higher-Population Areas','68,637')
        q.metric('Areas Also Flagged by Model Screen','81 of 93')
        z.metric('Flagged Areas with <1 Resident','19')
        st.caption('Population values are modeled estimates, not official census counts for individual hexagons.')
        with st.expander('View all 93 flagged areas'):
            table=flagged[['GRID_ID','can_p','Mean_HeatIndex_AllDayAvg','estimated_population']].copy()
            table['Neighborhood']=table['GRID_ID'].map(lambda x: location_format(x).rsplit(' · ',1)[0])
            table=table.rename(columns={'GRID_ID':'Hexagon ID','can_p':'Canopy (%)','Mean_HeatIndex_AllDayAvg':'Heat Index (July 2019, full-day average, °F)','estimated_population':'Estimated Residents'})
            table=table[['Neighborhood','Hexagon ID','Canopy (%)','Heat Index (July 2019, full-day average, °F)','Estimated Residents']]
            st.dataframe(table,hide_index=True,use_container_width=True)

    st.subheader('Where Should Boston Focus First? · Screening Stability')
    x,y,z=st.columns(3)
    x.metric('Weighting Scenarios','11')
    y.metric('Strongest Signals','13')
    z.metric('Never Flagged under Tested Weightings','528 of 645')
    st.write('Allston contains 6 of the 13 strongest signals. East Boston, South Boston, Mattapan and Dorchester contain possible priorities under some weighting choices. These are separate sensitivity-test results, not additional published-data flagged areas.')
    

elif page == 'Model Results':
    if final_results is None or model_summary is None:
        st.warning('Final hexagon results and model performance CSV files are required.')
    else:
        import plotly.graph_objects as go
        res = with_location(final_results, 'GRID_ID')
        observed = pd.to_numeric(res['Mean_HeatIndex_AllDayAvg'], errors='coerce')
        predicted = pd.to_numeric(res['predicted_heat'], errors='coerce')
        ok = observed.notna() & predicted.notna()
        st.info('The model helps explain spatial heat patterns. Priority areas are identified from published heat and canopy values.')
        a, b, c = st.columns(3)
        a.metric('2024 Land Cover · Explained Variation', '63%')
        b.metric('2019 Canopy · Explained Variation', '65%')
        c.metric('Spatial Validation Regions', '5')
        st.caption('These percentages describe model fit to the analyzed data.')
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
            section('Spatial Cross-Validation by Model', 'Five geographic regions were held out in turn. These are team-reported cross-validation scores, not the primary priority screening.')
            perf = model_summary.sort_values('mean_held_out_R2', ascending=True)
            fig = px.bar(perf, x='mean_held_out_R2', y='model', orientation='h',
                         color_discrete_sequence=['#e47d45'], text='mean_held_out_R2',
                         labels={'mean_held_out_R2':'Prediction Score (R²)', 'model':''})
            fig.update_traces(texttemplate='%{text:.3f}', textposition='inside')
            fig.update_layout(margin=dict(l=10,r=20,t=20,b=35), yaxis=dict(automargin=True))
            st.plotly_chart(chart_style(fig, 390), use_container_width=True)
        section('Model Performance Comparison', 'Model diagnostics and five-region spatial validation results.')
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
        st.subheader('Spatial Modeling and Validation')
        st.write('Across five held-out geographic regions, none of the four models outperformed the simple regional-average benchmark on average. The regional-average benchmark was outperformed in two regions, matched in one, and was better in two.')
        st.write('After accounting for neighboring areas, the estimated canopy effect fell to about one-third of its earlier size; the apparent effects of bare soil and buildings disappeared. These associations do not establish causal cooling.')
        st.info('The priority list uses published heat and canopy data. All flagged areas require field verification before planting decisions.')

st.divider()
st.caption('Interactive map values are descriptive. Priority areas are candidates for further field assessment.')


