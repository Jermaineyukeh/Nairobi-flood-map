import altair as alt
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
header, footer, #MainMenu, [data-testid="stSidebar"], [data-testid="collapsedControl"] { visibility: hidden; height: 0; }
.block-container { padding: 0 !important; max-width: 100% !important; }
[data-testid="stVerticalBlock"] { gap: 0; }
.st-key-brand, .st-key-stats, .st-key-detail {
    background: rgba(16,16,18,0.58);
    -webkit-backdrop-filter: blur(18px) saturate(130%); backdrop-filter: blur(18px) saturate(130%);
    border: 1px solid rgba(255,255,255,0.07); border-radius: 16px;
    box-shadow: 0 10px 30px rgba(0,0,0,0.35); }
.st-key-brand [data-testid="stElementContainer"], .st-key-stats [data-testid="stElementContainer"],
.st-key-detail [data-testid="stElementContainer"], .st-key-brand [data-testid="stMarkdownContainer"],
.st-key-stats [data-testid="stMarkdownContainer"], .st-key-detail [data-testid="stMarkdownContainer"] { margin: 0; padding: 0; }
.st-key-tools button { background: rgba(16,16,18,0.58) !important; color: #FFFFFF !important;
    -webkit-backdrop-filter: blur(18px) saturate(130%); backdrop-filter: blur(18px) saturate(130%);
    border: 1px solid rgba(255,255,255,0.1) !important; border-radius: 12px !important; }
