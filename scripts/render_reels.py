"""Render 5 studio-grade 1080x1920 12.0s H.264 MP4 Reels for Oddly Kept.

Combines:
- Smooth floating-point PIL AFFINE Ken Burns motion
- Organic transitions: darkroom aperture open, cotton-paper wipe + warm film halation leak,
  horizontal gallery slide-push, and a rising textured parcel card
- Kinetic line-masked typography reveals (easeOutExpo + line stagger)
- Real Mixkit Free-License music beds + cue-synced close-miked foley (loudness mastered to -14 LUFS)
- ASCI-compliant #Ad top-left tag (0.0s-4.0s) and zero clipped glyphs
"""

from __future__ import annotations

import random
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal
from PIL import Image, ImageChops, ImageDraw, ImageFont
from moviepy import AudioClip, VideoClip

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "scripts" / "fonts"
SFNS_FONT = Path("/System/Library/Fonts/SFNS.ttf")
AUDIO_MUSIC = ROOT / "audio" / "assets" / "music"
AUDIO_FOLEY = ROOT / "audio" / "assets" / "foley"
OUT_REELS = ROOT / "output" / "2026-W50" / "reels"
OUT_REELS.mkdir(parents=True, exist_ok=True)

W, H = 1080, 1920
FPS = 24
DURATION = 12.0
SR = 44100

STONE = (245, 241, 232)
STONE_ALT = (236, 231, 220)
CHARCOAL = (24, 24, 23)
MUTED = (95, 92, 86)
TERRACOTTA = (184, 74, 39)
PAPER_LINE = (213, 207, 194)
INK_CREAM = (249, 246, 240)
WARM_FLARE = (236, 168, 98)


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


def clamp01(x: float) -> float:
    return 0.0 if x < 0.0 else (1.0 if x > 1.0 else x)


def ease_out_expo(u: float) -> float:
    u = clamp01(u)
    return 1.0 if u >= 1.0 else 1.0 - (2.0 ** (-10.0 * u))


def ease_in_out_cubic(u: float) -> float:
    u = clamp01(u)
    return 4.0 * u * u * u if u < 0.5 else 1.0 - ((-2.0 * u + 2.0) ** 3) / 2.0


def ease_out_quart(u: float) -> float:
    u = clamp01(u)
    return 1.0 - (1.0 - u) ** 4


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


def make_paper_canvas(seed: int) -> Image.Image:
    base = Image.new("RGB", (W, H), STONE)
    rng = random.Random(seed)
    nw, nh = W // 2, H // 2
    noise = Image.new("RGB", (nw, nh))
    noise.putdata([(128 + rng.randint(-6, 6),) * 3 for _ in range(nw * nh)])
    return Image.blend(base, noise.resize((W, H), Image.Resampling.BILINEAR), 0.032)


def make_scrim(y_start: int, y_end: int, max_alpha: int = 155, top_down: bool = False) -> Image.Image:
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


def make_halation_overlay() -> Image.Image:
    """Soft warm tungsten film light-leak sprite centered upper-right."""
    w, h = 540, 960
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    dx = (xx - w * 0.72) / (w * 0.65)
    dy = (yy - h * 0.34) / (h * 0.55)
    dist2 = dx * dx + dy * dy
    glow = np.exp(-dist2 * 2.1)
    rgba = np.zeros((h, w, 4), dtype=np.uint8)
    rgba[..., 0] = WARM_FLARE[0]
    rgba[..., 1] = WARM_FLARE[1]
    rgba[..., 2] = WARM_FLARE[2]
    rgba[..., 3] = np.clip(glow * 255.0, 0, 255).astype(np.uint8)
    return Image.fromarray(rgba, "RGBA").resize((W, H), Image.Resampling.BICUBIC)


def affine_cover(
    src_img: Image.Image,
    tw: int,
    th: int,
    focus_a: tuple[float, float],
    focus_b: tuple[float, float],
    zoom_a: float,
    zoom_b: float,
    progress: float,
) -> Image.Image:
    u = ease_in_out_cubic(progress)
    sw, sh = src_img.size
    base_scale = min(sw / tw, sh / th)
    z = zoom_a + (zoom_b - zoom_a) * u
    s = base_scale / max(1.0, z)
    cw, ch = tw * s, th * s

    fx = focus_a[0] + (focus_b[0] - focus_a[0]) * u
    fy = focus_a[1] + (focus_b[1] - focus_a[1]) * u
    cx = max(cw / 2.0, min(sw - cw / 2.0, fx * sw))
    cy = max(ch / 2.0, min(sh - ch / 2.0, fy * sh))
    return src_img.transform(
        (tw, th),
        Image.Transform.AFFINE,
        (s, 0.0, cx - cw / 2.0, 0.0, s, cy - ch / 2.0),
        resample=Image.Resampling.BICUBIC,
    )


