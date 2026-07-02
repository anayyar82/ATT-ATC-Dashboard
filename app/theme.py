"""Visual theme — executive typography, alignment, chart styling."""

from __future__ import annotations

COLORS = {
    "bg": "#0a0e0a",
    "bg_card": "#121812",
    "accent": "#6ef7a8",
    "blue": "#5bc0ff",
    "amber": "#f4c542",
    "red": "#ff6b6b",
    "purple": "#b794f6",
    "text_muted": "#8fa892",
}

HEALTH_COLORS = {
    "Critical": COLORS["red"],
    "Needs Attention": COLORS["amber"],
    "Healthy": COLORS["accent"],
    "Unknown": COLORS["text_muted"],
}

PLOTLY_TEMPLATE = {
    "layout": {
        "paper_bgcolor": "rgba(0,0,0,0)",
        "plot_bgcolor": "#121812",
        "font": {"color": "#e8f5e9", "size": 14},
        "colorway": [COLORS["accent"], COLORS["blue"], COLORS["amber"], COLORS["red"], COLORS["purple"]],
        "margin": {"l": 56, "r": 28, "t": 64, "b": 56},
        "xaxis": {
            "gridcolor": "#1f2b1f",
            "linecolor": "#2d3f2d",
            "zerolinecolor": "#2d3f2d",
            "tickfont": {"size": 13},
            "title": {"font": {"size": 14}},
        },
        "yaxis": {
            "gridcolor": "#1f2b1f",
            "linecolor": "#2d3f2d",
            "zerolinecolor": "#2d3f2d",
            "tickfont": {"size": 13},
            "title": {"font": {"size": 14}},
        },
        "legend": {"bgcolor": "rgba(0,0,0,0)", "font": {"color": "#c8e6c9", "size": 13}},
        "title": {"font": {"color": "#e8f5e9", "size": 17}, "x": 0.02},
    }
}

PLOTLY_CONFIG = {
    "displayModeBar": True,
    "displaylogo": False,
    "modeBarButtonsToRemove": ["lasso2d", "select2d"],
    "toImageButtonOptions": {"format": "png", "scale": 2},
}

