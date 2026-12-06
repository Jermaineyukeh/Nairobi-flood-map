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
.st-key-settings [data-testid="stVerticalBlock"], .st-key-datapanel [data-testid="stVerticalBlock"] { gap: 0.8rem; }

/* positions */
.st-key-brand { position: fixed; top: 22px; left: 28px; z-index: 50; width: fit-content; padding: 16px 24px; border-radius: 26px; }
.st-key-tools { position: fixed; top: 22px; right: 32px; z-index: 80; width: 200px; }
.st-key-stats { position: fixed; bottom: 22px; left: 28px; z-index: 50; width: fit-content; padding: 12px 28px; border-radius: 999px; }
.st-key-detail { position: fixed; top: 92px; right: 32px; width: 330px; z-index: 50; padding: 20px 24px; border-radius: 26px; }
.st-key-settings { position: fixed; top: 76px; right: 32px; width: 320px; z-index: 60; padding: 20px 24px; border-radius: 24px;
                   transform-origin: top right; }
.st-key-datapanel { position: fixed; top: 50%; left: 50%; transform: translate(-50%, -50%); width: min(920px, 92vw);
                    max-height: 82vh; overflow-y: auto !important; z-index: 70; padding: 24px 28px; border-radius: 24px;
                    box-shadow: inset 0 1px 0 rgba(255,255,255,0.07), 0 0 0 100vmax rgba(0,0,0,0.45), 0 24px 60px rgba(0,0,0,0.55); }
.st-key-brand [data-testid="stElementContainer"], .st-key-stats [data-testid="stElementContainer"],
.st-key-detail [data-testid="stElementContainer"], .st-key-brand [data-testid="stMarkdownContainer"],
.st-key-stats [data-testid="stMarkdownContainer"], .st-key-detail [data-testid="stMarkdownContainer"] { margin: 0; padding: 0; }

/* glass: soft tint, blur, faint rim and inner glow */
.st-key-brand, .st-key-stats, .st-key-detail, .st-key-settings, .st-key-datapanel,
.st-key-tools button, .st-key-settings button, .st-key-datapanel button {
    background: linear-gradient(145deg, rgba(255,255,255,0.05) 0%, rgba(255,255,255,0.015) 40%, rgba(255,255,255,0.03) 100%),
                rgba(14,16,20,0.5) !important;
    -webkit-backdrop-filter: blur(22px) saturate(130%); backdrop-filter: blur(22px) saturate(130%);
    border: 1px solid rgba(255,255,255,0.09) !important;
    box-shadow: inset 0 1px 0 rgba(255,255,255,0.07), inset 0 -12px 24px rgba(255,255,255,0.01), 0 14px 38px rgba(0,0,0,0.42);
    transition: transform 0.4s cubic-bezier(0.2,0.8,0.2,1), box-shadow 0.4s ease; }
