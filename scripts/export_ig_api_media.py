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
    """Create a full-bleed 1080x1920 atmospheric indie shop Story card (zero boilerplate)."""
    W, H = 1080, 1920
    INK_CREAM = (249, 246, 240)
    SOFT_CREAM = (230, 224, 212)
    TERRACOTTA_WARM = (224, 122, 82)
    STONE = (245, 241, 232)
    CHARCOAL = (24, 24, 23)

    src = Image.open(ROOT / "assets/editorial/kakuno/mood_1.jpg").convert("RGB")
    sw, sh = src.size
    scale = min(sw / W, sh / H)
    cw, ch = int(W * scale), int(H * scale)
    l = (sw - cw) // 2
    t = (sh - ch) // 2
    img = src.crop((l, t, l + cw, t + ch)).resize((W, H), Image.Resampling.LANCZOS).convert("RGBA")

    # Smooth atmospheric bottom & top scrims leaving the sunlit center untouched
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    for y in range(0, 320):
        u = 1.0 - y / 320.0
        eased = u * u * (3.0 - 2.0 * u)
        od.line([(0, y), (W, y)], fill=(14, 13, 12, int(68 * eased)))
    for y in range(980, H):
        u = min(1.0, (y - 980) / 560.0)
        eased = u * u * (3.0 - 2.0 * u)
        od.line([(0, y), (W, y)], fill=(14, 13, 12, int(218 * eased)))
    img = Image.alpha_composite(img, overlay)

    # Whisper-quiet translucent #Ad corner tag safely below IG Story chrome
    sans_ad = ImageFont.truetype(str(SFNS_FONT if SFNS_FONT.exists() else FONTS / "InstrumentSans-Var.ttf"), 22)
    badge = Image.new("RGBA", (110, 44), (0, 0, 0, 0))
    bd = ImageDraw.Draw(badge)
    bd.rounded_rectangle((0, 0, 108, 42), radius=21, fill=(245, 241, 232, 215))
    bd.text((28, 9), "#Ad", font=sans_ad, fill=CHARCOAL)
    img.alpha_composite(badge, (68, 168))

    # Human editorial story typography anchored cleanly in lower-mid Story safe zone
    d = ImageDraw.Draw(img)
    sans_xs = ImageFont.truetype(str(FONTS / "InstrumentSans-Var.ttf"), 22)
    try:
        sans_xs.set_variation_by_axes([500])
    except Exception:
        pass
    serif = ImageFont.truetype(str(FONTS / "InstrumentSerif-Regular.ttf"), 78)
    sans_body = ImageFont.truetype(str(SFNS_FONT if SFNS_FONT.exists() else FONTS / "InstrumentSans-Var.ttf"), 30)

    d.text((76, 1180), "ODDLY KEPT  ·  OUR FILTER", font=sans_xs, fill=TERRACOTTA_WARM)
    d.text((76, 1228), "Small objects worth", font=serif, fill=INK_CREAM)
    d.text((76, 1310), "keeping around.", font=serif, fill=INK_CREAM)
    d.line((76, 1418, 158, 1418), fill=TERRACOTTA_WARM, width=3)

    d.text((76, 1452), "Everything on this shelf clears 4.2★+ by real buyers", font=sans_body, fill=SOFT_CREAM)
    d.text((76, 1498), "— chosen for honest materials and daily calm.", font=sans_body, fill=SOFT_CREAM)
    d.text((76, 1604), "oddlykept.github.io  ·  desk, carry & morning coffee", font=sans_xs, fill=(206, 199, 186))

    out = DST_CAROUSELS / "story_vetted_standard.jpg"
    img.convert("RGB").save(out, "JPEG", quality=93, optimize=True)
    return f"{BASE_URL}/assets/carousels/story_vetted_standard.jpg"


