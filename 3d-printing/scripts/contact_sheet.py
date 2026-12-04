"""Tile images into one labelled contact sheet: a concept gallery, or a critique
sheet that pairs reference crops with model crops.

  python scripts/run.py contact_sheet.py out.png "1 Bat wings=d01.png" "2 Ghost=d02.png" ...
  python scripts/run.py contact_sheet.py out.png --cols 2 \\
      "1 top spiral: kink=zoom_top.png,overlay_top.png,closeup_top.png" ...

Each item is "label=path[,path...]". Paths in one item sit side by side in one cell,
scaled to the same height, and the cell is --cell-width wide per image; the label is
printed above them. Cells keep the order given,
so the numbers in the labels are the numbers the user replies with.
"""
import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def font(size):
    try:
        return ImageFont.truetype(FONT, size)
    except OSError:
        return ImageFont.load_default(size)


def wrap(draw, text, f, width):
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if line and draw.textlength(trial, font=f) > width:
            lines.append(line)
            line = word
        else:
            line = trial
    return lines + [line] if line else lines


def cell(paths, label, width, f, pad):
    ims = [Image.open(p).convert("RGB") for p in paths]
    gap = pad if len(ims) > 1 else 0
    inner = width - gap * (len(ims) - 1)
    # same height for every image, total width = inner
    h = inner / sum(im.width / im.height for im in ims)
    ims = [im.resize((max(1, round(im.width * h / im.height)), round(h))) for im in ims]
    probe = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    lines = wrap(probe, label, f, width)
    line_h = f.size + 4
    out = Image.new("RGB", (width, line_h * len(lines) + pad // 2 + round(h)), "white")
    d = ImageDraw.Draw(out)
    for i, text in enumerate(lines):
        d.text((0, i * line_h), text, fill="black", font=f)
    x, y = 0, line_h * len(lines) + pad // 2
    for im in ims:
        out.paste(im, (x, y))
        x += im.width + gap
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out")
    ap.add_argument("items", nargs="+", help='"label=path[,path...]"')
    ap.add_argument("--cols", type=int, default=5)
    ap.add_argument("--cell-width", type=int, default=360, help="pixels per cell (default 360)")
    ap.add_argument("--font-size", type=int, default=18)
    ap.add_argument("--title", default="")
    a = ap.parse_args()

    f, pad = font(a.font_size), 16
    cells = []
    for item in a.items:
        label, _, paths = item.rpartition("=")
        paths = [p for p in paths.split(",") if p]
        missing = [p for p in paths if not Path(p).is_file()]
        if not label or not paths or missing:
            ap.error(f"bad item {item!r}" + (f": missing {missing}" if missing else ""))
        cells.append(cell(paths, label, a.cell_width * len(paths), f, pad))

    cols = min(a.cols, len(cells))
    rows = [cells[i:i + cols] for i in range(0, len(cells), cols)]
    row_h = [max(c.height for c in r) for r in rows]
    row_w = [sum(c.width + pad for c in r) for r in rows]
    title_h = (a.font_size + 14) if a.title else 0
    sheet = Image.new("RGB", (pad + max(row_w), title_h + pad + sum(h + pad for h in row_h)), "white")
    d = ImageDraw.Draw(sheet)
    if a.title:
        d.text((pad, pad // 2), a.title, fill="black", font=font(a.font_size + 4))
    y = title_h + pad
    for r, h in zip(rows, row_h):
        x = pad
        for c in r:
            sheet.paste(c, (x, y))
            x += c.width + pad
        y += h + pad
    sheet.save(a.out)
    print(f"{a.out}: {sheet.width}x{sheet.height}, {len(cells)} cells")


if __name__ == "__main__":
    main()