.st-key-brand, .st-key-stats, .st-key-detail, .st-key-settings { overflow: hidden; }
.st-key-tools button, .st-key-settings button, .st-key-datapanel button { position: relative; color: #FFFFFF !important; border-radius: 999px !important; }

/* faint rim light */
.st-key-brand::before, .st-key-stats::before, .st-key-detail::before, .st-key-settings::before,
.st-key-tools button::before, .st-key-settings button::before, .st-key-datapanel button::before {
    content: ""; position: absolute; inset: 0; border-radius: inherit; padding: 1px; pointer-events: none; opacity: 0.5;
    background: linear-gradient(135deg, rgba(255,255,255,0.22), rgba(255,255,255,0.04) 30%, rgba(255,255,255,0.02) 70%, rgba(255,255,255,0.14));
    -webkit-mask: linear-gradient(#000 0 0) content-box, linear-gradient(#000 0 0); -webkit-mask-composite: xor;
    mask: linear-gradient(#000 0 0) content-box exclude, linear-gradient(#000 0 0); mask-composite: exclude; }

/* hover: small lift only */
.st-key-brand:hover, .st-key-stats:hover, .st-key-detail:hover,
.st-key-tools button:hover, .st-key-settings button:hover, .st-key-datapanel button:hover {
    transform: translateY(-2px); }

/* panels drop down when opened and lift away when closed */
.st-key-settings { transition: opacity 0.3s ease, transform 0.35s cubic-bezier(0.2,0.8,0.2,1), visibility 0.3s; }
.st-key-datapanel { transition: opacity 0.3s ease, transform 0.35s cubic-bezier(0.2,0.8,0.2,1), visibility 0.3s; }

/* slider */
.st-key-settings [data-baseweb="slider"] div[role="slider"] {
    background: #FFFFFF !important; border: none !important;
    box-shadow: 0 0 0 5px rgba(58,134,191,0.35), 0 4px 14px rgba(0,0,0,0.5) !important;
    transition: box-shadow 0.25s ease; }
.st-key-settings [data-baseweb="slider"] div[role="slider"]:hover {
    box-shadow: 0 0 0 9px rgba(58,134,191,0.4), 0 4px 14px rgba(0,0,0,0.5) !important; }

.st-key-datapanel table.gt { width: 100%; border-collapse: collapse; background: transparent; margin-top: 0.2rem; }
.st-key-datapanel table.gt th { text-align: left !important; color: #A9A9AF; font-size: 0.75rem; font-weight: 500;
    padding: 0.5rem 0.6rem; border-bottom: 1px solid rgba(255,255,255,0.14); background: transparent; }
.st-key-datapanel table.gt td { padding: 0.5rem 0.6rem; font-size: 0.9rem; color: #ECECEC;
    border-bottom: 1px solid rgba(255,255,255,0.06); background: transparent; }

/* text */
.title { font-size: 1.7rem; font-weight: 700; letter-spacing: -0.8px; line-height: 1.1; }
.sub { color: #D6D6DA; font-size: 0.88rem; line-height: 1.4; margin-top: 0.35rem; max-width: 21rem; }
.stats { display: flex; gap: 1.6rem; align-items: flex-start; }
.stat .n { font-size: 1.4rem; font-weight: 500; letter-spacing: -0.5px; color: #FFFFFF; line-height: 1.1; }
.stat .l { color: #D6D6DA; font-size: 0.75rem; white-space: nowrap; line-height: 1.3; margin-top: 0.15rem; }
.dot { display: inline-block; width: 0.55rem; height: 0.55rem; border-radius: 50%; margin-right: 0.4rem; }
.h { font-size: 1.3rem; font-weight: 700; letter-spacing: -0.4px; }
.k { color: #A9A9AF; font-size: 0.75rem; margin-top: 0.8rem; }
.v { font-size: 1.05rem; font-weight: 500; border-bottom: 1px solid rgba(255,255,255,0.1); padding-bottom: 0.3rem; }
.note { color: #A9A9AF; font-size: 0.85rem; margin-top: 0.9rem; }
</style>
""", unsafe_allow_html=True)

S = st.session_state
S.setdefault("open", None)


def toggle(name):
    S["open"] = None if S.get("open") == name else name


# closed panels stay in the page but are invisible, so their settings are kept
closed = []
if S["open"] != "settings":
    closed.append(".st-key-settings { opacity: 0 !important; visibility: hidden !important; "
                  "transform: translateY(-14px) scale(0.97) !important; pointer-events: none !important; }")
if S["open"] != "data":
    closed.append(".st-key-datapanel { opacity: 0 !important; visibility: hidden !important; "
                  "transform: translate(-50%, -47%) !important; pointer-events: none !important; }")
if closed:
    st.markdown("<style>" + " ".join(closed) + "</style>", unsafe_allow_html=True)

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


def chart_style(chart):
    return (chart.properties(height=200, background="transparent").configure_view(stroke=None)
            .configure_axis(labelColor="#D6D6DA", titleColor="#D6D6DA", gridColor="rgba(255,255,255,0.08)",
                            domainColor="rgba(255,255,255,0.2)", tickColor="rgba(255,255,255,0.2)",
                            labelFont="DM Sans", titleFont="DM Sans"))


def table(df):
    st.markdown(df.to_html(index=False, border=0, classes="gt"), unsafe_allow_html=True)


def data_view():
    st.markdown("**Points by risk level**")
    df = pd.DataFrame({"level": ORDER, "points": [int(counts[lv]) for lv in ORDER]})
    bars = alt.Chart(df).mark_bar().encode(
        x=alt.X("level:N", sort=ORDER, title=None, axis=alt.Axis(labelAngle=0)),
        y=alt.Y("points:Q", title="Grid points"),
        color=alt.Color("level:N", scale=scale, legend=None))
    st.altair_chart(chart_style(bars), use_container_width=True, theme=None)
    st.markdown("**How the scores are spread**")
    hist = alt.Chart(grid).mark_bar().encode(
        x=alt.X("score:Q", bin=alt.Bin(step=0.05), title="Score"), y=alt.Y("count()", title="Grid points"),
        color=alt.Color("level:N", scale=scale, legend=None))
    st.altair_chart(chart_style(hist), use_container_width=True, theme=None)
    st.markdown("**Highest scoring grid points**")
    cols = ["point_id", "level", "score", "elevation", "slope", "dist_river", "builtup_500", "local_relief_500"]
    top = grid.sort_values("score", ascending=False).head(25)[cols].round(
        {"score": 2, "elevation": 0, "slope": 2, "dist_river": 0, "builtup_500": 2, "local_relief_500": 1})
    table(top.astype({"elevation": int, "dist_river": int}))
    if len(bld):
        st.markdown("**Structures on High points**")
        high = bld[bld["level"] == "High"].sort_values("score", ascending=False).head(25)
        high = high[["structure_id", "nearest_point_id", "distance_m", "score", "level"]].round(
            {"score": 2, "distance_m": 0})
        table(high.astype({"nearest_point_id": int, "distance_m": int}))


with st.container(key="tools"):
    gear, data_btn = st.columns(2)
    gear.button("⚙️", key="btn_gear", on_click=toggle, args=("settings",), help="Settings")
    data_btn.button("Data", key="btn_data", on_click=toggle, args=("data",))

with st.container(key="settings"):
    st.markdown("**Show levels**")
    levels = [lv for lv in ORDER if st.checkbox(lv, value=True, key=f"lv_{lv}")]
    min_score = st.slider("Minimum score", 0.0, 1.0, 0.0, 0.05)
    show_bld = st.checkbox("Show UNOSAT affected structures", value=True)
    st.download_button("Download scored grid", grid.to_csv(index=False), "grid_scored.csv", "text/csv")

with st.container(key="datapanel"):
    st.button("Close", key="btn_close", on_click=toggle, args=("data",))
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
