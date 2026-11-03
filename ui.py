"""Shared UI pieces used by every page: page setup, logo, profile menu,
disclaimer, and the sidebar date filter + time helpers.

Usage in a page:
    from ui import setup_page, page_header, render_disclaimer, sidebar_date_filter
"""
from datetime import timedelta
import html
from pathlib import Path
import pandas as pd
import streamlit as st
import base64
import streamlit.components.v1 as components

from db import get_user_client
from insights import INSIGHTS, NO_INSIGHT

# ------ COLOUR PALETTE -------
RED_01 = "#d93025"       #strong red
RED_02 = "#ff5757"       #softer red
RED_03 = "#ec7676"       #medium red
BLUE_01 = "#A0C8EB"      #logo blue
BLUE_02 = "#1f5f99"      #darker blue
BLUE_03 = "#6fbbdb"      #light blue
BLUE_04 = "#71a9dd"      #deeper blue (accent and header)
BLUE_05 = "#C3E8FA"      #medium blue (sidebar)
NAVY_01 = "#1F2A44"      #dark text colour
BLACK_01 = "#000000"
WHITE_01 = "#ffffff"
WHITE_02 = "#fce6de"
GREY_01 = "#afafaf"
ORANGE_01 = "#f79f3b"
GREEN_01 = "#87ae73"
PURPLE_01 = "#a47dab"

# ------- COLOUR ROLES (where colours from the palette are assigned to certain jobs) --------
# these are what should be imported to pages, not colours from the palette directly
HEADER_BG = BLUE_04          #header bar (darker than the logo as requested)
HEADER_TEXT = NAVY_01        #text and icons on the header
HEADER_HOVER = WHITE_01      #highlight when hovering over a header tab
SIDEBAR_BG = BLUE_05         #sidebar background lighterthan logo as requested
ALERT_COLOR = RED_01         #disclaimer icon and box
ALERT_TEXT = WHITE_01        #disclaimer text
SHADOW = BLACK_01            #disclaimer box shadow

# ------ Dark/Light Mode ------
THEMES = {
    "light": dict(
        header_bg=BLUE_04, header_text=NAVY_01, header_hover=WHITE_01,
        heading_text=BLUE_02,
        account_text="#4A7BB0", account_button="#6194C7",
        sidebar_bg=BLUE_05, card_bg="#f4f8fb", card_border="#cbd9e5",
        divider="#e5e9ed", dot="#c7c7c7",
        app_bg="#ffffff", text="#31333F", muted="#6b7280", input_bg="#ffffff",
    ),
    "dark": dict(
        header_bg="#14243a", header_text="#e6edf3", header_hover=WHITE_01,
        heading_text="#e6edf3",
        account_text="#e6edf3", account_button="#223148",
        sidebar_bg="#162033", card_bg="#1a2535", card_border="#2f3f55",
        divider="#2f3f55", dot="#5b6678",
        app_bg="#0e1621", text="#e6edf3", muted="#9aa8ba", input_bg="#223148",
    ),
}

def current_theme() -> str:
    return st.session_state.get("theme_mode", "light")

#student spending roles
GIRL_COLOR = RED_02
BOY_COLOR = BLUE_02
OTHER_COLOR = BLUE_03
AVERAGE_COLOR = BLACK_01    
AGE_GROUPS = ["17-20", "21-25", "26-30", "31-35"]
AGE_COLORS = [RED_02, GREEN_01, BLUE_03, PURPLE_01]

# --- CHART PALETTE (Chart series colours) ----
CHART_PALETTE = ["#5761F5", "#EF553B", "#00CC96", "#AB63FA", "#FFA15A", "#19D3F3", "#FF6692", "#B6E880", "#FF97FF", "#FECB52"]
CHART_CARD_BG = "#f4f8fb"
CHART_CARD_BORDER = "#cbd9e5"

# ------- LOGO -------
IMG_DIR = Path(__file__).parent / "assets"
LOGO_BADGE = IMG_DIR / "PPC_new_logo.svg"
COMPANY_NAME = "PPC Ltd."

# -------- DISCLAIMER --------
DISCLAIMER_TEXT = "Disclaimer! Insights provided by PPC Ltd. do not guarantee increased sales. "


@st.cache_data
def wide_logo(text_color: str) -> str:
    """Badge + company name as one wide SVG, returned as a data URI for st.logo."""
    badge = base64.b64encode(LOGO_BADGE.read_bytes()).decode()
    wide = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1890 567">'
        f'<image href="data:image/svg+xml;base64,{badge}" x="0" y="0" width="567" height="567"/>'
        f'<text x="620" y="385" font-size="300" font-weight="700" fill="{text_color}" '
        'font-family="Arial, Helvetica, sans-serif" textLength="1250" '
        f'lengthAdjust="spacingAndGlyphs">{COMPANY_NAME}</text></svg>'
    )
    return "data:image/svg+xml;base64," + base64.b64encode(wide.encode()).decode()


def apply_logo() -> None:
    """Wide logo when the sidebar is open, badge only when collapsed."""
    colour = THEMES[current_theme()]["header_text"]
    st.logo(wide_logo(colour), icon_image=str(LOGO_BADGE), size="large")    


