"""Render 5 animated 1080x1920 12-second H.264 MP4 Reels for Oddly Kept.

Uses Pillow float AFFINE transforms for jitter-free Ken Burns motion, soft editorial
cross-dissolves, ASCI-compliant #Ad top-left overlay (0.0s-4.0s), safe-zone
Instagram Reels margins, and an archival cardstock closing card.
"""

from __future__ import annotations

import json
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from moviepy import AudioClip, VideoClip

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "scripts" / "fonts"
SFNS_FONT = Path("/System/Library/Fonts/SFNS.ttf")
OUT_REELS = ROOT / "output" / "2026-W50" / "reels"
OUT_REELS.mkdir(parents=True, exist_ok=True)

W, H = 1080, 1920
FPS = 24
DURATION = 12.0

STONE = (245, 241, 232)
STONE_ALT = (237, 232, 222)
CHARCOAL = (28, 29, 31)
MUTED = (95, 92, 86)
TERRACOTTA = (184, 74, 39)
PAPER_LINE = (213, 207, 194)
INK_CREAM = (249, 246, 240)


def load_font(name: str, size: int, weight: int | None = None) -> ImageFont.FreeTypeFont:
    font = ImageFont.truetype(str(FONTS / name), size=size)
    if weight is not None:
        try:
            font.set_variation_by_axes([weight])
        except Exception:
            pass
    return font


def load_ui_font(size: int, weight: int | None = None) -> ImageFont.FreeTypeFont:
    if SFNS_FONT.exists():
        font = ImageFont.truetype(str(SFNS_FONT), size=size)
        if weight is not None:
            try:
                font.set_variation_by_axes([weight])
            except Exception:
                pass
        return font
    return load_font("InstrumentSans-Var.ttf", size=size, weight=weight)


def ease_in_out_cubic(u: float) -> float:
    u = max(0.0, min(1.0, u))
    return 4.0 * u * u * u if u < 0.5 else 1.0 - ((-2.0 * u + 2.0) ** 3) / 2.0


def clamp01(x: float) -> float:
    return max(0.0, min(1.0, x))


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


def make_scrim(y_start: int, y_end: int, max_alpha: int = 150, top_down: bool = False) -> Image.Image:
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    span = max(1, y_end - y_start)
    for y in range(0, H):
        if top_down:
            if y > y_end:
                continue
            u = 1.0 - max(0.0, (y - y_start) / span)
        else:
            if y < y_start:
                continue
            u = min(1.0, (y - y_start) / span)
        eased = u * u * (3.0 - 2.0 * u)
        od.line([(0, y), (W, y)], fill=(16, 15, 13, int(max_alpha * eased)))
    return overlay


def affine_ken_burns(
    src_img: Image.Image,
    focus_a: tuple[float, float],
    focus_b: tuple[float, float],
    zoom_a: float,
    zoom_b: float,
    progress: float,
) -> Image.Image:
    u = ease_in_out_cubic(progress)
    sw, sh = src_img.size
    base_scale = min(sw / W, sh / H)
    z = zoom_a + (zoom_b - zoom_a) * u
    s = base_scale / max(1.0, z)
    crop_w = W * s
    crop_h = H * s

    fx = focus_a[0] + (focus_b[0] - focus_a[0]) * u
    fy = focus_a[1] + (focus_b[1] - focus_a[1]) * u
    cx = max(crop_w / 2.0, min(sw - crop_w / 2.0, fx * sw))
    cy = max(crop_h / 2.0, min(sh - crop_h / 2.0, fy * sh))

    left = cx - crop_w / 2.0
    top = cy - crop_h / 2.0
    return src_img.transform(
        (W, H),
        Image.Transform.AFFINE,
        (s, 0.0, left, 0.0, s, top),
        resample=Image.Resampling.BICUBIC,
    )


