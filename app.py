import pandas as pd
import pydeck as pdk
import streamlit as st

st.set_page_config(page_title="Nairobi Flood Hotspot Finder", layout="wide")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;700&family=Inter:wght@400;600&display=swap');
html, body, [class*="css"] { font-family: 'Inter', sans-serif; }
.stApp { background: linear-gradient(180deg, #04101A 0%, #0A2236 100%); color: #E6F1FA; }
.block-container { padding-top: 2rem; max-width: 1500px; }
section[data-testid="stSidebar"] { background: #06182A; border-right: 1px solid #12324D; }
.hero { padding: 1.5rem 1.8rem; border-radius: 18px; border: 1px solid #1B4A72; margin-bottom: 1.2rem;
        background: linear-gradient(120deg, #0E3A5F 0%, #0A2740 60%, #08192B 100%); }
.tag { color: #7CC3D0; letter-spacing: 3px; text-transform: uppercase; font-size: 0.75rem; font-weight: 600; }
.title { font-family: 'Space Grotesk', sans-serif; font-size: 2.8rem; font-weight: 700; line-height: 1.1; margin: 0.3rem 0; }
.sub { color: #A9C4DA; max-width: 48rem; }
.card { background: rgba(58,134,191,0.12); border: 1px solid #1F4D75; border-radius: 14px; padding: 0.9rem 1.1rem; }
.card .n { font-family: 'Space Grotesk', sans-serif; font-size: 2.3rem; font-weight: 700; color: #7DB8E8; }
.card .l { color: #A9C4DA; font-size: 0.9rem; }
.panel { background: #0B2236; border: 1px solid #1F4D75; border-radius: 14px; padding: 1rem 1.2rem; }
.panel h3 { font-family: 'Space Grotesk', sans-serif; margin: 0 0 0.6rem 0; }
.kv { display: flex; justify-content: space-between; border-bottom: 1px solid #12324D; padding: 0.4rem 0; color: #A9C4DA; }
.kv b { color: #E6F1FA; }
.chip { display: inline-block; width: 0.8rem; height: 0.8rem; border-radius: 50%; margin-right: 0.4rem; }
.legend { color: #A9C4DA; font-size: 0.9rem; margin-top: 0.8rem; }
</style>
""", unsafe_allow_html=True)

ACCENT = "#3A86BF"
COLOURS = {"Low": [34, 66, 98], "Medium": [58, 134, 191], "High": [226, 244, 255]}
HEX = {"Low": "#224262", "Medium": "#3A86BF", "High": "#E2F4FF"}
ORDER = ["High", "Medium", "Low"]
MEANING = {
    "High": "Looks very much like places that flooded on 1 May 2024.",
    "Medium": "Shares some features with places that flooded on 1 May 2024.",
    "Low": "Looks unlike the places that flooded. This does not mean it is safe.",
}


@st.cache_data
def load():
    grid = pd.read_csv("grid_scored.csv")
    try:
        bld = pd.read_csv("buildings_at_risk.csv")
    except FileNotFoundError:
        bld = pd.DataFrame()
    return grid, bld


def fmt(value, spec="", unit=""):
    try:
        return f"{float(value):{spec}}{unit}"
    except (TypeError, ValueError):
        return "n/a"


def kv(pairs):
    return "".join(f'<div class="kv"><span>{k}</span><b>{v}</b></div>' for k, v in pairs)


grid, bld = load()

st.markdown(
    '<div class="hero"><div class="tag">Moringa School · Data Science Capstone</div>'
    '<div class="title">Nairobi Flood Hotspot Finder</div>'
    '<div class="sub">Flood susceptibility for north and east Nairobi, learned from the UNOSAT flood map '
    'of 1 May 2024. It ranks places by susceptibility. It is not a forecast.</div></div>',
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
st.write("")

tab_map, tab_data = st.tabs(["Map", "Data"])

with tab_map:
    left, right = st.columns([3, 1.25])

    shown = grid[grid["level"].isin(levels) & (grid["score"] >= min_score)].copy()
    shown["colour"] = shown["level"].map(COLOURS)
    shown["score"] = shown["score"].round(3)
    layers = [pdk.Layer("ScatterplotLayer", shown, id="grid", get_position=["lon", "lat"],
                        get_fill_color="colour", get_radius=180, radius_min_pixels=3,
                        radius_max_pixels=16, opacity=0.9, pickable=True)]

    if show_bld and len(bld):
        cols_b = ["structure_id", "lon", "lat", "nearest_point_id", "distance_m", "score", "level"]
        pts = bld[bld["level"].isin(ORDER)][cols_b].copy()
        pts["score"] = pts["score"].round(3)
        layers.append(pdk.Layer("ScatterplotLayer", pts, id="structures", get_position=["lon", "lat"],
                                get_fill_color=[124, 195, 208], get_radius=60, radius_min_pixels=3,
                                radius_max_pixels=9, pickable=True))

    view = pdk.ViewState(latitude=float(grid["lat"].mean()), longitude=float(grid["lon"].mean()), zoom=10.5)
    tooltip = {"html": "<b>{level}</b> · score {score}",
               "style": {"backgroundColor": "#06182A", "color": "#E6F1FA", "border": "1px solid #3A86BF"}}
    deck = pdk.Deck(layers=layers, initial_view_state=view, tooltip=tooltip, map_style="dark")

    objects = {}
    with left:
        try:
            event = st.pydeck_chart(deck, use_container_width=True, on_select="rerun",
                                    selection_mode="single-object", key="map")
            objects = (getattr(event, "selection", None) or {}).get("objects", {})
        except TypeError:
            st.pydeck_chart(deck, use_container_width=True)
        legend = "".join(f'<span class="chip" style="background:{HEX[l]}"></span>{l}&nbsp;&nbsp;&nbsp;'
                         for l in ORDER)
        st.markdown(f'<div class="legend">{legend}<span class="chip" style="background:#7CC3D0"></span>'
                    'UNOSAT affected structure</div>', unsafe_allow_html=True)

    selected = next((rows[0] for rows in objects.values() if rows), None)
    with right:
        if selected and "structure_id" in selected:
            level = selected.get("level")
            html = kv([("Structure", f"#{fmt(selected.get('structure_id'), '.0f')}"),
                       ("Nearest grid point", f"#{fmt(selected.get('nearest_point_id'), '.0f')}"),
                       ("Distance to it", fmt(selected.get("distance_m"), ".0f", " m")),
                       ("Risk level", level), ("Score", fmt(selected.get("score"), ".2f"))])
            st.markdown(f'<div class="panel"><h3>Affected structure</h3>{html}'
                        f'<p class="sub">UNOSAT marked this structure as affected on 1 May 2024. {MEANING.get(level, "")}</p></div>',
                        unsafe_allow_html=True)
        elif selected and "point_id" in selected:
            level = selected.get("level")
            full = grid[grid["point_id"] == selected.get("point_id")]
            row = full.iloc[0] if len(full) else selected
            html = kv([("Grid point", f"#{fmt(row.get('point_id'), '.0f')}"), ("Risk level", level),
                       ("Score", fmt(row.get("score"), ".2f")),
                       ("Elevation", fmt(row.get("elevation"), ".0f", " m")),
                       ("Slope", fmt(row.get("slope"), ".1f", "°")),
                       ("Distance to river", fmt(row.get("dist_river"), ".0f", " m")),
                       ("Built-up share, 500 m", fmt(row.get("builtup_500"), ".0%")),
                       ("Local relief, 500 m", fmt(row.get("local_relief_500"), ".1f", " m")),
                       ("Land cover code", fmt(row.get("land_cover"), ".0f"))])
            st.markdown(f'<div class="panel"><h3>Grid point</h3>{html}'
                        f'<p class="sub">{MEANING.get(level, "")}</p></div>', unsafe_allow_html=True)
        else:
            st.markdown('<div class="panel"><h3>Click the map</h3><p class="sub">Click a grid point or a '
                        'structure to see its score, level and the features behind it.</p></div>',
                        unsafe_allow_html=True)

with tab_data:
    st.subheader("Points by risk level")
    st.bar_chart(counts.rename("points"), color=ACCENT)
    st.subheader("Highest scoring grid points")
    st.dataframe(grid.sort_values("score", ascending=False).head(100), hide_index=True,
                 use_container_width=True)
    if len(bld):
        st.subheader("Structures on High points")
        top = bld[bld["level"] == "High"].sort_values("score", ascending=False).head(200)
        st.dataframe(top, hide_index=True, use_container_width=True)

with st.expander("How to read this map"):
    st.write("Each point is a place on a 500 m grid. The score from 0 to 1 shows how much the place looks like "
             "the places that flooded on 1 May 2024. Low is below 0.33, Medium is 0.33 to 0.66 and High is "
             "above 0.66. A Low score does not mean a place is safe. Scores rank places and are not flood "
             "probabilities.")
