"""Weekly Sunday automation pipeline for Oddly Kept.

Reads products.json and emits:
1. 15 Pinterest Pins (1000x1500 PNG) into assets/pins/ and output/<week>/pins/
2. 3 Instagram Starter Grid Posts (1080x1350 PNG) into output/<week>/ig_posts/
3. output/<week>/pinterest_batch.csv (exact 8 Pinterest bulk headers, UTC dates)
4. output/<week>/reels/captions.txt (IG starter captions + 5 Reel scripts/captions)
5. output/<week>/inro_setup.md (copy-paste Inro Comment-to-DM setup)
"""

from __future__ import annotations

import csv
import json
import math
import random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "scripts" / "fonts"
WEEK_ID = "2026-W50"
OUT_WEEK = ROOT / "output" / WEEK_ID
OUT_PINS_WEEK = OUT_WEEK / "pins"
OUT_IG = OUT_WEEK / "ig_posts"
OUT_REELS = OUT_WEEK / "reels"
ASSETS_PINS = ROOT / "assets" / "pins"

for d in (OUT_PINS_WEEK, OUT_IG, OUT_REELS, ASSETS_PINS):
    d.mkdir(parents=True, exist_ok=True)

STONE = (238, 238, 235)      # #eeeeeb
LINEN = (225, 225, 221)      # #e1e1dd
CHARCOAL = (28, 29, 31)      # #1c1d1f
MUTED = (92, 94, 98)         # #5c5e62
TERRACOTTA = (194, 80, 27)   # #c2501b
PAPER_LINE = (206, 204, 198)


def load_font(name: str, size: int, weight: int | None = None) -> ImageFont.FreeTypeFont:
    font = ImageFont.truetype(str(FONTS / name), size=size)
    if weight is not None:
        try:
            font.set_variation_by_axes([weight])
        except Exception:
            pass
    return font


