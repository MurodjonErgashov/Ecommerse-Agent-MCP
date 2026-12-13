"""Turn a query result into a PNG. One series, one axis."""
import uuid

import matplotlib

matplotlib.use("Agg")  # draw to files, no window
import matplotlib.pyplot as plt

from . import config, db

SERIES, SURFACE, INK, MUTED, GRID = "#2a78d6", "#fcfcfb", "#0b0b0b", "#52514e", "#e4e3df"


def render(result: dict, chart_type: str, x: str, y: str, title: str) -> str:
    columns = result["columns"]
    if x not in columns or y not in columns:
        raise db.QueryError(f"x and y must be result columns: {columns}")
    if not result["rows"]:
        raise db.QueryError("The query returned no rows, nothing to draw.")
    if result["row_count"] > 60:
        raise db.QueryError("Too many points for a chart (max 60). Aggregate or add LIMIT.")

    labels = [str(row[columns.index(x)]) for row in result["rows"]]
    values = [row[columns.index(y)] for row in result["rows"]]
    if not all(v is None or isinstance(v, (int, float)) for v in values):
        raise db.QueryError(f"Column '{y}' is not numeric.")
    values = [float("nan") if v is None else v for v in values]

    horizontal = chart_type == "bar" and max(map(len, labels)) > 8
    fig, ax = plt.subplots(figsize=(9, max(4.5, 0.32 * len(labels)) if horizontal else 4.5))
    fig.patch.set_facecolor(SURFACE)
    ax.set_facecolor(SURFACE)
    if chart_type == "line":
        ax.plot(labels, values, color=SERIES, linewidth=2, marker="o", markersize=6)
    elif horizontal:
        ax.barh(labels, values, color=SERIES, height=0.7)
        ax.invert_yaxis()  # first row of the query on top
    else:
        ax.bar(labels, values, color=SERIES, width=0.7)

    value_axis = "x" if horizontal else "y"
    ax.grid(axis=value_axis, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.ticklabel_format(axis=value_axis, style="plain", useOffset=False)
    ax.tick_params(colors=MUTED, length=0)
    if not horizontal and len(labels) > 6:
        plt.setp(ax.get_xticklabels(), rotation=45, ha="right")
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.set_title(title, loc="left", color=INK, fontsize=13, pad=12)
    (ax.set_xlabel if horizontal else ax.set_ylabel)(y.replace("_", " "), color=MUTED)

    config.CHART_DIR.mkdir(parents=True, exist_ok=True)
    path = config.CHART_DIR / f"chart_{uuid.uuid4().hex[:10]}.png"  # model never picks the path
    fig.savefig(path, dpi=140, bbox_inches="tight", facecolor=SURFACE)
    plt.close(fig)
    return str(path)