def make_reel_cover_jpg(
    photo_rel: str,
    eyebrow: str,
    title_l1: str,
    title_l2: str,
    sub: str,
    out_name: str,
    focus: tuple[float, float] = (0.5, 0.5),
) -> str:
    """Create 1080x1920 sRGB JPEG Reel cover anchored strictly in center 4:5/3:4 safe zone (y=300..1580)."""
    W, H = 1080, 1920
    STONE = (245, 241, 232)
    STONE_ALT = (237, 232, 222)
    CHARCOAL = (24, 24, 23)
    MUTED = (95, 92, 86)
    TERRACOTTA = (184, 74, 39)
    PAPER_LINE = (213, 207, 194)

    img = Image.new("RGB", (W, H), STONE)
    d = ImageDraw.Draw(img)

    sans_xs = ImageFont.truetype(str(FONTS / "InstrumentSans-Var.ttf"), 22)
    try:
        sans_xs.set_variation_by_axes([500])
    except Exception:
        pass
    sans_sub = ImageFont.truetype(str(SFNS_FONT if SFNS_FONT.exists() else FONTS / "InstrumentSans-Var.ttf"), 26)
    serif = ImageFont.truetype(str(FONTS / "InstrumentSerif-Regular.ttf"), 68)

    # Mounted exhibition photo window (inside 4:5 & 3:4 safe crop y=320..1580)
    d.text((100, 326), f"#Ad  ·  {eyebrow}", font=sans_xs, fill=TERRACOTTA)
    pw, ph = 880, 740
    src = Image.open(ROOT / photo_rel).convert("RGB")
    sw, sh = src.size
    scale = min(sw / pw, sh / ph)
    cw, ch = int(pw * scale), int(ph * scale)
    l = max(0, min(sw - cw, int(sw * focus[0] - cw / 2)))
    t = max(0, min(sh - ch, int(sh * focus[1] - ch / 2)))
    crop = src.crop((l, t, l + cw, t + ch)).resize((pw, ph), Image.Resampling.LANCZOS)

    d.rectangle((106, 376, 986, 1116), fill=STONE_ALT)
    img.paste(crop, (100, 370))
    d.rectangle((100, 370, 980, 1110), outline=PAPER_LINE, width=2)

    d.line((100, 1152, 168, 1152), fill=TERRACOTTA, width=3)
    d.text((100, 1180), title_l1, font=serif, fill=CHARCOAL)
    d.text((100, 1254), title_l2, font=serif, fill=CHARCOAL)
    d.text((100, 1344), sub, font=sans_sub, fill=MUTED)
    d.text((100, 1424), "oddlykept.github.io", font=sans_xs, fill=MUTED)

    out = DST_CAROUSELS / out_name
    img.save(out, "JPEG", quality=93, optimize=True)
    return f"{BASE_URL}/assets/carousels/{out_name}"