def crop_card_thumb(src_img: Image.Image, tw: int, th: int, focus: tuple[float, float] = (0.5, 0.5)) -> Image.Image:
    sw, sh = src_img.size
    s = min(sw / tw, sh / th)
    cw, ch = tw * s, th * s
    cx = max(cw / 2.0, min(sw - cw / 2.0, focus[0] * sw))
    cy = max(ch / 2.0, min(sh - ch / 2.0, focus[1] * sh))
    return src_img.transform(
        (tw, th),
        Image.Transform.AFFINE,
        (s, 0.0, cx - cw / 2.0, 0.0, s, cy - ch / 2.0),
        resample=Image.Resampling.BICUBIC,
    )


def build_ad_badge() -> Image.Image:
    font = load_font("InstrumentSans-Var.ttf", 24, weight=600)
    badge = Image.new("RGBA", (140, 52), (0, 0, 0, 0))
    d = ImageDraw.Draw(badge)
    d.rounded_rectangle((0, 0, 128, 48), radius=24, fill=(245, 241, 232, 224), outline=(213, 207, 194, 240), width=2)
    d.text((28, 10), "#Ad", font=font, fill=CHARCOAL)
    return badge


def build_caption_layer(text: str, sub: str | None = None) -> Image.Image:
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    serif = load_font("InstrumentSerif-Regular.ttf", 62)
    sans = load_font("InstrumentSans-Var.ttf", 26, weight=400)
    lines = wrap_lines(d, text, serif, 900)[:2]
    y = 1360 if len(lines) == 2 else 1420
    for ln in lines:
        d.text((76, y), ln, font=serif, fill=INK_CREAM)
        y += 70
    if sub:
        d.text((76, y + 12), sub, font=sans, fill=(228, 221, 209, 240))
    return layer


def build_end_card(spec: dict, hero_img: Image.Image) -> Image.Image:
    card = Image.new("RGB", (W, H), STONE)
    rng = random.Random(spec["seed"])
    nw, nh = W // 2, H // 2
    noise = Image.new("RGB", (nw, nh))
    noise.putdata([(128 + rng.randint(-6, 6),) * 3 for _ in range(nw * nh)])
    card = Image.blend(card, noise.resize((W, H), Image.Resampling.BILINEAR), 0.03)
    d = ImageDraw.Draw(card)

    # Tactile parcel sheet border
    d.rectangle((56, 160, W - 56, H - 220), outline=PAPER_LINE, width=2)
    d.rectangle((66, 170, W - 66, H - 230), outline=(228, 223, 212), width=1)

    thumb = crop_card_thumb(hero_img, 820, 620, focus=spec["card_focus"])
    card.paste(thumb, (130, 260))
    d.rectangle((130, 260, 950, 880), outline=PAPER_LINE, width=2)

    sans_xs = load_font("InstrumentSans-Var.ttf", 21, weight=500)
    serif = load_font("InstrumentSerif-Regular.ttf", 58)
    sans_body = load_font("InstrumentSans-Var.ttf", 29, weight=400)
    ui_meta = load_ui_font(25, weight=500)
    sans_invite = load_font("InstrumentSans-Var.ttf", 27, weight=600)

    d.text((130, 926), f"ODDLY KEPT  ·  {spec['kicker']}", font=sans_xs, fill=TERRACOTTA)
    y = 968
    for ln in wrap_lines(d, spec["card_title"], serif, 820)[:2]:
        d.text((130, y), ln, font=serif, fill=CHARCOAL)
        y += 66

    y += 14
    for ln in wrap_lines(d, spec["card_note"], sans_body, 820)[:2]:
        d.text((130, y), ln, font=sans_body, fill=MUTED)
        y += 40

    y += 26
    d.line((130, y, 950, y), fill=PAPER_LINE, width=1)
    y += 28
    d.text((130, y), spec["card_proof"], font=ui_meta, fill=CHARCOAL)

    y += 62
    for ln in wrap_lines(d, f"Say {spec['keyword']} below if you'd like the Amazon India shelf link.", sans_invite, 820)[:2]:
        d.text((130, y), ln, font=sans_invite, fill=TERRACOTTA)
        y += 38

    d.text((130, H - 290), "oddlykept.github.io  ·  #Ad paid affiliate archive", font=sans_xs, fill=MUTED)
    return card