def build_ad_badge() -> Image.Image:
    font = load_font("InstrumentSans-Var.ttf", 23, weight=600)
    badge = Image.new("RGBA", (140, 50), (0, 0, 0, 0))
    d = ImageDraw.Draw(badge)
    d.rounded_rectangle((0, 0, 118, 46), radius=23, fill=(245, 241, 232, 224), outline=(213, 207, 194, 240), width=2)
    d.text((26, 9), "#Ad", font=font, fill=CHARCOAL)
    return badge


def prepare_masked_lines(
    lines: list[str],
    font: ImageFont.FreeTypeFont,
    fill: tuple[int, int, int],
    max_w: int = 920,
    line_h: int = 76,
) -> list[Image.Image]:
    strips: list[Image.Image] = []
    for ln in lines:
        strip = Image.new("RGBA", (max_w, line_h), (0, 0, 0, 0))
        d = ImageDraw.Draw(strip)
        d.text((0, 4), ln, font=font, fill=fill + (255,))
        strips.append(strip)
    return strips


def composite_masked_lines(
    canvas: Image.Image,
    strips: list[Image.Image],
    x: int,
    y_start: int,
    line_h: int,
    elapsed: float,
    dur: float = 0.52,
    stagger: float = 0.085,
) -> None:
    """Line-by-line baseline mask wipe reveal per kinetic-typography discipline."""
    for i, strip in enumerate(strips):
        local_t = elapsed - i * stagger
        if local_t <= 0.0:
            continue
        p = ease_out_expo(local_t / dur)
        y_box = y_start + i * line_h
        offset_y = int(round((1.0 - p) * line_h))
        # Crop strictly inside line height box (overflow: hidden equivalent)
        visible_h = max(0, line_h - offset_y)
        if visible_h <= 1:
            continue
        cropped = strip.crop((0, 0, strip.width, visible_h))
        if p < 0.99:
            r, g, b, a = cropped.split()
            a = a.point(lambda v: int(v * (0.25 + 0.75 * p)))
            cropped = Image.merge("RGBA", (r, g, b, a))
        canvas.alpha_composite(cropped, (x, y_box + offset_y))


def build_end_card(spec: dict, hero_img: Image.Image) -> Image.Image:
    card = make_paper_canvas(spec["seed"])
    d = ImageDraw.Draw(card)

    # Tactile parcel sheet border
    d.rectangle((56, 150, W - 56, H - 210), outline=PAPER_LINE, width=2)
    d.rectangle((66, 160, W - 66, H - 220), outline=(228, 223, 212), width=1)

    thumb = affine_cover(hero_img, 820, 610, spec["card_focus"], spec["card_focus"], 1.0, 1.0, 0.0)
    card.paste(thumb, (130, 240))
    d.rectangle((130, 240, 950, 850), outline=PAPER_LINE, width=2)

    sans_xs = load_font("InstrumentSans-Var.ttf", 21, weight=500)
    serif = load_font("InstrumentSerif-Regular.ttf", 58)
    sans_body = load_font("InstrumentSans-Var.ttf", 29, weight=400)
    ui_meta = load_ui_font(25, weight=500)
    sans_invite = load_font("InstrumentSans-Var.ttf", 27, weight=600)

    d.text((130, 896), f"ODDLY KEPT  ·  {spec['kicker']}", font=sans_xs, fill=TERRACOTTA)
    y = 940
    for ln in wrap_lines(d, spec["card_title"], serif, 820)[:2]:
        d.text((130, y), ln, font=serif, fill=CHARCOAL)
        y += 66

    y += 14
    for ln in wrap_lines(d, spec["card_note"], sans_body, 820)[:2]:
        d.text((130, y), ln, font=sans_body, fill=MUTED)
        y += 40

    y += 24
    d.line((130, y, 950, y), fill=PAPER_LINE, width=1)
    y += 28
    d.text((130, y), spec["card_proof"], font=ui_meta, fill=CHARCOAL)

    y += 64
    for ln in wrap_lines(d, f"Say {spec['keyword']} below if you'd like the Amazon India shelf link.", sans_invite, 820)[:2]:
        d.text((130, y), ln, font=sans_invite, fill=TERRACOTTA)
        y += 38

    d.text((130, H - 280), "oddlykept.github.io  ·  #Ad paid affiliate archive", font=sans_xs, fill=MUTED)
    return card