.st-key-brand { position: fixed; top: 22px; left: 28px; z-index: 50; width: fit-content; padding: 14px 20px; }
.st-key-tools { position: fixed; top: 22px; right: 32px; z-index: 50; width: 190px; }
.st-key-stats { position: fixed; bottom: 22px; left: 28px; z-index: 50; padding: 12px 20px; width: fit-content; }
.st-key-detail { position: fixed; top: 92px; right: 32px; width: 330px; z-index: 50; padding: 18px 22px; }
.title { font-size: 1.7rem; font-weight: 700; letter-spacing: -0.8px; line-height: 1.1; }
.sub { color: #D6D6DA; font-size: 0.88rem; line-height: 1.4; margin-top: 0.35rem; max-width: 21rem; }
.stats { display: flex; gap: 1.5rem; align-items: flex-start; }
.stat .n { font-size: 1.4rem; font-weight: 500; letter-spacing: -0.5px; color: #FFFFFF; line-height: 1.1; }
.stat .l { color: #D6D6DA; font-size: 0.75rem; white-space: nowrap; line-height: 1.3; margin-top: 0.15rem; }
.dot { display: inline-block; width: 0.55rem; height: 0.55rem; border-radius: 50%; margin-right: 0.4rem; }
.h { font-size: 1.3rem; font-weight: 700; letter-spacing: -0.4px; }
.k { color: #9A9A9F; font-size: 0.75rem; margin-top: 0.8rem; }
.v { font-size: 1.05rem; font-weight: 500; border-bottom: 1px solid #2A2A2D; padding-bottom: 0.3rem; }
.note { color: #9A9A9F; font-size: 0.85rem; margin-top: 0.9rem; }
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


def tag(level):
    return f'<span class="dot" style="background:{HEX.get(level, "#777")}"></span>{level}'


grid, bld = load()
counts = grid["level"].value_counts().reindex(ORDER).fillna(0).astype(int)
scale = alt.Scale(domain=ORDER, range=[HEX[lv] for lv in ORDER])


@st.dialog("Data", width="large")
def data_view():
    st.markdown("**Points by risk level**")
    df = pd.DataFrame({"level": ORDER, "points": [int(counts[lv]) for lv in ORDER]})
    bars = alt.Chart(df).mark_bar().encode(
        x=alt.X("level:N", sort=ORDER, title=None), y=alt.Y("points:Q", title="Grid points"),
        color=alt.Color("level:N", scale=scale, legend=None))
    st.altair_chart(bars, use_container_width=True)
    st.markdown("**How the scores are spread**")
    hist = alt.Chart(grid).mark_bar().encode(
        x=alt.X("score:Q", bin=alt.Bin(step=0.05), title="Score"), y=alt.Y("count()", title="Grid points"),
        color=alt.Color("level:N", scale=scale, legend=None))
    st.altair_chart(hist, use_container_width=True)
    st.markdown("**Highest scoring grid points**")
    st.dataframe(grid.sort_values("score", ascending=False).head(100), hide_index=True,
                 use_container_width=True)
    if len(bld):
        st.markdown("**Structures on High points**")
        top = bld[bld["level"] == "High"].sort_values("score", ascending=False).head(200)
        st.dataframe(top, hide_index=True, use_container_width=True)


with st.container(key="tools"):
    gear, data_btn = st.columns(2)
    with gear:
        with st.popover("⚙️", help="Settings"):
            st.markdown("**Show levels**")
            levels = [lv for lv in ORDER if st.checkbox(lv, value=True, key=f"lv_{lv}")]
            min_score = st.slider("Minimum score", 0.0, 1.0, 0.0, 0.05)
            show_bld = st.checkbox("Show UNOSAT affected structures", value=True)
            st.download_button("Download scored grid", grid.to_csv(index=False), "grid_scored.csv", "text/csv")
    with data_btn:
        if st.button("Data"):
            data_view()

shown = grid[grid["level"].isin(levels) & (grid["score"] >= min_score)].copy()
shown["colour"] = shown["level"].map(COLOURS)
shown["score"] = shown["score"].round(3)
layers = [pdk.Layer("ScatterplotLayer", shown, id="grid", get_position=["lon", "lat"],
                    get_fill_color="colour", get_radius=190, radius_min_pixels=4,
                    radius_max_pixels=18, opacity=1.0, pickable=True)]

if show_bld and len(bld):
    cols_b = ["structure_id", "lon", "lat", "nearest_point_id", "distance_m", "score", "level"]
    pts = bld[bld["level"].isin(ORDER)][cols_b].copy()
    pts["score"] = pts["score"].round(3)
    layers.insert(0, pdk.Layer("ScatterplotLayer", pts, id="structures", get_position=["lon", "lat"],
                               get_fill_color=[110, 170, 180, 150], get_radius=60, radius_min_pixels=2,
                               radius_max_pixels=7, pickable=True))

view = pdk.ViewState(latitude=float(grid["lat"].mean()), longitude=float(grid["lon"].mean()), zoom=11.3)
tooltip = {"html": "<b>{level}</b> · score {score}",
           "style": {"backgroundColor": "#0B0B0C", "color": "#ECECEC", "border": "1px solid #3A86BF"}}
deck = pdk.Deck(layers=layers, initial_view_state=view, tooltip=tooltip, map_style="dark")

objects = {}
try:
    event = st.pydeck_chart(deck, use_container_width=True, height=900, on_select="rerun",
                            selection_mode="single-object", key="map")
    objects = (getattr(event, "selection", None) or {}).get("objects", {})
except TypeError:
    st.pydeck_chart(deck, use_container_width=True)

with st.container(key="brand"):
    st.markdown('<div class="title">Nairobi Flood Hotspot Finder</div>'
                '<div class="sub">Flood susceptibility learned from the UNOSAT map of 1 May 2024. '
                'A ranking, not a forecast.</div>', unsafe_allow_html=True)

with st.container(key="stats"):
    stats = "".join(f'<div class="stat"><div class="n">{counts[lv]:,}</div><div class="l">{tag(lv)}</div></div>'
                    for lv in ORDER)
    if len(bld):
        stats += (f'<div class="stat"><div class="n">{int((bld["level"] == "High").sum()):,}</div>'
                  '<div class="l"><span class="dot" style="background:#6EAAB4"></span>Structures</div></div>')
    st.markdown(f'<div class="stats">{stats}</div>', unsafe_allow_html=True)

selected = next((r[0] for r in objects.values() if r), None)
if selected:
    with st.container(key="detail"):
        level = selected.get("level")
        if "structure_id" in selected:
            st.markdown(f'<div class="h">Structure #{fmt(selected.get("structure_id"), ".0f")}</div>'
                        + rows([("Risk level", tag(level)), ("Score", fmt(selected.get("score"), ".2f")),
                                ("Nearest grid point", f"#{fmt(selected.get('nearest_point_id'), '.0f')}"),
                                ("Distance to it", fmt(selected.get("distance_m"), ".0f", " m"))])
                        + '<div class="note">UNOSAT marked this structure as affected on 1 May 2024. '
                          f'{MEANING.get(level, "")}</div>', unsafe_allow_html=True)
        else:
            full = grid[grid["point_id"] == selected.get("point_id")]
            row = full.iloc[0] if len(full) else selected
            st.markdown(f'<div class="h">Grid point #{fmt(row.get("point_id"), ".0f")}</div>'
                        + rows([("Risk level", tag(level)), ("Score", fmt(row.get("score"), ".2f")),
                                ("Elevation", fmt(row.get("elevation"), ".0f", " m")),
                                ("Slope", fmt(row.get("slope"), ".1f", "°")),
                                ("Distance to river", fmt(row.get("dist_river"), ".0f", " m")),
                                ("Built-up share, 500 m", fmt(row.get("builtup_500"), ".0%")),
                                ("Local relief, 500 m", fmt(row.get("local_relief_500"), ".1f", " m"))])
                        + f'<div class="note">{MEANING.get(level, "")}</div>', unsafe_allow_html=True)
