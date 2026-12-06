import pandas as pd
import pydeck as pdk
import streamlit as st

st.set_page_config(page_title="Nairobi Flood Hotspot Finder", layout="wide",
                   initial_sidebar_state="collapsed")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;700&display=swap');
html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
.stApp { background: #0B0B0C; color: #ECECEC; }
header[data-testid="stHeader"] { background: transparent; }
[data-testid="stSidebar"], [data-testid="collapsedControl"] { display: none; }
.block-container { padding-top: 2.2rem; max-width: 1500px; }
.title { font-size: 3rem; font-weight: 700; letter-spacing: -1.5px; line-height: 1.05; }
.sub { color: #9A9A9F; max-width: 44rem; margin-top: 0.5rem; }
.stats { display: flex; gap: 3.5rem; border-top: 1px solid #2A2A2D; padding-top: 1rem; margin: 1.4rem 0 1.2rem; }
.stat .n { font-size: 2.4rem; font-weight: 500; letter-spacing: -1px; }
.stat .l { color: #9A9A9F; font-size: 0.85rem; }
.dot { display: inline-block; width: 0.55rem; height: 0.55rem; border-radius: 50%; margin-right: 0.45rem; }
.h { font-size: 1.5rem; font-weight: 700; letter-spacing: -0.5px; }
.k { color: #9A9A9F; font-size: 0.8rem; margin-top: 0.9rem; }
.v { font-size: 1.15rem; font-weight: 500; border-bottom: 1px solid #232326; padding-bottom: 0.35rem; }
.note { color: #9A9A9F; font-size: 0.9rem; margin-top: 1rem; }
.legend { color: #9A9A9F; font-size: 0.85rem; margin-top: 0.6rem; }
</style>
""", unsafe_allow_html=True)

ACCENT = "#3A86BF"
COLOURS = {"Low": [48, 164, 108], "Medium": [245, 165, 36], "High": [229, 72, 77]}
HEX = {"Low": "#30A46C", "Medium": "#F5A524", "High": "#E5484D"}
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


def rows(pairs):
    return "".join(f'<div class="k">{k}</div><div class="v">{v}</div>' for k, v in pairs)


def level_tag(level):
    return f'<span class="dot" style="background:{HEX.get(level, "#777")}"></span>{level}'


grid, bld = load()

head, tools = st.columns([14, 1])
with head:
    st.markdown('<div class="title">Nairobi Flood Hotspot Finder</div>'
                '<div class="sub">Flood susceptibility for north and east Nairobi, learned from the UNOSAT '
                'flood map of 1 May 2024. It ranks places by susceptibility. It is not a forecast.</div>',
                unsafe_allow_html=True)
with tools:
    with st.popover("⚙️", help="Settings", use_container_width=True):
        st.markdown("**Show levels**")
        levels = [lv for lv in ORDER if st.checkbox(lv, value=True, key=f"lv_{lv}")]
        min_score = st.slider("Minimum score", 0.0, 1.0, 0.0, 0.05)
        show_bld = st.checkbox("Show UNOSAT affected structures", value=True)
        st.download_button("Download scored grid", grid.to_csv(index=False), "grid_scored.csv", "text/csv")

counts = grid["level"].value_counts().reindex(ORDER).fillna(0).astype(int)
stats = "".join(f'<div class="stat"><div class="n">{counts[lv]:,}</div><div class="l">{level_tag(lv)} points</div></div>'
                for lv in ORDER)
if len(bld):
    n_high = int((bld["level"] == "High").sum())
    stats += f'<div class="stat"><div class="n">{n_high:,}</div><div class="l">Structures on High points</div></div>'
st.markdown(f'<div class="stats">{stats}</div>', unsafe_allow_html=True)

tab_map, tab_data = st.tabs(["Map", "Data"])

with tab_map:
    left, right = st.columns([3.2, 1])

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
                                get_fill_color=[110, 170, 180], get_radius=60, radius_min_pixels=3,
                                radius_max_pixels=9, pickable=True))

    view = pdk.ViewState(latitude=float(grid["lat"].mean()), longitude=float(grid["lon"].mean()), zoom=10.5)
    tooltip = {"html": "<b>{level}</b> · score {score}",
               "style": {"backgroundColor": "#0B0B0C", "color": "#ECECEC", "border": "1px solid #3A86BF"}}
    deck = pdk.Deck(layers=layers, initial_view_state=view, tooltip=tooltip, map_style="dark")

    objects = {}
    with left:
        try:
            event = st.pydeck_chart(deck, use_container_width=True, height=640, on_select="rerun",
                                    selection_mode="single-object", key="map")
            objects = (getattr(event, "selection", None) or {}).get("objects", {})
        except TypeError:
            st.pydeck_chart(deck, use_container_width=True)
        legend = "".join(f'{level_tag(lv)}&nbsp;&nbsp;&nbsp;&nbsp;' for lv in ORDER)
        st.markdown(f'<div class="legend">{legend}<span class="dot" style="background:#6EAAB4"></span>'
                    'UNOSAT affected structure</div>', unsafe_allow_html=True)

    selected = next((r[0] for r in objects.values() if r), None)
    with right:
        if selected and "structure_id" in selected:
            level = selected.get("level")
            st.markdown(f'<div class="h">Structure #{fmt(selected.get("structure_id"), ".0f")}</div>'
                        + rows([("Risk level", level_tag(level)),
                                ("Score", fmt(selected.get("score"), ".2f")),
                                ("Nearest grid point", f"#{fmt(selected.get('nearest_point_id'), '.0f')}"),
                                ("Distance to it", fmt(selected.get("distance_m"), ".0f", " m"))])
                        + f'<div class="note">UNOSAT marked this structure as affected on 1 May 2024. '
                          f'{MEANING.get(level, "")}</div>', unsafe_allow_html=True)
        elif selected and "point_id" in selected:
            level = selected.get("level")
            full = grid[grid["point_id"] == selected.get("point_id")]
            row = full.iloc[0] if len(full) else selected
            st.markdown(f'<div class="h">Grid point #{fmt(row.get("point_id"), ".0f")}</div>'
                        + rows([("Risk level", level_tag(level)),
                                ("Score", fmt(row.get("score"), ".2f")),
                                ("Elevation", fmt(row.get("elevation"), ".0f", " m")),
                                ("Slope", fmt(row.get("slope"), ".1f", "°")),
                                ("Distance to river", fmt(row.get("dist_river"), ".0f", " m")),
                                ("Built-up share, 500 m", fmt(row.get("builtup_500"), ".0%")),
                                ("Local relief, 500 m", fmt(row.get("local_relief_500"), ".1f", " m"))])
                        + f'<div class="note">{MEANING.get(level, "")}</div>', unsafe_allow_html=True)
        else:
            st.markdown('<div class="h">Click the map</div><div class="note">Click a grid point or a '
                        'structure to see its score, its level and the features behind it.</div>',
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