def render_reel(spec: dict) -> Path:
    shot_imgs = [Image.open(ROOT / s["path"]).convert("RGB") for s in spec["shots"]]
    card_img = build_end_card(spec, shot_imgs[0])
    scrim_bot = make_scrim(1180, 1740, max_alpha=155)
    scrim_top = make_scrim(0, 320, max_alpha=65, top_down=True)
    ad_badge = build_ad_badge()

    caption_overlays = [
        build_caption_layer(s["line"], s.get("sub")) for s in spec["shots"]
    ]

    # Timeline segments:
    # Shot 0: 0.0 -> 3.4 (dissolves to Shot 1 over 3.0 -> 3.45)
    # Shot 1: 3.0 -> 6.4 (dissolves to Shot 2 over 6.0 -> 6.45)
    # Shot 2: 6.0 -> 9.4 (dissolves to End Card over 9.0 -> 9.45)
    # End Card: 9.0 -> 12.0
    shot_ranges = [(0.0, 3.5), (3.0, 6.5), (6.0, 9.5)]

    def render_shot(idx: int, t: float) -> Image.Image:
        s_cfg = spec["shots"][idx]
        t0, t1 = shot_ranges[idx]
        p = clamp01((t - t0) / max(0.01, t1 - t0))
        frame = affine_ken_burns(
            shot_imgs[idx],
            s_cfg["fa"],
            s_cfg["fb"],
            s_cfg["za"],
            s_cfg["zb"],
            p,
        ).convert("RGBA")
        frame = Image.alpha_composite(frame, scrim_bot)
        frame = Image.alpha_composite(frame, scrim_top)

        # Fade caption gently
        cap_alpha = 1.0
        if t - t0 < 0.35:
            cap_alpha = clamp01((t - t0) / 0.35)
        elif t1 - t < 0.4:
            cap_alpha = clamp01((t1 - t) / 0.4)
        if cap_alpha > 0.02:
            ov = caption_overlays[idx]
            if cap_alpha < 0.99:
                r, g, b, a = ov.split()
                a = a.point(lambda v: int(v * cap_alpha))
                ov = Image.merge("RGBA", (r, g, b, a))
            frame = Image.alpha_composite(frame, ov)
        return frame.convert("RGB")

    def make_frame(t: float) -> np.ndarray:
        if t < 3.0:
            img = render_shot(0, t)
        elif t < 3.45:
            alpha = ease_in_out_cubic((t - 3.0) / 0.45)
            img = Image.blend(render_shot(0, t), render_shot(1, t), alpha)
        elif t < 6.0:
            img = render_shot(1, t)
        elif t < 6.45:
            alpha = ease_in_out_cubic((t - 6.0) / 0.45)
            img = Image.blend(render_shot(1, t), render_shot(2, t), alpha)
        elif t < 9.0:
            img = render_shot(2, t)
        elif t < 9.45:
            alpha = ease_in_out_cubic((t - 9.0) / 0.45)
            img = Image.blend(render_shot(2, t), card_img, alpha)
        else:
            img = card_img

        # ASCI compliance: #Ad visible cleanly from 0.0s to 4.0s (smooth fade 3.8->4.0s)
        if t <= 4.0:
            rgba = img.convert("RGBA")
            badge = ad_badge
            if t > 3.7:
                fade = clamp01((4.0 - t) / 0.3)
                r, g, b, a = badge.split()
                badge = Image.merge("RGBA", (r, g, b, a.point(lambda v: int(v * fade))))
            rgba.alpha_composite(badge, (68, 194))
            img = rgba.convert("RGB")

        return np.asarray(img, dtype=np.uint8)

    clip = VideoClip(make_frame, duration=DURATION)
    silent_audio = AudioClip(lambda t: np.zeros((2,) if np.isscalar(t) else (len(t), 2), dtype=np.float32), duration=DURATION, fps=44100)
    clip = clip.with_audio(silent_audio)

    out_path = OUT_REELS / spec["filename"]
    clip.write_videofile(
        str(out_path),
        fps=FPS,
        codec="libx264",
        audio_codec="aac",
        preset="medium",
        ffmpeg_params=["-pix_fmt", "yuv420p", "-movflags", "+faststart", "-crf", "20"],
        logger=None,
    )
    clip.close()
    silent_audio.close()
    return out_path


