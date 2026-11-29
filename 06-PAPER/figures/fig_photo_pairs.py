"""Two photographs side by side at one height, lettered (a) and (b) underneath.

For the RRL pairs whose images are too small to stand alone at full width:
the blade's cross-sections beside a blade reused whole, and recovered glass
fibre from two pyrolysis routes. Sources and licences are in each caption in
master.md and in _assets/photos/CREDITS.md.

Run:  python3 06-PAPER/figures/fig_photo_pairs.py
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
PHOTOS = ROOT / "_assets" / "photos"
HERE = Path(__file__).resolve().parent

PAIRS = {
    "fig_rrl_blade_pair.png": ("blade_section.jpg", "blade_reuse.jpg"),
    "fig_rrl_fibre_pair.png": ("recyclate_fibre_carbonrivers.png", "recyclate_decomblades.png"),
}
H, GAP, LAB = 900, 40, 70


def pair(out: str, left: str, right: str) -> None:
    ims = []
    for name in (left, right):
        im = Image.open(PHOTOS / name).convert("RGB")
        ims.append(im.resize((round(im.width * H / im.height), H), Image.LANCZOS))
    sheet = Image.new("RGB", (ims[0].width + GAP + ims[1].width, H + LAB), "white")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Times New Roman.ttf", 48)
    x = 0
    for letter, im in zip("ab", ims):
        sheet.paste(im, (x, 0))
        draw.text((x + im.width // 2, H + 12), f"({letter})", fill="black", font=font, anchor="mt")
        x += im.width + GAP
    sheet.save(HERE / out, dpi=(300, 300))
    print(f"-> {HERE / out}  {sheet.width}x{sheet.height}")


if __name__ == "__main__":
    for out, (left, right) in PAIRS.items():
        pair(out, left, right)
