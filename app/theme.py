"""Visual theme — executive typography, alignment, chart styling."""

from __future__ import annotations

COLORS = {
    "bg": "#f4f7fb",
    "bg_elevated": "#eef2f7",
    "bg_card": "#ffffff",
    "bg_card_alt": "#f8fafc",
    "border": "#d8e0ea",
    "border_subtle": "#e8edf3",
    "accent": "#009fdb",
    "accent_soft": "#0077b3",
    "accent_deep": "#005a85",
    "green": "#059669",
    "blue": "#009fdb",
    "amber": "#d97706",
    "red": "#dc2626",
    "purple": "#7c3aed",
    "text": "#0f172a",
    "text_secondary": "#334155",
    "text_muted": "#64748b",
    "sidebar": "#ffffff",
    "bg_card_legacy": "#ffffff",
}

HEALTH_COLORS = {
    "Critical": COLORS["red"],
    "Needs Attention": COLORS["amber"],
    "Healthy": COLORS["green"],
    "Unknown": COLORS["text_muted"],
}

PLOTLY_TEMPLATE = {
    "layout": {
        "paper_bgcolor": "rgba(0,0,0,0)",
        "plot_bgcolor": "#fafbfc",
        "font": {"color": "#0f172a", "size": 14},
        "colorway": [COLORS["accent"], COLORS["green"], COLORS["amber"], COLORS["red"], COLORS["purple"]],
        "margin": {"l": 56, "r": 28, "t": 64, "b": 56},
        "xaxis": {
            "gridcolor": "#e2e8f0",
            "linecolor": "#cbd5e1",
            "zerolinecolor": "#cbd5e1",
            "tickfont": {"size": 13, "color": "#475569"},
            "title": {"font": {"size": 14, "color": "#334155"}},
        },
        "yaxis": {
            "gridcolor": "#e2e8f0",
            "linecolor": "#cbd5e1",
            "zerolinecolor": "#cbd5e1",
            "tickfont": {"size": 13, "color": "#475569"},
            "title": {"font": {"size": 14, "color": "#334155"}},
        },
        "legend": {"bgcolor": "rgba(0,0,0,0)", "font": {"color": "#475569", "size": 13}},
        "title": {"font": {"color": "#0f172a", "size": 17}, "x": 0.02},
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
    @import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600;700;800&display=swap');

    /* ── AT&T Executive — Light Command Center ── */
    :root {
        --atc-bg: #f4f7fb;
        --atc-bg-elevated: #eef2f7;
        --atc-card: #ffffff;
        --atc-card-alt: #f8fafc;
        --atc-border: #d8e0ea;
        --atc-border-subtle: #e8edf3;
        --atc-blue: #009fdb;
        --atc-blue-soft: #0077b3;
        --atc-blue-deep: #005a85;
        --atc-green: #059669;
        --atc-amber: #d97706;
        --atc-red: #dc2626;
        --atc-purple: #7c3aed;
        --atc-text: #0f172a;
        --atc-text-secondary: #334155;
        --atc-text-muted: #64748b;
        --atc-sidebar: #ffffff;
        --atc-shadow: 0 1px 3px rgba(15, 23, 42, 0.08), 0 6px 20px rgba(15, 23, 42, 0.06);
        --atc-shadow-sm: 0 1px 2px rgba(15, 23, 42, 0.06);
        --atc-radius: 12px;
        --atc-radius-lg: 16px;
    }

    /* ── App shell ── */
    .stApp, [data-testid="stAppViewContainer"] {
        background:
            radial-gradient(ellipse 90% 60% at 50% -10%, rgba(0, 159, 219, 0.06) 0%, transparent 50%),
            linear-gradient(180deg, #ffffff 0%, #f4f7fb 45%, #eef2f7 100%);
        font-family: "IBM Plex Sans", system-ui, -apple-system, sans-serif;
    }
    html, body, [class*="css"] {
        font-family: "IBM Plex Sans", system-ui, -apple-system, sans-serif;
        font-size: 15px;
        color: var(--atc-text);
    }
    .block-container {
        padding-top: 0.75rem;
        padding-bottom: 2.5rem;
        max-width: 100%;
    }
    [data-testid="stMainBlockContainer"] {
        padding-left: 1.5rem;
        padding-right: 1.5rem;
        max-width: 1680px;
        margin: 0 auto;
    }
    [data-testid="stHorizontalBlock"] {
        gap: 0.85rem;
        align-items: flex-start !important;
    }
    [data-testid="stVerticalBlock"] > [data-testid="stVerticalBlock"] {
        gap: 0.5rem;
    }

    /* ── Typography scale (executive) ── */
    .hero-eyebrow, .page-eyebrow {
        color: var(--atc-blue-deep);
        font-size: 0.8rem;
        font-weight: 700;
        letter-spacing: 0.18em;
        text-transform: uppercase;
        margin: 0 0 0.55rem 0;
        line-height: 1.5;
    }
    .hero-title {
        color: var(--atc-text);
        font-size: 2.5rem;
        font-weight: 800;
        margin: 0 0 0.65rem 0;
        line-height: 1.12;
        letter-spacing: -0.03em;
    }
    .page-title {
        color: var(--atc-text);
        font-size: 1.65rem;
        font-weight: 700;
        margin: 0 0 0.4rem 0;
        line-height: 1.2;
        letter-spacing: -0.02em;
    }
    .hero-sub, .page-sub {
        color: var(--atc-text-secondary);
        font-size: 0.98rem;
        margin: 0;
        line-height: 1.55;
        max-width: 720px;
    }
    .hero-meta {
        color: var(--atc-text-muted);
        font-size: 0.82rem;
        margin: 1.1rem 0 0 0;
        line-height: 1.45;
    }
    .section-label {
        color: var(--atc-blue-deep);
        font-size: 0.72rem;
        font-weight: 700;
        letter-spacing: 0.14em;
        text-transform: uppercase;
        margin: 2rem 0 0.75rem 0;
        padding-left: 0.75rem;
        border-left: 3px solid var(--atc-blue);
        line-height: 1.3;
    }
    .section-title, .panel-title {
        color: var(--atc-text);
        font-size: 1.1rem;
        font-weight: 700;
        margin: 0 0 0.65rem 0;
        line-height: 1.35;
    }
    .page-banner {
        position: relative;
        padding-left: 0.25rem;
    }
    .page-banner::before {
        content: "";
        position: absolute;
        left: 0;
        top: 0;
        bottom: 0;
        width: 3px;
        border-radius: 2px;
        background: linear-gradient(180deg, var(--atc-blue) 0%, var(--atc-blue-deep) 100%);
    }
    .chart-panel-header {
        padding: 0.95rem 1rem 0.55rem 1rem;
        border-bottom: 1px solid var(--atc-border-subtle);
        margin-bottom: 0.35rem;
    }
    .chart-panel-header .panel-title {
        margin: 0 0 0.4rem 0;
        font-size: 1.05rem;
    }
    .chart-panel-header .panel-desc {
        margin: 0;
        font-size: 0.84rem;
        line-height: 1.45;
        color: var(--atc-text-muted);
    }
    .panel-desc {
        color: var(--atc-text-muted);
        font-size: 0.92rem;
        margin: 0 0 0.65rem 0;
        line-height: 1.5;
    }

    /* ── CDO home hero ── */
    .cdo-hero {
        background: linear-gradient(145deg, #ffffff 0%, #f8fafc 55%, #f1f5f9 100%);
        border-radius: var(--atc-radius-lg);
        padding: 1.65rem 1.85rem 1.45rem;
        border: 1px solid var(--atc-border);
        box-shadow: var(--atc-shadow);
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
    .posture-pill.crit { background: #fef2f2; color: #b91c1c; border: 1px solid #fecaca; }
    .posture-pill.warn { background: #fffbeb; color: #b45309; border: 1px solid #fde68a; }
    .posture-pill.ok   { background: #ecfdf5; color: #047857; border: 1px solid #a7f3d0; }
    .posture-note {
        color: var(--atc-text-muted);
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
    .status-pill.crit  { background: #fef2f2; color: #b91c1c; border: 1px solid #fecaca; }
    .status-pill.warn  { background: #fffbeb; color: #b45309; border: 1px solid #fde68a; }
    .status-pill.ok    { background: #ecfdf5; color: #047857; border: 1px solid #a7f3d0; }
    .status-pill.info  { background: #eff6ff; color: #0369a1; border: 1px solid #bae6fd; }

    .pill-hint {
        color: var(--atc-text-muted);
        font-size: 0.88rem;
        margin: 0.5rem 0 0.35rem 0;
        line-height: 1.4;
    }

    /* Clickable status pills (Streamlit st-key-* widget classes) */
    .st-key-pill_critical button {
        background: #fef2f2 !important;
        color: #b91c1c !important;
        border: 1px solid #fecaca !important;
        border-radius: 999px !important;
        font-weight: 700 !important;
        font-size: 0.92rem !important;
        min-height: 2.65rem;
    }
    .st-key-pill_critical button:hover {
        background: #fee2e2 !important;
        border-color: #f87171 !important;
        color: #991b1b !important;
    }
    .st-key-pill_attention button {
        background: #fffbeb !important;
        color: #b45309 !important;
        border: 1px solid #fde68a !important;
        border-radius: 999px !important;
        font-weight: 700 !important;
        font-size: 0.92rem !important;
        min-height: 2.65rem;
    }
    .st-key-pill_attention button:hover {
        background: #fef3c7 !important;
        border-color: #fbbf24 !important;
        color: #92400e !important;
    }
    .st-key-pill_healthy button {
        background: #ecfdf5 !important;
        color: #047857 !important;
        border: 1px solid #a7f3d0 !important;
        border-radius: 999px !important;
        font-weight: 700 !important;
        font-size: 0.92rem !important;
        min-height: 2.65rem;
    }
    .st-key-pill_healthy button:hover {
        background: #d1fae5 !important;
        border-color: var(--atc-green) !important;
        color: #065f46 !important;
    }
    .st-key-pill_at_risk button {
        background: #eff6ff !important;
        color: #0369a1 !important;
        border: 1px solid #bae6fd !important;
        border-radius: 999px !important;
        font-weight: 700 !important;
        font-size: 0.92rem !important;
        min-height: 2.65rem;
    }
    .st-key-pill_at_risk button:hover {
        background: #dbeafe !important;
        border-color: var(--atc-blue) !important;
        color: #075985 !important;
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
        background: var(--atc-card);
        border: 1px solid var(--atc-border);
        border-radius: var(--atc-radius);
        padding: 1rem 1.05rem;
        border-top: 4px solid var(--atc-blue);
        min-height: 96px;
        display: flex;
        flex-direction: column;
        justify-content: center;
        box-shadow: var(--atc-shadow-sm);
    }
    .stat-card.crit  { border-top-color: var(--atc-red); }
    .stat-card.warn  { border-top-color: var(--atc-amber); }
    .stat-card.ok    { border-top-color: var(--atc-green); }
    .stat-card.info  { border-top-color: var(--atc-blue); }
    .stat-card.purple { border-top-color: var(--atc-purple); }
    .stat-label {
        display: block;
        color: var(--atc-text-muted);
        font-size: 0.72rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.07em;
        margin-bottom: 0.4rem;
    }
    .stat-value {
        display: block;
        color: var(--atc-text);
        font-size: 2rem;
        font-weight: 800;
        line-height: 1.05;
        letter-spacing: -0.02em;
    }
    .stat-sub {
        display: block;
        color: var(--atc-text-muted);
        font-size: 0.78rem;
        margin-top: 0.25rem;
    }

    /* ── Narrative & nav cards ── */
    .exec-narrative {
        color: var(--atc-text-secondary);
        font-size: 1.02rem;
        line-height: 1.65;
        margin: 0;
    }
    .exec-narrative strong { color: var(--atc-text); }
    .exec-brief-plain {
        color: var(--atc-text-muted);
        font-size: 0.92rem;
        line-height: 1.55;
        margin: 0.75rem 0 0 0;
        border-top: 1px solid var(--atc-border);
        padding-top: 0.75rem;
    }

    /* ── Top filter bar ── */
    .filter-bar-anchor { display: none; }
    .filter-bar-anchor + div [data-testid="stVerticalBlockBorderWrapper"] {
        background: linear-gradient(180deg, var(--atc-bg-elevated) 0%, var(--atc-card) 100%) !important;
        border-color: var(--atc-border) !important;
        padding: 1rem 1.15rem 1.05rem !important;
    }
    .filter-bar-header {
        display: flex;
        align-items: center;
        min-height: 2.4rem;
        padding-top: 0.15rem;
    }
    .filter-bar-label {
        color: var(--atc-text);
        font-size: 0.95rem;
        font-weight: 700;
        letter-spacing: 0.02em;
        text-transform: none;
        margin: 0;
        line-height: 1.3;
        display: flex;
        align-items: center;
        flex-wrap: wrap;
        gap: 0.45rem;
    }
    .st-key-btn_back_nav {
        margin: 0 0 0.65rem 0;
    }
    .st-key-btn_back_nav button {
        background: #eff6ff !important;
        border: 1px solid #93c5fd !important;
        color: var(--atc-blue-deep) !important;
        font-weight: 600 !important;
        font-size: 0.88rem !important;
        min-height: 2.35rem !important;
        width: auto !important;
        padding: 0.45rem 1rem !important;
    }
    .st-key-btn_back_nav button:hover {
        background: #dbeafe !important;
        border-color: var(--atc-blue) !important;
        color: var(--atc-blue-deep) !important;
    }
    .filter-active-chip {
        display: inline-flex;
        align-items: center;
        padding: 0.2rem 0.6rem;
        border-radius: 999px;
        background: #eff6ff;
        border: 1px solid #bae6fd;
        color: var(--atc-blue-deep);
        font-size: 0.68rem;
        font-weight: 700;
        letter-spacing: 0.06em;
        text-transform: uppercase;
    }
    .filter-active-chip.muted {
        background: rgba(122, 141, 163, 0.1);
        border-color: rgba(122, 141, 163, 0.28);
        color: var(--atc-text-muted);
    }
    .filter-bar-anchor + div [data-testid="stVerticalBlockBorderWrapper"] > div > [data-testid="stHorizontalBlock"]:first-child {
        align-items: center !important;
        margin-bottom: 0.15rem;
    }
    .st-key-filter_bar_clear {
        margin-top: 0 !important;
    }
    .st-key-filter_bar_clear button {
        background: transparent !important;
        border: 1px solid var(--atc-border) !important;
        color: var(--atc-text-secondary) !important;
        font-size: 0.84rem !important;
        font-weight: 600 !important;
        min-height: 2.35rem !important;
        padding: 0.4rem 0.65rem !important;
        border-radius: 9px !important;
    }
    .st-key-filter_bar_clear button:hover {
        background: rgba(0, 159, 219, 0.08) !important;
        border-color: var(--atc-blue) !important;
        color: var(--atc-text) !important;
    }
    .st-key-filter_bar_refresh button {
        background: linear-gradient(180deg, #006fa3 0%, #005a85 100%) !important;
        border: 1px solid var(--atc-blue) !important;
        color: #ffffff !important;
        font-size: 0.84rem !important;
        font-weight: 700 !important;
        min-height: 2.35rem !important;
        padding: 0.4rem 0.65rem !important;
        border-radius: 9px !important;
        box-shadow: 0 2px 12px rgba(0, 159, 219, 0.25);
    }
    .st-key-filter_bar_refresh button:hover {
        background: linear-gradient(180deg, #0088c7 0%, #006fa3 100%) !important;
        border-color: var(--atc-blue-soft) !important;
        color: #ffffff !important;
    }
    .filter-field-label {
        color: var(--atc-text-muted);
        font-size: 0.68rem;
        font-weight: 700;
        letter-spacing: 0.1em;
        text-transform: uppercase;
        margin: 0.65rem 0 0.35rem 0;
        line-height: 1.2;
    }
    .filter-field-empty {
        color: var(--atc-text-muted);
        font-size: 0.86rem;
        margin: 0.45rem 0 0 0;
        padding: 0.55rem 0.65rem;
        border: 1px dashed var(--atc-border);
        border-radius: 8px;
        background: var(--atc-bg-elevated);
    }
    div[data-testid="stMultiSelect"] > div > div {
        min-height: 2.35rem;
        border-radius: 9px !important;
        border-color: var(--atc-border) !important;
        background: var(--atc-card) !important;
    }
    div[data-testid="stMultiSelect"] [data-baseweb="tag"] {
        font-size: 0.8rem !important;
        background: #eff6ff !important;
        border: 1px solid #bae6fd !important;
        color: var(--atc-blue-deep) !important;
    }
    .genie-prompt-label {
        color: var(--atc-text-muted);
        font-size: 0.78rem;
        font-weight: 700;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        margin: 0.35rem 0 0.25rem 0;
    }
    .genie-empty-state {
        color: var(--atc-text-muted);
        font-size: 0.88rem;
        line-height: 1.5;
        margin: 0.5rem 0;
        padding: 0.5rem 0.25rem;
    }

    .genie-section-intro {
        color: var(--atc-text-secondary);
        font-size: 0.95rem;
        line-height: 1.55;
        margin: 0 0 0.85rem 0;
        max-width: 900px;
    }
    .genie-footer-anchor { display: none; }
    .genie-footer-anchor + div [data-testid="stVerticalBlockBorderWrapper"] {
        background: var(--atc-card) !important;
        border: 1px solid var(--atc-border) !important;
        border-radius: 14px !important;
        padding: 1.15rem 1.25rem 1.05rem !important;
        box-shadow: var(--atc-shadow-sm);
    }
    .genie-footer-anchor + div [data-testid="stVerticalBlockBorderWrapper"] > div {
        gap: 0.65rem !important;
    }
    .genie-prompts-anchor { display: none; }
    .genie-prompts-anchor ~ div [data-testid="stHorizontalBlock"]:has(.stButton),
    .genie-footer-anchor + div [data-testid="stVerticalBlockBorderWrapper"] > div > [data-testid="stHorizontalBlock"]:has(.stButton) {
        align-items: stretch !important;
        gap: 0.55rem !important;
        margin-bottom: 0.15rem;
    }
    .genie-prompts-anchor ~ div [data-testid="stHorizontalBlock"]:has(.stButton) [data-testid="column"],
    .genie-footer-anchor + div [data-testid="stVerticalBlockBorderWrapper"] > div > [data-testid="stHorizontalBlock"]:has(.stButton) [data-testid="column"] {
        display: flex !important;
        flex-direction: column !important;
    }
    .genie-prompts-anchor ~ div [data-testid="stHorizontalBlock"]:has(.stButton) .stButton,
    .genie-footer-anchor + div [data-testid="stVerticalBlockBorderWrapper"] > div > [data-testid="stHorizontalBlock"]:has(.stButton) .stButton {
        flex: 1 1 auto;
        width: 100%;
    }
    .genie-prompts-anchor ~ div .stButton > button,
    .genie-footer-anchor + div .stButton > button {
        font-size: 0.8rem !important;
        min-height: 3.1rem !important;
        padding: 0.5rem 0.55rem !important;
        line-height: 1.3 !important;
        white-space: normal !important;
        height: 100% !important;
        display: inline-flex !important;
        align-items: center !important;
        justify-content: center !important;
        text-align: center !important;
    }
    .genie-footer-anchor + div [data-testid="stChatInput"] {
        margin-top: 0.35rem;
    }
    .genie-footer-anchor + div [data-testid="stChatInput"] textarea {
        border-color: var(--atc-border) !important;
        background: var(--atc-card) !important;
    }

    /* ── Executive one-pager ── */
    .summary-hero-band {
        margin-bottom: 0.25rem;
    }
    .summary-hero-copy {
        flex: 1 1 480px;
        min-width: 0;
    }
    .one-pager-title-row {
        display: flex;
        flex-wrap: wrap;
        align-items: flex-start;
        justify-content: space-between;
        gap: 1.25rem;
        margin: 0.25rem 0 1rem 0;
    }
    .one-pager-posture {
        display: flex;
        flex-direction: column;
        align-items: flex-end;
        gap: 0.4rem;
        flex: 0 0 auto;
        max-width: 280px;
        text-align: right;
    }
    .one-pager-meta {
        color: var(--atc-text-muted);
        font-size: 0.82rem;
        margin: 0.65rem 0 0 0;
        line-height: 1.4;
    }
    .hero-actions {
        display: flex;
        flex-direction: column;
        align-items: flex-end;
        gap: 0.45rem;
        margin-bottom: 0.5rem;
        text-align: right;
        width: 100%;
    }
    .summary-hero-side {
        display: flex;
        flex-direction: column;
        align-items: flex-end;
        width: 100%;
    }
    .hero-actions .posture-note {
        margin: 0;
        max-width: 240px;
    }
    div[class*="st-key-btn_ask_genie"] {
        width: 100%;
        margin-top: 0.15rem;
    }
    .st-key-btn_ask_genie button {
        background: linear-gradient(135deg, #009FDB 0%, #0077b3 100%) !important;
        border: 1px solid rgba(0, 159, 219, 0.55) !important;
        font-weight: 700 !important;
        letter-spacing: 0.02em;
        box-shadow: 0 4px 14px rgba(0, 159, 219, 0.25);
        width: 100% !important;
        min-height: 2.65rem !important;
    }
    .st-key-btn_ask_genie button:hover {
        border-color: #4dc4f0 !important;
        box-shadow: 0 6px 18px rgba(0, 159, 219, 0.35);
    }
    .ask-genie-scroll-anchor {
        scroll-margin-top: 1.5rem;
        height: 0;
        overflow: hidden;
    }
    .exec-stat-card-wrap {
        margin-bottom: 0.15rem;
    }
    div[class*="st-key-kpi_drill_"] button {
        background: #ffffff !important;
        border: 1px solid #93c5fd !important;
        color: var(--atc-blue-deep) !important;
        font-size: 0.78rem !important;
        font-weight: 600 !important;
        min-height: 2rem !important;
        padding: 0.3rem 0.5rem !important;
        margin-top: 0.35rem;
    }
    div[class*="st-key-kpi_drill_"] button:hover {
        background: #eff6ff !important;
        border-color: var(--atc-blue) !important;
        color: var(--atc-blue-deep) !important;
    }
    .block-section-label {
        color: var(--atc-blue-deep);
        font-size: 0.72rem;
        font-weight: 700;
        letter-spacing: 0.14em;
        text-transform: uppercase;
        margin: 1rem 0 0.5rem 0;
        line-height: 1.2;
    }
    .block-section-label.genie-col-label {
        margin-top: 1rem;
    }
    .content-split-anchor { display: none; }

    /* ── Genie side panel ── */
    .genie-panel-anchor { display: none; }
    .genie-panel-anchor + div [data-testid="stVerticalBlockBorderWrapper"] {
        background: var(--atc-card);
        border: 1px solid var(--atc-border) !important;
        border-radius: 14px !important;
        box-shadow: var(--atc-shadow);
        padding: 0.85rem 0.9rem 0.75rem !important;
        margin-top: 0;
    }
    .genie-panel-box { margin-bottom: 0.35rem; padding: 0 0.65rem; }
    .genie-panel-eyebrow {
        color: var(--atc-blue-deep);
        font-size: 0.72rem;
        font-weight: 700;
        letter-spacing: 0.14em;
        text-transform: uppercase;
        margin: 0 0 0.35rem 0;
    }
    .genie-panel-title {
        color: var(--atc-text);
        font-size: 1.15rem;
        font-weight: 700;
        margin: 0 0 0.25rem 0;
        line-height: 1.3;
    }
    .genie-panel-sub {
        color: var(--atc-text-muted);
        font-size: 0.86rem;
        margin: 0 0 0.65rem 0;
        line-height: 1.45;
        padding-bottom: 0.55rem;
        border-bottom: 1px solid var(--atc-border);
    }
    .genie-panel-empty {
        color: var(--atc-text-muted);
        font-size: 0.9rem;
        line-height: 1.5;
        margin: 0 0 0.65rem 0;
    }

    .nav-card-wrap {
        background: var(--atc-card);
        border: 1px solid var(--atc-border);
        border-radius: var(--atc-radius);
        padding: 1rem 1.1rem 0.65rem;
        height: 100%;
        min-height: 118px;
        display: flex;
        flex-direction: column;
        gap: 0.35rem;
        box-shadow: var(--atc-shadow-sm);
    }
    .nav-card-title {
        color: var(--atc-text);
        font-size: 0.98rem;
        font-weight: 700;
        margin: 0;
        line-height: 1.35;
    }
    .nav-card-desc {
        color: var(--atc-text-muted);
        font-size: 0.86rem;
        margin: 0 0 0.35rem 0;
        line-height: 1.45;
        flex: 1;
    }

    /* ── Bordered panels ── */
    div[data-testid="stVerticalBlockBorderWrapper"] {
        padding: 1.2rem 1.35rem 1.1rem !important;
        overflow: visible !important;
        border-color: var(--atc-border) !important;
        border-radius: 14px !important;
        background: var(--atc-card);
        box-shadow: var(--atc-shadow-sm);
    }
    div[data-testid="stVerticalBlockBorderWrapper"] > div {
        overflow: visible !important;
    }

    /* ── Columns & metrics ── */
    div[data-testid="column"] {
        display: flex;
        flex-direction: column;
        align-items: stretch;
        min-width: 0;
    }
    div[data-testid="column"] > div {
        width: 100%;
        min-width: 0;
    }

    /* CSS grids — equal height cards */
    .exec-stat-grid {
        display: grid;
        gap: 0.85rem;
        margin: 0 0 0.15rem 0;
        width: 100%;
    }
    .exec-stat-grid.cols-3 {
        grid-template-columns: repeat(3, minmax(0, 1fr));
    }
    @media (max-width: 1100px) {
        .exec-stat-grid.cols-3 { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    }
    @media (max-width: 720px) {
        .exec-stat-grid.cols-3 { grid-template-columns: 1fr; }
    }
    .signal-grid {
        display: grid;
        gap: 0.75rem;
        margin: 0 0 0.5rem 0;
        width: 100%;
    }
    .signal-grid.cols-3 {
        grid-template-columns: repeat(3, minmax(0, 1fr));
    }
    @media (max-width: 900px) {
        .signal-grid.cols-3 { grid-template-columns: 1fr; }
    }

    /* Equal-height chart panels */
    .chart-panel-marker { display: none; }
    .portfolio-visuals-grid { display: none; }
    .portfolio-visuals-grid + div[data-testid="stHorizontalBlock"] {
        align-items: stretch !important;
        gap: 0.65rem !important;
    }
    .portfolio-visuals-grid + div [data-testid="column"] {
        min-width: 0;
    }
    .portfolio-visuals-grid + div [data-testid="column"] > div {
        height: 100%;
    }
    .chart-panel-marker + div[data-testid="stVerticalBlockBorderWrapper"] {
        height: 100%;
        min-height: 400px;
        display: flex;
        flex-direction: column;
        overflow: hidden;
    }
    .chart-panel-marker.equal + div[data-testid="stVerticalBlockBorderWrapper"] {
        min-height: 500px;
    }
    .chart-panel-marker + div[data-testid="stVerticalBlockBorderWrapper"] > div {
        padding: 0 !important;
        gap: 0 !important;
    }
    .chart-panel-marker + div [data-testid="stPlotlyChart"] {
        flex: 1;
        min-height: 300px !important;
        padding: 0 0.65rem 0.35rem 0.65rem !important;
        margin-top: 0 !important;
    }
    .chart-panel-marker + div [data-testid="stPlotlyChart"] > div {
        margin-left: 0 !important;
        margin-right: 0 !important;
    }
    .chart-panel-marker + div [class*="st-key-"][class*="_explore_pick"] {
        padding: 0 0.85rem 0.75rem 0.85rem;
    }
    .chart-panel-marker + div [class*="st-key-"][class*="_explore_pick"] div[data-baseweb="select"] {
        font-size: 0.82rem !important;
    }

    div[data-testid="stMetric"] {
        background: var(--atc-card);
        border: 1px solid var(--atc-border);
        border-radius: var(--atc-radius);
        padding: 14px 16px 12px;
        border-top: 4px solid var(--atc-blue);
        min-height: 108px;
        height: 100%;
        box-sizing: border-box;
        box-shadow: var(--atc-shadow-sm);
    }
    div[data-testid="stMetric"] label,
    div[data-testid="stMetric"] label p,
    [data-testid="stMetricLabel"],
    [data-testid="stMetricLabel"] p {
        color: var(--atc-text-muted) !important;
        font-size: 0.76rem !important;
        font-weight: 700 !important;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        white-space: normal !important;
        overflow: visible !important;
        text-overflow: unset !important;
        word-wrap: break-word !important;
        line-height: 1.35 !important;
        max-width: 100% !important;
    }
    div[data-testid="stMetric"] [data-testid="stMetricValue"] {
        color: var(--atc-text) !important;
        font-size: 1.85rem !important;
        font-weight: 800 !important;
        letter-spacing: -0.02em;
    }
    div[data-testid="stMetric"] [data-testid="stTooltipIcon"] {
        color: var(--atc-blue-deep) !important;
        font-size: 1rem !important;
    }

    .stat-sub-metric {
        color: var(--atc-text-muted);
        font-size: 0.82rem;
        margin: -0.15rem 0 0.5rem 0;
        padding-left: 2px;
        line-height: 1.35;
    }

    /* Executive stat cards — CSS grid */
    .exec-stat-card {
        background: var(--atc-card);
        border: 1px solid var(--atc-border);
        border-radius: 12px;
        padding: 1rem 1.05rem 0.95rem;
        border-top: 4px solid var(--atc-green);
        min-height: 112px;
        height: 100%;
        box-sizing: border-box;
        display: flex;
        flex-direction: column;
        justify-content: flex-start;
        box-shadow: var(--atc-shadow-sm);
    }
    .exec-stat-card.info   { border-top-color: var(--atc-blue); }
    .exec-stat-card.purple { border-top-color: #9b8cff; }
    .exec-stat-card.ok     { border-top-color: var(--atc-green); }
    .exec-stat-card.crit   { border-top-color: #ff5c5c; }
    .exec-stat-card.warn   { border-top-color: #f5a623; }
    .exec-stat-label-row {
        display: flex;
        align-items: flex-start;
        justify-content: space-between;
        gap: 0.35rem;
        margin-bottom: 0.45rem;
    }
    .exec-stat-label {
        color: var(--atc-text-muted);
        font-size: 0.72rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.07em;
        line-height: 1.4;
        flex: 1;
    }
    .exec-stat-tip {
        position: relative;
        flex: 0 0 auto;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        cursor: help;
        z-index: 10;
    }
    .exec-stat-tip-icon {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        width: 1.2rem;
        height: 1.2rem;
        border-radius: 50%;
        border: 1px solid #93c5fd;
        background: #eff6ff;
        color: var(--atc-blue-deep);
        font-size: 0.68rem;
        font-weight: 800;
        font-style: italic;
        line-height: 1;
        font-family: Georgia, "Times New Roman", serif;
    }
    .exec-stat-tip::after {
        content: attr(data-tip);
        position: absolute;
        bottom: calc(100% + 10px);
        right: 0;
        width: min(280px, 70vw);
        padding: 0.7rem 0.85rem;
        background: #ffffff;
        border: 1px solid var(--atc-blue);
        border-radius: 10px;
        color: var(--atc-text);
        font-size: 0.82rem;
        font-weight: 400;
        font-style: normal;
        line-height: 1.5;
        letter-spacing: normal;
        text-transform: none;
        text-align: left;
        white-space: normal;
        box-shadow: var(--atc-shadow);
        opacity: 0;
        visibility: hidden;
        transform: translateY(4px);
        transition: opacity 0.18s ease, transform 0.18s ease, visibility 0.18s;
        pointer-events: none;
        z-index: 10000;
    }
    .exec-stat-tip::before {
        content: "";
        position: absolute;
        bottom: calc(100% + 4px);
        right: 0.45rem;
        border: 6px solid transparent;
        border-top-color: var(--atc-blue);
        opacity: 0;
        visibility: hidden;
        transition: opacity 0.18s ease, visibility 0.18s;
        pointer-events: none;
        z-index: 10001;
    }
    .exec-stat-tip:hover::after,
    .exec-stat-tip:focus-within::after {
        opacity: 1;
        visibility: visible;
        transform: translateY(0);
    }
    .exec-stat-tip:hover::before,
    .exec-stat-tip:focus-within::before {
        opacity: 1;
        visibility: visible;
    }
    .exec-stat-value {
        color: var(--atc-text);
        font-size: 1.85rem;
        font-weight: 800;
        line-height: 1.05;
        letter-spacing: -0.02em;
    }
    .exec-stat-sub {
        color: var(--atc-text-muted);
        font-size: 0.8rem;
        margin-top: 0.3rem;
        line-height: 1.35;
    }

    /* Streamlit metric / popover tooltips */
    [data-testid="stTooltipIcon"] {
        color: var(--atc-blue-deep) !important;
        font-size: 1rem !important;
    }
    [data-testid="stMetric"] [data-testid="stTooltipIcon"] {
        vertical-align: middle;
    }
    div[data-baseweb="popover"] {
        background: #ffffff !important;
        border: 1px solid var(--atc-border) !important;
        border-radius: 10px !important;
        box-shadow: var(--atc-shadow) !important;
        max-width: 320px !important;
    }
    div[data-baseweb="popover"] div {
        color: var(--atc-text) !important;
        font-size: 0.86rem !important;
        line-height: 1.5 !important;
    }

    .hero-stat-row-marker { display: none; }

    /* ── Signal cards ── */
    .signal-card {
        background: var(--atc-card);
        border: 1px solid var(--atc-border);
        border-radius: var(--atc-radius);
        padding: 1rem 1.1rem;
        min-height: 100px;
        height: 100%;
        box-sizing: border-box;
        display: flex;
        flex-direction: column;
        box-shadow: var(--atc-shadow-sm);
    }
    .signal-card.spacer { visibility: hidden; border: none; background: transparent; }
    .signal-card.crit { border-left: 4px solid var(--atc-red); }
    .signal-card.warn { border-left: 4px solid var(--atc-amber); }
    .signal-card.info { border-left: 4px solid var(--atc-blue); }
    .signal-card.ok   { border-left: 4px solid var(--atc-green); }
    .signal-card .sig-title {
        color: var(--atc-text);
        font-size: 1rem;
        font-weight: 700;
        margin: 0 0 0.35rem 0;
        line-height: 1.35;
    }
    .signal-card .sig-body {
        color: var(--atc-text-muted);
        font-size: 0.88rem;
        margin: 0;
        line-height: 1.5;
        flex: 1;
    }

    /* Genie panel internals */
    .genie-panel-box {
        margin-bottom: 0.5rem;
        padding: 0;
        border-bottom: 1px solid var(--atc-border);
        padding-bottom: 0.65rem;
    }
    .genie-panel-anchor + div .stButton > button {
        font-size: 0.78rem !important;
        padding: 0.45rem 0.55rem !important;
        min-height: 2.2rem !important;
        line-height: 1.25 !important;
        white-space: normal !important;
        height: auto !important;
    }
    [data-testid="stChatMessage"] {
        font-size: 0.9rem;
        line-height: 1.5;
    }
    [data-testid="stBottomBlockContainer"] {
        padding-bottom: 0.5rem;
    }

    /* ── Charts, tables, inputs ── */
    [data-testid="stPlotlyChart"] {
        min-height: 280px;
        border-radius: 8px;
        overflow: hidden;
    }
    [data-testid="stPlotlyChart"] .gtitle,
    [data-testid="stPlotlyChart"] .ytitle:empty,
    [data-testid="stPlotlyChart"] text:empty {
        display: none !important;
    }
    div[data-testid="stDataFrame"] {
        border: 1px solid var(--atc-border);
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
        color: var(--atc-text-muted) !important;
    }

    /* ── Buttons ── */
    .stButton > button {
        background: var(--atc-card) !important;
        border: 1px solid var(--atc-border) !important;
        color: var(--atc-text-secondary) !important;
        border-radius: 10px !important;
        font-size: 0.92rem !important;
        font-weight: 600 !important;
        padding: 0.55rem 0.85rem !important;
        min-height: 2.5rem;
        transition: border-color 0.15s, background 0.15s, color 0.15s !important;
        box-shadow: var(--atc-shadow-sm);
    }
    .stButton > button:hover {
        border-color: var(--atc-blue) !important;
        color: var(--atc-blue-deep) !important;
        background: #eff6ff !important;
    }
    .stLinkButton > a {
        font-size: 0.92rem !important;
        font-weight: 600 !important;
    }

    /* ── Sidebar ── */
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #ffffff 0%, #f8fafc 100%) !important;
        border-right: 1px solid var(--atc-border) !important;
        box-shadow: 2px 0 16px rgba(15, 23, 42, 0.06);
        min-width: 300px !important;
        width: 300px !important;
    }
    section[data-testid="stSidebar"] > div {
        background: transparent !important;
    }
    section[data-testid="stSidebar"] .block-container {
        padding: 1.35rem 1.1rem 1.5rem;
    }
    .sidebar-brand {
        background: linear-gradient(135deg, #eff6ff 0%, #f8fafc 100%);
        border: 1px solid #bae6fd;
        border-radius: 12px;
        padding: 1rem 1.05rem 0.9rem;
        margin-bottom: 1.1rem;
    }
    .sidebar-eyebrow {
        color: var(--atc-blue-deep);
        font-size: 0.72rem;
        font-weight: 800;
        letter-spacing: 0.2em;
        text-transform: uppercase;
        margin: 0 0 0.3rem 0;
    }
    .sidebar-title {
        color: var(--atc-text);
        font-size: 1.15rem;
        font-weight: 800;
        margin: 0;
        line-height: 1.25;
        letter-spacing: -0.02em;
    }
    .sidebar-sub {
        color: var(--atc-text-muted);
        font-size: 0.84rem;
        margin: 0.35rem 0 0 0;
        line-height: 1.4;
    }
    .sidebar-nav-label {
        color: var(--atc-blue-deep);
        font-size: 0.68rem;
        font-weight: 700;
        letter-spacing: 0.14em;
        text-transform: uppercase;
        margin: 0 0 0.4rem 0;
    }
    section[data-testid="stSidebar"] div[data-baseweb="select"] > div {
        background: var(--atc-card) !important;
        border: 1px solid var(--atc-border) !important;
        border-radius: 10px !important;
        min-height: 2.6rem !important;
    }
    section[data-testid="stSidebar"] div[data-baseweb="select"] span {
        color: var(--atc-text) !important;
        font-size: 0.92rem !important;
        font-weight: 600 !important;
    }
    section[data-testid="stSidebar"] .stLinkButton > a {
        background: var(--atc-card) !important;
        border: 1px solid var(--atc-border) !important;
        color: var(--atc-text-secondary) !important;
        border-radius: 10px !important;
        font-weight: 600 !important;
    }
    section[data-testid="stSidebar"] .stLinkButton > a:hover {
        border-color: var(--atc-blue) !important;
        color: var(--atc-blue-deep) !important;
        background: #eff6ff !important;
    }
    section[data-testid="stSidebar"] hr {
        border-color: var(--atc-border) !important;
        margin: 1rem 0 !important;
    }
    section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
    section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] {
        font-size: 0.92rem !important;
    }
    section[data-testid="stSidebar"] label {
        font-size: 0.9rem !important;
        color: var(--atc-text-secondary) !important;
    }
    div[data-testid="stRadio"] > label { display: none; }
    div[data-testid="stRadio"] [data-baseweb="radio"] { background: transparent; gap: 4px; }
    div[data-testid="stRadio"] label[data-baseweb="radio"] {
        background: var(--atc-bg-elevated);
        border: 1px solid var(--atc-border);
        border-radius: 10px;
        padding: 0.55rem 0.75rem;
        margin: 2px 0;
        font-size: 0.9rem;
        font-weight: 500;
        color: var(--atc-text-secondary);
        white-space: normal !important;
        overflow: visible !important;
        text-overflow: unset !important;
        line-height: 1.35 !important;
        min-height: 2.5rem;
        height: auto !important;
    }
    div[data-testid="stRadio"] label[data-baseweb="radio"]:has(input:checked) {
        background: #eff6ff;
        border-color: var(--atc-blue);
        color: var(--atc-blue-deep);
        font-weight: 600;
    }
    div[data-testid="stRadio"] label[data-baseweb="radio"] > div:first-child { display: none; }

    h3, [data-testid="stHeading"] { margin-top: 0 !important; padding-top: 0 !important; }
</style>
"""