def make_story_cover_jpg(
    photo_rel: str,
    eyebrow: str,
    title_l1: str,
    title_l2: str,
    sub: str,
    out_name: str,
    focus: tuple[float, float] = (0.5, 0.5),
) -> str:
    """Create a 1080x1920 full-bleed warm film cover with typography strictly inside 3:4/4:5 safe crop (y=320..1580)."""
    W, H = 1080, 1920
    INK_CREAM = (249, 246, 240)
    SOFT_CREAM = (230, 224, 212)
    WARM_AMBER = (224, 122, 82)
    STONE = (245, 241, 232)
    CHARCOAL = (24, 24, 23)

    src = Image.open(ROOT / photo_rel).convert("RGB")
    sw, sh = src.size
    scale = min(sw / W, sh / H)
    cw, ch = int(W * scale), int(H * scale)
    l = max(0, min(sw - cw, int(sw * focus[0] - cw / 2)))
    t = max(0, min(sh - ch, int(sh * focus[1] - ch / 2)))
    img = src.crop((l, t, l + cw, t + ch)).resize((W, H), Image.Resampling.LANCZOS).convert("RGBA")

    # Smooth bottom gradient inside the center-crop lower band (y=980..1720) so 3:4 grid & 4:5 feed stay high-contrast
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    for y in range(960, H):
        u = min(1.0, (y - 960) / 560.0)
        eased = u * u * (3.0 - 2.0 * u)
        od.line([(0, y), (W, y)], fill=(14, 13, 12, int(205 * eased)))
    img = Image.alpha_composite(img, overlay)

    sans_xs = ImageFont.truetype(str(FONTS / "InstrumentSans-Var.ttf"), 22)
    try:
        sans_xs.set_variation_by_axes([500])
    except Exception:
        pass
    sans_sub = ImageFont.truetype(str(SFNS_FONT if SFNS_FONT.exists() else FONTS / "InstrumentSans-Var.ttf"), 27)
    serif = ImageFont.truetype(str(FONTS / "InstrumentSerif-Regular.ttf"), 72)

    # Discreet top badge inside 3:4 center grid top margin (y=320)
    badge = Image.new("RGBA", (116, 44), (0, 0, 0, 0))
    bd = ImageDraw.Draw(badge)
    bd.rounded_rectangle((0, 0, 114, 42), radius=21, fill=(245, 241, 232, 224))
    bd.text((31, 9), "#Ad", font=sans_sub, fill=CHARCOAL)
    img.alpha_composite(badge, (72, 326))

    d = ImageDraw.Draw(img)
    d.text((74, 1254), eyebrow, font=sans_xs, fill=WARM_AMBER)
    d.text((74, 1296), title_l1, font=serif, fill=INK_CREAM)
    if title_l2:
        d.text((74, 1372), title_l2, font=serif, fill=INK_CREAM)
        sub_y = 1466
    else:
        sub_y = 1390
    d.text((74, sub_y), sub, font=sans_sub, fill=SOFT_CREAM)

    out = DST_CAROUSELS / out_name
    img.convert("RGB").save(out, "JPEG", quality=93, optimize=True)
    return f"{BASE_URL}/assets/carousels/{out_name}"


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

    story_covers = {
        "story_01_9pm_room.mp4": make_story_cover_jpg(
            "assets/editorial/reels/lamp_night_desk.jpg", "DESK & LIGHT", "When overhead", "lights feel too loud.", "wipro garnet 6w + vegan blotter", "story_01_desk_cover.jpg", (0.50, 0.48),
        ),
        "story_02_noisy_wrist.mp4": make_story_cover_jpg(
            "assets/editorial/reels/timex_wrist_editorial.jpg", "ANALOG TIME", "Wear time without", "the buzz.", "timex classics · crisp roman dial", "story_02_watch_cover.jpg", (0.50, 0.50),
        ),
        "story_03_bitter_7am.mp4": make_story_cover_jpg(
            "assets/editorial/kettle/mood_1.jpg", "HOME CAFE", "Why 7 AM coffee", "tastes bitter.", "hasthip 1.2l gooseneck kettle", "story_03_brew_cover.jpg", (0.50, 0.52),
        ),
        "story_04_the_table_swap.mp4": make_story_cover_jpg(
            "assets/editorial/zouk/mood_2.jpg", "TACTILE CARRY", "Made for tables,", "not hidden pockets.", "zouk handmade jute + vegan leather", "story_04_carry_cover.jpg", (0.50, 0.56),
        ),
        "story_05_ten_slow_minutes.mp4": make_story_cover_jpg(
            "assets/editorial/kakuno/mood_1.jpg", "ANALOG CRAFT", "Ten slow minutes", "before opening apps.", "pilot kaküno matte fountain pen", "story_05_archive_cover.jpg", (0.50, 0.54),
        ),
    }

    story_urls = []
    for mp4 in sorted((WEEK_DIR / "story_ads").glob("*.mp4")):
        dst = DST_VID_STORY / mp4.name
        shutil.copy2(mp4, dst)
        story_urls.append({
            "filename": mp4.name,
            "video_url": f"{BASE_URL}/assets/videos/story_ads/{mp4.name}",
            "cover_url": story_covers[mp4.name],
            "caption": story_captions[mp4.name],
        })

    reel_covers = {
        "reel_01_desk.mp4": make_reel_cover_jpg(
            "assets/editorial/reels/lamp_night_desk.jpg", "DESK & LIGHT", "Warm task light over", "matte forest leather.", "wipro garnet 6w lamp · vegan leather blotter", "reel_01_desk_cover.jpg", (0.50, 0.32),
        ),
        "reel_02_watch.mp4": make_reel_cover_jpg(
            "assets/editorial/reels/timex_wrist_editorial.jpg", "ANALOG TIME", "Quiet dials built", "for everyday cuffs.", "timex classics roman · stainless & gold", "reel_02_watch_cover.jpg", (0.50, 0.50),
        ),
        "reel_03_brew.mp4": make_reel_cover_jpg(
            "assets/editorial/kettle/mood_2.jpg", "HOME CAFE", "Slowing down the", "first ten minutes.", "hasthip 1.2l gooseneck · analog lid dial", "reel_03_brew_cover.jpg", (0.50, 0.48),
        ),
        "reel_04_carry.mp4": make_reel_cover_jpg(
            "assets/editorial/zouk/mood_2.jpg", "TACTILE CARRY", "Woven pieces that", "belong on the table.", "zouk jute & terracotta vegan leather", "reel_04_carry_cover.jpg", (0.50, 0.55),
        ),
        "reel_05_archive.mp4": make_reel_cover_jpg(
            "assets/editorial/kakuno/mood_2.jpg", "ANALOG CRAFT", "Ten slow minutes", "away from screens.", "pilot kaküno · hexagonal grey & steel nib", "reel_05_archive_cover.jpg", (0.50, 0.48),
        ),
    }

    reel_urls = []
    for mp4 in sorted((WEEK_DIR / "reels").glob("*.mp4")):
        dst = DST_VID_REELS / mp4.name
        shutil.copy2(mp4, dst)
        reel_urls.append({
            "filename": mp4.name,
            "video_url": f"{BASE_URL}/assets/videos/reels/{mp4.name}",
            "cover_url": reel_covers[mp4.name],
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
