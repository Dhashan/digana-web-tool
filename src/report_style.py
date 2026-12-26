"""Shared figure style for the report (RUN-023).

- Width 6.3 in (A4 text width), height per figure, saved as 300 dpi PNG.
- Serif font: Times New Roman if installed, otherwise DejaVu Serif. 10 pt text, 9 pt ticks.
- No in-image titles: captions live in report/captions.md.
- One fixed, colour-blind-safe colour per model (Okabe & Ito 2008), used in every figure.
- PNGs are saved with fixed metadata (no software version, no timestamp), so reruns are byte-identical.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt                     # noqa: E402
from matplotlib import font_manager                 # noqa: E402
from matplotlib.ticker import FuncFormatter         # noqa: E402

WIDTH_IN = 6.3                  # A4 text width (210 mm − 2 × 25 mm margins ≈ 160 mm)
DPI = 300
WIDTH_PX = round(WIDTH_IN * DPI)
TEXT_PT, TICK_PT = 10, 9
FONT_PREFERRED, FONT_FALLBACK = "Times New Roman", "DejaVu Serif"

# Okabe–Ito palette (https://jfly.uni-koeln.de/color/), plus its usual grey for the baseline
OKABE_ITO = {"black": "#000000", "orange": "#E69F00", "sky blue": "#56B4E9", "bluish green": "#009E73",
             "yellow": "#F0E442", "blue": "#0072B2", "vermillion": "#D55E00", "reddish purple": "#CC79A7",
             "grey": "#999999"}
MODEL_COLORS = {"seasonal naive": OKABE_ITO["grey"], "SARIMA": OKABE_ITO["blue"],
                "HW-selected": OKABE_ITO["orange"], "Prophet": OKABE_ITO["bluish green"]}
MODEL_MARKERS = {"seasonal naive": "D", "SARIMA": "o", "HW-selected": "s", "Prophet": "^"}
MODELS = list(MODEL_COLORS)     # report order: baseline first, then by complexity
# colours for things that are not models (sections, measures, checks); none of them is a model colour
OTHER_COLORS = [OKABE_ITO[k] for k in ("black", "vermillion", "sky blue", "reddish purple", "yellow")]
MUTED, GRID, BAND_FILL, EVENT_FILL = "#555555", "#DDDDDD", "#E8E8E8", "#F2E3D9"

# PNG text chunks matplotlib would write: only 'Software' (with the version). Removing it keeps the bytes fixed.
PNG_METADATA = {"Software": None}


def font_family():
    """The serif font used: Times New Roman if matplotlib can find it, otherwise DejaVu Serif (bundled)."""
    names = {f.name for f in font_manager.fontManager.ttflist}
    return FONT_PREFERRED if FONT_PREFERRED in names else FONT_FALLBACK


def apply():
    """Set the report style for all following figures and return the font name in use."""
    font = font_family()
    plt.rcdefaults()
    plt.rcParams.update({
        "font.family": "serif", "font.serif": [font, FONT_FALLBACK], "mathtext.fontset": "stix",
        "font.size": TEXT_PT, "axes.labelsize": TEXT_PT, "axes.titlesize": TEXT_PT, "legend.fontsize": TICK_PT,
        "xtick.labelsize": TICK_PT, "ytick.labelsize": TICK_PT, "legend.title_fontsize": TICK_PT,
        "axes.spines.top": False, "axes.spines.right": False, "axes.axisbelow": True,
        "axes.edgecolor": MUTED, "axes.linewidth": 0.7, "xtick.color": MUTED, "ytick.color": MUTED,
        "xtick.labelcolor": "black", "ytick.labelcolor": "black", "xtick.major.width": 0.7, "ytick.major.width": 0.7,
        "grid.color": GRID, "grid.linewidth": 0.6, "lines.linewidth": 1.3, "lines.markersize": 4,
        "legend.frameon": False, "legend.handlelength": 2.2, "axes.titlelocation": "left", "axes.titlepad": 4,
        "figure.dpi": 100, "savefig.dpi": DPI, "savefig.facecolor": "white", "figure.facecolor": "white",
        "svg.hashsalt": "RUN-023", "path.simplify": False,
    })
    return font


def figure(height_in, **subplot_kw):
    """A figure 6.3 in wide with constrained layout; subplot_kw goes to plt.subplots (nrows, ncols, sharex …)."""
    return plt.subplots(figsize=(WIDTH_IN, height_in), layout="constrained", **subplot_kw)


def save(fig, path):
    """Save as a 300 dpi PNG at exactly 6.3 in wide, with fixed metadata, then close the figure."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=DPI, format="png", metadata=PNG_METADATA)
    plt.close(fig)
    return path


def thousands(decimals=0):
    """Tick formatter for units shown in thousands (pair it with an axis label saying so)."""
    return FuncFormatter(lambda v, _: f"{v / 1e3:,.{decimals}f}".replace("-", "−"))


def percent(decimals=0):
    return FuncFormatter(lambda v, _: f"{v:.{decimals}f}%".replace("-", "−"))


def panel(ax, label, text=""):
    """A panel label such as '(a) Set Yoghurt Plain 80 g' above the axes, left-aligned (not a figure title)."""
    ax.set_title(f"({label}) {text}".strip(), loc="left", fontsize=TICK_PT, pad=3)