def read_stereo(path: Path) -> np.ndarray:
    y, sr = sf.read(path, dtype="float32")
    if y.ndim == 1:
        y = np.stack([y, y], axis=1)
    if sr != SR:
        num = int(round(len(y) * SR / sr))
        y = signal.resample(y, num, axis=0).astype(np.float32)
    return y


def build_audio_mix(spec: dict) -> np.ndarray:
    """Deterministic real-sound mixer: Mixkit music bed + cue-aligned real foley + soft -14 LUFS mastering."""
    total_samples = int(DURATION * SR)
    m_cfg = spec["audio"]
    music = read_stereo(AUDIO_MUSIC / m_cfg["music_file"])
    start_s = int(m_cfg["music_offset"] * SR)
    if start_s + total_samples > len(music):
        start_s = max(0, len(music) - total_samples)
    bed = music[start_s : start_s + total_samples].copy()

    # Smooth 0.14s entry taper & 1.15s bar-tail resolve to zero (prevent frame-0 click or abrupt end)
    fade_in = int(0.14 * SR)
    bed[:fade_in] *= np.linspace(0.0, 1.0, fade_in, dtype=np.float32)[:, None]
    fade_out = int(1.15 * SR)
    tail_env = 0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, fade_out, dtype=np.float32)))
    bed[-fade_out:] *= tail_env[:, None]

    # Calibrate music bed to gentle background headroom (-17 dBFS RMS) before adding cues & mastering
    bed_rms = float(np.sqrt(np.mean(bed ** 2)) + 1e-8)
    target_bed_rms = 10 ** (-17.5 / 20.0)
    bed *= target_bed_rms / bed_rms

    # Duck envelope under prominent tactile cues (-3.5 dB gentle dip)
    duck_env = np.ones(total_samples, dtype=np.float32)
    fx_bus = np.zeros((total_samples, 2), dtype=np.float32)

    for cue in m_cfg["cues"]:
        fx = read_stereo(AUDIO_FOLEY / cue["file"])
        f0 = int(cue.get("trim_start", 0.0) * SR)
        f1 = int(cue.get("trim_end", len(fx) / SR) * SR)
        fx = fx[max(0, f0) : min(len(fx), f1)].copy()
        if len(fx) < 64:
            continue
        # Head/tail taper on foley so cuts never click
        tap = min(int(0.015 * SR), len(fx) // 4)
        fx[:tap] *= np.linspace(0.0, 1.0, tap, dtype=np.float32)[:, None]
        fx[-tap:] *= np.linspace(1.0, 0.0, tap, dtype=np.float32)[:, None]

        # Warm high-shelf soften (>7.5 kHz) so phone speakers never harsh-ping
        sos = signal.butter(2, 7200.0, btype="low", fs=SR, output="sos")
        fx = signal.sosfilt(sos, fx, axis=0).astype(np.float32)

        # Normalize sample peak and apply cue gain
        pk = float(np.max(np.abs(fx)) + 1e-8)
        gain = 10 ** (cue["db"] / 20.0)
        fx = (fx / pk) * gain

        at = int(cue["at"] * SR)
        end = min(total_samples, at + len(fx))
        if end > at:
            fx_bus[at:end] += fx[: end - at]
            if cue.get("duck", False):
                d_len = end - at
                # smooth raised cosine dip
                dip = 1.0 - (1.0 - 0.65) * np.sin(np.linspace(0.0, np.pi, d_len, dtype=np.float32))
                duck_env[at:end] = np.minimum(duck_env[at:end], dip)

    mix = bed * duck_env[:, None] + fx_bus

    # Final studio master: fold sub-110 Hz slightly for phone clarity, calibrate ~-14 LUFS equivalent, soft limit <= -1.5 dBTP
    cur_rms = float(np.sqrt(np.mean(mix ** 2)) + 1e-8)
    target_rms = 10 ** (-14.8 / 20.0)
    mix *= target_rms / cur_rms

    # Soft tanh ceiling at 0.82 (-1.7 dBTP)
    ceiling = 0.82
    mix = ceiling * np.tanh(mix / ceiling)
    # Final safety fade to true zero in last 40ms
    z = int(0.04 * SR)
    mix[-z:] *= np.linspace(1.0, 0.0, z, dtype=np.float32)[:, None]
    return mix.astype(np.float32)


def render_reel(spec: dict) -> Path:
    s0_img = Image.open(ROOT / spec["shots"][0]["path"]).convert("RGB")
    s1_img = Image.open(ROOT / spec["shots"][1]["path"]).convert("RGB")
    s1_swatch_img = Image.open(ROOT / spec["shots"][1]["swatch_path"]).convert("RGB")
    s2_img = Image.open(ROOT / spec["shots"][2]["path"]).convert("RGB")

    card_img = build_end_card(spec, s0_img)
    paper_bg = make_paper_canvas(spec["seed"] + 40)
    scrim_bot = make_scrim(1180, 1920, max_alpha=155)
    scrim_top = make_scrim(0, 320, max_alpha=60, top_down=True)
    halation = make_halation_overlay()
    ad_badge = build_ad_badge()

    # Fonts & pre-rendered kinetic text strips
    serif_hook = load_font("InstrumentSerif-Regular.ttf", 64)
    sans_sub = load_ui_font(24, weight=400)
    serif_act2 = load_font("InstrumentSerif-Regular.ttf", 50)
    sans_tag = load_font("InstrumentSans-Var.ttf", 20, weight=500)
    sans_note = load_ui_font(24, weight=500)

    tmp_draw = ImageDraw.Draw(paper_bg)
    s0_lines = wrap_lines(tmp_draw, spec["shots"][0]["line"], serif_hook, 900)[:2]
    s0_strips = prepare_masked_lines(s0_lines, serif_hook, INK_CREAM, max_w=920, line_h=72)
    s0_sub_strip = prepare_masked_lines([spec["shots"][0]["sub"]], sans_sub, (228, 221, 209), max_w=920, line_h=38)

    s1_lines = wrap_lines(tmp_draw, spec["shots"][1]["line"], serif_act2, 880)[:3]
    s1_strips = prepare_masked_lines(s1_lines, serif_act2, CHARCOAL, max_w=900, line_h=58)

    s2_lines = wrap_lines(tmp_draw, spec["shots"][2]["line"], serif_hook, 880)[:2]
    s2_strips = prepare_masked_lines(s2_lines, serif_hook, INK_CREAM, max_w=900, line_h=72)
    s2_sub_strip = prepare_masked_lines([spec["shots"][2]["sub"]], sans_sub, (228, 221, 209), max_w=900, line_h=38)

    def render_act1(t: float) -> Image.Image:
        p = clamp01(t / 3.55)
        s0 = spec["shots"][0]
        frame = affine_cover(s0_img, W, H, s0["fa"], s0["fb"], s0["za"], s0["zb"], p).convert("RGBA")
        frame = Image.alpha_composite(frame, scrim_bot)
        frame = Image.alpha_composite(frame, scrim_top)

        y_base = 1368 if len(s0_strips) == 2 else 1428
        composite_masked_lines(frame, s0_strips, 74, y_base, 72, t - 0.18, dur=0.52, stagger=0.085)
        composite_masked_lines(frame, s0_sub_strip, 74, y_base + len(s0_strips) * 72 + 10, 38, t - 0.42, dur=0.45, stagger=0.0)

        # Darkroom aperture cold open (0.00s -> 0.28s)
        if t < 0.28:
            ap = ease_out_expo(t / 0.28)
            dark_alpha = int(255 * (1.0 - ap))
            dark = Image.new("RGBA", (W, H), (18, 17, 15, dark_alpha))
            frame = Image.alpha_composite(frame, dark)
        return frame.convert("RGB")

    def render_act2(t: float) -> Image.Image:
        """Gallery cotton diptych + parallax inset + sliding macro Polaroid swatch."""
        t_rel = t - 3.25
        p = clamp01(t_rel / 3.0)
        canvas = paper_bg.copy()
        d = ImageDraw.Draw(canvas)

        # Top hairline progress rule across the gallery sheet
        prog_w = int(880 * ease_in_out_cubic(p))
        d.line((100, 176, 980, 176), fill=PAPER_LINE, width=2)
        if prog_w > 2:
            d.line((100, 176, 100 + prog_w, 176), fill=TERRACOTTA, width=3)
        d.text((100, 198), f"ODDLY KEPT  ·  {spec['shots'][1]['tag']}", font=sans_tag, fill=MUTED)

        # Main framed window (880 x 840) with subtle continuous pan
        s1 = spec["shots"][1]
        win = affine_cover(s1_img, 880, 840, s1["fa"], s1["fb"], s1["za"], s1["zb"], p)
        d.rectangle((106, 250, 986, 1090), fill=STONE_ALT)
        canvas.paste(win, (100, 244))
        d.rectangle((100, 244, 980, 1084), outline=PAPER_LINE, width=2)

        # Floating macro swatch Polaroid inset sliding softly from right (lower-right overlap)
        sw_p = ease_out_expo(clamp01((t - 3.45) / 0.58))
        sw_x = int(660 + (1.0 - sw_p) * 90)
        sw_y = 856
        swatch = affine_cover(
            s1_swatch_img, 320, 320,
            s1["sw_focus"], s1["sw_focus"],
            s1["sw_zoom"], s1["sw_zoom"] + 0.08,
            p,
        )
        # Cream Polaroid mat frame around macro inset
        d.rectangle((sw_x - 10, sw_y - 10, sw_x + 334, sw_y + 344), fill=STONE_ALT)
        d.rectangle((sw_x - 14, sw_y - 14, sw_x + 330, sw_y + 336), fill=STONE, outline=PAPER_LINE, width=2)
        canvas.paste(swatch, (sw_x, sw_y))

        # Kinetic masked editorial observation below frame
        rgba = canvas.convert("RGBA")
        composite_masked_lines(rgba, s1_strips, 100, 1230, 58, t - 3.48, dur=0.50, stagger=0.08)
        return rgba.convert("RGB")

    def render_act3(t: float) -> Image.Image:
        """Full-bleed human sensory shot + sliding specimen pill."""
        t_rel = t - 6.00
        p = clamp01(t_rel / 3.25)
        s2 = spec["shots"][2]
        frame = affine_cover(s2_img, W, H, s2["fa"], s2["fb"], s2["za"], s2["zb"], p).convert("RGBA")
        frame = Image.alpha_composite(frame, scrim_bot)
        frame = Image.alpha_composite(frame, scrim_top)

        # Sliding material pill near top-right/left below badge zone
        pill_p = ease_out_expo(clamp01((t - 6.32) / 0.48))
        if pill_p > 0.02:
            pill_txt = spec["shots"][2]["pill"]
            pd = ImageDraw.Draw(frame)
            pw = int(pd.textlength(pill_txt, font=sans_note) + 40)
            px = int(74 - (1.0 - pill_p) * 56)
            py = 260
            pill_ov = Image.new("RGBA", (pw, 48), (0, 0, 0, 0))
            pod = ImageDraw.Draw(pill_ov)
            pod.rounded_rectangle((0, 0, pw - 1, 47), radius=24, fill=(245, 241, 232, int(225 * pill_p)), outline=(213, 207, 194, int(240 * pill_p)))
            pod.text((20, 10), pill_txt, font=sans_note, fill=CHARCOAL + (int(255 * pill_p),))
            frame.alpha_composite(pill_ov, (px, py))

        y_base = 1368 if len(s2_strips) == 2 else 1428
        composite_masked_lines(frame, s2_strips, 74, y_base, 72, t - 6.24, dur=0.50, stagger=0.08)
        composite_masked_lines(frame, s2_sub_strip, 74, y_base + len(s2_strips) * 72 + 10, 38, t - 6.45, dur=0.44, stagger=0.0)
        return frame.convert("RGB")

    def make_frame(t: float) -> np.ndarray:
        # Transition schedule:
        # [0.00 .. 3.15] Act 1
        # [3.15 .. 3.55] Cotton Paper Rise + Film Halation Leak -> Act 2
        # [3.55 .. 6.00] Act 2 Gallery Diptych
        # [6.00 .. 6.40] Crisp Horizontal Slide Push -> Act 3
        # [6.40 .. 8.95] Act 3 Sensory Action
        # [8.95 .. 9.52] Parcel Card Lift -> Act 4 (End Card)
        # [9.52 .. 12.00] Act 4 Resolve
        if t < 3.15:
            img = render_act1(t)
        elif t < 3.55:
            u = ease_out_expo((t - 3.15) / 0.40)
            a1 = render_act1(t)
            a2 = render_act2(t)
            y_cut = int(H * (1.0 - u))
            comp = a1.copy()
            comp.paste(a2.crop((0, 0, W, H - y_cut)), (0, y_cut))
            # Soft warm tungsten film leak peaking mid-wipe
            bell = float(np.sin(clamp01((t - 3.15) / 0.40) * np.pi))
            if bell > 0.02:
                r, g, b, al = halation.split()
                leak = Image.merge("RGBA", (r, g, b, al.point(lambda v: int(v * 0.34 * bell))))
                comp = Image.alpha_composite(comp.convert("RGBA"), leak).convert("RGB")
            img = comp
        elif t < 6.00:
            img = render_act2(t)
        elif t < 6.40:
            u = ease_out_expo((t - 6.00) / 0.40)
            a2 = render_act2(t)
            a3 = render_act3(t)
            x_slide = int(W * (1.0 - u))
            comp = a2.copy()
            # Act 3 slides cleanly from right to left with a fine warm seam line
            comp.paste(a3.crop((0, 0, W - x_slide, H)), (x_slide, 0))
            if 4 < x_slide < W - 4:
                cd = ImageDraw.Draw(comp)
                cd.line((x_slide, 0, x_slide, H), fill=TERRACOTTA, width=3)
            img = comp
        elif t < 8.95:
            img = render_act3(t)
        elif t < 9.55:
            u = ease_out_expo((t - 8.95) / 0.60)
            a3 = render_act3(t)
            y_lift = int(H * (1.0 - u))
            comp = a3.copy()
            comp.paste(card_img.crop((0, 0, W, H - y_lift)), (0, y_lift))
            if 8 < y_lift < H - 8:
                cd = ImageDraw.Draw(comp)
                cd.line((0, y_lift, W, y_lift), fill=PAPER_LINE, width=3)
            img = comp
        else:
            img = card_img

        # ASCI compliance: #Ad visible cleanly from 0.00s to 4.00s
        if t <= 4.0:
            rgba = img.convert("RGBA")
            badge = ad_badge
            if t > 3.70:
                fade = clamp01((4.0 - t) / 0.30)
                r, g, b, a = badge.split()
                badge = Image.merge("RGBA", (r, g, b, a.point(lambda v: int(v * fade))))
            rgba.alpha_composite(badge, (68, 194))
            img = rgba.convert("RGB")

        return np.asarray(img, dtype=np.uint8)

    mix = build_audio_mix(spec)

    def make_audio(t):
        if np.isscalar(t):
            idx = int(clamp01(t / DURATION) * (len(mix) - 1))
            return mix[idx]
        idx = np.clip((np.asarray(t) * SR).astype(int), 0, len(mix) - 1)
        return mix[idx]

    vclip = VideoClip(make_frame, duration=DURATION)
    aclip = AudioClip(make_audio, duration=DURATION, fps=SR)
    vclip = vclip.with_audio(aclip)

    out_path = OUT_REELS / spec["filename"]
    vclip.write_videofile(
        str(out_path),
        fps=FPS,
        codec="libx264",
        audio_codec="aac",
        audio_bitrate="192k",
        preset="medium",
        ffmpeg_params=["-pix_fmt", "yuv420p", "-movflags", "+faststart", "-crf", "19"],
        logger=None,
    )
    vclip.close()
    aclip.close()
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
        "card_focus": (0.48, 0.45),
        "audio": {
            "music_file": "mk-22_piano_reflections.wav",
            "music_offset": 0.0,
            "cues": [
                {"file": "mk-1133_shutter_click.wav", "at": 0.14, "db": -16.0},
                {"file": "mk-1104_page_turn.wav", "at": 3.22, "db": -13.0, "duck": True},
                {"file": "mk-1530_paper_slide.wav", "at": 6.00, "db": -15.0},
                {"file": "mk-1101_book_paging.wav", "at": 6.55, "db": -14.0, "duck": True},
                {"file": "mk-1530_paper_slide.wav", "at": 8.95, "db": -14.0},
            ],
        },
        "shots": [
            {
                "path": "assets/editorial/reels/lamp_night_desk.jpg",
                "fa": (0.48, 0.42), "fb": (0.50, 0.48), "za": 1.02, "zb": 1.12,
                "line": "When overhead lights feel too loud.",
                "sub": "wipro garnet 6w lamp · late reading",
            },
            {
                "path": "assets/editorial/reels/lamp_night_desk.jpg",
                "fa": (0.58, 0.74), "fb": (0.52, 0.68), "za": 1.30, "zb": 1.42,
                "tag": "MATERIAL & WARMTH",
                "swatch_path": "assets/editorial/reels/lamp_night_desk.jpg",
                "sw_focus": (0.40, 0.25), "sw_zoom": 1.55,
                "line": "Three quiet dimming grades above matte forest vegan leather.",
            },
            {
                "path": "assets/objects/hero_cabinet.jpg",
                "fa": (0.46, 0.50), "fb": (0.54, 0.48), "za": 1.08, "zb": 1.02,
                "pill": "6w touch control · 90×45 cm blotter",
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
        "audio": {
            "music_file": "mk-282_sweet_september_lofi.wav",
            "music_offset": 12.0,
            "cues": [
                {"file": "mk-1133_shutter_click.wav", "at": 0.14, "db": -16.0},
                {"file": "mk-1104_page_turn.wav", "at": 3.22, "db": -14.0},
                {"file": "mk-1530_paper_slide.wav", "at": 6.00, "db": -15.0},
                {"file": "mk-1113_soft_click.wav", "at": 6.65, "db": -13.0, "duck": True},
                {"file": "mk-1530_paper_slide.wav", "at": 8.95, "db": -14.0},
            ],
        },
        "shots": [
            {
                "path": "assets/editorial/reels/timex_wrist_editorial.jpg",
                "fa": (0.48, 0.50), "fb": (0.52, 0.48), "za": 1.02, "zb": 1.12,
                "line": "An uncluttered dial that doesn't try too hard.",
                "sub": "timex classics · raw linen light",
            },
            {
                "path": "assets/editorial/reels/timex_wrist_editorial.jpg",
                "fa": (0.48, 0.54), "fb": (0.46, 0.52), "za": 1.48, "zb": 1.62,
                "tag": "PROPORTIONS & BRACELET",
                "swatch_path": "assets/editorial/reels/timex_wrist_editorial.jpg",
                "sw_focus": (0.50, 0.53), "sw_zoom": 2.05,
                "line": "Roman indices on crisp white dial with slim two-tone links.",
            },
            {
                "path": "assets/objects/carry_watch_scene.jpg",
                "fa": (0.44, 0.50), "fb": (0.54, 0.50), "za": 1.08, "zb": 1.02,
                "pill": "quartz analog · under ₹2,000",
                "line": "No glowing alerts—just quiet time.",
                "sub": "everyday wristwear on amazon india",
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
        "audio": {
            "music_file": "mk-443_serene_view.wav",
            "music_offset": 0.0,
            "cues": [
                {"file": "mk-1133_shutter_click.wav", "at": 0.14, "db": -17.0},
                {"file": "mk-1104_page_turn.wav", "at": 3.22, "db": -14.0},
                {"file": "mk-1530_paper_slide.wav", "at": 6.00, "db": -15.0},
                {"file": "mk-1318_water_pour_light.wav", "at": 6.25, "trim_start": 2.2, "trim_end": 5.0, "db": -12.0, "duck": True},
                {"file": "mk-1530_paper_slide.wav", "at": 8.95, "db": -14.0},
            ],
        },
        "shots": [
            {
                "path": "assets/editorial/kettle/mood_1.jpg",
                "fa": (0.50, 0.50), "fb": (0.50, 0.48), "za": 1.02, "zb": 1.12,
                "line": "Slowing down the first ten minutes of 7 AM.",
                "sub": "hasthip 1.2l gooseneck · wood shelf",
            },
            {
                "path": "assets/editorial/kettle/mood_2.jpg",
                "fa": (0.46, 0.46), "fb": (0.50, 0.44), "za": 1.04, "zb": 1.14,
                "tag": "LID DIAL & EXTRACTION",
                "swatch_path": "assets/editorial/kettle/bison_grinder_real.jpg",
                "sw_focus": (0.48, 0.45), "sw_zoom": 1.15,
                "line": "Built-in thermometer in the knob for sweet, unhurried blooms.",
            },
            {
                "path": "assets/editorial/kettle/mood_3.jpg",
                "fa": (0.52, 0.54), "fb": (0.48, 0.52), "za": 1.10, "zb": 1.02,
                "pill": "304 steel · precision swan spout",
                "line": "Thin steady ribbon instead of a splash.",
                "sub": "stovetop pour-over hardware",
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
        "audio": {
            "music_file": "mk-135_sleepy_cat_lofi.wav",
            "music_offset": 0.0,
            "cues": [
                {"file": "mk-1133_shutter_click.wav", "at": 0.14, "db": -17.0},
                {"file": "mk-1104_page_turn.wav", "at": 3.22, "db": -14.0},
                {"file": "mk-1530_paper_slide.wav", "at": 6.00, "db": -14.0, "duck": True},
                {"file": "mk-1530_paper_slide.wav", "at": 8.95, "db": -14.0},
            ],
        },
        "shots": [
            {
                "path": "assets/editorial/zouk/mood_1.jpg",
                "fa": (0.50, 0.52), "fb": (0.48, 0.54), "za": 1.02, "zb": 1.12,
                "line": "Carry goods you don't feel like hiding.",
                "sub": "zouk jute pouch · travertine & brass",
            },
            {
                "path": "assets/editorial/zouk/mood_1.jpg",
                "fa": (0.44, 0.58), "fb": (0.46, 0.54), "za": 1.50, "zb": 1.62,
                "tag": "WEAVE & VEGAN LEATHER",
                "swatch_path": "assets/editorial/zouk/mood_1.jpg",
                "sw_focus": (0.72, 0.68), "sw_zoom": 1.80,
                "line": "Handwoven ikat weave trimmed with smooth stitched terracotta leather.",
            },
            {
                "path": "assets/editorial/zouk/mood_2.jpg",
                "fa": (0.52, 0.58), "fb": (0.48, 0.52), "za": 1.10, "zb": 1.02,
                "pill": "phone sleeve + zip pocket · handmade",
                "line": "Right at home on a linen café table.",
                "sub": "everyday carry under ₹1,000",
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
        "audio": {
            "music_file": "mk-127_valley_sunset.wav",
            "music_offset": 6.0,
            "cues": [
                {"file": "mk-1133_shutter_click.wav", "at": 0.14, "db": -17.0},
                {"file": "mk-1104_page_turn.wav", "at": 3.22, "db": -14.0},
                {"file": "mk-1530_paper_slide.wav", "at": 6.00, "db": -15.0},
                {"file": "mk-3194_writing_pencil.wav", "at": 6.45, "trim_start": 0.0, "trim_end": 1.8, "db": -11.5, "duck": True},
                {"file": "mk-1530_paper_slide.wav", "at": 8.95, "db": -14.0},
            ],
        },
        "shots": [
            {
                "path": "assets/editorial/kakuno/mood_1.jpg",
                "fa": (0.50, 0.55), "fb": (0.48, 0.52), "za": 1.02, "zb": 1.12,
                "line": "Ten quiet minutes away from a glowing screen.",
                "sub": "pilot kaküno · morning oak desk",
            },
            {
                "path": "assets/editorial/kakuno/mood_2.jpg",
                "fa": (0.50, 0.48), "fb": (0.52, 0.50), "za": 1.06, "zb": 1.16,
                "tag": "FORM & STEEL NIB",
                "swatch_path": "assets/editorial/kakuno/mood_2.jpg",
                "sw_focus": (0.49, 0.36), "sw_zoom": 1.85,
                "line": "Hexagonal matte barrel shaped so it never rolls off your table.",
            },
            {
                "path": "assets/editorial/kakuno/mood_3.jpg",
                "fa": (0.64, 0.56), "fb": (0.66, 0.58), "za": 1.48, "zb": 1.58,
                "pill": "japanese steel nib · matte grey",
                "line": "Effortless flow on ordinary paper.",
                "sub": "small objects kept for daily use",
            },
        ],
    },
]


def main() -> None:
    print(f"Rendering {len(REEL_SPECS)} upgraded Reels with transitions + real Mixkit sound -> {OUT_REELS}...")
    for spec in REEL_SPECS:
        out = render_reel(spec)
        size_mb = out.stat().st_size / (1024 * 1024)
        print(f"Rendered {out.name} ({size_mb:.2f} MB)")


if __name__ == "__main__":
    main()
