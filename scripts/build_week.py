"""Weekly automation pipeline for Oddly Kept.

Reads products.json and emits:
1. 15 Pinterest Pins (1000x1500 PNG) into assets/pins/ and output/<week>/pins/
2. 4 Indie Art-Store Instagram Carousels (4 slides x 1080x1350 PNG each = 16 slides)
   into output/<week>/ig_carousels/<slug>/slide_01.png .. slide_04.png
3. output/<week>/pinterest_batch.csv (exact 8 Pinterest bulk headers, UTC dates)
4. output/<week>/reels/captions.txt (4 human art-store carousel captions + 5 Reel scripts)
5. output/<week>/inro_setup.md (Inro Comment-to-DM setup)
"""

from __future__ import annotations

import csv
import json
import math
import random
import shutil
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "scripts" / "fonts"
SFNS_FONT = Path("/System/Library/Fonts/SFNS.ttf")
WEEK_ID = "2026-W50"
OUT_WEEK = ROOT / "output" / WEEK_ID
OUT_PINS_WEEK = OUT_WEEK / "pins"
OUT_CAROUSELS = OUT_WEEK / "ig_carousels"
OUT_REELS = OUT_WEEK / "reels"
ASSETS_PINS = ROOT / "assets" / "pins"

for d in (OUT_PINS_WEEK, OUT_CAROUSELS, OUT_REELS, ASSETS_PINS):
    d.mkdir(parents=True, exist_ok=True)

# Tactile indie paper & ink palette
STONE = (245, 241, 232)       # #F5F1E8 warm cotton cardstock
STONE_ALT = (237, 232, 222)   # #EDE8DE subtle inset mat
CHARCOAL = (28, 29, 31)       # #1C1D1F ink black
MUTED = (95, 92, 86)          # #5F5C56 warm graphite
TERRACOTTA = (184, 74, 39)    # #B84A27 studio ochre-terracotta
PAPER_LINE = (213, 207, 194)  # #D5CFC2 hairline divider
INK_CREAM = (249, 246, 240)   # #F9F6F0 warm photo type


def load_font(name: str, size: int, weight: int | None = None) -> ImageFont.FreeTypeFont:
    font = ImageFont.truetype(str(FONTS / name), size=size)
    if weight is not None:
        try:
            font.set_variation_by_axes([weight])
        except Exception:
            pass
    return font


def load_ui_font(size: int, weight: int | None = None) -> ImageFont.FreeTypeFont:
    """Use SFNS when ₹ or ★ glyph support is needed alongside clean studio sans."""
    if SFNS_FONT.exists():
        font = ImageFont.truetype(str(SFNS_FONT), size=size)
        if weight is not None:
            try:
                font.set_variation_by_axes([weight])
            except Exception:
                pass
        return font
    return load_font("InstrumentSans-Var.ttf", size=size, weight=weight)


