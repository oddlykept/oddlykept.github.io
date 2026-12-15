"""Export public HTTPS-compatible JPEG Carousels, Story slide, and Videos for Meta Graph API.

Meta's Instagram Graph API requires JPEG images and MP4 videos served over public HTTPS.
Outputs:
- assets/carousels/<slug>/slide_01..04.jpg
- assets/carousels/story_vetted_standard.jpg (1080x1920)
- assets/videos/story_ads/story_01..05.mp4
- assets/videos/reels/reel_01..05.mp4
- output/2026-W50/ig_api_manifest.json (ready URLs + captions for MCP/script publishing)
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
WEEK_DIR = ROOT / "output" / "2026-W50"
SRC_CAROUSELS = WEEK_DIR / "ig_carousels"
DST_CAROUSELS = ROOT / "assets" / "carousels"
DST_VID_STORY = ROOT / "assets" / "videos" / "story_ads"
DST_VID_REELS = ROOT / "assets" / "videos" / "reels"
FONTS = ROOT / "scripts" / "fonts"
SFNS_FONT = Path("/System/Library/Fonts/SFNS.ttf")
BASE_URL = "https://oddlykept.github.io"

for d in (DST_CAROUSELS, DST_VID_STORY, DST_VID_REELS):
    d.mkdir(parents=True, exist_ok=True)


def export_carousels() -> list[dict]:
    entries = []
    captions = {
        "01_pilot_kakuno": (
            "#Ad Pilot Kaküno matte grey fountain pen — minimalist Japanese stationery find on Amazon India.\n\n"
            "There is a small shift between rushing a to-do list and sitting down with a quiet notebook for ten minutes. "
            "The six-sided charcoal barrel stays put beside your coffee mug without rolling off, and its medium steel nib writes smoothly right out of the box.\n\n"
            "Reply ARCHIVE below if you'd like the shelf link sent to your DMs (or tap oddlykept.github.io in bio).\n\n"
            "As an Amazon Associate I earn from qualifying purchases.\n"
            "#fountainpen #stationeryindia #analogdesk #minimaldesk #slowlivingindia"
        ),
        "02_zouk_wallet": (
            "#Ad ZOUK handmade woven jute and vegan leather zip wallet — tactile everyday carry find under ₹1,000 on Amazon India.\n\n"
            "Instead of bulky black nylon or synthetic flaps, this indigo-coral geometric jacquard pouch pairs textured raw jute with smooth terracotta vegan leather trim and room inside for a phone, cards, and loose keys.\n\n"
            "Say CARRY below and I'll send the direct Oddly Kept shelf note to your inbox.\n\n"
            "As an Amazon Associate I earn from qualifying purchases.\n"
            "#everydaycarry #everydaycarryindia #handmadegoods #zouk #minimalstyleindia"
        ),
        "03_hasthip_kettle": (
            "#Ad HASTHIP 1200ml stovetop gooseneck kettle with built-in lid thermometer — home café pour-over setup under ₹2,000.\n\n"
            "Boiling water poured too fast scalds half the sweetness out of morning coffee. A balanced 304 stainless steel swan-neck kettle and an analog temperature dial right inside the knob make manual pour-over blooming calm and steady.\n\n"
            "Comment BREW below if you want the direct Amazon India shelf link.\n\n"
            "As an Amazon Associate I earn from qualifying purchases.\n"
            "#homecafeindia #pourovercoffee #morningritual #slowmorning #coffeecorner"
        ),
        "04_wipro_garnet_desk": (
            "#Ad Wipro Garnet 6W touch dimming desk lamp over a deep-green vegan leather desk mat — warm WFH study corner under ₹1,500.\n\n"
            "Overhead tube lights flatten an entire room after dark. Pairing a soft three-step touch gooseneck lamp with a 90x45 cm wipeable vegan leather desk blotter turns any plain wooden table into a quiet late-evening reading desk.\n\n"
            "Say DESK below if you'd like links to both objects from our shelf.\n\n"
            "As an Amazon Associate I earn from qualifying purchases.\n"
            "#desksetup #wfhindia #minimalsetups #studycorner #aestheticspaces"
        ),
    }

    for folder in sorted(SRC_CAROUSELS.iterdir()):
        if not folder.is_dir():
            continue
        out_dir = DST_CAROUSELS / folder.name
        out_dir.mkdir(parents=True, exist_ok=True)
        urls = []
        for png in sorted(folder.glob("slide_*.png")):
            jpg = out_dir / png.with_suffix(".jpg").name
            Image.open(png).convert("RGB").save(jpg, "JPEG", quality=93, optimize=True)
            urls.append(f"{BASE_URL}/assets/carousels/{folder.name}/{jpg.name}")
        entries.append({
            "slug": folder.name,
            "image_urls": urls,
            "caption": captions[folder.name],
        })
    return entries


def export_vetted_story() -> str:
    """Create 1080x1920 JPEG Vetted Standard Story card ready for API Story publishing."""
    W, H = 1080, 1920
    STONE = (245, 241, 232)
    CHARCOAL = (24, 24, 23)
    MUTED = (95, 92, 86)
    TERRACOTTA = (184, 74, 39)
    PAPER_LINE = (213, 207, 194)

    img = Image.new("RGB", (W, H), STONE)
    d = ImageDraw.Draw(img)
    d.rectangle((64, 180, W - 64, H - 220), outline=PAPER_LINE, width=2)
    d.rectangle((74, 190, W - 74, H - 230), outline=(228, 223, 212), width=1)

    photo = Image.open(ROOT / "assets/editorial/kakuno/mood_1.jpg").convert("RGB")
    sw, sh = photo.size
    pw, ph = 820, 620
    s = min(pw / sw, ph / sh)
    tw, th = int(pw / s), int(ph / s)
    # cover crop center
    scale = min(sw / pw, sh / ph)
    cw, ch = int(pw * scale), int(ph * scale)
    l = (sw - cw) // 2
    t = (sh - ch) // 2
    photo_crop = photo.crop((l, t, l + cw, t + ch)).resize((pw, ph), Image.Resampling.LANCZOS)
    img.paste(photo_crop, (130, 290))
    d.rectangle((130, 290, 950, 910), outline=PAPER_LINE, width=2)

    sans_xs = ImageFont.truetype(str(SFNS_FONT if SFNS_FONT.exists() else FONTS / "InstrumentSans-Var.ttf"), 24)
    serif = ImageFont.truetype(str(FONTS / "InstrumentSerif-Regular.ttf"), 66)
    sans_body = ImageFont.truetype(str(SFNS_FONT if SFNS_FONT.exists() else FONTS / "InstrumentSans-Var.ttf"), 31)

    d.text((130, 965), "#Ad  ·  ODDLY KEPT STANDARD", font=sans_xs, fill=TERRACOTTA)
    d.text((130, 1020), "Every piece in this cabinet", font=serif, fill=CHARCOAL)
    d.text((130, 1094), "is checked before it lands here.", font=serif, fill=CHARCOAL)
    d.line((130, 1190, 240, 1190), fill=TERRACOTTA, width=4)

    notes = [
        "•  Rated ≥ 4.2 ★ across 100+ verified buyers",
        "•  Selected for natural material and daily utility",
        "•  As an Amazon Associate I earn from",
        "   qualifying purchases.",
    ]
    y = 1235
    for line in notes:
        d.text((130, y), line, font=sans_body, fill=CHARCOAL if not line.startswith("   ") else MUTED)
        y += 50

    d.text((130, H - 300), "oddlykept.github.io", font=sans_xs, fill=MUTED)
    out = DST_CAROUSELS / "story_vetted_standard.jpg"
    img.save(out, "JPEG", quality=93, optimize=True)
    return f"{BASE_URL}/assets/carousels/story_vetted_standard.jpg"


def export_videos() -> dict:
    story_captions = {
        "story_01_9pm_room.mp4": (
            "#Ad Why home desks feel exhausting after 9 PM — warm touch lamp & vegan leather desk mat under ₹1,500 on Amazon India.\n\n"
            "One harsh ceiling tube makes an entire room feel like overtime. Replacing overhead glare with a 3-grade warm dimming Wipro Garnet LED lamp over a wipeable forest-green blotter builds a quiet evening corner in thirty seconds.\n\n"
            "Say DESK below and I'll send both direct Oddly Kept shelf links to your messages.\n\n"
            "As an Amazon Associate I earn from qualifying purchases.\n"
            "#desksetup #wfhindia #minimalsetups #studycorner #aestheticspaces"
        ),
        "story_02_noisy_wrist.mp4": (
            "#Ad Minimalist Roman-dial analog wristwatch under ₹2,000 on Amazon India — why clean quartz beats buzzing wrist screens.\n\n"
            "Smartwatches turn checking the time into checking work notifications. Going back to two thin hands, twelve crisp Roman numerals, and a slim Timex Classics bracelet brings quiet poise back to everyday linen cuffs.\n\n"
            "Comment WATCH if you'd like the Amazon India shelf note.\n\n"
            "As an Amazon Associate I earn from qualifying purchases.\n"
            "#minimalwatch #watchcommunityindia #everydaycarry #classicstyle #edcindia"
        ),
        "story_03_bitter_7am.mp4": (
            "#Ad Home café pour-over coffee setup under ₹2,000 on Amazon India — fix harsh morning extraction with a stovetop gooseneck kettle.\n\n"
            "Rolling-boil water dumped from a wide teapot scalds delicate coffee aromatics before your bloom even starts. An analog thermometer inside the HASTHIP 1.2L lid knob and a narrow swan-neck spout make gentle concentric pouring effortless.\n\n"
            "Comment BREW below for the Oddly Kept pour-over links.\n\n"
            "As an Amazon Associate I earn from qualifying purchases.\n"
            "#homecafe #homecafeindia #pourovercoffee #morningritual #slowmorning"
        ),
        "story_04_the_table_swap.mp4": (
            "#Ad ZOUK handmade woven jute & vegan leather zip wallet under ₹1,000 on Amazon India — tactile everyday carry for café tables.\n\n"
            "Most wallets are black synthetic bricks you stuff out of sight. Indigo-coral jacquard jute trimmed in terracotta vegan leather belongs beside a linen napkin and iced black coffee—with room inside for a phone, cards, and keys.\n\n"
            "Say CARRY below if you want the direct shelf link.\n\n"
            "As an Amazon Associate I earn from qualifying purchases.\n"
            "#everydaycarry #everydaycarryindia #edcgear #handmadegoods #zouk"
        ),
        "story_05_ten_slow_minutes.mp4": (
            "#Ad Pilot Kaküno matte grey fountain pen under ₹1,000 on Amazon India — trade rushed digital checklists for ten slow analog minutes.\n\n"
            "Everything feels urgent when the morning begins inside three to-do apps. Keeping a balanced six-sided Japanese fountain pen beside your morning cup slows your thoughts down to handwriting speed without costing boutique pen money.\n\n"
            "Comment ARCHIVE for the full analog craft & stationery shelf.\n\n"
            "As an Amazon Associate I earn from qualifying purchases.\n"
            "#fountainpen #stationeryindia #analogdesk #slowlivingindia #desksetupindia"
        ),
    }
    reel_captions = {
        "reel_01_desk.mp4": (
            "#Ad Minimalist WFH desk lighting upgrade under ₹1,500 on Amazon India: warm 3-grade touch dimming Wipro Garnet LED lamp paired with a matte green vegan leather desk mat for cozy late-night reading without overhead glare. Say DESK for the Oddly Kept shelf links.\n"
            "As an Amazon Associate I earn from qualifying purchases.\n"
            "#desksetup #wfhindia #minimalsetups #deskgoals #aestheticspaces"
        ),
        "reel_02_watch.mp4": (
            "#Ad Minimalist Roman-dial analog wristwatch under ₹2,000 on Amazon India: clean white Timex Classics dial with slim two-tone steel bracelet that pairs quietly with linen shirts and everyday coffee runs. Comment WATCH for the shelf link.\n"
            "As an Amazon Associate I earn from qualifying purchases.\n"
            "#minimalwatch #watchcommunityindia #everydaycarry #classicstyle #edcindia"
        ),
        "reel_03_brew.mp4": (
            "#Ad Home café pour-over coffee setup under ₹2,000 on Amazon India: HASTHIP 1.2L stainless stovetop gooseneck kettle with built-in lid thermometer and steady precision spout for sweet, slow morning extraction. Comment BREW for the direct link.\n"
            "As an Amazon Associate I earn from qualifying purchases.\n"
            "#homecafe #homecafeindia #pourovercoffee #morningritual #slowmorning"
        ),
        "reel_04_carry.mp4": (
            "#Ad Handmade woven jute and vegan leather everyday carry wallet under ₹1,000 on Amazon India: ZOUK indigo-coral craft zip pouch with phone sleeve and stitched terracotta trim built for clean café tables. Say CARRY for the Oddly Kept link.\n"
            "As an Amazon Associate I earn from qualifying purchases.\n"
            "#everydaycarry #everydaycarryindia #edcgear #minimalbag #indianhomes"
        ),
        "reel_05_archive.mp4": (
            "#Ad Screen-free desk stationery find under ₹1,000 on Amazon India: Japanese Pilot Kaküno matte charcoal fountain pen with balanced hexagonal grip and forgiving medium steel nib for unhurried daily notebooks. Comment ARCHIVE for the full cabinet link.\n"
            "As an Amazon Associate I earn from qualifying purchases.\n"
            "#fountainpen #stationeryshop #analogdesk #slowlivingindia #desksetupindia"
        ),
    }

    story_urls = []
    for mp4 in sorted((WEEK_DIR / "story_ads").glob("*.mp4")):
        dst = DST_VID_STORY / mp4.name
        shutil.copy2(mp4, dst)
        story_urls.append({
            "filename": mp4.name,
            "video_url": f"{BASE_URL}/assets/videos/story_ads/{mp4.name}",
            "caption": story_captions[mp4.name],
        })

    reel_urls = []
    for mp4 in sorted((WEEK_DIR / "reels").glob("*.mp4")):
        dst = DST_VID_REELS / mp4.name
        shutil.copy2(mp4, dst)
        reel_urls.append({
            "filename": mp4.name,
            "video_url": f"{BASE_URL}/assets/videos/reels/{mp4.name}",
            "caption": reel_captions[mp4.name],
        })

    return {"story_ads": story_urls, "reels": reel_urls}


def main() -> None:
    carousels = export_carousels()
    story_url = export_vetted_story()
    videos = export_videos()
    manifest = {
        "carousels": carousels,
        "vetted_story_url": story_url,
        "videos": videos,
    }
    mpath = WEEK_DIR / "ig_api_manifest.json"
    mpath.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"Exported {len(carousels)} JPEG carousels, 1 Story JPEG, {len(videos['story_ads'])} story ads + {len(videos['reels'])} reels -> {mpath}")


if __name__ == "__main__":
    main()