def add_paper_grain(img: Image.Image, strength: int = 8, seed: int = 11) -> Image.Image:
    rng = random.Random(seed)
    w, h = img.size
    noise = Image.new("RGB", (w // 2, h // 2))
    pixels = []
    for _ in range((w // 2) * (h // 2)):
        d = rng.randint(-strength, strength)
        pixels.append((128 + d, 128 + d, 128 + d))
    noise.putdata(pixels)
    noise = noise.resize((w, h), Image.Resampling.BILINEAR)
    return Image.blend(img, noise, 0.035)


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


def crop_cover(src_path: Path, target_w: int, target_h: int, focus: tuple[float, float] = (0.5, 0.5)) -> Image.Image:
    im = Image.open(src_path).convert("RGB")
    sw, sh = im.size
    target_ratio = target_w / target_h
    src_ratio = sw / sh
    if src_ratio > target_ratio:
        new_w = int(sh * target_ratio)
        left = int((sw - new_w) * focus[0])
        left = max(0, min(sw - new_w, left))
        im = im.crop((left, 0, left + new_w, sh))
    else:
        new_h = int(sw / target_ratio)
        top = int((sh - new_h) * focus[1])
        top = max(0, min(sh - new_h, top))
        im = im.crop((0, top, sw, top + new_h))
    return im.resize((target_w, target_h), Image.Resampling.LANCZOS)


def to_ascii_tier(price_tier: str) -> str:
    return price_tier.replace("₹", "INR ").upper()


def render_pin(item: dict, idx: int) -> Path:
    W, H = 1000, 1500
    canvas = Image.new("RGB", (W, H), STONE)
    canvas = add_paper_grain(canvas, strength=7, seed=idx + 10)
    draw = ImageDraw.Draw(canvas)

    # Top editorial photograph frame (880 x 720, inset 60px)
    photo_path = ROOT / item["photo_ref"]
    focus_options = [(0.5, 0.5), (0.72, 0.45), (0.32, 0.55), (0.6, 0.35), (0.42, 0.6)]
    focus = focus_options[idx % len(focus_options)]
    photo = crop_cover(photo_path, 880, 700, focus=focus)
    canvas.paste(photo, (60, 60))

    # Subtle outer frame line around photo
    draw.rectangle((60, 60, 940, 760), outline=PAPER_LINE, width=2)

    # Hard-coded #Ad pill in top-left safe margin
    sans_ad = load_font("InstrumentSans-Var.ttf", 22, weight=600)
    draw.rounded_rectangle((84, 84, 166, 128), radius=6, fill=CHARCOAL)
    draw.text((104, 93), "#Ad", font=sans_ad, fill=STONE)

    # Brand header line under photo
    sans_meta = load_font("InstrumentSans-Var.ttf", 24, weight=500)
    mono_meta = load_font("JetBrainsMono-Medium.ttf", 21)
    y = 796
    draw.text((60, y), f"Oddly Kept  ·  {item['pillar']}", font=sans_meta, fill=MUTED)
    tier_txt = to_ascii_tier(item["price_tier"])
    tier_w = draw.textlength(tier_txt, font=mono_meta)
    draw.text((940 - tier_w, y + 3), tier_txt, font=mono_meta, fill=TERRACOTTA)

    # Editorial serif headline
    serif_title = load_font("InstrumentSerif-Regular.ttf", 66)
    title_lines = wrap_lines(draw, item["title"], serif_title, 880)[:3]
    y = 852
    for line in title_lines:
        draw.text((60, y), line, font=serif_title, fill=CHARCOAL)
        y += 72

    # Subtle terracotta rule
    y += 14
    draw.line((60, y, 164, y), fill=TERRACOTTA, width=4)
    y += 26

    # Tactile body sentence
    sans_body = load_font("InstrumentSans-Var.ttf", 30, weight=400)
    body_lines = wrap_lines(draw, item["editorial_note"], sans_body, 880)[:3]
    for line in body_lines:
        draw.text((60, y), line, font=sans_body, fill=CHARCOAL)
        y += 42

    # Spec line
    mono_spec = load_font("JetBrainsMono-Medium.ttf", 20)
    draw.line((60, 1272, 940, 1272), fill=PAPER_LINE, width=2)
    draw.text((60, 1292), item["spec_line"], font=mono_spec, fill=MUTED)

    # Vetted rating stamp pill (bottom-left safe zone) + CTA hint (bottom-right)
    stamp_y = 1354
    stamp_h = 58
    stamp_text = f" {item['rating']:.1f}  //  {item['reviews_count']:,} RATINGS  //  VETTED"
    text_w = draw.textlength(stamp_text, font=mono_meta)
    pill_w = int(text_w + 56)
    draw.rounded_rectangle((60, stamp_y, 60 + pill_w, stamp_y + stamp_h), radius=6, fill=CHARCOAL, outline=CHARCOAL, width=2)
    draw_star(draw, 86, stamp_y + stamp_h / 2, 11, TERRACOTTA)
    draw.text((100, stamp_y + 17), stamp_text, font=mono_meta, fill=STONE)

    cta_txt = "oddlykept.github.io"
    cta_w = draw.textlength(cta_txt, font=sans_meta)
    draw.text((940 - cta_w, stamp_y + 15), cta_txt, font=sans_meta, fill=CHARCOAL)

    fname = Path(item["image_source_path"]).name
    out_asset = ASSETS_PINS / fname
    out_week = OUT_PINS_WEEK / fname
    canvas.save(out_asset, "PNG", optimize=True)
    canvas.save(out_week, "PNG", optimize=True)
    return out_asset


def render_ig_starter_post(
    filename: str,
    photo_path: Path,
    kicker: str,
    headline: str,
    picks: list[dict],
    keyword: str,
    seed: int,
) -> Path:
    W, H = 1080, 1350
    canvas = Image.new("RGB", (W, H), STONE)
    canvas = add_paper_grain(canvas, strength=7, seed=seed)
    draw = ImageDraw.Draw(canvas)

    # Top photo frame
    photo = crop_cover(photo_path, 960, 620, focus=(0.55, 0.48))
    canvas.paste(photo, (60, 60))
    draw.rectangle((60, 60, 1020, 680), outline=PAPER_LINE, width=2)

    # Top-left #Ad pill
    sans_ad = load_font("InstrumentSans-Var.ttf", 22, weight=600)
    draw.rounded_rectangle((84, 84, 168, 128), radius=6, fill=CHARCOAL)
    draw.text((105, 93), "#Ad", font=sans_ad, fill=STONE)

    # Kicker & Serif headline
    sans_meta = load_font("InstrumentSans-Var.ttf", 24, weight=500)
    draw.text((60, 712), f"Oddly Kept  ·  {kicker}", font=sans_meta, fill=TERRACOTTA)

    serif = load_font("InstrumentSerif-Regular.ttf", 62)
    h_lines = wrap_lines(draw, headline, serif, 960)[:2]
    y = 758
    for line in h_lines:
        draw.text((60, y), line, font=serif, fill=CHARCOAL)
        y += 68

    # Compact editorial list of 3 picks
    sans_item = load_font("InstrumentSans-Var.ttf", 26, weight=600)
    mono_sub = load_font("JetBrainsMono-Medium.ttf", 20)
    y += 18
    for p in picks[:3]:
        draw.line((60, y, 1020, y), fill=PAPER_LINE, width=2)
        y += 18
        draw.text((60, y), p["title"], font=sans_item, fill=CHARCOAL)
        tier = to_ascii_tier(p["price_tier"])
        tw = draw.textlength(tier, font=mono_sub)
        draw.text((1020 - tw, y + 4), tier, font=mono_sub, fill=TERRACOTTA)
        y += 38
        draw.text((60, y), f"{p['rating']:.1f} / 5 ({p['reviews_count']:,} ratings)  ·  {p['spec_line']}", font=mono_sub, fill=MUTED)
        y += 40

    # Bottom trigger bar
    draw.rounded_rectangle((60, 1218, 1020, 1286), radius=6, fill=CHARCOAL)
    draw_star(draw, 94, 1252, 10, TERRACOTTA)
    draw.text((118, 1236), f"Comment {keyword} for direct Amazon India archive links", font=sans_item, fill=STONE)

    out_path = OUT_IG / filename
    canvas.save(out_path, "PNG", optimize=True)
    return out_path


def write_pinterest_csv(items: list[dict], base_url: str) -> Path:
    # 15 upcoming future slots starting Tue 2026-12-15 through Mon 2026-12-21 (IST -> UTC)
    # 2:30 PM IST = 09:00:00Z, 8:30 PM IST = 15:00:00Z
    # Sun Dec 20: 12:00 PM IST = 06:30:00Z, 8:00 PM IST = 14:30:00Z, 9:30 PM IST = 16:00:00Z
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


def write_captions_and_inro(items: list[dict], base_url: str) -> tuple[Path, Path]:
    captions_path = OUT_REELS / "captions.txt"
    captions_text = f"""# ODDLY KEPT (@oddlykept) — WEEK 1 INSTAGRAM STARTER POSTS & REEL SCRIPTS
# Always enable Meta Paid Partnership / Branded Content toggle alongside #Ad in line 1.

========================================================================
STARTER GRID POST 01 (Upload before publishing Reels) — Image: ig_posts/post_01_desk_light.png
========================================================================
#Ad Five tactile upgrades for a calmer desk under ₹2,500 on Amazon India.
Every object passes ≥4.2★ across 100+ ratings — from the V-CUBE 90×45 vegan leather mat (4.3★) and Wipro Garnet 6W touch lamp (4.4★, 19,200+ ratings) to the Quntis asymmetric monitor light bar and Dyazo clamp-on mesh tray.
Comment DESK and I'll send the direct Oddly Kept shelf link.

As an Amazon Associate I earn from qualifying purchases.
#minimaldesk #desksetupindia #wfhsetup #oddlykept #amazonfindsindia

========================================================================
STARTER GRID POST 02 — Image: ig_posts/post_02_carry_watch.png
========================================================================
#Ad Clean wristwear, slim pocket carry and 925 silver under ₹2,500 on Amazon India.
Includes Timex Classics round-dial analog watches (4.2★, 1,100+ ratings), ZOUK's handmade jute & vegan leather wallet (4.6★), DailyObjects Sol Box sling (4.3★), Storite slim RFID holder (4.3★), and GIVA's 925 silver prism pendant.
Comment WATCH or CARRY for the vetted archive links.

As an Amazon Associate I earn from qualifying purchases.
#everydaycarry #minimalwatch #edcindia #oddlykept #minimalstyle

========================================================================
STARTER GRID POST 03 — Image: ig_posts/post_03_home_cafe.png
========================================================================
#Ad Slow morning pour-over hardware and screen-free craft under ₹2,000 on Amazon India.
Featuring the HASTHIP 1.2L stovetop gooseneck kettle with lid thermometer (4.4★), Bison stepped manual burr grinder (4.2★, 955 ratings), Sipologie borosilicate pour-over carafe (4.5★), and CUTEBEE's wooden DIY book nook kit (4.7★, 1,568 ratings).
Comment BREW for the setup links.

As an Amazon Associate I earn from qualifying purchases.
#homecafeindia #pourovercoffee #slowmornings #oddlykept #analogcraft

========================================================================
WEEK 1 REELS SCHEDULE (IST) & 12-SECOND SCRIPTS (#Ad burned 0.0s–3.5s)
========================================================================

REEL 01 | Mon 7:30 PM IST | Trigger: DESK
- 0.0–3.5s: Dark desk fade-in; warm task lamp switches on over vegan leather mat. Text: "Stop ruining good desks with RGB glare." + top-left #Ad.
- 3.5–9.0s: Split wipe showing stitched vegan leather grain, 3-grade touch dimming, and clamp-on cable tray.
- 9.0–12.0s: End-card stamp "4.4★ // 19,233 RATINGS // VETTED" -> "Comment DESK"
Caption:
#Ad Matte vegan leather + warm touch task light, vetted ≥4.2★ on Amazon India. Comment DESK for the Oddly Kept links.

REEL 02 | Tue 7:00 PM IST | Trigger: WATCH
- 0.0–3.5s: Macro orbit pan across brushed analog dial on warm limestone. Text: "Clean analog dials without the luxury markup." + top-left #Ad.
- 3.5–9.0s: 3 beat-synced cuts: stitched leather strap, wrist profile, brown dial sunlight gleam.
- 9.0–12.0s: End-card stamp "4.2★ // 1,152 RATINGS // UNDER ₹2,000" -> "Comment WATCH"
Caption:
#Ad Two Timex round-dial analog watches under ₹2,500 vetted for everyday wear on Amazon India. Comment WATCH for archive links.

REEL 03 | Wed 6:00 PM IST | Trigger: BREW
- 0.0–3.5s: Warm morning light + steam as gooseneck spout tilts slowly. Text: "Your morning coffee tastes harsh for one reason." + top-left #Ad.
- 3.5–9.0s: Stepped manual burr grinder click + clear borosilicate pour-over bloom.
- 9.0–12.0s: End-card stamp "4.4★ // 151 RATINGS // 304 STEEL" -> "Comment BREW"
Caption:
#Ad Stovetop gooseneck precision & manual burr milling under ₹2,000—vetted 4.2★+ on Amazon India. Comment BREW for the setup.

REEL 04 | Thu 11:30 AM IST | Trigger: CARRY
- 0.0–3.5s: Overhead flatlay drop-in on limestone; slim RFID card holder snaps into frame. Text: "Fix your bulky pocket EDC in two swaps." + top-left #Ad.
- 3.5–9.0s: Thick bifold comparison vs. slim vertical sleeve + ZOUK raw jute wallet + DailyObjects box sling.
- 9.0–12.0s: End-card stamp "4.6★ // ZOUK + STORITE // CARRY" -> "Comment CARRY"
Caption:
#Ad Slim RFID sleeves, raw jute wallets & structured slings under ₹1,500 on Amazon India. Comment CARRY for the vetted list.

REEL 05 | Sun 8:30 PM IST | Trigger: ARCHIVE
- 0.0–3.5s: Top-down glide from messy cords to clamp-on tray, Pilot Kakuno pen, and lit wooden Book Nook. Text: "3 quiet desk fixes that make any table feel custom." + top-left #Ad.
- 3.5–9.0s: Asymmetric monitor light bar sweep + notebook writing + warm miniature shelf glow.
- 9.0–12.0s: End-card stamp "4.7★ // 1,568 RATINGS // BOOK NOOK" -> "Comment ARCHIVE"
Caption:
#Ad Glare-free screen lighting, cable control, Japanese fountain pens & wooden craft kits under ₹2,500. Comment ARCHIVE for links.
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


def main() -> None:
    data = json.loads((ROOT / "products.json").read_text(encoding="utf-8"))
    items = data["items"]
    base_url = data["brand"]["base_url"]

    pin_paths = [render_pin(item, idx) for idx, item in enumerate(items)]
    ig_paths = [
        render_ig_starter_post(
            "post_01_desk_light.png",
            ROOT / "assets/objects/hero_cabinet.jpg",
            "01 // DESK & LIGHT",
            "Five desk upgrades under INR 2,500",
            [i for i in items if i["pillar_slug"] == "desk-light"],
            "DESK",
            seed=101,
        ),
        render_ig_starter_post(
            "post_02_carry_watch.png",
            ROOT / "assets/objects/carry_watch_scene.jpg",
            "02 // CARRY & WATCH",
            "Minimalist dials, wallets and 925 silver",
            [i for i in items if i["pillar_slug"] == "carry-watch"],
            "WATCH or CARRY",
            seed=102,
        ),
        render_ig_starter_post(
            "post_03_home_cafe.png",
            ROOT / "assets/objects/cafe_craft_scene.jpg",
            "03 // HOME CAFE & CRAFT",
            "Slow pour-over tools and wooden kits",
            [i for i in items if i["pillar_slug"] == "home-cafe"],
            "BREW",
            seed=103,
        ),
    ]
    csv_path = write_pinterest_csv(items, base_url)
    captions_path, inro_path = write_captions_and_inro(items, base_url)

    print(f"Rendered {len(pin_paths)} Pinterest Pins -> {ASSETS_PINS}")
    print(f"Rendered {len(ig_paths)} IG Starter Posts -> {OUT_IG}")
    print(f"Exported Pinterest CSV -> {csv_path}")
    print(f"Exported Reel/IG Captions -> {captions_path}")
    print(f"Exported Inro Setup -> {inro_path}")


if __name__ == "__main__":
    main()
