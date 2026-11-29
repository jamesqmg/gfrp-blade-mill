"""Fieldwork panel: the Bacoor shop's crusher and extruder, and what the chain makes.

Four images from Resiklo's own Facebook page (https://www.facebook.com/resiklomachines/),
two of them MENRO Indang's Project Ecocycle posts it reshared. Each is fitted
whole into its cell (the spec card is text, so it is never cropped) and lettered
under the cell; the caption in master.md says what each shows.

Run:  python3 06-PAPER/figures/fig_fieldwork_resiklo.py
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
PHOTOS = ROOT / "_assets" / "photos"
OUT = Path(__file__).resolve().parent / "fig_fieldwork_resiklo.png"

CELLS = ["fieldwork_resiklo_crusher.jpg", "fieldwork_resiklo_demo.jpg",
         "fieldwork_resiklo_extruder_shop.jpg", "fieldwork_menro_bench.jpg"]
CW, CH, GAP, LAB = 1100, 800, 40, 70


def main() -> None:
    ims = []
    for name in CELLS:
        im = Image.open(PHOTOS / name).convert("RGB")
        im.thumbnail((CW, CH), Image.LANCZOS)
        ims.append(im)
    rows = [max(ims[0].height, ims[1].height), max(ims[2].height, ims[3].height)]
    sheet = Image.new("RGB", (2 * CW + GAP, sum(rows) + 2 * LAB + GAP), "white")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Times New Roman.ttf", 44)
    for i, im in enumerate(ims):
        r = i // 2
        x0 = (i % 2) * (CW + GAP)
        y0 = r * (rows[0] + LAB + GAP)
        sheet.paste(im, (x0 + (CW - im.width) // 2, y0 + (rows[r] - im.height) // 2))
        draw.text((x0 + CW // 2, y0 + rows[r] + 12), f"({'abcd'[i]})", fill="black", font=font, anchor="mt")
    sheet.save(OUT, dpi=(300, 300))
    print(f"-> {OUT}")


if __name__ == "__main__":
    main()
