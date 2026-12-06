import pandas as pd
import pydeck as pdk
import streamlit as st

st.set_page_config(page_title="Nairobi Flood Hotspot Finder", layout="wide")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=EB+Garamond:wght@500&family=Public+Sans:wght@400;600&display=swap');
html, body, [class*="css"] { font-family: 'Public Sans', sans-serif; }
.stApp { background: #0F0F10; color: #F6F3EC; }
.block-container { padding-top: 2.5rem; max-width: 1400px; }
h1 { font-family: 'EB Garamond', serif !important; font-weight: 500 !important; font-size: 3.6rem !important; }
section[data-testid="stSidebar"] { background: #161617; }
.eyebrow { color: #C9A45C; letter-spacing: 4px; text-transform: uppercase; font-size: 0.8rem; font-weight: 600; }
.sub { color: #BDB9AD; max-width: 46rem; font-size: 1.05rem; margin-bottom: 1.5rem; }
.card { border-top: 2px solid #C9A45C; padding-top: 0.8rem; margin-bottom: 1rem; }
.card .n { font-size: 2.6rem; color: #C9A45C; line-height: 1.1; }
.card .l { color: #BDB9AD; font-size: 0.9rem; }
.chip { display: inline-block; width: 0.8rem; height: 0.8rem; margin-right: 0.4rem; }
.legend { color: #BDB9AD; font-size: 0.9rem; margin-top: 0.8rem; }
</style>
""", unsafe_allow_html=True)

COLOURS = {"Low": [75, 75, 82], "Medium": [201, 164, 92], "High": [246, 243, 236]}
HEX = {"Low": "#4B4B52", "Medium": "#C9A45C", "High": "#F6F3EC"}
ORDER = ["High", "Medium", "Low"]


@st.cache_data
def load():
    grid = pd.read_csv("grid_scored.csv")
    try:
        bld = pd.read_csv("buildings_at_risk.csv")
    except FileNotFoundError:
        bld = pd.DataFrame()
    return grid, bld


grid, bld = load()

st.markdown('<div class="eyebrow">Moringa School · Data Science Capstone</div>', unsafe_allow_html=True)
st.title("Nairobi Flood Hotspot Finder")
st.markdown('<div class="sub">Flood susceptibility for north and east Nairobi, learned from the UNOSAT flood '
            'map of 1 May 2024. It ranks places by susceptibility. It is not a forecast.</div>',
            unsafe_allow_html=True)

st.sidebar.header("Filters")
levels = st.sidebar.multiselect("Show levels", ORDER, default=ORDER)
min_score = st.sidebar.slider("Minimum score", 0.0, 1.0, 0.0, 0.05)
show_bld = st.sidebar.checkbox("Show UNOSAT affected structures", value=True)
st.sidebar.download_button("Download scored grid", grid.to_csv(index=False), "grid_scored.csv", "text/csv")

counts = grid["level"].value_counts().reindex(ORDER).fillna(0).astype(int)
cards = [(f"{level} points", f"{counts[level]:,}") for level in ORDER]
if len(bld):
    cards.append(("Structures on High points", f"{int((bld['level'] == 'High').sum()):,}"))
for col, (label, value) in zip(st.columns(len(cards)), cards):
    col.markdown(f'<div class="card"><div class="n">{value}</div><div class="l">{label}</div></div>',
                 unsafe_allow_html=True)

shown = grid[grid["level"].isin(levels) & (grid["score"] >= min_score)].copy()
shown["colour"] = shown["level"].map(COLOURS)
shown["score"] = shown["score"].round(2)
layers = [pdk.Layer("ScatterplotLayer", shown, get_position=["lon", "lat"], get_fill_color="colour",
                    get_radius=180, radius_min_pixels=2, radius_max_pixels=14, opacity=0.9, pickable=True)]

if show_bld and len(bld):
    pts = bld[bld["level"].isin(ORDER)].copy()
    pts["score"] = pts["score"].round(2)
    layers.append(pdk.Layer("ScatterplotLayer", pts, get_position=["lon", "lat"],
                            get_fill_color=[110, 170, 180], get_radius=60, radius_min_pixels=2,
                            radius_max_pixels=8, pickable=True))

view = pdk.ViewState(latitude=float(grid["lat"].mean()), longitude=float(grid["lon"].mean()), zoom=10.5)
tooltip = {"html": "<b>{level}</b> · score {score}",
           "style": {"backgroundColor": "#0F0F10", "color": "#F6F3EC", "border": "1px solid #C9A45C"}}
st.pydeck_chart(pdk.Deck(layers=layers, initial_view_state=view, tooltip=tooltip, map_style="dark"),
                use_container_width=True)

legend = "".join(f'<span class="chip" style="background:{HEX[level]}"></span>{level}&nbsp;&nbsp;&nbsp;'
                 for level in ORDER)
st.markdown(f'<div class="legend">{legend}<span class="chip" style="background:#6EAAB4"></span>'
            'UNOSAT affected structure</div>', unsafe_allow_html=True)

with st.expander("How to read this map"):
    st.write("Each point is a place on a 500 m grid. The score from 0 to 1 shows how much the place looks like "
             "the places that flooded on 1 May 2024. Low is below 0.33, Medium is 0.33 to 0.66 and High is "
             "above 0.66. A Low score does not mean a place is safe. Scores rank places and are not flood "
             "probabilities.")
