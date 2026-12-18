"""
make_sample_dxf.py

Makes a fake floor layout DXF to test the mapper with.
The real drawings I worked with are confidential, so this just builds
something with the same kind of structure:
  - column grid lines with "bubble" blocks that hold the row letter / column number
  - detector tags as MTEXT scattered around the floor

Everything in here is made up.
"""

import random
import ezdxf

random.seed(7)

ROWS = list("ABCDEF")      # grid rows (go down the page)
COLS = list(range(1, 21))  # grid columns (go across the page)
SPACING = 9000             # mm between grid lines, roughly what a fab column grid looks like
NUM_TAGS = 300

doc = ezdxf.new("R2010")
msp = doc.modelspace()

doc.layers.add("GRID-LINES", color=8)
doc.layers.add("GRID-BUBBLE", color=3)
doc.layers.add("DET-TAGS", color=6)
doc.layers.add("WALLS", color=7)

# bubble block: a circle with an attribute for the grid label
bubble = doc.blocks.new(name="GRID_BUBBLE")
bubble.add_circle((0, 0), radius=600)
bubble.add_attdef("LABEL", (0, 0), dxfattribs={"height": 500})

width = (len(COLS) - 1) * SPACING
height = (len(ROWS) - 1) * SPACING

# column lines (vertical) with a bubble at the top
for i, c in enumerate(COLS):
    x = i * SPACING
    msp.add_line((x, 1500), (x, -height - 1500), dxfattribs={"layer": "GRID-LINES"})
    ref = msp.add_blockref("GRID_BUBBLE", (x, 2500), dxfattribs={"layer": "GRID-BUBBLE"})
    ref.add_auto_attribs({"LABEL": str(c)})

# row lines (horizontal) with a bubble on the left. rows go DOWN the page so y is negative
for j, r in enumerate(ROWS):
    y = -j * SPACING
    msp.add_line((-1500, y), (width + 1500, y), dxfattribs={"layer": "GRID-LINES"})
    ref = msp.add_blockref("GRID_BUBBLE", (-2500, y), dxfattribs={"layer": "GRID-BUBBLE"})
    ref.add_auto_attribs({"LABEL": r})

# outer wall, just so it looks like a building
msp.add_lwpolyline(
    [(-800, 800), (width + 800, 800), (width + 800, -height - 800), (-800, -height - 800)],
    close=True,
    dxfattribs={"layer": "WALLS"},
)

# detector tags. keep them inside the grid
areas = ["GAS", "CHM", "SLR", "EXH"]
for n in range(1, NUM_TAGS + 1):
    x = random.uniform(200, width - 200)
    y = -random.uniform(200, height - 200)
    tag = f"DET-{random.choice(areas)}-{n:03d}"
    msp.add_mtext(tag, dxfattribs={"layer": "DET-TAGS", "char_height": 250, "insert": (x, y)})

doc.saveas("sample_layout.dxf")
print(f"wrote sample_layout.dxf  ({NUM_TAGS} tags, {len(ROWS)}x{len(COLS)} grid)")
