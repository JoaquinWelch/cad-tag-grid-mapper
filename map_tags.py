"""
map_tags.py

Reads a layout DXF, finds every detector tag, figures out which grid square
it's in, and writes it all to an Excel file.

How the grid square is decided:
  The grid bubbles tell you where each row line and column line is.
  A tag sitting between row lines B and C, and column lines 7 and 8,
  is in square "B-7" (named after the row line above it and the column line to its left).

If a tag is really close to a grid line it gets flagged, since those are the ones
that could go either way and should be checked by hand.

Usage:
    python map_tags.py sample_layout.dxf
    python map_tags.py sample_layout.dxf --plot
"""

import argparse
import re
import sys

import ezdxf
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

# ---- settings, change these to match your drawing ----
TAG_LAYER = "DET-TAGS"
TAG_PATTERN = r"^DET-[A-Z]{3}-\d{3}$"
BUBBLE_LAYER = "GRID-BUBBLE"
BUBBLE_ATTRIB = "LABEL"
CLOSE_TO_LINE_MM = 300   # flag tags closer than this to a grid line
# ------------------------------------------------------


def read_grid(msp):
    """Return two sorted lists: rows [(y, letter)] top to bottom, cols [(x, number)] left to right."""
    rows, cols = [], []
    for ref in msp.query(f'INSERT[layer=="{BUBBLE_LAYER}"]'):
        label = None
        for att in ref.attribs:
            if att.dxf.tag == BUBBLE_ATTRIB:
                label = att.dxf.text.strip()
        if not label:
            continue
        x, y = ref.dxf.insert.x, ref.dxf.insert.y
        if label.isdigit():
            cols.append((x, int(label)))   # column bubbles: x is what matters
        else:
            rows.append((y, label))        # row bubbles: y is what matters
    rows.sort(key=lambda r: -r[0])  # top of page first
    cols.sort(key=lambda c: c[0])
    return rows, cols


def read_tags(msp):
    pattern = re.compile(TAG_PATTERN)
    tags = []
    for m in msp.query(f'MTEXT[layer=="{TAG_LAYER}"]'):
        text = m.plain_text().strip()
        if pattern.match(text):
            tags.append((text, m.dxf.insert.x, m.dxf.insert.y))
    # some drawings use plain TEXT instead of MTEXT
    for t in msp.query(f'TEXT[layer=="{TAG_LAYER}"]'):
        text = t.dxf.text.strip()
        if pattern.match(text):
            tags.append((text, t.dxf.insert.x, t.dxf.insert.y))
    return tags


def find_square(x, y, rows, cols):
    """Which row band and column band the point falls in."""
    # last row line that is above (or on) the point
    row = None
    for ry, letter in rows:
        if y <= ry:
            row = (ry, letter)
    # last column line that is left of (or on) the point
    col = None
    for cx, num in cols:
        if x >= cx:
            col = (cx, num)
    if row is None or col is None:
        return None, None

    # distance to the closest grid line, to catch borderline ones
    d_row = min(abs(y - ry) for ry, _ in rows)
    d_col = min(abs(x - cx) for cx, _ in cols)
    return f"{row[1]}-{col[1]}", min(d_row, d_col)


def write_excel(results, path):
    wb = Workbook()
    ws = wb.active
    ws.title = "Tag Locations"
    headers = ["Tag", "Grid Square", "X (mm)", "Y (mm)", "Dist to Nearest Line (mm)", "Check?"]
    ws.append(headers)
    for c in ws[1]:
        c.font = Font(bold=True)

    yellow = PatternFill("solid", fgColor="FFF2CC")
    for tag, square, x, y, dist in results:
        flag = "CHECK" if square is None or dist < CLOSE_TO_LINE_MM else ""
        ws.append([tag, square or "OUTSIDE GRID", round(x), round(y), round(dist or 0), flag])
        if flag:
            for c in ws[ws.max_row]:
                c.fill = yellow

    widths = [18, 12, 10, 10, 24, 8]
    for i, w in enumerate(widths):
        ws.column_dimensions[chr(65 + i)].width = w
    ws.freeze_panes = "A2"
    wb.save(path)


def plot(results, rows, cols, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(14, 5.5))
    for ry, letter in rows:
        ax.axhline(ry, color="#bbb", lw=0.8)
        ax.text(cols[0][0] - 1800, ry, letter, ha="center", va="center", fontsize=9, weight="bold")
    for cx, num in cols:
        ax.axvline(cx, color="#bbb", lw=0.8)
        ax.text(cx, rows[0][0] + 1500, str(num), ha="center", va="center", fontsize=8, weight="bold")

    ok = [(x, y) for _, s, x, y, d in results if s and d >= CLOSE_TO_LINE_MM]
    chk = [(x, y) for _, s, x, y, d in results if not s or d < CLOSE_TO_LINE_MM]
    if ok:
        ax.scatter(*zip(*ok), s=10, c="#2b6cb0", label="mapped")
    if chk:
        ax.scatter(*zip(*chk), s=22, c="#e07a00", marker="x", label=f"close to a line (<{CLOSE_TO_LINE_MM} mm), check")

    # label a few so you can see what the output looks like
    for tag, s, x, y, d in results[:12]:
        ax.annotate(f"{tag}\n{s}", (x, y), fontsize=6, xytext=(4, 4), textcoords="offset points")

    ax.set_aspect("equal")
    ax.set_xticks([]); ax.set_yticks([])
    ax.legend(loc="lower right", fontsize=8)
    ax.set_title("Detector tags mapped to grid squares (sample data)")
    fig.tight_layout()
    fig.savefig(path, dpi=110)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("dxf")
    p.add_argument("-o", "--out", default="tag_locations.xlsx")
    p.add_argument("--plot", action="store_true", help="also save a picture of the grid + tags")
    args = p.parse_args()

    print(f"loading {args.dxf} (big files can take a minute)...")
    try:
        doc = ezdxf.readfile(args.dxf)
    except IOError:
        sys.exit("couldn't open the file. if it's a .dwg, convert it to .dxf first (ODA File Converter works)")
    msp = doc.modelspace()

    rows, cols = read_grid(msp)
    tags = read_tags(msp)
    print(f"found {len(rows)} row lines, {len(cols)} column lines, {len(tags)} tags")
    if not rows or not cols:
        sys.exit("no grid bubbles found, check BUBBLE_LAYER / BUBBLE_ATTRIB at the top of the script")

    results = []
    for tag, x, y in tags:
        square, dist = find_square(x, y, rows, cols)
        results.append((tag, square, x, y, dist))
    results.sort(key=lambda r: r[0])

    write_excel(results, args.out)
    flagged = sum(1 for r in results if r[1] is None or r[4] < CLOSE_TO_LINE_MM)
    print(f"wrote {args.out}: {len(results)} tags, {flagged} flagged to check by hand")

    if args.plot:
        plot(results, rows, cols, "grid_plot.png")
        print("wrote grid_plot.png")


if __name__ == "__main__":
    main()