INJECT_CSS = """
<style>
    /* ── Base & shell ── */
    html, body, [class*="css"] {
        font-size: 16px;
    }
    .block-container {
        padding-top: 1rem;
        padding-bottom: 3rem;
        max-width: 1440px;
    }
    [data-testid="stMainBlockContainer"] {
        padding-left: 2rem;
        padding-right: 2rem;
    }
    [data-testid="stHorizontalBlock"] {
        gap: 1rem;
        align-items: stretch;
    }
    [data-testid="stVerticalBlock"] > [data-testid="stVerticalBlock"] {
        gap: 0.35rem;
    }

    /* ── Typography scale (executive) ── */
    .hero-eyebrow, .page-eyebrow {
        color: #6ef7a8;
        font-size: 0.8rem;
        font-weight: 700;
        letter-spacing: 0.18em;
        text-transform: uppercase;
        margin: 0 0 0.55rem 0;
        line-height: 1.5;
    }
    .hero-title {
        color: #f4fcf5;
        font-size: 2.65rem;
        font-weight: 800;
        margin: 0 0 0.65rem 0;
        line-height: 1.12;
        letter-spacing: -0.03em;
    }
    .page-title {
        color: #f4fcf5;
        font-size: 1.85rem;
        font-weight: 700;
        margin: 0 0 0.45rem 0;
        line-height: 1.2;
    }
    .hero-sub, .page-sub {
        color: #a8bdaa;
        font-size: 1.05rem;
        margin: 0;
        line-height: 1.6;
        max-width: 920px;
    }
    .hero-meta {
        color: #6d8570;
        font-size: 0.82rem;
        margin: 1.1rem 0 0 0;
        line-height: 1.45;
    }
    .section-label {
        color: #6ef7a8;
        font-size: 0.78rem;
        font-weight: 700;
        letter-spacing: 0.16em;
        text-transform: uppercase;
        margin: 2rem 0 0.75rem 0;
    }
    .section-title, .panel-title {
        color: #eef8ef;
        font-size: 1.2rem;
        font-weight: 700;
        margin: 0 0 0.65rem 0;
        line-height: 1.35;
    }
    .panel-desc {
        color: #8aa38c;
        font-size: 0.92rem;
        margin: 0 0 0.65rem 0;
        line-height: 1.5;
    }

    /* ── CDO home hero ── */
    .cdo-hero {
        background: linear-gradient(145deg, #081008 0%, #101a12 38%, #0c1410 72%, #080d09 100%);
        border-radius: 16px;
        padding: 1.65rem 1.85rem 1.45rem;
        border: 1px solid #243524;
        box-shadow: 0 12px 40px rgba(0, 0, 0, 0.35);
    }
    .cdo-hero-top {
        display: flex;
        flex-wrap: wrap;
        align-items: flex-start;
        justify-content: space-between;
        gap: 1rem;
        margin-bottom: 1.25rem;
    }
    .cdo-hero-copy { flex: 1 1 520px; min-width: 280px; }
    .posture-badge {
        display: inline-flex;
        flex-direction: column;
        align-items: flex-end;
        gap: 0.35rem;
        flex: 0 0 auto;
    }
    .posture-pill {
        font-size: 0.88rem;
        font-weight: 700;
        letter-spacing: 0.06em;
        text-transform: uppercase;
        padding: 0.45rem 1rem;
        border-radius: 999px;
    }
    .posture-pill.crit { background: rgba(255,107,107,0.18); color: #ff9a9a; border: 1px solid rgba(255,107,107,0.45); }
    .posture-pill.warn { background: rgba(244,197,66,0.15); color: #f7d56a; border: 1px solid rgba(244,197,66,0.4); }
    .posture-pill.ok   { background: rgba(110,247,168,0.14); color: #8dffc0; border: 1px solid rgba(110,247,168,0.4); }
    .posture-note {
        color: #8aa38c;
        font-size: 0.88rem;
        text-align: right;
        max-width: 280px;
        line-height: 1.45;
        margin: 0;
    }
    .status-pills {
        display: flex;
        flex-wrap: wrap;
        gap: 0.55rem;
        margin: 1rem 0 0.15rem 0;
    }
    .status-pill {
        display: inline-block;
        font-size: 0.88rem;
        font-weight: 600;
        padding: 0.38rem 0.85rem;
        border-radius: 999px;
    }
    .status-pill.crit  { background: rgba(255,107,107,0.15); color: #ff9a9a; border: 1px solid rgba(255,107,107,0.35); }
    .status-pill.warn  { background: rgba(244,197,66,0.12); color: #f4c542; border: 1px solid rgba(244,197,66,0.3); }
    .status-pill.ok    { background: rgba(110,247,168,0.1); color: #6ef7a8; border: 1px solid rgba(110,247,168,0.28); }
    .status-pill.info  { background: rgba(91,192,255,0.1); color: #5bc0ff; border: 1px solid rgba(91,192,255,0.28); }

    .pill-hint {
        color: #8aa38c;
        font-size: 0.88rem;
        margin: 0.5rem 0 0.35rem 0;
        line-height: 1.4;
    }

    /* Clickable status pills (Streamlit st-key-* widget classes) */
    .st-key-pill_critical button {
        background: rgba(255,107,107,0.14) !important;
        color: #ff9a9a !important;
        border: 1px solid rgba(255,107,107,0.42) !important;
        border-radius: 999px !important;
        font-weight: 700 !important;
        font-size: 0.92rem !important;
        min-height: 2.65rem;
    }
    .st-key-pill_critical button:hover {
        background: rgba(255,107,107,0.24) !important;
        border-color: #ff6b6b !important;
        color: #ffc4c4 !important;
    }
    .st-key-pill_attention button {
        background: rgba(244,197,66,0.12) !important;
        color: #f4c542 !important;
        border: 1px solid rgba(244,197,66,0.38) !important;
        border-radius: 999px !important;
        font-weight: 700 !important;
        font-size: 0.92rem !important;
        min-height: 2.65rem;
    }
    .st-key-pill_attention button:hover {
        background: rgba(244,197,66,0.22) !important;
        border-color: #f4c542 !important;
        color: #ffe08a !important;
    }
    .st-key-pill_healthy button {
        background: rgba(110,247,168,0.1) !important;
        color: #6ef7a8 !important;
        border: 1px solid rgba(110,247,168,0.35) !important;
        border-radius: 999px !important;
        font-weight: 700 !important;
        font-size: 0.92rem !important;
        min-height: 2.65rem;
    }
    .st-key-pill_healthy button:hover {
        background: rgba(110,247,168,0.2) !important;
        border-color: #6ef7a8 !important;
        color: #b8ffd4 !important;
    }
    .st-key-pill_at_risk button {
        background: rgba(91,192,255,0.1) !important;
        color: #5bc0ff !important;
        border: 1px solid rgba(91,192,255,0.35) !important;
        border-radius: 999px !important;
        font-weight: 700 !important;
        font-size: 0.92rem !important;
        min-height: 2.65rem;
    }
    .st-key-pill_at_risk button:hover {
        background: rgba(91,192,255,0.2) !important;
        border-color: #5bc0ff !important;
        color: #9edcff !important;
    }

    .stat-grid {
        display: grid;
        grid-template-columns: repeat(6, 1fr);
        gap: 0.75rem;
        margin: 1.15rem 0 0.35rem 0;
    }
    @media (max-width: 1200px) {
        .stat-grid { grid-template-columns: repeat(3, 1fr); }
    }
    @media (max-width: 720px) {
        .stat-grid { grid-template-columns: repeat(2, 1fr); }
        .hero-title { font-size: 2rem; }
    }
    .stat-card {
        background: linear-gradient(180deg, #151c15 0%, #101610 100%);
        border: 1px solid #2d3d2d;
        border-radius: 12px;
        padding: 1rem 1.05rem;
        border-top: 4px solid #6ef7a8;
        min-height: 96px;
        display: flex;
        flex-direction: column;
        justify-content: center;
    }
    .stat-card.crit  { border-top-color: #ff6b6b; }
    .stat-card.warn  { border-top-color: #f4c542; }
    .stat-card.ok    { border-top-color: #6ef7a8; }
    .stat-card.info  { border-top-color: #5bc0ff; }
    .stat-card.purple { border-top-color: #b794f6; }
    .stat-label {
        display: block;
        color: #8aa38c;
        font-size: 0.72rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.07em;
        margin-bottom: 0.4rem;
    }
    .stat-value {
        display: block;
        color: #f4fcf5;
        font-size: 2rem;
        font-weight: 800;
        line-height: 1.05;
        letter-spacing: -0.02em;
    }
    .stat-sub {
        display: block;
        color: #6d8570;
        font-size: 0.78rem;
        margin-top: 0.25rem;
    }

    /* ── Narrative & nav cards ── */
    .exec-narrative {
        color: #c5d8c7;
        font-size: 1.02rem;
        line-height: 1.65;
        margin: 0;
    }
    .exec-narrative strong { color: #eef8ef; }
    .nav-card-wrap {
        background: linear-gradient(180deg, #141a14 0%, #101610 100%);
        border: 1px solid #2a382a;
        border-radius: 12px;
        padding: 1rem 1.1rem 0.65rem;
        height: 100%;
        min-height: 118px;
        display: flex;
        flex-direction: column;
        gap: 0.35rem;
    }
    .nav-card-title {
        color: #eef8ef;
        font-size: 0.98rem;
        font-weight: 700;
        margin: 0;
        line-height: 1.35;
    }
    .nav-card-desc {
        color: #7f9a82;
        font-size: 0.86rem;
        margin: 0 0 0.35rem 0;
        line-height: 1.45;
        flex: 1;
    }

    /* ── Bordered panels ── */
    div[data-testid="stVerticalBlockBorderWrapper"] {
        padding: 1.2rem 1.35rem 1.1rem !important;
        overflow: visible !important;
        border-color: #2a382a !important;
        border-radius: 14px !important;
        background: #0d110d;
    }
    div[data-testid="stVerticalBlockBorderWrapper"] > div {
        overflow: visible !important;
    }

    /* ── Columns & metrics ── */
    div[data-testid="column"] {
        display: flex;
        flex-direction: column;
        align-items: stretch;
    }
    div[data-testid="column"] > div { flex: 1; width: 100%; }

    div[data-testid="stMetric"] {
        background: linear-gradient(180deg, #151c15 0%, #101610 100%);
        border: 1px solid #2d3d2d;
        border-radius: 12px;
        padding: 14px 16px 12px;
        border-top: 4px solid #6ef7a8;
        min-height: 108px;
        height: 100%;
        box-sizing: border-box;
    }
    div[data-testid="stMetric"] label {
        color: #8aa38c !important;
        font-size: 0.76rem !important;
        font-weight: 700 !important;
        text-transform: uppercase;
        letter-spacing: 0.06em;
    }
    div[data-testid="stMetric"] [data-testid="stMetricValue"] {
        color: #f4fcf5 !important;
        font-size: 1.85rem !important;
        font-weight: 800 !important;
        letter-spacing: -0.02em;
    }
    div[data-testid="stMetric"] [data-testid="stTooltipIcon"] {
        color: #6ef7a8 !important;
        font-size: 1rem !important;
    }

    .stat-sub-metric {
        color: #6d8570;
        font-size: 0.82rem;
        margin: -0.15rem 0 0.5rem 0;
        padding-left: 2px;
        line-height: 1.35;
    }
    .hero-stat-row-marker { display: none; }
    .hero-stat-row-marker + div [data-testid="column"]:nth-child(1) [data-testid="stMetric"] { border-top-color: #5bc0ff !important; }
    .hero-stat-row-marker + div [data-testid="column"]:nth-child(2) [data-testid="stMetric"] { border-top-color: #b794f6 !important; }
    .hero-stat-row-marker + div [data-testid="column"]:nth-child(3) [data-testid="stMetric"] { border-top-color: #6ef7a8 !important; }
    .hero-stat-row-marker + div [data-testid="column"]:nth-child(4) [data-testid="stMetric"] { border-top-color: #6ef7a8 !important; }
    .hero-stat-row-marker + div [data-testid="column"]:nth-child(5) [data-testid="stMetric"] { border-top-color: #ff6b6b !important; }
    .hero-stat-row-marker + div [data-testid="column"]:nth-child(6) [data-testid="stMetric"] { border-top-color: #f4c542 !important; }

    /* ── Signal cards ── */
    .signal-card {
        background: linear-gradient(180deg, #151c15 0%, #101610 100%);
        border: 1px solid #2d3d2d;
        border-radius: 12px;
        padding: 1rem 1.15rem;
        min-height: 96px;
        height: 100%;
        box-sizing: border-box;
    }
    .signal-card.spacer { visibility: hidden; border: none; background: transparent; }
    .signal-card.crit { border-left: 4px solid #ff6b6b; }
    .signal-card.warn { border-left: 4px solid #f4c542; }
    .signal-card.info { border-left: 4px solid #5bc0ff; }
    .signal-card.ok   { border-left: 4px solid #6ef7a8; }
    .signal-card .sig-title {
        color: #f4fcf5;
        font-size: 1rem;
        font-weight: 700;
        margin: 0 0 0.35rem 0;
        line-height: 1.35;
    }
    .signal-card .sig-body {
        color: #8aa38c;
        font-size: 0.9rem;
        margin: 0;
        line-height: 1.5;
    }

    /* ── Charts, tables, inputs ── */
    [data-testid="stPlotlyChart"] {
        min-height: 360px;
        border-radius: 10px;
        overflow: hidden;
    }
    div[data-testid="stDataFrame"] {
        border: 1px solid #2d3d2d;
        border-radius: 12px;
        font-size: 0.92rem;
    }
    div[data-testid="stDataFrame"] div {
        font-size: 0.92rem !important;
    }
    .stTextInput input, .stSelectbox div[data-baseweb="select"] {
        font-size: 0.95rem !important;
    }
    .stCaption, [data-testid="stCaptionContainer"] {
        font-size: 0.88rem !important;
        color: #7f9a82 !important;
    }

    /* ── Buttons ── */
    .stButton > button {
        background: linear-gradient(180deg, #181f18 0%, #131913 100%) !important;
        border: 1px solid #324432 !important;
        color: #d8eeda !important;
        border-radius: 10px !important;
        font-size: 0.92rem !important;
        font-weight: 600 !important;
        padding: 0.55rem 0.85rem !important;
        min-height: 2.5rem;
        transition: border-color 0.15s, background 0.15s, color 0.15s !important;
    }
    .stButton > button:hover {
        border-color: #6ef7a8 !important;
        color: #6ef7a8 !important;
        background: #162218 !important;
    }
    .stLinkButton > a {
        font-size: 0.92rem !important;
        font-weight: 600 !important;
    }

    /* ── Sidebar ── */
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #070a07 0%, #0b100b 100%);
        border-right: 1px solid #1e2a1e;
        min-width: 300px !important;
    }
    section[data-testid="stSidebar"] .block-container {
        padding-top: 1.25rem;
    }
    section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
    section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] {
        font-size: 0.92rem !important;
    }
    section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] h3 {
        color: #6ef7a8 !important;
        font-size: 0.8rem !important;
        font-weight: 700 !important;
        letter-spacing: 0.15em;
        text-transform: uppercase;
        margin-bottom: 0.35rem;
    }
    section[data-testid="stSidebar"] label {
        font-size: 0.9rem !important;
        color: #b8d0ba !important;
    }
    div[data-testid="stRadio"] > label { display: none; }
    div[data-testid="stRadio"] [data-baseweb="radio"] { background: transparent; gap: 4px; }
    div[data-testid="stRadio"] label[data-baseweb="radio"] {
        background: #101610;
        border: 1px solid #243524;
        border-radius: 10px;
        padding: 0.55rem 0.75rem;
        margin: 2px 0;
        font-size: 0.94rem;
        font-weight: 500;
        color: #c8e6c9;
    }
    div[data-testid="stRadio"] label[data-baseweb="radio"]:has(input:checked) {
        background: #162218;
        border-color: #6ef7a8;
        color: #6ef7a8;
        font-weight: 600;
    }
    div[data-testid="stRadio"] label[data-baseweb="radio"] > div:first-child { display: none; }

    h3, [data-testid="stHeading"] { margin-top: 0 !important; padding-top: 0 !important; }
</style>
"""