def add_paper_grain(img: Image.Image, strength: int = 6, seed: int = 11, blend: float = 0.03) -> Image.Image:
    rng = random.Random(seed)
    w, h = img.size
    noise = Image.new("RGB", (w // 2, h // 2))
    pixels = []
    for _ in range((w // 2) * (h // 2)):
        d = rng.randint(-strength, strength)
        pixels.append((128 + d, 128 + d, 128 + d))
    noise.putdata(pixels)
    noise = noise.resize((w, h), Image.Resampling.BILINEAR)
    return Image.blend(img, noise, blend)


def draw_star(draw: ImageDraw.ImageDraw, cx: float, cy: float, r_outer: float, fill: tuple[int, int, int]) -> None:
    pts = []
    r_inner = r_outer * 0.42
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        r = r_outer if i % 2 == 0 else r_inner
        pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
    draw.polygon(pts, fill=fill)


def wrap_lines(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_w: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    curr = ""
    for w in words:
        cand = f"{curr} {w}".strip()
        if draw.textlength(cand, font=font) <= max_w or not curr:
            curr = cand
        else:
            lines.append(curr)
            curr = w
    if curr:
        lines.append(curr)
    return lines


def crop_cover_zoom(
    src_path: Path,
    target_w: int,
    target_h: int,
    focus: tuple[float, float] = (0.5, 0.5),
    zoom: float = 1.0,
) -> Image.Image:
    """Cover crop with optional center-point magnification (`zoom >= 1.0`)."""
    im = Image.open(src_path).convert("RGB")
    sw, sh = im.size
    target_ratio = target_w / target_h
    src_ratio = sw / sh
    if src_ratio > target_ratio:
        base_h = sh
        base_w = sh * target_ratio
    else:
        base_w = sw
        base_h = sw / target_ratio

    crop_w = base_w / max(1.0, zoom)
    crop_h = base_h / max(1.0, zoom)
    cx = sw * focus[0]
    cy = sh * focus[1]
    left = max(0.0, min(sw - crop_w, cx - crop_w / 2.0))
    top = max(0.0, min(sh - crop_h, cy - crop_h / 2.0))
    im = im.crop((left, top, left + crop_w, top + crop_h))
    return im.resize((target_w, target_h), Image.Resampling.LANCZOS)


def apply_vertical_scrim(
    base: Image.Image,
    y_start: int,
    y_end: int,
    max_alpha: int = 145,
    top_down: bool = False,
) -> Image.Image:
    """Soft gradient scrim so light ink text remains effortlessly legible over raw photography."""
    w, h = base.size
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    odraw = ImageDraw.Draw(overlay)
    span = max(1, y_end - y_start)
    for y in range(max(0, y_start), min(h, y_end)):
        t = (y - y_start) / span
        if top_down:
            t = 1.0 - t
        # Smoothstep falloff
        eased = t * t * (3.0 - 2.0 * t)
        a = int(max_alpha * eased)
        odraw.line([(0, y), (w, y)], fill=(18, 17, 15, a))
    return Image.alpha_composite(base.convert("RGBA"), overlay).convert("RGB")


def render_pin(item: dict, idx: int) -> Path:
    W, H = 1000, 1500
    canvas = Image.new("RGB", (W, H), STONE)
    canvas = add_paper_grain(canvas, strength=6, seed=idx + 10)
    draw = ImageDraw.Draw(canvas)

    photo_path = ROOT / item["photo_ref"]
    focus_options = [(0.5, 0.5), (0.58, 0.45), (0.42, 0.55), (0.55, 0.40), (0.48, 0.52)]
    focus = focus_options[idx % len(focus_options)]
    photo = crop_cover_zoom(photo_path, 880, 720, focus=focus, zoom=1.0)
    canvas.paste(photo, (60, 60))
    draw.rectangle((60, 60, 940, 780), outline=PAPER_LINE, width=2)

    # Hard-coded #Ad pill in top-left safe margin
    sans_ad = load_font("InstrumentSans-Var.ttf", 21, weight=600)
    draw.rounded_rectangle((84, 84, 162, 126), radius=5, fill=CHARCOAL)
    draw.text((103, 93), "#Ad", font=sans_ad, fill=STONE)

    sans_meta = load_font("InstrumentSans-Var.ttf", 23, weight=500)
    ui_meta = load_ui_font(22, weight=500)
    y = 812
    draw.text((60, y), f"Oddly Kept  ·  {item['pillar']}", font=sans_meta, fill=MUTED)
    tier_txt = item["price_tier"]
    tier_w = draw.textlength(tier_txt, font=ui_meta)
    draw.text((940 - tier_w, y + 2), tier_txt, font=ui_meta, fill=TERRACOTTA)

    serif_title = load_font("InstrumentSerif-Regular.ttf", 64)
    title_lines = wrap_lines(draw, item["title"], serif_title, 880)[:3]
    y = 864
    for line in title_lines:
        draw.text((60, y), line, font=serif_title, fill=CHARCOAL)
        y += 70

    y += 12
    draw.line((60, y, 148, y), fill=TERRACOTTA, width=3)
    y += 24

    sans_body = load_font("InstrumentSans-Var.ttf", 29, weight=400)
    body_lines = wrap_lines(draw, item["editorial_note"], sans_body, 880)[:3]
    for line in body_lines:
        draw.text((60, y), line, font=sans_body, fill=CHARCOAL)
        y += 40

    mono_spec = load_font("JetBrainsMono-Medium.ttf", 19)
    draw.line((60, 1280, 940, 1280), fill=PAPER_LINE, width=2)
    draw.text((60, 1300), item["spec_line"], font=mono_spec, fill=MUTED)

    stamp_y = 1362
    stamp_h = 56
    stamp_text = f" {item['rating']:.1f}  ·  {item['reviews_count']:,} ratings  ·  vetted"
    text_w = draw.textlength(stamp_text, font=sans_meta)
    pill_w = int(text_w + 56)
    draw.rounded_rectangle((60, stamp_y, 60 + pill_w, stamp_y + stamp_h), radius=6, fill=CHARCOAL)
    draw_star(draw, 86, stamp_y + stamp_h / 2, 10, TERRACOTTA)
    draw.text((100, stamp_y + 15), stamp_text, font=sans_meta, fill=STONE)

    cta_txt = "oddlykept.github.io"
    cta_w = draw.textlength(cta_txt, font=sans_meta)
    draw.text((940 - cta_w, stamp_y + 15), cta_txt, font=sans_meta, fill=CHARCOAL)

    fname = Path(item["image_source_path"]).name
    out_asset = ASSETS_PINS / fname
    out_week = OUT_PINS_WEEK / fname
    canvas.save(out_asset, "PNG", optimize=True)
    canvas.save(out_week, "PNG", optimize=True)
    return out_asset


def draw_translucent_tag(base: Image.Image, xy: tuple[int, int], text: str, font: ImageFont.FreeTypeFont) -> Image.Image:
    rgba = base.convert("RGBA")
    tmp_draw = ImageDraw.Draw(rgba)
    tw = tmp_draw.textlength(text, font=font)
    px, py = xy
    box = (px, py, int(px + tw + 32), py + 40)
    overlay = Image.new("RGBA", rgba.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    od.rounded_rectangle(box, radius=20, fill=(245, 241, 232, 218), outline=(213, 207, 194, 240), width=1)
    od.text((px + 16, py + 8), text, font=font, fill=CHARCOAL)
    return Image.alpha_composite(rgba, overlay).convert("RGB")


def render_object_carousel(story: dict, item: dict) -> list[Path]:
    """Render a 4-slide 1080x1350 indie art-store carousel for a single real object."""
    slug_dir = OUT_CAROUSELS / story["folder"]
    slug_dir.mkdir(parents=True, exist_ok=True)
    W, H = 1080, 1350
    saved: list[Path] = []

    serif_hero = load_font("InstrumentSerif-Regular.ttf", 70)
    serif_mid = load_font("InstrumentSerif-Regular.ttf", 48)
    serif_card = load_font("InstrumentSerif-Regular.ttf", 52)
    sans_sm = load_font("InstrumentSans-Var.ttf", 22, weight=500)
    sans_xs = load_font("InstrumentSans-Var.ttf", 19, weight=500)
    sans_body = load_font("InstrumentSans-Var.ttf", 27, weight=400)
    ui_sm = load_ui_font(22, weight=500)

    # ── SLIDE 01: Full-bleed opening mood + quiet editorial whisper ──
    s1 = crop_cover_zoom(ROOT / story["s1_photo"], W, H, focus=story.get("s1_focus", (0.5, 0.5)), zoom=story.get("s1_zoom", 1.0))
    s1 = apply_vertical_scrim(s1, 900, H, max_alpha=150)
    s1 = apply_vertical_scrim(s1, 0, 210, max_alpha=55, top_down=True)
    s1 = add_paper_grain(s1, strength=5, seed=story["seed"] + 1, blend=0.025)
    s1 = draw_translucent_tag(s1, (64, 62), f"#Ad  ·  object {item['index']}", sans_xs)
    d1 = ImageDraw.Draw(s1)

    h1_lines = wrap_lines(d1, story["s1_title"], serif_hero, 920)[:2]
    y = 1058 if len(h1_lines) == 2 else 1126
    for line in h1_lines:
        d1.text((64, y), line, font=serif_hero, fill=INK_CREAM)
        y += 76
    d1.text((64, y + 10), story["s1_sub"], font=sans_sm, fill=(230, 224, 212))
    c1 = "01 / 04  →"
    d1.text((1016 - d1.textlength(c1, font=sans_xs), y + 13), c1, font=sans_xs, fill=(230, 224, 212))
    p1 = slug_dir / "slide_01.png"
    s1.save(p1, "PNG", optimize=True)
    saved.append(p1)

    # ── SLIDE 02: Gallery cotton mount + mood-2 print + shopkeeper observation ──
    s2 = Image.new("RGB", (W, H), STONE)
    s2 = add_paper_grain(s2, strength=6, seed=story["seed"] + 2, blend=0.03)
    d2 = ImageDraw.Draw(s2)

    print_img = crop_cover_zoom(ROOT / story["s2_photo"], 904, 860, focus=story.get("s2_focus", (0.5, 0.5)), zoom=story.get("s2_zoom", 1.0))
    # Subtle soft drop mat behind mounted print
    d2.rectangle((92, 92, 996, 956), fill=STONE_ALT)
    s2.paste(print_img, (88, 86))
    d2.rectangle((88, 86, 992, 946), outline=PAPER_LINE, width=2)

    d2.line((88, 1004, 140, 1004), fill=TERRACOTTA, width=3)
    s2_lines = wrap_lines(d2, story["s2_note"], serif_mid, 904)[:3]
    y = 1034
    for line in s2_lines:
        d2.text((88, y), line, font=serif_mid, fill=CHARCOAL)
        y += 58

    d2.text((88, 1262), f"Oddly Kept  ·  {story['s2_mood_tag']}", font=sans_xs, fill=MUTED)
    c2 = "02 / 04  →"
    d2.text((992 - d2.textlength(c2, font=sans_xs), 1262), c2, font=sans_xs, fill=MUTED)
    p2 = slug_dir / "slide_02.png"
    s2.save(p2, "PNG", optimize=True)
    saved.append(p2)

    # ── SLIDE 03: Tactile close-up / hands-in-frame detail mood ──
    s3 = crop_cover_zoom(ROOT / story["s3_photo"], W, H, focus=story.get("s3_focus", (0.5, 0.5)), zoom=story.get("s3_zoom", 1.0))
    s3 = apply_vertical_scrim(s3, 1010, H, max_alpha=155)
    s3 = add_paper_grain(s3, strength=5, seed=story["seed"] + 3, blend=0.025)
    d3 = ImageDraw.Draw(s3)
    s3_lines = wrap_lines(d3, story["s3_note"], sans_body, 860)[:2]
    y = 1170 if len(s3_lines) == 2 else 1206
    for line in s3_lines:
        d3.text((64, y), line, font=sans_body, fill=INK_CREAM)
        y += 38
    d3.text((64, 1266), story["s3_mood_tag"], font=sans_xs, fill=(215, 209, 198))
    c3 = "03 / 04  →"
    d3.text((1016 - d3.textlength(c3, font=sans_xs), 1266), c3, font=sans_xs, fill=(215, 209, 198))
    p3 = slug_dir / "slide_03.png"
    s3.save(p3, "PNG", optimize=True)
    saved.append(p3)

    # ── SLIDE 04: Tactile parcel / art-store specimen card ──
    s4 = Image.new("RGB", (W, H), STONE)
    s4 = add_paper_grain(s4, strength=6, seed=story["seed"] + 4, blend=0.03)
    d4 = ImageDraw.Draw(s4)

    # Delicate archival stationery double hairline frame
    d4.rectangle((48, 48, W - 48, H - 48), outline=PAPER_LINE, width=2)
    d4.rectangle((58, 58, W - 58, H - 58), outline=(228, 223, 212), width=1)

    thumb = crop_cover_zoom(ROOT / story["s4_photo"], 884, 480, focus=story.get("s4_focus", (0.5, 0.5)), zoom=story.get("s4_zoom", 1.0))
    s4.paste(thumb, (98, 102))
    d4.rectangle((98, 102, 982, 582), outline=PAPER_LINE, width=2)

    d4.text((98, 618), f"ODDLY KEPT  ·  SHELF OBJECT {item['index']}", font=sans_xs, fill=TERRACOTTA)
    card_title_lines = wrap_lines(d4, item["title"], serif_card, 884)[:2]
    y = 656
    for line in card_title_lines:
        d4.text((98, y), line, font=serif_card, fill=CHARCOAL)
        y += 60

    y += 12
    why_lines = wrap_lines(d4, story["s4_why"], sans_body, 884)[:3]
    for line in why_lines:
        d4.text((98, y), line, font=sans_body, fill=CHARCOAL)
        y += 39

    y += 22
    d4.line((98, y, 982, y), fill=PAPER_LINE, width=1)
    y += 24
    material_line = f"{story['s4_materials']}  ·  {item['price_tier']} on Amazon India"
    for line in wrap_lines(d4, material_line, ui_sm, 884)[:2]:
        d4.text((98, y), line, font=ui_sm, fill=MUTED)
        y += 32

    y += 22
    invite_lines = wrap_lines(d4, story["s4_invite"], sans_sm, 884)[:2]
    for line in invite_lines:
        d4.text((98, y), line, font=sans_sm, fill=TERRACOTTA)
        y += 32

    # Quiet compliance footer inside specimen card
    d4.line((98, 1206, 982, 1206), fill=PAPER_LINE, width=1)
    foot_left = f"{item['rating']:.1f} stars across {item['reviews_count']:,} reader reviews  ·  #Ad paid affiliate archive"
    d4.text((98, 1228), foot_left, font=sans_xs, fill=MUTED)
    c4 = "04 / 04"
    d4.text((982 - d4.textlength(c4, font=sans_xs), 1228), c4, font=sans_xs, fill=MUTED)

    p4 = slug_dir / "slide_04.png"
    s4.save(p4, "PNG", optimize=True)
    saved.append(p4)
    return saved


def write_pinterest_csv(items: list[dict], base_url: str) -> Path:
    utc_slots = [
        "2026-12-15T09:00:00",
        "2026-12-15T15:00:00",
        "2026-12-16T09:00:00",
        "2026-12-16T15:00:00",
        "2026-12-17T09:00:00",
        "2026-12-17T15:00:00",
        "2026-12-18T09:00:00",
        "2026-12-18T15:00:00",
        "2026-12-19T09:00:00",
        "2026-12-19T15:00:00",
        "2026-12-20T06:30:00",
        "2026-12-20T14:30:00",
        "2026-12-20T16:00:00",
        "2026-12-21T09:00:00",
        "2026-12-21T15:00:00",
    ]
    csv_path = OUT_WEEK / "pinterest_batch.csv"
    headers = [
        "Title",
        "Media URL",
        "Pinterest board",
        "Thumbnail",
        "Description",
        "Link",
        "Publish date",
        "Keywords",
    ]
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        for item, dt in zip(items, utc_slots):
            title = item["pin_title"][:100]
            desc = item["pin_description"][:500]
            assert desc.startswith("#Ad"), f"Missing #Ad upfront for {item['id']}"
            media_url = f"{base_url.rstrip('/')}/{item['image_source_path']}"
            link = f"{base_url.rstrip('/')}/{item['lookbook_anchor']}"
            writer.writerow([
                title,
                media_url,
                item["board_name"],
                "",
                desc,
                link,
                dt,
                item["keywords"],
            ])
    return csv_path


def write_captions_and_inro(base_url: str) -> tuple[Path, Path]:
    captions_path = OUT_REELS / "captions.txt"
    captions_text = """# ODDLY KEPT (@oddlykept.archive) — WEEK 1 ART-STORE CAROUSELS, REELS & 2026 IG SEO CAPTIONS
# Strategy (verified 2026 Instagram guidance):
# - Hard limit of 3-5 hyper-relevant niche hashtags (avoid banned/generic spam like #reels #viral #explore).
# - Write searchable descriptive keywords naturally in lines 1-2 (Instagram indexes captions + on-screen text).
# - Always enable Meta Paid Partnership / Branded Content toggle alongside #Ad in line 1.

========================================================================
CAROUSEL 01 — ig_carousels/01_pilot_kakuno/ (4 slides)
Audio suggestion if sharing to Stories: "aesthetic calm piano"
========================================================================
#Ad Pilot Kaküno matte grey fountain pen — minimalist Japanese stationery find on Amazon India.

There is a small shift between rushing a to-do list and sitting down with a quiet notebook for ten minutes. The six-sided charcoal barrel stays put beside your coffee mug without rolling off, and its medium steel nib writes smoothly right out of the box.

Reply ARCHIVE below if you'd like the shelf link sent to your DMs (or tap oddlykept.github.io in bio).

As an Amazon Associate I earn from qualifying purchases.
#fountainpen #stationeryindia #analogdesk #minimaldesk #slowlivingindia

========================================================================
CAROUSEL 02 — ig_carousels/02_zouk_wallet/ (4 slides)
Audio suggestion if sharing to Stories: "warm acoustic guitar instrumental"
========================================================================
#Ad ZOUK handmade woven jute and vegan leather zip wallet — tactile everyday carry find under ₹1,000 on Amazon India.

Instead of bulky black nylon or synthetic flaps, this indigo-coral geometric jacquard pouch pairs textured raw jute with smooth terracotta vegan leather trim and room inside for a phone, cards, and loose keys.

Say CARRY below and I'll send the direct Oddly Kept shelf note to your inbox.

As an Amazon Associate I earn from qualifying purchases.
#everydaycarry #everydaycarryindia #handmadegoods #zouk #minimalstyleindia

========================================================================
CAROUSEL 03 — ig_carousels/03_hasthip_kettle/ (4 slides)
Audio suggestion if sharing to Stories: "cozy morning lofi instrumental"
========================================================================
#Ad HASTHIP 1200ml stovetop gooseneck kettle with built-in lid thermometer — home café pour-over setup under ₹2,000.

Boiling water poured too fast scalds half the sweetness out of morning coffee. A balanced 304 stainless steel swan-neck kettle and an analog temperature dial right inside the knob make manual pour-over blooming calm and steady.

Comment BREW below if you want the direct Amazon India shelf link.

As an Amazon Associate I earn from qualifying purchases.
#homecafeindia #pourovercoffee #morningritual #slowmorning #coffeecorner

========================================================================
CAROUSEL 04 — ig_carousels/04_wipro_garnet_desk/ (4 slides)
Audio suggestion if sharing to Stories: "slowed calm ambient instrumental"
========================================================================
#Ad Wipro Garnet 6W touch dimming desk lamp over a deep-green vegan leather desk mat — warm WFH study corner under ₹1,500.

Overhead tube lights flatten an entire room after dark. Pairing a soft three-step touch gooseneck lamp with a 90x45 cm wipeable vegan leather desk blotter turns any plain wooden table into a quiet late-evening reading desk.

Say DESK below if you'd like links to both objects from our shelf.

As an Amazon Associate I earn from qualifying purchases.
#desksetup #wfhindia #minimalsetups #studycorner #aestheticspaces

========================================================================
WEEK 1 REELS SCHEDULE (IST) — Pre-Mixed 1080x1920 H.264 MP4s in output/2026-W50/reels/
Note: Each MP4 includes mastered real music (-14 LUFS) + cue-locked ASMR foley.
Tip: Upload with Original Audio (keep 85-100%) OR layer trending IG "aesthetic lofi" audio softly at 15-20%.
========================================================================

REEL 01 (reel_01_desk.mp4) | Mon 7:30 PM IST | Trigger: DESK
Audio baked: Piano Reflections (Mixkit) + shutter & book-page foley | IG search alternative: "calm felt piano aesthetic"
Caption:
#Ad Minimalist WFH desk lighting upgrade under ₹1,500 on Amazon India: warm 3-grade touch dimming Wipro Garnet LED lamp paired with a matte green vegan leather desk mat for cozy late-night reading without overhead glare. Say DESK for the Oddly Kept shelf links.
As an Amazon Associate I earn from qualifying purchases.
#desksetup #wfhindia #minimalsetups #deskgoals #aestheticspaces

REEL 02 (reel_02_watch.mp4) | Tue 7:00 PM IST | Trigger: WATCH
Audio baked: Sweet September chill lofi (Mixkit) + crisp clasp/shutter foley | IG search alternative: "chill nostalgic lofi beat"
Caption:
#Ad Minimalist Roman-dial analog wristwatch under ₹2,000 on Amazon India: clean white Timex Classics dial with slim two-tone steel bracelet that pairs quietly with linen shirts and everyday coffee runs. Comment WATCH for the shelf link.
As an Amazon Associate I earn from qualifying purchases.
#minimalwatch #watchcommunityindia #everydaycarry #classicstyle #edcindia

REEL 03 (reel_03_brew.mp4) | Wed 6:00 PM IST | Trigger: BREW
Audio baked: Serene View ambient acoustic (Mixkit) + real gooseneck pour foley | IG search alternative: "cozy acoustic coffee morning"
Caption:
#Ad Home café pour-over coffee setup under ₹2,000 on Amazon India: HASTHIP 1.2L stainless stovetop gooseneck kettle with built-in lid thermometer and steady precision spout for sweet, slow morning extraction. Comment BREW for the direct link.
As an Amazon Associate I earn from qualifying purchases.
#homecafe #homecafeindia #pourovercoffee #morningritual #slowmorning

REEL 04 (reel_04_carry.mp4) | Thu 11:30 AM IST | Trigger: CARRY
Audio baked: Sleepy Cat sunlit lofi (Mixkit) + linen & paper slide foley | IG search alternative: "aesthetic lofi instrumental"
Caption:
#Ad Handmade woven jute and vegan leather everyday carry wallet under ₹1,000 on Amazon India: ZOUK indigo-coral craft zip pouch with phone sleeve and stitched terracotta trim built for clean café tables. Say CARRY for the Oddly Kept link.
As an Amazon Associate I earn from qualifying purchases.
#everydaycarry #everydaycarryindia #edcgear #minimalbag #indianhomes

REEL 05 (reel_05_archive.mp4) | Sun 8:30 PM IST | Trigger: ARCHIVE
Audio baked: Valley Sunset acoustic strings (Mixkit) + fountain-pen paper writing foley | IG search alternative: "studio ghibli inspired soft piano"
Caption:
#Ad Screen-free desk stationery find under ₹1,000 on Amazon India: Japanese Pilot Kaküno matte charcoal fountain pen with balanced hexagonal grip and forgiving medium steel nib for unhurried daily notebooks. Comment ARCHIVE for the full cabinet link.
As an Amazon Associate I earn from qualifying purchases.
#fountainpen #stationeryshop #analogdesk #slowlivingindia #desksetupindia
"""
    captions_path.write_text(captions_text, encoding="utf-8")

    inro_path = OUT_WEEK / "inro_setup.md"
    inro_text = f"""# Inrō Comment-to-DM Setup (Free Plan — 100 contacts/mo cap)

Enable **Comment Pacing** and set a **hard monthly active-contact cap** before turning on automations.

## Rotating Public Replies
- `"Sent the vetted cabinet link to your DMs."`
- `"Dropped the Oddly Kept shelf link in your messages."`
- `"Check your DMs — sent the Amazon India archive link."`

## 3 Free-Tier Automations (covering all 5 keywords)

1. **Automation 1 — Desk & Archive (`DESK`, `ARCHIVE`)**
   - DM text:
     `#Ad — Oddly Kept Vetted Archive (Amazon Associate): Here is the Desk & Warm Light shelf (all ≥4.2★, 100+ ratings): {base_url}/#desk`
2. **Automation 2 — Carry & Watch (`WATCH`, `CARRY`)**
   - DM text:
     `#Ad — Oddly Kept Vetted Archive (Amazon Associate): Here is the Watches, Carry & 925 Silver shelf: {base_url}/#carry`
3. **Automation 3 — Home Café (`BREW`)**
   - DM text:
     `#Ad — Oddly Kept Vetted Archive (Amazon Associate): Here is the Home Café & Analog Craft shelf: {base_url}/#cafe`
"""
    inro_path.write_text(inro_text, encoding="utf-8")
    return captions_path, inro_path


CAROUSEL_STORIES = [
    {
        "folder": "01_pilot_kakuno",
        "item_id": "pilot-kakuno-pen",
        "seed": 201,
        "s1_photo": "assets/editorial/kakuno/mood_1.jpg",
        "s1_focus": (0.5, 0.5),
        "s1_zoom": 1.0,
        "s1_title": "A quiet grey pen for morning pages.",
        "s1_sub": "Pilot Kaküno · matte charcoal hexagonal barrel",
        "s2_photo": "assets/editorial/kakuno/mood_2.jpg",
        "s2_focus": (0.5, 0.48),
        "s2_zoom": 1.0,
        "s2_note": "Faceted along six crisp edges so it rests safely beside your mug—no clip needed, never rolls away.",
        "s2_mood_tag": "morning studio flatlay",
        "s3_photo": "assets/editorial/kakuno/mood_3.jpg",
        "s3_focus": (0.64, 0.56),
        "s3_zoom": 1.48,
        "s3_note": "Featherlight resin body and a Japanese steel nib that starts cleanly without fuss.",
        "s3_mood_tag": "notes on cotton paper",
        "s4_photo": "assets/editorial/kakuno/mood_1.jpg",
        "s4_focus": (0.48, 0.55),
        "s4_zoom": 1.15,
        "s4_why": "Most budget fountain pens look loud and glossy. This charcoal barrel pairs understated Japanese restraint with a forgiving nib meant for everyday notebooks.",
        "s4_materials": "charcoal hexagonal resin · medium steel nib",
        "s4_invite": "Reply ARCHIVE in comments and we will send the shelf note over.",
    },
    {
        "folder": "02_zouk_wallet",
        "item_id": "zouk-jute-wallet",
        "seed": 202,
        "s1_photo": "assets/editorial/zouk/mood_1.jpg",
        "s1_focus": (0.5, 0.52),
        "s1_zoom": 1.0,
        "s1_title": "Woven carry that belongs on the table.",
        "s1_sub": "ZOUK handmade jute & terracotta vegan leather wallet",
        "s2_photo": "assets/editorial/zouk/mood_2.jpg",
        "s2_focus": (0.5, 0.55),
        "s2_zoom": 1.0,
        "s2_note": "Roomy zip silhouette crafted in indigo-coral jacquard with a dedicated sleeve for your phone and loose receipts.",
        "s2_mood_tag": "midday linen table",
        "s3_photo": "assets/editorial/zouk/mood_1.jpg",
        "s3_focus": (0.44, 0.58),
        "s3_zoom": 1.65,
        "s3_note": "Up close with raw woven jute threads, tonal stitching, and brushed silver zipper hardware.",
        "s3_mood_tag": "material study",
        "s4_photo": "assets/editorial/zouk/mood_2.jpg",
        "s4_focus": (0.52, 0.62),
        "s4_zoom": 1.15,
        "s4_why": "Instead of stiff anonymous synthetics, raw woven jute adds warmth against linen shirts, stoneware cups, and timber café tables.",
        "s4_materials": "handwoven jute · vegan leather trim · zip pouch",
        "s4_invite": "Reply CARRY below and we will quietly message you the link.",
    },
    {
        "folder": "03_hasthip_kettle",
        "item_id": "hasthip-gooseneck-kettle",
        "seed": 203,
        "s1_photo": "assets/editorial/kettle/mood_1.jpg",
        "s1_focus": (0.5, 0.52),
        "s1_zoom": 1.0,
        "s1_title": "The kettle that slowed down 7 AM.",
        "s1_sub": "HASTHIP 1.2L brushed 304 steel stovetop gooseneck",
        "s2_photo": "assets/editorial/kettle/mood_2.jpg",
        "s2_focus": (0.5, 0.45),
        "s2_zoom": 1.0,
        "s2_note": "An analog dial tucked directly into the lid knob lets you pour right at extraction warmth without extra gadgets.",
        "s2_mood_tag": "analog lid gauge",
        "s3_photo": "assets/editorial/kettle/mood_3.jpg",
        "s3_focus": (0.5, 0.54),
        "s3_zoom": 1.0,
        "s3_note": "Slender swan-neck spout and ergonomic black handle built for a calm, steady circular bloom.",
        "s3_mood_tag": "morning pour-over ritual",
        "s4_photo": "assets/editorial/kettle/mood_1.jpg",
        "s4_focus": (0.5, 0.56),
        "s4_zoom": 1.1,
        "s4_why": "Tiered stainless geometry looks timeless beside stoneware drippers while delivering slow-flow control at a fraction of café hardware pricing.",
        "s4_materials": "1.2L 304 steel · lid thermometer · stovetop safe",
        "s4_invite": "Say BREW below if you'd like the shelf link in your messages.",
    },
    {
        "folder": "04_wipro_garnet_desk",
        "item_id": "wipro-garnet-lamp",
        "seed": 204,
        "s1_photo": "assets/editorial/reels/lamp_night_desk.jpg",
        "s1_focus": (0.5, 0.5),
        "s1_zoom": 1.0,
        "s1_title": "When overhead tubes feel too loud.",
        "s1_sub": "Wipro Garnet 6W touch lamp · over matte vegan leather",
        "s2_photo": "assets/editorial/reels/lamp_night_desk.jpg",
        "s2_focus": (0.58, 0.78),
        "s2_zoom": 1.55,
        "s2_note": "Rested above a deep-green 90×45 cm vegan leather blotter that muffles teacup clinks and anchors open pages.",
        "s2_mood_tag": "tactile dusk corner",
        "s3_photo": "assets/editorial/reels/lamp_night_desk.jpg",
        "s3_focus": (0.43, 0.36),
        "s3_zoom": 1.6,
        "s3_note": "Three gentle touch-dimmed levels angle cleanly onto the desk instead of washing glare across walls.",
        "s3_mood_tag": "soft beam geometry",
        "s4_photo": "assets/editorial/reels/lamp_night_desk.jpg",
        "s4_focus": (0.48, 0.38),
        "s4_zoom": 1.05,
        "s4_why": "Two ordinary essentials—focused warm desk light and a soft stitched mat—quietly turn any basic table into a late-evening study corner.",
        "s4_materials": "6W touch gooseneck · 3 brightness grades · glare-free",
        "s4_invite": "Reply DESK below for direct links to both the lamp and blotter.",
    },
]


def main() -> None:
    data = json.loads((ROOT / "products.json").read_text(encoding="utf-8"))
    items = data["items"]
    by_id = {it["id"]: it for it in items}
    base_url = data["brand"]["base_url"]

    # Remove legacy single-card affiliate promos if present
    old_ig = OUT_WEEK / "ig_posts"
    if old_ig.exists():
        shutil.rmtree(old_ig)

    pin_paths = [render_pin(item, idx) for idx, item in enumerate(items)]
    carousel_count = 0
    for story in CAROUSEL_STORIES:
        slides = render_object_carousel(story, by_id[story["item_id"]])
        carousel_count += len(slides)

    csv_path = write_pinterest_csv(items, base_url)
    captions_path, inro_path = write_captions_and_inro(base_url)

    print(f"Rendered {len(pin_paths)} Pinterest Pins -> {ASSETS_PINS}")
    print(f"Rendered {len(CAROUSEL_STORIES)} Art-Store Carousels ({carousel_count} slides) -> {OUT_CAROUSELS}")
    print(f"Exported Pinterest CSV -> {csv_path}")
    print(f"Exported Captions -> {captions_path}")
    print(f"Exported Inro Setup -> {inro_path}")


if __name__ == "__main__":
    main()