REEL_SPECS = [
    {
        "filename": "reel_01_desk.mp4",
        "seed": 301,
        "keyword": "DESK",
        "kicker": "DESK & LIGHT",
        "card_title": "Wipro Garnet Lamp & Desk Mat",
        "card_note": "Soft glare-free task light paired with a wipeable deep-green vegan leather desk surface.",
        "card_proof": "4.4 ★ (19,233 ratings) · Under ₹1,500",
        "card_focus": (0.48, 0.48),
        "shots": [
            {
                "path": "assets/editorial/reels/lamp_night_desk.jpg",
                "fa": (0.48, 0.44), "fb": (0.50, 0.50), "za": 1.02, "zb": 1.12,
                "line": "When overhead lights feel too loud.",
                "sub": "quiet study light · odd desk shelf",
            },
            {
                "path": "assets/editorial/reels/lamp_night_desk.jpg",
                "fa": (0.60, 0.78), "fb": (0.54, 0.72), "za": 1.38, "zb": 1.50,
                "line": "Three touch levels, matte leather underneath.",
                "sub": "wipro garnet 6w + v-cube 90x45cm mat",
            },
            {
                "path": "assets/objects/hero_cabinet.jpg",
                "fa": (0.46, 0.50), "fb": (0.54, 0.48), "za": 1.08, "zb": 1.02,
                "line": "Built to keep evening desks calm.",
                "sub": "vetted ≥4.2★ on amazon india",
            },
        ],
    },
    {
        "filename": "reel_02_watch.mp4",
        "seed": 302,
        "keyword": "WATCH",
        "kicker": "ANALOG TIME",
        "card_title": "Timex Classics Roman Dial Watch",
        "card_note": "Clean white face, quiet Roman numerals and steel-gold bracelet built for everyday cuffs.",
        "card_proof": "4.2 ★ (1,152 ratings) · Under ₹2,000",
        "card_focus": (0.50, 0.50),
        "shots": [
            {
                "path": "assets/editorial/reels/timex_wrist_editorial.jpg",
                "fa": (0.48, 0.50), "fb": (0.52, 0.48), "za": 1.02, "zb": 1.12,
                "line": "An uncluttered dial that doesn't try too hard.",
                "sub": "quiet wristwear · raw linen daylight",
            },
            {
                "path": "assets/editorial/reels/timex_wrist_editorial.jpg",
                "fa": (0.48, 0.54), "fb": (0.46, 0.52), "za": 1.48, "zb": 1.62,
                "line": "Crisp Roman numerals and slim two-tone case.",
                "sub": "timex classics round quartz",
            },
            {
                "path": "assets/objects/carry_watch_scene.jpg",
                "fa": (0.44, 0.50), "fb": (0.54, 0.50), "za": 1.08, "zb": 1.02,
                "line": "Daily weight you forget until someone asks.",
                "sub": "no smart notifications, just time",
            },
        ],
    },
    {
        "filename": "reel_03_brew.mp4",
        "seed": 303,
        "keyword": "BREW",
        "kicker": "HOME CAFE",
        "card_title": "HASTHIP 1.2L Stovetop Gooseneck",
        "card_note": "Tiered 304 steel carafe with built-in lid thermometer for slow, unhurried blooms.",
        "card_proof": "4.4 ★ (151 ratings) · Under ₹2,000",
        "card_focus": (0.50, 0.52),
        "shots": [
            {
                "path": "assets/editorial/kettle/mood_1.jpg",
                "fa": (0.50, 0.50), "fb": (0.50, 0.48), "za": 1.02, "zb": 1.10,
                "line": "Slowing down the first ten minutes of 7 AM.",
                "sub": "stovetop gooseneck + morning light",
            },
            {
                "path": "assets/editorial/kettle/mood_2.jpg",
                "fa": (0.48, 0.44), "fb": (0.52, 0.46), "za": 1.05, "zb": 1.16,
                "line": "An analog lid gauge—pour at brew warmth.",
                "sub": "paired with stepped ceramic burr grind",
            },
            {
                "path": "assets/editorial/kettle/mood_3.jpg",
                "fa": (0.52, 0.54), "fb": (0.48, 0.52), "za": 1.10, "zb": 1.02,
                "line": "Thin steady ribbon instead of a messy splash.",
                "sub": "304 steel · clean coffee bloom",
            },
        ],
    },
    {
        "filename": "reel_04_carry.mp4",
        "seed": 304,
        "keyword": "CARRY",
        "kicker": "TACTILE CARRY",
        "card_title": "ZOUK Handmade Woven Jute Wallet",
        "card_note": "Indigo-coral geometric jute paired with matte terracotta vegan leather for tidy tables.",
        "card_proof": "4.6 ★ (155 ratings) · Under ₹1,000",
        "card_focus": (0.50, 0.52),
        "shots": [
            {
                "path": "assets/editorial/zouk/mood_1.jpg",
                "fa": (0.50, 0.52), "fb": (0.48, 0.54), "za": 1.02, "zb": 1.12,
                "line": "Carry goods you don't feel like hiding.",
                "sub": "woven jute · brass tray & morning light",
            },
            {
                "path": "assets/editorial/zouk/mood_1.jpg",
                "fa": (0.44, 0.58), "fb": (0.46, 0.55), "za": 1.52, "zb": 1.66,
                "line": "Raw jacquard weave and stitched terracotta leather.",
                "sub": "roomy zip closure for phone & cards",
            },
            {
                "path": "assets/editorial/zouk/mood_2.jpg",
                "fa": (0.52, 0.58), "fb": (0.48, 0.52), "za": 1.10, "zb": 1.02,
                "line": "At home on linen beside an iced black coffee.",
                "sub": "handmade everyday carry",
            },
        ],
    },
    {
        "filename": "reel_05_archive.mp4",
        "seed": 305,
        "keyword": "ARCHIVE",
        "kicker": "ANALOG CRAFT",
        "card_title": "Pilot Kaküno & Analog Shelf",
        "card_note": "Six-sided charcoal resin fountain pen paired with screen-free stationery tools.",
        "card_proof": "4.3 ★ (705 ratings) · Under ₹1,000",
        "card_focus": (0.50, 0.55),
        "shots": [
            {
                "path": "assets/editorial/kakuno/mood_1.jpg",
                "fa": (0.50, 0.55), "fb": (0.48, 0.52), "za": 1.02, "zb": 1.12,
                "line": "Ten quiet minutes away from a glowing screen.",
                "sub": "pilot kaküno · morning oak desk",
            },
            {
                "path": "assets/editorial/kakuno/mood_2.jpg",
                "fa": (0.50, 0.48), "fb": (0.52, 0.50), "za": 1.06, "zb": 1.18,
                "line": "Hexagonal grip crafted so it never rolls away.",
                "sub": "japanese steel nib · paper swatches",
            },
            {
                "path": "assets/editorial/kakuno/mood_3.jpg",
                "fa": (0.64, 0.56), "fb": (0.66, 0.58), "za": 1.48, "zb": 1.58,
                "line": "Effortless ink flow for everyday notebooks.",
                "sub": "small objects kept for daily use",
            },
        ],
    },
]


def main() -> None:
    print(f"Rendering {len(REEL_SPECS)} animated 1080x1920 MP4 Reels into {OUT_REELS}...")
    for spec in REEL_SPECS:
        out = render_reel(spec)
        size_mb = out.stat().st_size / (1024 * 1024)
        print(f"Rendered {out.name} ({size_mb:.2f} MB)")


if __name__ == "__main__":
    main()