DARK_CSS = """
<style>
/* page + text */
html, body, .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {
    background-color: var(--app-bg) !important; color: var(--text);
}
[data-testid="stMainBlockContainer"] :is(h1,h2,h3,h4,h5,h6,p,li,label,span,summary),
[data-testid="stSidebar"] :is(h1,h2,h3,h4,h5,h6,p,li,label,span),
[data-testid="stPopoverBody"] :is(h1,h2,h3,h4,h5,h6,p,li,label,span) {color: var(--text);}
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] * {color: var(--muted) !important;}
[data-testid="stMetric"] * {color: var(--text) !important;}

/* popovers, dropdowns, calendar picker */
[data-testid="stPopoverBody"] {
    background-color: var(--chart-card-bg) !important;
    border: 1px solid var(--chart-card-border);
}

/* inputs + buttons */
[data-baseweb="input"], [data-baseweb="base-input"],
[data-baseweb="select"] > div, [data-baseweb="textarea"] {background-color: var(--input-bg) !important;}
[data-baseweb="input"] input, [data-baseweb="select"] * {color: var(--text) !important;}
[data-testid="stBaseButton-secondary"], [data-testid="stBaseButton-pills"],
[data-testid="stPopoverButton"] {
    background-color: var(--input-bg); border-color: var(--chart-card-border);
}
[data-testid="stExpander"] details {
    background-color: var(--chart-card-bg); border-color: var(--chart-card-border);
}
.insight-pagination-dot.active {background-color: #6fbbdb;}

/* charts and tables draw to canvas, so CSS can't recolour them directly: flip them */
[data-testid="stVegaLiteChart"], [data-testid="stDataFrame"] {
    filter: invert(0.92) hue-rotate(180deg);
}

/* the heatmap gets its own dark colours (set in ops_hrs.py), so don't flip it */
.st-key-chart-card-demand-heatmap [data-testid="stVegaLiteChart"] {
    filter: none !important;
}

/* sidebar filter boxes: only the input boxes themselves, not their labels */
[data-testid="stWidgetLabel"],
[data-testid="stWidgetLabel"] * {
    background-color: transparent !important;
}
[data-testid="stDateInput"] [data-baseweb="input"],
[data-testid="stDateInput"] [data-baseweb="base-input"],
[data-testid="stDateInput"] input,
[data-testid="stSelectbox"] [data-baseweb="select"] > div,
[data-testid="stSelectbox"] input,
[data-testid="stTextInput"] [data-baseweb="input"],
[data-testid="stTextInput"] [data-baseweb="base-input"],
[data-testid="stTextInput"] input,
[data-testid="stNumberInput"] [data-baseweb="input"],
[data-testid="stNumberInput"] input {
    background-color: var(--input-bg) !important;
    color: var(--text) !important;
    border-color: var(--chart-card-border) !important;
}

[data-testid="stDateInput"] svg,
[data-testid="stSelectbox"] svg {
    fill: var(--text) !important;
    color: var(--text) !important;
}

[data-testid="stElementToolbar"] {background-color: var(--input-bg) !important;}

/* dark everything inside the filter widgets (boxes, icon areas, inner wrappers) */
html body :is([data-testid="stSidebar"], [data-testid="stMain"]) :is(
    [data-testid="stDateInput"], [data-testid="stSelectbox"],
    [data-testid="stTextInput"], [data-testid="stNumberInput"]
) :is(div, input) {
    background-color: var(--input-bg) !important;
    color: var(--text) !important;
    border-color: var(--chart-card-border) !important;
}

/* clear label rows (Pharmacy, Select date range, ...), must come AFTER rule 1 */
html body :is([data-testid="stSidebar"], [data-testid="stMain"]) [data-testid="stWidgetLabel"],
html body :is([data-testid="stSidebar"], [data-testid="stMain"]) [data-testid="stWidgetLabel"] :is(div, p, span, label),
html body :is([data-testid="stSidebar"], [data-testid="stMain"]) [data-testid="stTooltipHoverTarget"],
html body :is([data-testid="stSidebar"], [data-testid="stMain"]) [data-testid="stTooltipHoverTarget"] :is(div, span) {
    background: transparent !important;
    background-color: transparent !important;
    box-shadow: none !important;
    border: none !important;
}

/* the round profile button, top right */
html body .st-key-account_menu button {
    background-color: var(--input-bg) !important;
    border: 1px solid var(--chart-card-border) !important;
}
html body .st-key-account_menu button :is([data-testid="stIconMaterial"], svg, span) {
    color: var(--text) !important;
    fill: var(--text) !important;
}

/* pop-ups drawn outside the page: date picker calendar + Pharmacy dropdown list */
html body div:has([role="listbox"], [id$="-calendar"]):not(:has([data-testid="stMain"], [data-testid="stSidebar"], [data-testid="stHeader"])),
html body div:has([role="listbox"], [id$="-calendar"]):not(:has([data-testid="stMain"], [data-testid="stSidebar"], [data-testid="stHeader"]))
    :is(div, ul, li, span, p, button, label):not([aria-selected="true"], [aria-selected="true"] *) {
    background-color: var(--input-bg) !important;
    color: var(--text) !important;
    border-color: var(--chart-card-border) !important;
}

/* selected dates (start / end) stay blue */
html body div:has([id$="-calendar"]):not(:has([data-testid="stMain"], [data-testid="stSidebar"], [data-testid="stHeader"]))
    :is([aria-selected="true"], [aria-selected="true"] *) {
    background-color: #316ba1 !important;
    color: #ffffff !important;
}

/* selected + hovered options in the Pharmacy list */
html body div:has([role="listbox"]):not(:has([data-testid="stMain"], [data-testid="stSidebar"], [data-testid="stHeader"]))
    [role="option"]:is([aria-selected="true"], :hover),
html body div:has([role="listbox"]):not(:has([data-testid="stMain"], [data-testid="stSidebar"], [data-testid="stHeader"]))
    [role="option"]:is([aria-selected="true"], :hover) * {
    background-color: #2f4566 !important;
    color: var(--text) !important;
}

/* arrows and chevrons inside the pop-ups */
html body div:has([role="listbox"], [id$="-calendar"]):not(:has([data-testid="stMain"], [data-testid="stSidebar"], [data-testid="stHeader"])) svg {
    fill: var(--text) !important;
}

/* expander header ("Show chart data"): stay dark whether hovered, focused, open or closed */
html body [data-testid="stExpander"] summary,
html body [data-testid="stExpander"] details[open] > summary,
html body [data-testid="stExpander"] summary:is(:focus, :active, :focus-visible) {
    background-color: var(--chart-card-bg) !important;
    color: var(--text) !important;
}

/* slightly lighter on hover so it still feels interactive */
html body [data-testid="stExpander"] summary:hover {
    background-color: var(--input-bg) !important;
}

/* arrow and label inside the header */
html body [data-testid="stExpander"] summary :is(span, p, div) {
    color: var(--text) !important;
}
html body [data-testid="stExpander"] summary svg {
    fill: var(--text) !important;
    color: var(--text) !important;
}

/* chart toolbar (download / fullscreen icons) */
html body [data-testid="stElementToolbar"] {
    background-color: var(--chart-card-bg) !important;
    border: 1px solid var(--chart-card-border) !important;
    border-radius: 8px;
    box-shadow: none !important;
}
html body [data-testid="stElementToolbar"] :is(div, button, [data-testid="stElementToolbarButton"]) {
    background-color: transparent !important;
    border-color: transparent !important;
}
html body [data-testid="stElementToolbar"] button:hover {
    background-color: var(--input-bg) !important;
}
html body [data-testid="stElementToolbar"] :is(svg, span, [data-testid="stIconMaterial"]) {
    color: var(--text) !important;
    fill: var(--text) !important;
}

/* the little "Fullscreen" / "Download" tooltip that appears on hover */
html body :is([data-testid="stTooltipContent"], [data-baseweb="tooltip"]),
html body :is([data-testid="stTooltipContent"], [data-baseweb="tooltip"]) :is(div, p, span) {
    background-color: var(--input-bg) !important;
    color: var(--text) !important;
    border: none !important;
}

/* full-screen view of a chart or table: the frame around it */
html body [data-testid="stFullScreenFrame"] {
    background-color: var(--chart-card-bg) !important;
}

/* pill buttons (Promotions page brackets): found by widget key, so it works whatever Streamlit calls them */
html body :is(.st-key-promo_selected_brackets, [data-testid="stButtonGroup"]) button {
    background-color: var(--input-bg) !important;
    border: 1px solid var(--chart-card-border) !important;
    color: var(--text) !important;
}
html body :is(.st-key-promo_selected_brackets, [data-testid="stButtonGroup"]) button :is(p, span, div) {
    color: var(--text) !important;
}
html body :is(.st-key-promo_selected_brackets, [data-testid="stButtonGroup"]) button:hover {
    background-color: #2f4566 !important;
    border-color: #6fbbdb !important;
}

/* selected pills */
html body :is(.st-key-promo_selected_brackets, [data-testid="stButtonGroup"]) button:is(
    [aria-checked="true"], [aria-pressed="true"], [kind="pillsActive"],
    [data-testid="stBaseButton-pillsActive"]
) {
    background-color: #1f5f99 !important;
    border-color: #6fbbdb !important;
    color: #ffffff !important;
}
html body :is(.st-key-promo_selected_brackets, [data-testid="stButtonGroup"]) button:is(
    [aria-checked="true"], [aria-pressed="true"], [kind="pillsActive"],
    [data-testid="stBaseButton-pillsActive"]
) :is(p, span, div) {
    color: #ffffff !important;
}

html body [data-testid="stBaseButton-pills"] :is(p, span, div) {
    color: var(--text) !important;
}

/* table toolbar: it sits inside the flipped table, so flip it back */
html body [data-testid="stDataFrame"] [data-testid="stElementToolbar"] {
    filter: invert(0.92) hue-rotate(180deg);
}

/* links (e.g. emails in the user details) were dark blue on dark */
html body [data-testid="stMain"] a,
html body [data-testid="stMain"] a :is(p, span, div) {
    color: #6fbbdb !important;
}

/* dialogs (st.dialog): drawn outside stMain, so they need their own rules */
html body [data-testid="stDialog"] [role="dialog"] {
    background-color: var(--chart-card-bg) !important;
    border: 1px solid var(--chart-card-border) !important;
    color: var(--text) !important;
}

/* title, labels, captions, messages (but not text inside buttons) */
html body [data-testid="stDialog"] [role="dialog"]
    :is(h1, h2, h3, h4, h5, h6, p, li, label, span, div):not(button *) {
    color: var(--text) !important;
}
html body [data-testid="stDialog"] [data-testid="stCaptionContainer"] * {
    color: var(--muted) !important;
}

/* close (X) button */
html body [data-testid="stDialog"] button[aria-label="Close"] :is(svg, span) {
    color: var(--text) !important;
    fill: var(--text) !important;
}

/* tabs */
html body [data-testid="stDialog"] [data-baseweb="tab-list"] {
    background-color: transparent !important;
}
html body [data-testid="stDialog"] [data-baseweb="tab"],
html body [data-testid="stDialog"] [data-baseweb="tab"] :is(p, span, div) {
    background-color: transparent !important;
    color: var(--muted) !important;
}
html body [data-testid="stDialog"] [data-baseweb="tab"][aria-selected="true"],
html body [data-testid="stDialog"] [data-baseweb="tab"][aria-selected="true"] :is(p, span, div) {
    color: #6fbbdb !important;
}
html body [data-testid="stDialog"] [data-baseweb="tab-highlight"] {
    background-color: #6fbbdb !important;
}
html body [data-testid="stDialog"] [data-baseweb="tab-border"] {
    background-color: var(--chart-card-border) !important;
}

/* the form box around the inputs */
html body [data-testid="stDialog"] [data-testid="stForm"] {
    background-color: transparent !important;
    border-color: var(--chart-card-border) !important;
}

/* inputs, including the password eye button area */
html body [data-testid="stDialog"] :is([data-baseweb="input"], [data-baseweb="base-input"]),
html body [data-testid="stDialog"] [data-baseweb="input"] :is(div, input, button) {
    background-color: var(--input-bg) !important;
    color: var(--text) !important;
    border-color: var(--chart-card-border) !important;
}
html body [data-testid="stDialog"] [data-baseweb="input"] svg {
    fill: var(--text) !important;
    color: var(--text) !important;
}

/* secondary buttons (e.g. Cancel in the delete dialog) */
html body [data-testid="stDialog"] [data-testid="stBaseButton-secondary"] {
    background-color: var(--input-bg) !important;
    border-color: var(--chart-card-border) !important;
}
html body [data-testid="stDialog"] [data-testid="stBaseButton-secondary"] :is(p, span) {
    color: var(--text) !important;
}

/* dialog inputs: whole input row incl. the password eye, plus a darker border */
html body [data-testid="stDialog"] [data-testid="stTextInputRootElement"],
html body [data-testid="stDialog"] [data-testid="stTextInputRootElement"] * {
    background-color: var(--input-bg) !important;
    color: var(--text) !important;
}
html body [data-testid="stDialog"] [data-testid="stTextInputRootElement"] {
    border: 1px solid var(--chart-card-border) !important;
    box-shadow: none !important;
}
html body [data-testid="stDialog"] [data-testid="stTextInputRootElement"]:focus-within {
    border-color: #316ba1 !important;
}
html body [data-testid="stDialog"] [data-testid="stTextInputRootElement"] :is([data-baseweb="base-input"], input) {
    border: none !important;
    box-shadow: none !important;
    outline: none !important;
}

/* the eye (show/hide password) button and its icon */
html body [data-testid="stDialog"] [data-testid="stTextInputRootElement"] button {
    border: none !important;
}
html body [data-testid="stDialog"] [data-testid="stTextInputRootElement"] button svg {
    fill: var(--muted) !important;
    color: var(--muted) !important;
}
html body [data-testid="stDialog"] [data-testid="stTextInputRootElement"] button:hover svg {
    fill: var(--text) !important;
    color: var(--text) !important;
}

/* dataframe column visibility menu (eye icon): portalled outside the app */
html body [data-testid="stDataFrameColumnVisibilityMenu"],
html body [data-testid="stDataFrameColumnVisibilityMenu"] :is(div, label, span, p) {
    background-color: var(--input-bg) !important;
    color: var(--text) !important;
    border-color: var(--chart-card-border) !important;
}
html body [data-testid="stDataFrameColumnVisibilityMenu"] {
    border: 1px solid var(--chart-card-border) !important;
    box-shadow: 0 4px 16px rgba(0, 0, 0, 0.5) !important;
    border-radius: 8px;
}

/* divider under "Select all" */
html body [data-testid="stDataFrameColumnVisibilityMenu"] :is(hr, [role="separator"]) {
    background-color: var(--chart-card-border) !important;
    border-color: var(--chart-card-border) !important;
}

/* row hover */
html body [data-testid="stDataFrameColumnVisibilityMenu"] label:hover,
html body [data-testid="stDataFrameColumnVisibilityMenu"] label:hover :is(div, span) {
    background-color: #2f4566 !important;
}

/* unchecked boxes: dark fill, visible border */
html body [data-testid="stDataFrameColumnVisibilityMenu"] label:has(input:not(:checked)) > span:first-child,
html body [data-testid="stDataFrameColumnVisibilityMenu"] label:has(input:not(:checked)) > div:first-child {
    background-color: var(--chart-card-bg) !important;
    border-color: var(--muted) !important;
}

/* checked and "select all" (mixed) boxes stay blue */
html body [data-testid="stDataFrameColumnVisibilityMenu"] label:has(input:checked, input[aria-checked="mixed"]) > span:first-child,
html body [data-testid="stDataFrameColumnVisibilityMenu"] label:has(input:checked, input[aria-checked="mixed"]) > div:first-child {
    background-color: #316ba1 !important;
    border-color: #316ba1 !important;
}

/* row hover */
html body :is([data-baseweb="popover"], [data-testid="stPopoverBody"]):not(:has([class*="st-key-insight_popup_"])) label:not(:has(input[role="switch"], [data-testid="stToggle"])):hover,
html body :is([data-baseweb="popover"], [data-testid="stPopoverBody"]):not(:has([class*="st-key-insight_popup_"])) label:not(:has(input[role="switch"], [data-testid="stToggle"])):hover :is(div, span) {
    background-color: #2f4566 !important;
}

/* the white card itself: soft border and shadow */
html body [data-baseweb="popover"]:not(:has([data-testid="stPopoverBody"])) > div {
    border: 1px solid var(--chart-card-border) !important;
    box-shadow: 0 4px 16px rgba(0, 0, 0, 0.5) !important;
}

/* unchecked checkbox boxes: dark fill with a visible border */
html body [data-baseweb="popover"]:not(:has([data-testid="stPopoverBody"]))
    label:has(input[aria-checked="false"]) > span:first-child {
    background-color: var(--chart-card-bg) !important;
    border-color: var(--muted) !important;
}

/* checked boxes keep the blue fill (the generic rule above would otherwise flatten it) */
html body [data-baseweb="popover"]:not(:has([data-testid="stPopoverBody"]))
    label:has(input[aria-checked="true"], input[aria-checked="mixed"]) > span:first-child {
    background-color: #316ba1 !important;
    border-color: #316ba1 !important;
}

/* hover on a row */
html body [data-baseweb="popover"]:not(:has([data-testid="stPopoverBody"])) label:hover,
html body [data-baseweb="popover"]:not(:has([data-testid="stPopoverBody"])) label:hover :is(div, span) {
    background-color: #2f4566 !important;
}

/* chart hover tooltip: drawn on <body>, outside the flipped chart, so it needs its own dark colours */
html body :is(#vg-tooltip-element, .vg-tooltip) {
    background-color: var(--input-bg) !important;
    border: 1px solid var(--chart-card-border) !important;
    color: var(--text) !important;
    box-shadow: 0 4px 16px rgba(0, 0, 0, 0.5) !important;
}
html body :is(#vg-tooltip-element, .vg-tooltip) :is(table, tr, td, th, div, span, h2) {
    background-color: transparent !important;
    color: var(--text) !important;
}
html body :is(#vg-tooltip-element, .vg-tooltip) td.key {
    color: var(--muted) !important;
}
html body :is(#vg-tooltip-element, .vg-tooltip) td.value {
    color: var(--text) !important;
}

/* table search box */
html body [data-testid="stDataFrame"] :is([class*="gdg-search"], [class*="search-bar"]) :is(input, div, span, p, label) {
    color: #000000 !important;
    -webkit-text-fill-color: #000000 !important;
    opacity: 1 !important;
}
html body [data-testid="stDataFrame"] :is([class*="gdg-search"], [class*="search-bar"]) input::placeholder {
    color: #000000 !important;
    -webkit-text-fill-color: #000000 !important;
    opacity: 1 !important;
}

/* secondary buttons in the main area (All / None etc.): clear hover state */
html body [data-testid="stMain"] [data-testid="stBaseButton-secondary"]:hover {
    background-color: #3a6ea5 !important;
    border-color: #6fbbdb !important;
    color: #ffffff !important;
}
html body [data-testid="stMain"] [data-testid="stBaseButton-secondary"]:hover :is(p, span, svg, [data-testid="stIconMaterial"]) {
    color: #ffffff !important;
    fill: #ffffff !important;
}

</style>
"""


