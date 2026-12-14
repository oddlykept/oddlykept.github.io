"""Generate an editorial, Kinfolk/Aesop-inspired Brand Visual Kit for Oddly Kept."""

import random
from pathlib import Path
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "scripts" / "fonts"
OUT = ROOT / "assets" / "brand"
OBJECTS = ROOT / "assets" / "objects"
OUT.mkdir(parents=True, exist_ok=True)

STONE = (238, 238, 235)      # #eeeeeb
LINEN = (225, 225, 221)      # #e1e1dd
CHARCOAL = (28, 29, 31)      # #1c1d1f
MUTED = (92, 94, 98)         # #5c5e62
TERRACOTTA = (194, 80, 27)   # #c2501b


def load_font(path: Path, size: int, weight: int | None = None) -> ImageFont.FreeTypeFont:
    font = ImageFont.truetype(str(path), size=size)
    if weight is not None:
        try:
            font.set_variation_by_axes([weight])
        except Exception:
            pass
    return font


def add_paper_grain(img: Image.Image, strength: int = 5) -> Image.Image:
    """Add subtle tactile uncoated paper grain."""
    rng = random.Random(42)
    w, h = img.size
    noise = Image.new("RGB", (w // 2, h // 2))
    pixels = []
    for _ in range((w // 2) * (h // 2)):
        delta = rng.randint(-strength, strength)
        pixels.append((128 + delta, 128 + delta, 128 + delta))
    noise.putdata(pixels)
    noise = noise.resize((w, h), Image.Resampling.BILINEAR)
    return Image.blend(img, noise, 0.04)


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


def build_editorial_avatar() -> Path:
    size = 1080
    img = Image.new("RGB", (size, size), STONE)
    img = add_paper_grain(img, strength=10)
    draw = ImageDraw.Draw(img)
    cx = cy = size // 2

    # Tactile subtle blind-deboss circle inside safe Instagram crop
    draw.ellipse((116, 116, size - 116, size - 116), fill=LINEN, outline=(206, 204, 198), width=2)

    # Small burnt-terracotta arc/seal mark at top
    draw.arc((cx - 24, 290, cx + 24, 338), start=200, end=340, fill=TERRACOTTA, width=5)
    draw.ellipse((cx - 7, 326, cx + 7, 340), fill=TERRACOTTA)

    # Instrument Serif literary wordmark
    serif_lg = load_font(FONTS / "InstrumentSerif-Regular.ttf", 214)
    draw_centered_text(draw, "Oddly", cx, 468, serif_lg, CHARCOAL, tracking=-2)
    draw_centered_text(draw, "Kept", cx, 646, serif_lg, CHARCOAL, tracking=-2)

    # Quiet hairline + sub-label
    draw.line((cx - 90, 766, cx + 90, 766), fill=TERRACOTTA, width=3)
    sans_sub = load_font(FONTS / "InstrumentSans-Var.ttf", 30, weight=500)
    draw_centered_text(draw, "Curated Objects", cx, 814, sans_sub, MUTED, tracking=2)

    out = OUT / "profile_avatar_1080.png"
    img.save(out, "PNG", optimize=True)
    return out


def build_standard_highlight() -> Path:
    size = 1080
    img = Image.new("RGB", (size, size), STONE)
    img = add_paper_grain(img, strength=10)
    draw = ImageDraw.Draw(img)
    cx = cy = size // 2

    draw.ellipse((96, 96, size - 96, size - 96), fill=LINEN, outline=(206, 204, 198), width=2)

    serif_xl = load_font(FONTS / "InstrumentSerif-Regular.ttf", 250)
    draw_centered_text(draw, "4.2+", cx, cy - 42, serif_xl, CHARCOAL, tracking=-4)

    draw.line((cx - 80, cy + 104, cx + 80, cy + 104), fill=TERRACOTTA, width=4)
    sans = load_font(FONTS / "InstrumentSans-Var.ttf", 34, weight=500)
    draw_centered_text(draw, "Vetted Standard", cx, cy + 162, sans, MUTED, tracking=1)

    out = OUT / "highlight_00_vetted_standard.png"
    img.save(out, "PNG", optimize=True)
    return out


def crop_photo_highlight(
    src_path: Path,
    crop_box: tuple[float, float, float, float],
    out_name: str,
) -> Path:
    """Create a 1080x1080 Instagram Story Highlight cover from an editorial photograph."""
    src = Image.open(src_path).convert("RGB")
    sw, sh = src.size
    left = int(sw * crop_box[0])
    top = int(sh * crop_box[1])
    right = int(sw * crop_box[2])
    bottom = int(sh * crop_box[3])

    cropped = src.crop((left, top, right, bottom))
    cw, ch = cropped.size
    side = min(cw, ch)
    cx, cy = cw // 2, ch // 2
    square = cropped.crop((cx - side // 2, cy - side // 2, cx + side // 2, cy + side // 2))
    square = square.resize((1080, 1080), Image.Resampling.LANCZOS)

    out = OUT / out_name
    square.save(out, "PNG", optimize=True)
    return out


if __name__ == "__main__":
    hero = OBJECTS / "hero_cabinet.jpg"
    carry = OBJECTS / "carry_watch_scene.jpg"
    cafe = OBJECTS / "cafe_craft_scene.jpg"

    outputs = [
        build_editorial_avatar(),
        build_standard_highlight(),
        # 01 Desk & Light: glowing articulated lamp on walnut & dark plaster
        crop_photo_highlight(hero, (0.58, 0.04, 0.96, 0.72), "highlight_01_desk_light.png"),
        # 02 Carry & Watch: brushed steel watch & leather card sleeve on limestone
        crop_photo_highlight(carry, (0.12, 0.05, 0.88, 0.96), "highlight_02_carry_watch.png"),
        # 03 Home Cafe: matte gooseneck kettle + lid dial & steel burr grinder
        crop_photo_highlight(cafe, (0.04, 0.10, 0.62, 0.86), "highlight_03_home_cafe.png"),
    ]
    print("Generated soulful editorial Brand Kit:")
    for p in outputs:
        print(f" - {p}")
