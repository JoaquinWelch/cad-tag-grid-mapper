# CAD Tag Grid Mapper

This is a Python tool that reads a floor layout drawing (DXF), finds all the detector tags on it, and figures out which grid square each one is in. Then it puts everything into an Excel sheet.

During my internship this past summer I was on site at a semiconductor fab, working on the gas detection system. Part of the job was figuring out where every detector was on the column grid so we could build out the tag databases. The way it was being done was basically looking at CAD screenshots and writing down locations by hand, which takes forever when there are hundreds of detectors. So I wrote a script to pull the locations straight out of the drawing file instead.

The real drawings and tag names are confidential, so this repo is a cleaned up version of the tool with made up sample data. `make_sample_dxf.py` builds a fake layout with a 6 x 20 column grid and 300 fake detector tags so you can see it work.

![grid plot](grid_plot.png)

## How it works

The script reads the DXF with ezdxf and looks for the grid "bubbles", which are the circles at the end of each grid line with the row letter or column number in them. That gives the position of every row and column line. Then it grabs every tag on the tag layer and checks which row band and column band it's in. So a tag between row lines B and C and column lines 7 and 8 ends up in square B-7.

Anything really close to a grid line (under 300 mm) gets flagged, since those could go either way and should be checked by hand. Everything gets written to tag_locations.xlsx with the flagged ones highlighted.

On the real drawing it pulled 444 detector tags, and when I checked the output against the mapping we already had, 95% of them matched exactly. The rest needed a look by hand, which is why I added the flag in this version.

## Running it

```
pip install -r requirements.txt
python make_sample_dxf.py
python map_tags.py sample_layout.dxf --plot
```

Output:
```
found 6 row lines, 20 column lines, 300 tags
wrote tag_locations.xlsx: 300 tags, 32 flagged to check by hand
wrote grid_plot.png
```

To use it on a different drawing, change the settings at the top of `map_tags.py` (tag layer, tag pattern, bubble layer, etc.) to match how that drawing is set up.

## Things I ran into

- ezdxf can't read DWG files, only DXF, so the drawing had to be converted first. I used the ODA File Converter. The real file was also huge (400+ MB as a text DXF), saving it as binary DXF made it a lot smaller and faster to load
- The drawing had a ton of layers and it took a while to figure out which one the tags were on and where the grid was actually defined. The grid ended up coming from the bubble blocks, not the lines
- At first I matched each tag to the nearest grid line, but that's not how the squares are named. It's based on which band between two lines the tag is in, so I switched to that

## What I'd add

- Sub-squares (the real drawings split some squares into smaller sections like B-7 A-1)
- Reading DWG directly instead of needing to convert first