def enable_header_shrink() -> None:
    """Resize the shell while scrolling without animating during page reruns."""
    st.markdown(
        """
        <style>
        body.ppc-scroll-transition [data-testid="stHeader"],
        body.ppc-scroll-transition [data-testid="stHeaderLogo"],
        body.ppc-scroll-transition [data-testid="stSidebarHeader"],
        body.ppc-scroll-transition [data-testid="stSidebarLogo"],
        body.ppc-scroll-transition [data-testid="stHeader"] a,
        body.ppc-scroll-transition [data-testid="stHeader"] a p,
        body.ppc-scroll-transition [data-testid="stHeader"] a span {
            transition: height .25s ease, min-height .25s ease, font-size .25s ease;
        }

        body.ppc-scroll-transition .st-key-account_menu {transition: translate .25s ease;}
        body.ppc-compact.ppc-ready [data-testid="stHeader"] {height: 3.75rem !important;}
        body.ppc-compact.ppc-ready [data-testid="stHeaderLogo"] {
            height: 3rem !important;
            width: auto !important;
        }
        body.ppc-compact.ppc-ready [data-testid="stSidebarHeader"] {min-height: 3.75rem;}
        [data-testid="stSidebar"][aria-expanded="true"] [data-testid="stSidebarLogo"] {
            height: 4rem !important;
            width: auto !important;
        }
        body.ppc-compact.ppc-ready .st-key-account_menu {translate: 0 -0.875rem;}
        body.ppc-compact.ppc-ready [data-testid="stHeader"] a,
        body.ppc-compact.ppc-ready [data-testid="stHeader"] a p,
        body.ppc-compact.ppc-ready [data-testid="stHeader"] a span {
            font-size: 1.05rem !important;
        }
        [data-testid="stElementContainer"]:has(iframe[height="0"]) {
            position: absolute; width: 0; height: 0; overflow: hidden;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
    components.html(
        """
        <script>
        const win = window.parent;
        const doc = win.document;
        let transitionTimer;
        const sync = (element, animate) => {
            const y = element ? element.scrollTop : 0;
            if (animate) doc.body.classList.add('ppc-scroll-transition');
            doc.body.classList.toggle('ppc-compact', y > 0);
            doc.body.classList.add('ppc-ready');
            if (animate) {
                clearTimeout(transitionTimer);
                transitionTimer = setTimeout(() => {
                    doc.body.classList.remove('ppc-scroll-transition');
                }, 300);
            }
        };
        if (win.__ppcHeaderShrinkHandler) {
            doc.removeEventListener('scroll', win.__ppcHeaderShrinkHandler, true);
        }
        win.__ppcHeaderShrinkHandler = (event) => {
            const target = event.target === doc ? doc.documentElement : event.target;
            if (target && typeof target.scrollTop === 'number') sync(target, true);
        };
        doc.addEventListener('scroll', win.__ppcHeaderShrinkHandler, true);

        win.__ppcHeaderShrinkSync = () => {
            const elements = [
                doc.querySelector('[data-testid="stMain"]'),
                doc.querySelector('[data-testid="stAppViewContainer"]'),
                doc.documentElement
            ];
            const element = elements.find((candidate) => candidate && candidate.scrollTop > 0) ||
                elements.find((candidate) => candidate);
            sync(element, false);
        };
        win.__ppcHeaderShrinkSync();
        </script>
        """,
        height=0,
    )

def apply_navigation_theme() -> None:
    """Apply shell colors before the selected navigation page is rendered."""
    t = THEMES[current_theme()]
    st.markdown(
        f"""
        <style>
        html, body, .stApp, [data-testid="stAppViewContainer"],
        [data-testid="stMain"] {{
            background-color: {t['app_bg']} !important;
            color: {t['text']};
        }}
        [data-testid="stHeader"] {{
            height: 5.5rem !important;
            background-color: {t['header_bg']} !important;
            opacity: 1 !important;
            visibility: visible !important;
            z-index: 999999 !important;
        }}
        [data-testid="stHeaderLogo"] {{
            height: 4.5rem !important;
            max-width: none;
        }}
        [data-testid="stSidebar"],
        [data-testid="stSidebarContent"],
        [data-testid="stSidebarHeader"] {{
            background-color: {t['sidebar_bg']} !important;
        }}
        [data-testid="stSidebar"] {{
            position: fixed !important;
            top: 0 !important;
            bottom: 0 !important;
            height: 100vh !important;
            z-index: 1000001 !important;
        }}
        [data-testid="stSidebarHeader"] {{
            min-height: 5.5rem !important;
        }}
        [data-testid="stSidebarLogo"] {{
            height: 4rem !important;
            max-width: none;
        }}
        [data-testid="stHeader"] a,
        [data-testid="stHeader"] button,
        [data-testid="stHeader"] span,
        [data-testid="stHeader"] p,
        [data-testid="stHeader"] svg {{
            color: {t['header_text']} !important;
            fill: {t['header_text']} !important;
            visibility: visible !important;
            opacity: 1 !important;
        }}
        [data-testid="stHeader"] a,
        [data-testid="stHeader"] a p,
        [data-testid="stHeader"] a span {{
            font-size: 1.25rem !important;
            font-weight: 600 !important;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )

def apply_theme() -> None:
    """Shared look (header bar colors, nav size). Colours come from the THEME block at the top of this file."""
    t = THEMES[current_theme()]
    st.markdown(
        f"<style>:root {{ --header-bg: {t['header_bg']}; --header-text:{t['header_text']};"
        f"--header-hover: {t['header_hover']}; --shadow: {SHADOW}; --sidebar-bg: {t['sidebar_bg']};"
        f"--chart-card-bg: {t['card_bg']}; --chart-card-border: {t['card_border']};"
        f"--divider: {t['divider']}; --dot: {t['dot']}; --app-bg: {t['app_bg']};"
        f"--text: {t['text']}; --muted: {t['muted']}; --input-bg: {t['input_bg']};"
        f"--heading-text: {t['heading_text']}; --interactive-text: {t['heading_text']};"
        f"--account-text: {t['account_text']}; --account-button: {t['account_button']}}}"
        f'[data-testid="stMainBlockContainer"] :is(h1, h2, h3, h4, h5, h6) '
        f'{{ color: {t["heading_text"]} !important; }}</style>',
        unsafe_allow_html=True
    )

    st.markdown(
        """
        <style>
        [data-testid="stHeader"] {height: 5.5rem; background-color: var(--header-bg)  !important;}
        [data-testid="stHeaderLogo"] {height: 4.5rem; max-width: none;}
        [data-testid="stSidebar"],
        [data-testid="stSidebarContent"] {background-color: var(--sidebar-bg);}
        [data-testid="stSidebar"] {
            position: fixed !important;
            top: 0 !important;
            bottom: 0 !important;
            left: 0 !important;
            height: 100vh !important;
            width: min(18.75rem, 85vw) !important;
            min-width: min(17rem, 85vw) !important;
            max-width: min(37.5rem, 85vw) !important;
            box-sizing: border-box;
            transform: translateX(0) !important;
            transition: transform .3s ease !important;
            overflow: hidden;
            z-index: 1000001 !important;
        }
        [data-testid="stSidebar"][aria-expanded="false"] {
            transform: translateX(-100%) !important;
        }
        [data-testid="stSidebar"][aria-expanded="true"] {min-width: min(17rem, 85vw) !important;}
        [data-testid="stSidebarCollapseButton"],
        [data-testid="stSidebarCollapseButton"] button {opacity: 1 !important; visibility: visible !important;}     
        [data-testid="stSidebarHeader"] {
            position: relative;
            z-index: 1000000;
            height: auto;
            min-height: 5.5rem;
            align-items: center;
            background-color: var(--sidebar-bg);
        }
        .stApp:has([data-testid="stSidebar"][aria-expanded="true"])
            [data-testid="stToolbar"] .rc-overflow {
            margin-left: min(18.75rem, 85vw) !important;
        }
        [data-testid="stToolbar"] .rc-overflow {
            transition: margin-left .3s ease;
        }
        [data-testid="stSidebarLogo"] {height: 4rem; max-width: none; width: auto; flex-shrink: 0;}
        [data-testid="stPopoverBody"]:has([class*="st-key-insight_popup_"]) {
            width: max-content; min-width: min(20rem, calc(100vw - 2rem));
            max-width: min(32rem, calc(100vw - 2rem));
            height: auto !important;
            max-height: none !important;
            overflow: visible !important;
            padding: 1rem 1.25rem 1.5rem !important;
            box-sizing: border-box;}
        [data-testid="stPopoverBody"]:has([class*="st-key-insight_popup_"]) > div {
            max-height: none !important; overflow: visible !important;}
        [data-testid="stPopoverBody"]:has([class*="st-key-insight_popup_"]) [data-testid="stVerticalBlock"] {
            padding-bottom: 0.5rem;}
        div[data-baseweb="popover"]:has(
            [data-testid="stPopoverBody"] [class*="st-key-insight_popup_"]
        ) {
            max-height: none !important; overflow: visible !important;}
        [data-testid="stHeader"] {
            z-index: 999999 !important;
        }
        [data-testid="stPopoverBody"]:has([class*="st-key-insight_popup_"]) {
            z-index: 999998 !important;
            padding-bottom: 0 !important;
        }
        [data-testid="stPopoverBody"]:has([class*="st-key-insight_popup_"]) > div {
            padding-bottom: 0 !important;
        }
        .st-key-settings-account-card {
            border-color: var(--chart-card-border) !important;
        }
        .st-key-settings-account-card :is(p, strong, label, span) {
            color: var(--account-text) !important;
            -webkit-text-fill-color: var(--account-text) !important;
        }
        .st-key-settings-account-card [data-testid="stBaseButton-primary"] {
            background-color: var(--account-button) !important;
            border-color: var(--account-button) !important;
            border-radius: 0.5rem !important;
        }
        .st-key-settings-account-card [data-testid="stBaseButton-primary"],
        .st-key-settings-account-card [data-testid="stBaseButton-primary"] * {
            color: #ffffff !important;
            -webkit-text-fill-color: #ffffff !important;
        }
        div[class*="st-key-insight_"] [data-testid="stPopoverButton"] {
            width: 7rem !important;
            min-width: 7rem !important;
            height: 2.5rem;
            padding: 0 0.75rem !important;
        }
        html body div[class*="st-key-insight_"] [data-testid="stPopoverButton"],
        html body div[class*="st-key-insight_"] [data-testid="stPopoverButton"] * {
            color: var(--interactive-text) !important;
            -webkit-text-fill-color: var(--interactive-text) !important;
        }
        div[class*="st-key-insight_popup_"] {
            padding: 0.5rem 0.4rem 0;
        }
        div[class*="st-key-insight_popup_"],
        div[class*="st-key-insight_pager_content_"],
        div[class*="st-key-insight_pagination_"] {
            padding-bottom: 0 !important;
        }
        div[class*="st-key-insight_pager_content_"] {
            display: flex;
            flex-direction: column;
            gap: 0 !important;
        }
        .insight-page-deck {
            display: grid;
            grid-template-areas: "page";
            grid-template-columns: minmax(0, 1fr);
        }
        .insight-page-deck > section {
            grid-area: page;
            min-width: 0;
            visibility: hidden;
        }
        .insight-page-deck > section.active {
            visibility: visible;
        }
        .insight-page-deck h4 {
            margin: 0 0 0.5rem;
        }
        .insight-page-deck h4 a {
            display: none !important;
        }
        .insight-page-deck p {
            margin: 0;
        }
        .insight-single-footer {
            height: 3.25rem;
            flex: 0 0 3.25rem;
        }
        .insight-pagination-dots {
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 0.4rem;
            min-height: 2.5rem;
        }
        .insight-pagination-dot {
            width: 0.45rem;
            height: 0.45rem;
            border-radius: 50%;
            background-color: var(--dot);
        }
        .insight-pagination-dot.active {
            background-color: var(--header-bg);
        }
        div[class*="st-key-insight_pagination_"] {
            padding-top: 0.75rem;
        }
        div[data-testid="stLayoutWrapper"]:has(
            > div[class*="st-key-insight_pagination_"]
        ) {
            margin-top: 0 !important;
        }
        div[class*="st-key-insight_pager_controls_"] {
            min-height: 2.5rem;
            width: 100%;
        }
        div[class*="st-key-insight_previous_"] button,
        div[class*="st-key-insight_next_"] button {
            width: 2rem;
            min-width: 2rem;
            height: 2rem;
            padding: 0 !important;
            border: none !important;
            box-shadow: none !important;
        }
        div[class*="st-key-insight_previous_"] button > div,
        div[class*="st-key-insight_next_"] button > div {
            position: relative;
            width: 100%;
            height: 100%;
        }
        div[class*="st-key-insight_previous_"] [data-testid="stIconMaterial"],
        div[class*="st-key-insight_next_"] [data-testid="stIconMaterial"] {
            position: absolute;
            top: 50%;
            left: 50%;
            width: 1.5rem;
            height: 1.5rem;
            font-size: 1.5rem !important;
            line-height: 1.5rem !important;
            transform: translate(-50%, -50%);
        }

.metric-card {
    position: relative; cursor: default; padding: 0.15rem 0.25rem 0.9rem;
    container-type: inline-size;
}

.metric-card .metric-label {
    font-size: 0.875rem;                    /* fallback for old browsers */
    font-size: min(0.875rem, 13cqw);        /* shrinks with the card, same as the value */
    color: var(--muted); line-height: 1.4;
    white-space: nowrap;
}

.metric-card .metric-value {
    font-size: 1.5rem;                      /* fallback for old browsers */
    font-size: min(1.5rem, 22cqw);          /* shrinks with the card, never bigger than 1.5rem */
    line-height: 1.25; color: var(--text);
    white-space: nowrap;
}
.metric-card .metric-tooltip {
    position: absolute; top: calc(100% + 0.4rem); left: 0.25rem;
    display: none; gap: 0.75rem; align-items: baseline;
    padding: 0.5rem 0.75rem;
    background: var(--input-bg); color: var(--text);
    border: 1px solid var(--chart-card-border); border-radius: 8px;
    box-shadow: 0 2px 8px color-mix(in srgb, var(--shadow) 15%, transparent);
    font-size: 0.75rem; line-height: 1.4; white-space: nowrap;
    pointer-events: none;
    z-index: 1000;
}
.metric-card:hover .metric-tooltip {
    display: flex;
    animation: metric-tip-in .15s ease;
}
@keyframes metric-tip-in { from {opacity: 0;} to {opacity: 1;} }

.metric-card .tt-key {color: var(--muted);}
.metric-card .tt-val {color: var(--text); font-weight: 600;}

/* help tooltips: appear instantly, hold briefly, then fade out slowly */
@keyframes ppc-tooltip-fade {
    0%, 35% {opacity: 1; visibility: visible;}
    99%     {opacity: 0; visibility: visible;}
    100%    {opacity: 0; visibility: hidden;}
}
html body div[data-baseweb="popover"]:has([data-testid="stTooltipContent"]),
html body div[data-baseweb="popover"]:has([data-testid="stTooltipContent"]) > div {
    transition: none !important;
}
html body div[data-baseweb="popover"]:has([data-testid="stTooltipContent"]) {
    animation: ppc-tooltip-fade 2s linear forwards;
    pointer-events: none;
}
        [data-testid="stMainBlockContainer"] {padding-top: 5.5rem;}

        /* collapse the empty elements that only carry CSS, so they don't add gaps above the title.
           The disclaimer is excluded because it is a visible fixed icon. */
        [data-testid="stMainBlockContainer"] [data-testid="stElementContainer"]:has(style):not(:has(.disclaimer)) {
            display: none;
        }
        div[class*="st-key-chart-card-"] [data-testid="stVerticalBlockBorderWrapper"] {
            background-color: var(--chart-card-bg);
            border-color: var(--chart-card-border);
        }
        
        [data-testid="stMainBlockContainer"] {
            padding-left: 1.5rem;
            padding-right: 1.5rem;
        }
        [data-testid="stMain"] {
            box-sizing: border-box !important;
            width: 100% !important;
            max-width: none !important;
            margin-left: 0 !important;
            transform: none !important;
            transition: width .3s ease, margin-left .3s ease !important;
        }
        .stApp:has([data-testid="stSidebar"][aria-expanded="true"])
            [data-testid="stMain"] {
            width: calc(100% - min(18.75rem, 85vw)) !important;
            margin-left: min(18.75rem, 85vw) !important;
        }
        [data-testid="stHeader"] a, [data-testid="stHeader"] button,
        [data-testid="stHeader"] span, [data-testid="stHeader"] p,
        [data-testid="stHeader"] svg {color: var(--header-text) !important; fill: var(--header-text);}
        [data-testid="stHeader"] a, [data-testid="stHeader"] a p,
        [data-testid="stHeader"] a span {font-size: 1.25rem !important; font-weight: 600 !important;}
        [data-testid="stHeader"] a:hover, [data-testid="stHeader"] button:hover {
            background-color: color-mix(in srgb, var(--header-hover) 50%, transparent) !important;}
        [data-testid="stHeader"] a[aria-current="page"] {
            background-color: rgba(195, 232, 250, 0.4) !important;
            border-radius: 0.4rem;
        }
        [data-testid="stElementToolbarButton"]:has(button[aria-label^="Show data"]),
        [data-testid="stElementToolbarButton"]:has(button[aria-label^="Copy Vega-Lite spec"]) {
            display: none !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    if current_theme() == "dark":
        st.markdown(DARK_CSS, unsafe_allow_html=True)

    enable_header_shrink()

#visualisation border
def chart_container(chart_id: str):
    """Return a bordered container with the shared chart-card styling."""
    return st.container(border=True, key=f"chart-card-{chart_id}")


# summary metrics card border
def metric_container(metric_id: str):
    return st.container(border=True, key=f"chart-card-metric-{metric_id}")

def format_metric(value, money: bool = False) -> tuple[str, str]:
    """Return (short, full) text for a metric, e.g. ('R5.8M', 'R5,812,345.67')."""
    if value is None or pd.isna(value):
        return "-", "-"

    prefix = "R" if money else ""
    sign = "-" if value < 0 else ""
    n = abs(float(value))
    full = f"{sign}{prefix}{n:,.2f}" if money else f"{sign}{n:,.0f}"

    units = ["", "K", "M", "B", "T"]
    i = 0
    while n >= 1000 and i < len(units) - 1:
        n /= 1000
        i += 1
    # 999,960 rounds to "1000.0K", so roll it over to "1.0M"
    if round(n, 1) >= 1000 and i < len(units) - 1:
        n /= 1000
        i += 1

    if i == 0:
        short = f"{n:,.2f}" if money else f"{n:,.0f}"
    else:
        short = f"{n:.1f}{units[i]}"
    return f"{sign}{prefix}{short}", full


def metric_card(metric_id: str, label: str, value, money: bool = False) -> None:
    """Bordered metric box showing a rounded value; hovering shows the full amount."""
    short, full = format_metric(value, money)
    with metric_container(metric_id):
        st.markdown(
            f'<div class="metric-card">'
            f'<div class="metric-label">{html.escape(label)}</div>'
            f'<div class="metric-value">{html.escape(short)}</div>'
            f'<div class="metric-tooltip">'
            f'<span class="tt-key">{html.escape(label)}</span>'
            f'<span class="tt-val">{html.escape(full)}</span>'
            f'</div>'
            f'</div>',
            unsafe_allow_html=True,
        )

def setup_page(title: str, icon: str = LOGO_BADGE) -> None:
    """Call first in every page. Sets the page layout (safe if already set)."""
    try:
        st.set_page_config(
            page_title=title, page_icon=icon, layout="wide", initial_sidebar_state="expanded",
        )
    except st.errors.StreamlitAPIException:
        pass  # app.py already called it (happens when app.py uses st.navigation)

    apply_theme()

    # Keep logged-out visitors off the page (like after a browser refresh)
    if not st.session_state.get("logged_in"):
        st.switch_page("log_in.py")
        st.stop()

    current_user = st.session_state.get("user_info") or {}
    if current_user.get("role") == "superuser":
        vendor_rows = (
            get_user_client()
            .table("vendors")
            .select("id, name")
            .order("name")
            .execute()
            .data
        )
        vendor_names = {row["id"]: row["name"] for row in vendor_rows}
        ALL_PHARMACIES = "__all__"

        with st.sidebar:
            choice = st.selectbox(
                "Organisation",
                options=[ALL_PHARMACIES, *vendor_names],
                index=None,
                placeholder="All Organisations (type to search)",
                format_func=lambda vendor_id: (
                    "All Organisations"
                    if vendor_id == ALL_PHARMACIES
                    else vendor_names[vendor_id]
                ),
                key="pharmacy_choice",
            )

        # db.py reads this key: None means "all pharmacies"
        st.session_state["selected_vendor_id"] = (
            None if choice in (None, ALL_PHARMACIES) else choice
        )
        st.session_state["selected_group_id"] = None
    elif current_user.get("role") == "manager" and current_user.get("group_id"):
        vendor_rows = (
            get_user_client()
            .table("vendor_group_members")
            .select("vendor_id")
            .eq("group_id", current_user["group_id"])
            .execute()
            .data
        )
        if vendor_rows is None:
            raise RuntimeError("Supabase returned no franchise branch data.")

        vendor_ids = [row["vendor_id"] for row in vendor_rows]
        vendor_response = (
            get_user_client()
            .table("vendors")
            .select("id, name")
            .in_("id", vendor_ids)
            .order("name")
            .execute()
        )
        if vendor_response.data is None:
            raise RuntimeError("No franchise organisation data.")

        vendor_names = {row["id"]: row["name"] for row in vendor_response.data}
        ALL_FRANCHISE = "__all_franchise__"
        own_vendor_id = current_user.get("vendor_id")
        if own_vendor_id not in vendor_names:
            raise RuntimeError(
                "Your assigned organisation is not included in your franchise group."
            )
        options = [
            own_vendor_id,
            *[
                vendor_id
                for vendor_id in vendor_names
                if vendor_id != own_vendor_id
            ],
            ALL_FRANCHISE,
        ]

        with st.sidebar:
            choice = st.selectbox(
                "Organisation view",
                options=options,
                index=options.index(own_vendor_id) if own_vendor_id in options else 0,
                format_func=lambda vendor_id: (
                    "All franchise branches"
                    if vendor_id == ALL_FRANCHISE
                    else vendor_names[vendor_id]
                ),
                key="franchise_pharmacy_choice",
            )

        if choice == ALL_FRANCHISE: #shows data for all vendors in the group
            st.session_state["selected_vendor_id"] = None 
            st.session_state["selected_group_id"] = current_user["group_id"] 
        else: #shows data for a single vendor
            st.session_state["selected_vendor_id"] = choice
            st.session_state["selected_group_id"] = None
    else:
        vendor_id = current_user.get("vendor_id")
        st.session_state["selected_vendor_id"] = vendor_id
        st.session_state["selected_group_id"] = None
        vendor_rows = (
            get_user_client()
            .table("vendors")
            .select("name")
            .eq("id", vendor_id)
            .execute()
            .data
        )
        if not vendor_rows:
            st.error("Unable to determine the organisation assigned to your account.")
            st.stop()
        with st.sidebar:
            st.info(f"Showing data for: **{vendor_rows[0]['name']}**")

def page_header(title: str) -> None:
    """Page title on the left."""
    st.title(title)


def render_disclaimer(text: str = DISCLAIMER_TEXT) -> None:
    """Red '!' fixed at bottom right corner; shows text while hovering over"""
    st.markdown(
        f"""
        <style>
        .disclaimer {{position: fixed; bottom: 24px; right: 24px; z-index: 9999;}}
        .disclaimer .icon {{
            width: 42px; height: 42px; border-radius: 50%;
             background: {ALERT_COLOR}; color: {ALERT_TEXT}; font-weight: 800; font-size: 26px;
            display: flex; align-items: center; justify-content: center;
            cursor: help; box-shadow: 0 2px 8px color-mix(in srgb, var(--shadow) 30%, transparent);
        }}
        .disclaimer .text {{
            position: absolute; bottom: 52px; right: 0; width: 280px;
            background: {ALERT_COLOR} ; border: 2px solid {ALERT_COLOR}; color: {ALERT_TEXT}; padding: 12px; border-radius: 8px;
            font-size: 18px; line-height: 1.4;
            opacity: 0; visibility: hidden; transition: opacity 2s ease 1s, visibility 0s linear 5s;
        }}
        .disclaimer:hover .text {{
            opacity: 1; visibility: visible; transition: opacity .2s ease 0s, visibility 0s;
        }}
        </style>
        <div class="disclaimer">
            <div class="text">{text}</div>
            <div class="icon">!</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# SHARED TIME / FILTER SETTINGS

TZ = "Africa/Johannesburg"        # transactions are stored in UTC; show local time

# Options for the "View by" time filter
TIME_LEVELS = ["Hour", "Day", "Week", "Month", "Year"]

# Frequency used to create an (empty) slot for every period in the range
FREQ = {"Hour": "h", "Day": "D", "Week": "W-MON", "Month": "MS", "Year": "YS"}

# Text shown under the x-axis for each time filter option
X_TITLE = {
    "Hour": "Time of day",
    "Day": "Day",
    "Week": "Weeks",
    "Month": "Month",
    "Year": "Year",
}


# time/filter settings, converts SA date/time to UTC for the purpose of supabase queries
def local_range_to_utc(range_start, range_end) -> tuple[str, str]:
    start_utc = (
        pd.Timestamp(range_start)
        .tz_localize(TZ)
        .tz_convert("UTC")
        .isoformat()
    )
    end_utc = (
        pd.Timestamp(range_end)
        .tz_localize(TZ)
        .tz_convert("UTC")
        .isoformat()
    )
    return start_utc, end_utc


# SIDEBAR FILTER

# Preset date ranges that a page opens up on.
RANGE_PRESETS = {"Week": 7, "Month": 30, "Year": 365}

def sidebar_date_filter(data_min, data_max, default_days=30, show_view_by=False, default_view ="Month", default_range="Year"):
    """Calendar date-range filter (and optionally the 'View by' picker) in the sidebar.

    data_min / data_max must be datetime.date objects (e.g. df["datetime"].min().date()).

    Returns (range_start, range_end)               when show_view_by=False
    Returns (range_start, range_end, view_by)      when show_view_by=True

    range_end is the day AFTER the chosen end date, so filter with:
        df["datetime"] >= range_start   and   df["datetime"] < range_end

    When view_by == "Week" the range is stretched to whole weeks (Mon-Sun).

    What the page opens on: (can stil be changed by the user)
    default_view  -> "Hour", "Day", "Week", "Month" or "Year"
    default_range -> "Week", "Month", "6 Months", "Year" or "All"
        (range of the whole data set). Overrides default_days when supplied.
    """

    if default_view not in TIME_LEVELS:
        raise ValueError(f"default_view must be one of {TIME_LEVELS}, not {default_view!r}")
    default_start = None
    if default_range == "All":
        default_days = (data_max - data_min).days + 1
    elif default_range == "6 Months":
        default_start = (pd.Timestamp(data_max) - pd.DateOffset(months=6)).date()
    elif default_range in RANGE_PRESETS:
        default_days = RANGE_PRESETS[default_range]
    elif default_range is not None:
        allowed_ranges = ["All", "6 Months", *RANGE_PRESETS]
        raise ValueError(
            f"default_range must be one of {allowed_ranges}, not {default_range!r}"
        )

    if default_start is None:
        default_start = data_max - timedelta(days=default_days - 1)
    default_start = max(data_min, default_start)

    with st.sidebar:
        st.subheader("Filter")

        date_range = st.date_input(
            "Select date range.",
            value=(default_start, data_max),
            min_value=data_min,
            max_value=data_max,
            format="DD/MM/YYYY",
            help="Pick a start date and an end date.",
        )

        view_by = None
        if show_view_by:
            view_by = st.radio(
                "View by",
                TIME_LEVELS,
                index=TIME_LEVELS.index(default_view), 
                horizontal=True,
                help="Group the visits by hour, day, week, month or year.",
            )

    # date_input returns only one date while the user is still picking the end date
    if not isinstance(date_range, (tuple, list)) or len(date_range) != 2:
        st.info("Select an end date to show the chart.")
        st.stop()

    start, end = date_range
    range_start = pd.Timestamp(start)
    range_end = pd.Timestamp(end) + pd.Timedelta(days=1)      # end date is included

    # Week view: stretch the range to whole weeks (Monday to Sunday)
    if view_by == "Week":
        range_start = range_start - pd.Timedelta(days=range_start.weekday())
        range_end = range_end + pd.Timedelta(days=(7 - range_end.weekday()) % 7)

    if show_view_by:
        return range_start, range_end, view_by
    return range_start, range_end


# TIME GROUPING HELPERS

def period_start(ts: pd.Series, level: str) -> pd.Series:
    """Round each timestamp down to the start of its hour / day / week /
    month / year, so rows can be counted per period."""
    day = ts.dt.floor("D")
    if level == "Hour":
        return ts.dt.floor("h")
    if level == "Day":
        return day
    if level == "Week":           # weeks start on Monday
        return day - pd.to_timedelta(ts.dt.weekday, unit="D")
    if level == "Month":          # 1st of the month
        return day - pd.to_timedelta(ts.dt.day - 1, unit="D")
    return day - pd.to_timedelta(ts.dt.dayofyear - 1, unit="D")   # 1 Jan


def period_start_one(ts: pd.Timestamp, level: str) -> pd.Timestamp:
    """Same as period_start() but for a single timestamp."""
    return period_start(pd.Series([ts]), level).iloc[0]


def all_periods_in_range(range_start, range_end, view_by) -> pd.DatetimeIndex:
    """One slot for every period in the range (so gaps show as empty space)."""
    return pd.date_range(
        period_start_one(range_start, view_by),
        period_start_one(range_end - pd.Timedelta(seconds=1), view_by),
        freq=FREQ[view_by],
    )


def make_labels(periods: pd.DatetimeIndex, level: str, range_start, range_end) -> list:
    """Visible x-axis text for each period.

    Hour  -> '14:00' (one day) or 'Monday 08/04 14:00' (several days)
    Day   -> 'Monday 08/04'
    Week  -> '08/04 - 08/10'
    Month -> 'August 2026'
    Year  -> '2026'
    A year is added to day / week labels only if the range crosses two years.
    """
    last_day = range_end - pd.Timedelta(days=1)
    multi_day = last_day.date() > range_start.date()
    multi_year = last_day.year != range_start.year
    year = "/%Y" if multi_year else ""

    if level == "Hour":
        return list(periods.strftime("%A %d/%m %H:%M" if multi_day else "%H:%M"))
    if level == "Day":
        return list(periods.strftime("%A %d/%m" + year))
    if level == "Week":
        fmt = "%d/%m" + year
        week_ends = periods + pd.Timedelta(days=6)
        return [f"{s:{fmt}} - {e:{fmt}}" for s, e in zip(periods, week_ends)]
    if level == "Month":
        return list(periods.strftime("%b %y"))
    return list(periods.strftime("%Y"))


# Invisible characters so the bars stay in time order on the x-axis
_SORT_CHARS = ["\u200b", "\u200c", "\u200d", "\u2060", "\ufeff"]


def sort_prefix(position: int, length: int = 5) -> str:
    """Invisible prefix that encodes the position of a period in time order."""
    digits = []
    for _ in range(length):
        digits.append(_SORT_CHARS[position % 5])
        position //= 5
    return "".join(reversed(digits))


def sorted_labels(periods, level, range_start, range_end) -> list:
    """make_labels() + the invisible sort prefix. Use this as the chart index."""
    labels = make_labels(periods, level, range_start, range_end)
    return [sort_prefix(i) + text for i, text in enumerate(labels)]

# INSIGHTS POP-UP

def get_insight(insight_key: str) -> list[dict[str, str]]:
    """Look up insight pages by key (text lives in insights.py)."""
    #return heading and insight text
    return [
        {"heading": page["heading"].strip(), "text": page["text"].strip()}
        for page in INSIGHTS.get(insight_key, NO_INSIGHT)
        if page["heading"].strip() and page["text"].strip()
    ]


def _change_insight_page(insight_key: str, page_count: int, direction: int) -> None:
    """Move the selected insight page within its available range."""
    page_key = f"insight_page_{insight_key}"
    st.session_state[page_key] = max(
        0, min(st.session_state[page_key] + direction, page_count - 1)
    )


@st.fragment
def _render_insight_pager(
    insight_key: str, insights: list[dict[str, str]]
) -> None:
    """Render insight content and controls as a fragment to avoid full-page reruns."""
    # tracks current page in terms of insight pagination
    page_key = f"insight_page_{insight_key}"
    # sets default page to 0
    st.session_state.setdefault(page_key, 0)
    # page range based on number of available insights
    current_page = max(0, min(st.session_state[page_key], len(insights) - 1))
    st.session_state[page_key] = current_page

    with st.container(key=f"insight_pager_content_{insight_key}"):
        pages = "".join(
            f'<section class="{"active" if page == current_page else ""}" '
            f'aria-hidden="{"false" if page == current_page else "true"}">'
            f"<h4>{html.escape(insight['heading'])}</h4>"
            f"<p>{html.escape(insight['text']).replace(chr(10), '<br>')}</p></section>"
            for page, insight in enumerate(insights)
        )
        st.markdown(
            f'<div class="insight-page-deck">{pages}</div>',
            unsafe_allow_html=True,
        )
        if len(insights) == 1:
            st.markdown(
                '<div class="insight-single-footer" aria-hidden="true"></div>',
                unsafe_allow_html=True,
            )
        else:
            with st.container(key=f"insight_pagination_{insight_key}"):
                with st.container(key=f"insight_pager_controls_{insight_key}"):
                    previous_col, dots_col, next_col = st.columns(
                        3, vertical_alignment="center"
                    )
                    with previous_col:
                        if current_page > 0:
                            st.button(
                                " ",
                                icon=":material/chevron_left:",
                                key=f"insight_previous_{insight_key}",
                                help="Previous insight",
                                on_click=_change_insight_page,
                                args=(insight_key, len(insights), -1),
                            )
                    dots = "".join(
                        '<span class="insight-pagination-dot'
                        f'{" active" if page == current_page else ""}"></span>'
                        for page in range(len(insights))
                    )
                    with dots_col:
                        st.markdown(
                            f'<div class="insight-pagination-dots" role="img" '
                            f'aria-label="Page {current_page + 1} of {len(insights)}">{dots}</div>',
                            unsafe_allow_html=True,
                        )
                    with next_col:
                        if current_page < len(insights) - 1:
                            with st.container(
                                horizontal=True, horizontal_alignment="right"
                            ):
                                st.button(
                                    " ",
                                    icon=":material/chevron_right:",
                                    key=f"insight_next_{insight_key}",
                                    help="Next insight",
                                    on_click=_change_insight_page,
                                    args=(insight_key, len(insights), 1),
                                )


def insights_button(insight_key: str) -> None:
    """Lightbulb button. Opens a small pop-up attached to the button;
    press the button again (or click outside) to close it."""
    # grab insight text for relevant graph, with default backup if no text is available
    insights = get_insight(insight_key) or NO_INSIGHT

    with st.popover("Insights 💡", key=f"insight_{insight_key}"):
        with st.container(key=f"insight_popup_{insight_key}"):
            _render_insight_pager(insight_key, insights)


def graph_header(title: str, graph_id: str, small: bool = False) -> None:
    """Graph title on the left, Insights lightbulb on the right.
    small=True gives a smaller heading (used for the Females / Males sub-graphs)."""
    left, right = st.columns([5, 2], vertical_alignment="center")
    with left:
        st.markdown(f"##### {title}") if small else st.subheader(title)
    with right:
        with st.container(horizontal=True, horizontal_alignment="right"):
            insights_button(insight_key=graph_id)
