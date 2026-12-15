"""Generate an editorial, art-store Brand Visual Kit for Oddly Kept.

Matches the final warm cardstock (#F5F1E8), deep ink (#181817), terracotta (#B84A27),
Instrument Serif typography, and real-object photography in assets/editorial/.
"""

from __future__ import annotations

import math
import random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "scripts" / "fonts"
OUT = ROOT / "assets" / "brand"
EDITORIAL = ROOT / "assets" / "editorial"
OUT.mkdir(parents=True, exist_ok=True)

STONE = (245, 241, 232)       # #F5F1E8 warm cotton cardstock
STONE_ALT = (237, 232, 222)   # #EDE8DE subtle inset mat
CHARCOAL = (24, 24, 23)       # #181817 deep ink
MUTED = (95, 92, 86)          # #5F5C56 warm graphite
TERRACOTTA = (184, 74, 39)    # #B84A27 studio ochre
PAPER_LINE = (213, 207, 194)  # #D5CFC2 fine border


def load_font(path: Path, size: int, weight: int | None = None) -> ImageFont.FreeTypeFont:
    font = ImageFont.truetype(str(path), size=size)
    if weight is not None:
        try:
            font.set_variation_by_axes([weight])
        except Exception:
            pass
    return font


def add_paper_grain(img: Image.Image, strength: int = 8, seed: int = 42, blend: float = 0.038) -> Image.Image:
    rng = random.Random(seed)
    w, h = img.size
    noise = Image.new("RGB", (w // 2, h // 2))
    pixels = [(128 + rng.randint(-strength, strength),) * 3 for _ in range((w // 2) * (h // 2))]
    noise.putdata(pixels)
    noise = noise.resize((w, h), Image.Resampling.BILINEAR)
    return Image.blend(img, noise, blend)


def draw_centered_text(
    draw: ImageDraw.ImageDraw,
    text: str,
    cx: float,
    cy: float,
    font: ImageFont.FreeTypeFont,
    fill: tuple[int, int, int],
    tracking: int = 0,
) -> None:
    if tracking == 0:
        bbox = draw.textbbox((0, 0), text, font=font)
        w = bbox[2] - bbox[0]
        h = bbox[3] - bbox[1]
        draw.text((cx - w / 2 - bbox[0], cy - h / 2 - bbox[1]), text, font=font, fill=fill)
        return

    widths = [draw.textlength(ch, font=font) for ch in text]
    total_w = sum(widths) + tracking * max(0, len(text) - 1)
    sample_bbox = draw.textbbox((0, 0), text, font=font)
    h = sample_bbox[3] - sample_bbox[1]
    x = cx - total_w / 2
    y = cy - h / 2 - sample_bbox[1]
    for ch, w in zip(text, widths):
        draw.text((x, y), ch, font=font, fill=fill)
        x += w + tracking


def draw_wax_seal_mark(draw: ImageDraw.ImageDraw, cx: float, cy: float, r: float = 28) -> None:
    """Minimal boutique colophon emblem: terracotta wax-seal circle with crisp archival key-notch."""
    draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=TERRACOTTA)
    # Fine off-center cream inner dot & hairline stem (keeps silhouette distinct at 32px thumbnail size)
    ir = r * 0.24
    draw.ellipse((cx - ir, cy - ir, cx + ir, cy + ir), fill=STONE)
    draw.line((cx, cy + ir, cx, cy + r * 0.62), fill=STONE, width=3)


def build_editorial_avatar() -> Path:
    size = 1080
    img = Image.new("RGB", (size, size), STONE)
    img = add_paper_grain(img, strength=7, seed=42)
    draw = ImageDraw.Draw(img)
    cx = cy = size // 2

    # Warm cotton stationery inner dial inside safe IG circular mask
    draw.ellipse((96, 96, size - 96, size - 96), fill=STONE_ALT, outline=PAPER_LINE, width=2)
    draw.ellipse((116, 116, size - 116, size - 116), outline=(228, 223, 212), width=1)

    # Artisanal terracotta parcel seal mark above wordmark
    draw_wax_seal_mark(draw, cx, 294, r=24)

    # Instrument Serif literary wordmark sized to stay legible at tiny comment-avatar scales
    serif_lg = load_font(FONTS / "InstrumentSerif-Regular.ttf", 224)
    draw_centered_text(draw, "Oddly", cx, 472, serif_lg, CHARCOAL, tracking=-3)
    draw_centered_text(draw, "Kept", cx, 646, serif_lg, CHARCOAL, tracking=-3)

    # Terracotta stitch hairline + boutique descriptor
    draw.line((cx - 72, 766, cx + 72, 766), fill=TERRACOTTA, width=3)
    sans_sub = load_font(FONTS / "InstrumentSans-Var.ttf", 28, weight=500)
    draw_centered_text(draw, "objects worth keeping", cx, 814, sans_sub, MUTED, tracking=1)

    out = OUT / "profile_avatar_1080.png"
    img.save(out, "PNG", optimize=True)
    return out


def crop_square_highlight(
    src_path: Path,
    focus: tuple[float, float],
    zoom: float,
    out_name: str,
) -> Path:
    """Create a 1080x1080 Story Highlight cover framed cleanly for IG's circular mask."""
    im = Image.open(src_path).convert("RGB")
    sw, sh = im.size
    side = int(min(sw, sh) / max(1.0, zoom))
    cx = sw * focus[0]
    cy = sh * focus[1]
    left = max(0, min(sw - side, int(cx - side / 2)))
    top = max(0, min(sh - side, int(cy - side / 2)))
    sq = im.crop((left, top, left + side, top + side)).resize((1080, 1080), Image.Resampling.LANCZOS)
    sq = add_paper_grain(sq, strength=5, seed=hash(out_name) & 0xFF, blend=0.025)
    out = OUT / out_name
    sq.save(out, "PNG", optimize=True)
    return out


if __name__ == "__main__":
    outputs = [
        build_editorial_avatar(),
        # 00 Vetted Standard: Pilot Kakuno fountain pen & brass studio flatlay
        crop_square_highlight(EDITORIAL / "kakuno" / "mood_2.jpg", (0.49, 0.50), 1.12, "highlight_00_vetted_standard.png"),
        # 01 Desk & Light: Wipro Garnet white lamp glowing over open book & green blotter
        crop_square_highlight(EDITORIAL / "reels" / "lamp_night_desk.jpg", (0.48, 0.44), 1.05, "highlight_01_desk_light.png"),
        # 02 Carry & Watch: Timex Classics Roman-numeral wristwear in café window light
        crop_square_highlight(EDITORIAL / "reels" / "timex_wrist_editorial.jpg", (0.50, 0.52), 1.25, "highlight_02_carry_watch.png"),
        # 03 Home Cafe: HASTHIP 304 steel gooseneck kettle in morning sunlight
        crop_square_highlight(EDITORIAL / "kettle" / "mood_1.jpg", (0.50, 0.54), 1.05, "highlight_03_home_cafe.png"),
        # 04 Everyday Carry (optional 5th highlight): ZOUK woven jute & terracotta wallet on travertine
        crop_square_highlight(EDITORIAL / "zouk" / "mood_1.jpg", (0.49, 0.54), 1.12, "highlight_04_everyday_carry.png"),
    ]
    print("Generated cohesive art-store Brand Kit:")
    for p in outputs:
        print(f" - {p}")
