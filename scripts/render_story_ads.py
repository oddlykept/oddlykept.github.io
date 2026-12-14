"""Render 5 narrative 25-second 1080x1920 H.264 story-telling Reel ads into output/2026-W50/story_ads/.

Zero edits to existing v1 Reels (output/2026-W50/reels/).
Applies creative ad storytelling frameworks (ad-creative-video + video-storytelling + real-sound + kinetic-typography):
- Act 1 (0.0-3.5s): Sensory Friction / Problem Hook in cool low-saturation stillness (#Ad 0-4s)
- Act 2 (3.5-8.2s): Relatable Agitation & Pull-Back tension
- Act 3 (8.2-14.5s): Warm Color-Bloom Reveal & Design Solution in the same spatial world
- Act 4 (14.5-20.5s): Radial Spotlight Craft Detail & Verified Social Proof
- Act 5 (20.5-25.0s): Seamless Return to Open-Loop World + Rising Linen Story Card & Matched CTA
"""

from __future__ import annotations

import random
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal
from PIL import Image, ImageDraw, ImageEnhance, ImageFont
from moviepy import AudioClip, VideoClip

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "scripts" / "fonts"
SFNS_FONT = Path("/System/Library/Fonts/SFNS.ttf")
AUDIO_MUSIC = ROOT / "audio" / "assets" / "music"
AUDIO_FOLEY = ROOT / "audio" / "assets" / "foley"
OUT_STORY = ROOT / "output" / "2026-W50" / "story_ads"
OUT_STORY.mkdir(parents=True, exist_ok=True)

W, H = 1080, 1920
FPS = 24
DURATION = 25.0
SR = 44100

STONE = (245, 241, 232)
CHARCOAL = (24, 24, 23)
MUTED = (95, 92, 86)
TERRACOTTA = (184, 74, 39)
PAPER_LINE = (213, 207, 194)
INK_CREAM = (249, 246, 240)
WARM_FLARE = (238, 174, 102)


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


def make_scrim(y_start: int, y_end: int, max_alpha: int = 165, top_down: bool = False) -> Image.Image:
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
        od.line([(0, y), (W, y)], fill=(14, 13, 12, int(max_alpha * eased)))
    return overlay


def make_spotlight_mask(cx_frac: float = 0.5, cy_frac: float = 0.44, radius_frac: float = 0.36, edge_dark: int = 128) -> Image.Image:
    """Attention-is-a-spotlight radial vignette keeping center subject luminous."""
    w, h = 270, 480
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    dx = (xx - w * cx_frac) / (w * radius_frac)
    dy = (yy - h * cy_frac) / (h * (radius_frac * 0.72))
    r2 = dx * dx + dy * dy
    dark = 1.0 - np.exp(-np.maximum(0.0, r2 - 0.35) * 1.15)
    rgba = np.zeros((h, w, 4), dtype=np.uint8)
    rgba[..., 0] = 15
    rgba[..., 1] = 14
    rgba[..., 2] = 13
    rgba[..., 3] = np.clip(dark * edge_dark, 0, edge_dark).astype(np.uint8)
    return Image.fromarray(rgba, "RGBA").resize((W, H), Image.Resampling.BICUBIC)


def make_cool_variant(img: Image.Image) -> Image.Image:
    """Muted, desaturated twilight look for the 'Before / Friction' opening acts."""
    desat = ImageEnhance.Color(img).enhance(0.42)
    dim = ImageEnhance.Brightness(desat).enhance(0.84)
    # Subtle cool slate tint
    arr = np.asarray(dim, dtype=np.float32)
    arr[..., 0] *= 0.92
    arr[..., 1] *= 0.96
    arr[..., 2] = np.minimum(255.0, arr[..., 2] * 1.06 + 6.0)
    return Image.fromarray(arr.astype(np.uint8), "RGB")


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


def prepare_masked_lines(
    lines: list[str],
    font: ImageFont.FreeTypeFont,
    fill: tuple[int, int, int],
    max_w: int = 910,
    line_h: int = 72,
    center: bool = False,
) -> list[Image.Image]:
    strips: list[Image.Image] = []
    for ln in lines:
        strip = Image.new("RGBA", (max_w, line_h), (0, 0, 0, 0))
        d = ImageDraw.Draw(strip)
        x = int((max_w - d.textlength(ln, font=font)) / 2) if center else 0
        d.text((max(0, x), 4), ln, font=font, fill=fill + (255,))
        strips.append(strip)
    return strips


def composite_masked_lines(
    canvas: Image.Image,
    strips: list[Image.Image],
    x: int,
    y_start: int,
    line_h: int,
    elapsed: float,
    dur: float = 0.56,
    stagger: float = 0.09,
    fade_out_elapsed: float | None = None,
) -> None:
    if elapsed <= 0.0:
        return
    global_fade = 1.0
    if fade_out_elapsed is not None and fade_out_elapsed > 0.0:
        global_fade = clamp01(1.0 - fade_out_elapsed / 0.32)
    if global_fade <= 0.01:
        return

    for i, strip in enumerate(strips):
        lt = elapsed - i * stagger
        if lt <= 0.0:
            continue
        p = ease_out_expo(lt / dur)
        y_box = y_start + i * line_h
        offset_y = int(round((1.0 - p) * line_h))
        visible_h = max(0, line_h - offset_y)
        if visible_h <= 1:
            continue
        cropped = strip.crop((0, 0, strip.width, visible_h))
        alpha_mul = (0.2 + 0.8 * p) * global_fade
        if alpha_mul < 0.99:
            r, g, b, a = cropped.split()
            a = a.point(lambda v: int(v * alpha_mul))
            cropped = Image.merge("RGBA", (r, g, b, a))
        canvas.alpha_composite(cropped, (x, y_box + offset_y))


def build_ad_badge() -> Image.Image:
    font = load_font("InstrumentSans-Var.ttf", 22, weight=600)
    badge = Image.new("RGBA", (130, 48), (0, 0, 0, 0))
    d = ImageDraw.Draw(badge)
    d.rounded_rectangle((0, 0, 114, 44), radius=22, fill=(245, 241, 232, 224), outline=(213, 207, 194, 240), width=2)
    d.text((26, 9), "#Ad", font=font, fill=CHARCOAL)
    return badge


def build_floating_story_card(spec: dict) -> Image.Image:
    """Translucent warm linen parcel tag anchored safely above IG Reels bottom chrome."""
    cw, ch = 920, 390
    card = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    d = ImageDraw.Draw(card)
    d.rounded_rectangle((0, 0, cw - 1, ch - 1), radius=14, fill=(245, 241, 232, 242), outline=PAPER_LINE + (255,), width=2)
    d.rectangle((14, 14, cw - 15, ch - 15), outline=(228, 223, 212, 255), width=1)

    sans_xs = load_font("InstrumentSans-Var.ttf", 20, weight=500)
    serif = load_font("InstrumentSerif-Regular.ttf", 48)
    ui_meta = load_ui_font(23, weight=500)
    sans_cta = load_ui_font(26, weight=600)

    d.text((42, 34), f"ODDLY KEPT  ·  {spec['kicker']}", font=sans_xs, fill=TERRACOTTA)
    y = 74
    for ln in wrap_lines(d, spec["card_title"], serif, cw - 84)[:2]:
        d.text((42, y), ln, font=serif, fill=CHARCOAL)
        y += 54

    d.line((42, y + 10, cw - 42, y + 10), fill=PAPER_LINE, width=1)
    d.text((42, y + 26), spec["card_proof"], font=ui_meta, fill=MUTED)

    cta_y = y + 74
    for ln in wrap_lines(d, spec["cta_line"], sans_cta, cw - 84)[:2]:
        d.text((42, cta_y), ln, font=sans_cta, fill=TERRACOTTA)
        cta_y += 34

    d.text((42, ch - 46), "oddlykept.github.io  ·  #Ad Amazon India archive", font=sans_xs, fill=MUTED)
    return card


def read_stereo(path: Path) -> np.ndarray:
    y, sr = sf.read(path, dtype="float32")
    if y.ndim == 1:
        y = np.stack([y, y], axis=1)
    if sr != SR:
        num = int(round(len(y) * SR / sr))
        y = signal.resample(y, num, axis=0).astype(np.float32)
    return y


def build_story_audio(spec: dict) -> np.ndarray:
    """25s storytelling audio arc: quiet cool tension (0-8.2s) -> warm lift -> foley spotlights -> calm resolve."""
    total_samples = int(DURATION * SR)
    a_cfg = spec["audio"]
    music = read_stereo(AUDIO_MUSIC / a_cfg["music_file"])
    start_s = int(a_cfg["music_offset"] * SR)
    if start_s + total_samples > len(music):
        start_s = max(0, len(music) - total_samples)
    bed = music[start_s : start_s + total_samples].copy()

    # Taper entry & 1.4s bar resolve at the end so looping feels effortless
    fade_in = int(0.18 * SR)
    bed[:fade_in] *= np.linspace(0.0, 1.0, fade_in, dtype=np.float32)[:, None]
    fade_out = int(1.40 * SR)
    bed[-fade_out:] *= (0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, fade_out, dtype=np.float32))))[:, None]

    # Calibrate base RMS, then sculpt emotional volume arc: quieter (-4.5 dB) during Act 1-2 tension, lifting at 8.2s!
    bed_rms = float(np.sqrt(np.mean(bed ** 2)) + 1e-8)
    bed *= (10 ** (-17.2 / 20.0)) / bed_rms

    t_axis = np.linspace(0.0, DURATION, total_samples, dtype=np.float32)
    arc = np.ones(total_samples, dtype=np.float32)
    # 0.0 -> 8.2s restrained tension (0.62 amplitude = ~-4.2 dB)
    arc[t_axis < 7.8] = 0.62
    rise_mask = (t_axis >= 7.8) & (t_axis < 9.2)
    arc[rise_mask] = 0.62 + 0.38 * 0.5 * (1.0 - np.cos(np.pi * (t_axis[rise_mask] - 7.8) / 1.4))
    # Gentle settle after 21.0s under CTA
    settle_mask = t_axis >= 21.0
    arc[settle_mask] = 1.0 - 0.32 * np.minimum(1.0, (t_axis[settle_mask] - 21.0) / 1.2)

    duck_env = np.ones(total_samples, dtype=np.float32)
    fx_bus = np.zeros((total_samples, 2), dtype=np.float32)

    for cue in a_cfg["cues"]:
        fx = read_stereo(AUDIO_FOLEY / cue["file"])
        f0 = int(cue.get("trim_start", 0.0) * SR)
        f1 = int(cue.get("trim_end", len(fx) / SR) * SR)
        fx = fx[max(0, f0) : min(len(fx), f1)].copy()
        if len(fx) < 64:
            continue
        tap = min(int(0.02 * SR), len(fx) // 4)
        fx[:tap] *= np.linspace(0.0, 1.0, tap, dtype=np.float32)[:, None]
        fx[-tap:] *= np.linspace(1.0, 0.0, tap, dtype=np.float32)[:, None]

        sos = signal.butter(2, 7000.0, btype="low", fs=SR, output="sos")
        fx = signal.sosfilt(sos, fx, axis=0).astype(np.float32)
        pk = float(np.max(np.abs(fx)) + 1e-8)
        fx = (fx / pk) * (10 ** (cue["db"] / 20.0))

        at = int(cue["at"] * SR)
        end = min(total_samples, at + len(fx))
        if end > at:
            fx_bus[at:end] += fx[: end - at]
            if cue.get("duck", False):
                d_len = end - at
                dip = 1.0 - 0.36 * np.sin(np.linspace(0.0, np.pi, d_len, dtype=np.float32))
                duck_env[at:end] = np.minimum(duck_env[at:end], dip)

    mix = bed * (arc * duck_env)[:, None] + fx_bus
    cur_rms = float(np.sqrt(np.mean(mix ** 2)) + 1e-8)
    mix *= (10 ** (-14.8 / 20.0)) / cur_rms

    ceiling = 0.82
    mix = ceiling * np.tanh(mix / ceiling)
    z = int(0.04 * SR)
    mix[-z:] *= np.linspace(1.0, 0.0, z, dtype=np.float32)[:, None]
    return mix.astype(np.float32)


def render_story_ad(spec: dict) -> Path:
    hero_raw = Image.open(ROOT / spec["hero_photo"]).convert("RGB")
    hero_cool = make_cool_variant(hero_raw)
    reveal_raw = Image.open(ROOT / spec["reveal_photo"]).convert("RGB")
    detail_raw = Image.open(ROOT / spec["detail_photo"]).convert("RGB")

    scrim_bot = make_scrim(1140, 1920, max_alpha=165)
    scrim_top = make_scrim(0, 320, max_alpha=65, top_down=True)
    spotlight = make_spotlight_mask(spec["spot_cx"], spec["spot_cy"], radius_frac=0.35, edge_dark=135)
    ad_badge = build_ad_badge()
    floating_card = build_floating_story_card(spec)

    serif_beat = load_font("InstrumentSerif-Regular.ttf", 60)
    sans_sub = load_ui_font(24, weight=400)
    sans_tag = load_font("InstrumentSans-Var.ttf", 20, weight=500)
    sans_proof = load_ui_font(24, weight=500)

    probe = Image.new("RGB", (W, H))
    pd = ImageDraw.Draw(probe)

    beats = []
    for b in spec["beats"]:
        lines = wrap_lines(pd, b["text"], serif_beat, 890)[:3]
        strips = prepare_masked_lines(lines, serif_beat, INK_CREAM, max_w=910, line_h=68)
        sub_strips = prepare_masked_lines([b["sub"]], sans_sub, (226, 220, 208), max_w=910, line_h=36) if b.get("sub") else []
        beats.append({**b, "strips": strips, "sub_strips": sub_strips})

    def draw_text_beat(rgba: Image.Image, b_idx: int, t: float) -> None:
        b = beats[b_idx]
        t0, t1 = b["t0"], b["t1"]
        if t < t0 or t > t1 + 0.32:
            return
        y_base = 1280 if len(b["strips"]) == 3 else (1336 if len(b["strips"]) == 2 else 1396)
        fade_out = (t - t1) if t > t1 else None
        composite_masked_lines(rgba, b["strips"], 82, y_base, 68, t - t0, dur=0.54, stagger=0.085, fade_out_elapsed=fade_out)
        if b["sub_strips"]:
            composite_masked_lines(rgba, b["sub_strips"], 82, y_base + len(b["strips"]) * 68 + 10, 36, t - (t0 + 0.24), dur=0.45, stagger=0.0, fade_out_elapsed=fade_out)

    def make_frame(t: float) -> np.ndarray:
        # 5-Act Continuous Visual World
        # Act 1 (0.0 - 3.6s): Tight cool-toned Hook inside hero window
        # Act 2 (3.6 - 8.2s): Cool pull-back revealing full bare/distracting context
        # Act 3 (8.2 - 14.5s): Color-bloom shift -> Reveal scene warm sunlight
        # Act 4 (14.5 - 20.5s): Radial spotlight onto macro/action craftsmanship + proof badge
        # Act 5 (20.5 - 25.0s): Smooth return to warm peaceful hero world + rising parchment CTA card
        if t < 8.2:
            # Continuous pull-back camera inside Act 1-2 cool world
            p = ease_in_out_cubic(t / 8.2)
            base_cool = affine_cover(hero_cool, W, H, spec["a1_fa"], spec["a2_fb"], spec["a1_za"], spec["a2_zb"], p)
            rgba = base_cool.convert("RGBA")
            rgba = Image.alpha_composite(rgba, scrim_bot)
            rgba = Image.alpha_composite(rgba, scrim_top)

            # Darkroom aperture cold open 0.0 -> 0.30s
            if t < 0.30:
                ap = ease_out_expo(t / 0.30)
                dark = Image.new("RGBA", (W, H), (16, 15, 14, int(255 * (1.0 - ap))))
                rgba = Image.alpha_composite(rgba, dark)

            draw_text_beat(rgba, 0, t)
            draw_text_beat(rgba, 1, t)

        elif t < 14.5:
            # Color-bloom cross-warm over 8.2 -> 9.0s into Act 3 warm reveal scene
            t_rel = t - 8.2
            p = clamp01(t_rel / 6.3)
            warm_img = affine_cover(reveal_raw, W, H, spec["a3_fa"], spec["a3_fb"], spec["a3_za"], spec["a3_zb"], p)
            if t < 9.0:
                u = ease_in_out_cubic((t - 8.2) / 0.8)
                prev_end = affine_cover(hero_cool, W, H, spec["a1_fa"], spec["a2_fb"], spec["a1_za"], spec["a2_zb"], 1.0)
                frame = Image.blend(prev_end, warm_img, u)
                # Gentle warm tungsten bloom right across the emotional shift
                flare = float(np.sin(u * np.pi))
                if flare > 0.03:
                    arr = np.asarray(frame, dtype=np.float32)
                    arr[..., 0] = np.minimum(255.0, arr[..., 0] + 28.0 * flare)
                    arr[..., 1] = np.minimum(255.0, arr[..., 1] + 18.0 * flare)
                    frame = Image.fromarray(arr.astype(np.uint8), "RGB")
            else:
                frame = warm_img
            rgba = frame.convert("RGBA")
            rgba = Image.alpha_composite(rgba, scrim_bot)
            rgba = Image.alpha_composite(rgba, scrim_top)
            draw_text_beat(rgba, 2, t)

        elif t < 20.5:
            # Act 4: Gallery Spotlight onto macro texture / human action detail + quiet social proof tag
            t_rel = t - 14.5
            p = clamp01(t_rel / 6.0)
            det = affine_cover(detail_raw, W, H, spec["a4_fa"], spec["a4_fb"], spec["a4_za"], spec["a4_zb"], p)
            if t < 15.05:
                u = ease_out_expo((t - 14.5) / 0.55)
                prev_warm = affine_cover(reveal_raw, W, H, spec["a3_fa"], spec["a3_fb"], spec["a3_za"], spec["a3_zb"], 1.0)
                x_slide = int(W * (1.0 - u))
                comp = prev_warm.copy()
                comp.paste(det.crop((0, 0, W - x_slide, H)), (x_slide, 0))
                det = comp
            rgba = det.convert("RGBA")
            rgba = Image.alpha_composite(rgba, spotlight)
            rgba = Image.alpha_composite(rgba, scrim_bot)

            # Sliding proof stamp upper-left
            sp_p = ease_out_expo(clamp01((t - 14.9) / 0.55))
            if sp_p > 0.02:
                txt = spec["proof_pill"]
                d_tmp = ImageDraw.Draw(rgba)
                pw = int(d_tmp.textlength(txt, font=sans_proof) + 40)
                pov = Image.new("RGBA", (pw, 48), (0, 0, 0, 0))
                pod = ImageDraw.Draw(pov)
                pod.rounded_rectangle((0, 0, pw - 1, 47), radius=24, fill=(245, 241, 232, int(230 * sp_p)), outline=PAPER_LINE + (int(245 * sp_p),))
                pod.text((20, 10), txt, font=sans_proof, fill=CHARCOAL + (int(255 * sp_p),))
                rgba.alpha_composite(pov, (int(74 - (1.0 - sp_p) * 56), 210))

            draw_text_beat(rgba, 3, t)

        else:
            # Act 5 (20.5 - 25.0s): Pull back into warm luminous Hero World (spatial loop closure!) + Rising Parcel Tag
            t_rel = t - 20.5
            p = clamp01(t_rel / 4.5)
            # Matches opening Act 1 zoom at very end so 25.0s -> 0.0s loops subtly!
            loop_img = affine_cover(hero_raw, W, H, spec["a5_fa"], spec["a1_fa"], spec["a5_za"], spec["a1_za"], p)
            if t < 21.1:
                u = ease_in_out_cubic((t - 20.5) / 0.6)
                det_end = affine_cover(detail_raw, W, H, spec["a4_fa"], spec["a4_fb"], spec["a4_za"], spec["a4_zb"], 1.0)
                loop_img = Image.blend(det_end, loop_img, u)
            rgba = loop_img.convert("RGBA")
            rgba = Image.alpha_composite(rgba, scrim_bot)

            # Translucent warm linen story card rises into lower-mid safe zone (above IG buttons/caption)
            card_p = ease_out_expo(clamp01((t - 21.0) / 0.65))
            if card_p > 0.01:
                cx = (W - floating_card.width) // 2
                cy = int(1150 + (1.0 - card_p) * 190)
                if card_p < 0.99:
                    r, g, b, a = floating_card.split()
                    fc = Image.merge("RGBA", (r, g, b, a.point(lambda v: int(v * card_p))))
                else:
                    fc = floating_card
                rgba.alpha_composite(fc, (cx, cy))

        # Top-left progress hairline subtly marking the 25s narrative arc + #Ad (0.0 -> 4.0s)
        d_top = ImageDraw.Draw(rgba)
        prog_w = int(W * clamp01(t / DURATION))
        d_top.line((0, 0, prog_w, 0), fill=TERRACOTTA + (220,), width=6)

        if t <= 4.0:
            badge = ad_badge
            if t > 3.7:
                fade = clamp01((4.0 - t) / 0.3)
                r, g, b, a = badge.split()
                badge = Image.merge("RGBA", (r, g, b, a.point(lambda v: int(v * fade))))
            rgba.alpha_composite(badge, (68, 188))

        return np.asarray(rgba.convert("RGB"), dtype=np.uint8)

    mix = build_story_audio(spec)

    def make_audio(t):
        if np.isscalar(t):
            idx = int(clamp01(t / DURATION) * (len(mix) - 1))
            return mix[idx]
        idx = np.clip((np.asarray(t) * SR).astype(int), 0, len(mix) - 1)
        return mix[idx]

    vclip = VideoClip(make_frame, duration=DURATION)
    aclip = AudioClip(make_audio, duration=DURATION, fps=SR)
    vclip = vclip.with_audio(aclip)

    out_path = OUT_STORY / spec["filename"]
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


STORY_SPECS = [
    {
        "filename": "story_01_9pm_room.mp4",
        "kicker": "ACT 01 · DESK & LIGHT",
        "card_title": "Wipro Garnet Lamp & Desk Mat",
        "card_proof": "4.4 ★ (19,233 ratings) · Under ₹1,500 on Amazon India",
        "cta_line": "Reclaim your 9 PM desk — say DESK for both archive links.",
        "hero_photo": "assets/editorial/reels/lamp_night_desk.jpg",
        "reveal_photo": "assets/objects/hero_cabinet.jpg",
        "detail_photo": "assets/editorial/reels/lamp_night_desk.jpg",
        "a1_fa": (0.48, 0.34), "a2_fb": (0.50, 0.50), "a1_za": 1.32, "a2_zb": 1.02,
        "a3_fa": (0.46, 0.50), "a3_fb": (0.56, 0.48), "a3_za": 1.04, "a3_zb": 1.14,
        "a4_fa": (0.58, 0.76), "a4_fb": (0.44, 0.52), "a4_za": 1.48, "a4_zb": 1.24,
        "a5_fa": (0.50, 0.48), "a5_za": 1.04,
        "spot_cx": 0.52, "spot_cy": 0.54,
        "proof_pill": "4.4 ★ · 19,233 evening readers",
        "audio": {
            "music_file": "mk-22_piano_reflections.wav",
            "music_offset": 0.0,
            "cues": [
                {"file": "mk-1133_shutter_click.wav", "at": 0.16, "db": -17.0},
                {"file": "mk-1113_soft_click.wav", "at": 8.20, "db": -13.0, "duck": True},
                {"file": "mk-1101_book_paging.wav", "at": 15.2, "db": -14.0, "duck": True},
                {"file": "mk-1530_paper_slide.wav", "at": 21.0, "db": -14.5},
            ],
        },
        "beats": [
            {"t0": 0.25, "t1": 3.55, "text": "Why most desks feel exhausting after 9 PM.", "sub": "it's rarely the chair"},
            {"t0": 3.85, "t1": 7.90, "text": "One harsh ceiling tube flattens the whole room.", "sub": "glare on open pages, zero quiet margin"},
            {"t0": 8.60, "t1": 14.1, "text": "Switch off the ceiling—build one warm island.", "sub": "6W touch dimmer over deep-green vegan leather"},
            {"t0": 15.1, "t1": 20.1, "text": "Three gentle brightness grades built for late reading.", "sub": "muffled surface · zero screen reflection"},
        ],
    },
    {
        "filename": "story_02_noisy_wrist.mp4",
        "kicker": "ACT 02 · ANALOG TIME",
        "card_title": "Timex Classics Roman Dial Watch",
        "card_proof": "4.2 ★ (1,152 ratings) · Under ₹2,000 on Amazon India",
        "cta_line": "Wear time without the buzz — say WATCH for the shelf link.",
        "hero_photo": "assets/editorial/reels/timex_wrist_editorial.jpg",
        "reveal_photo": "assets/editorial/reels/timex_wrist_editorial.jpg",
        "detail_photo": "assets/objects/carry_watch_scene.jpg",
        "a1_fa": (0.50, 0.52), "a2_fb": (0.48, 0.50), "a1_za": 1.38, "a2_zb": 1.02,
        "a3_fa": (0.46, 0.50), "a3_fb": (0.52, 0.52), "a3_za": 1.06, "a3_zb": 1.18,
        "a4_fa": (0.46, 0.50), "a4_fb": (0.56, 0.50), "a4_za": 1.32, "a4_zb": 1.12,
        "a5_fa": (0.50, 0.50), "a5_za": 1.04,
        "spot_cx": 0.50, "spot_cy": 0.50,
        "proof_pill": "4.2 ★ · crisp Roman quartz dial",
        "audio": {
            "music_file": "mk-282_sweet_september_lofi.wav",
            "music_offset": 12.0,
            "cues": [
                {"file": "mk-1133_shutter_click.wav", "at": 0.16, "db": -17.0},
                {"file": "mk-1113_soft_click.wav", "at": 8.20, "db": -13.0, "duck": True},
                {"file": "mk-1104_page_turn.wav", "at": 15.0, "db": -14.5},
                {"file": "mk-1530_paper_slide.wav", "at": 21.0, "db": -14.5},
            ],
        },
        "beats": [
            {"t0": 0.25, "t1": 3.55, "text": "Every screen you own wants a turn on your wrist.", "sub": "alerts before your coffee even cools"},
            {"t0": 3.85, "t1": 7.90, "text": "Charging cables. Red dots. Another tiny screen.", "sub": "checking the hour becomes checking work"},
            {"t0": 8.60, "t1": 14.1, "text": "So we went back to two hands and twelve numerals.", "sub": "Timex Classics on a slim two-tone bracelet"},
            {"t0": 15.1, "t1": 20.1, "text": "Proportions that pair cleanly with linen cuffs.", "sub": "no battery anxiety · honest daily quartz"},
        ],
    },
    {
        "filename": "story_03_bitter_7am.mp4",
        "kicker": "ACT 03 · HOME CAFE",
        "card_title": "HASTHIP 1.2L Stovetop Gooseneck",
        "card_proof": "4.4 ★ (151 ratings) · Under ₹2,000 on Amazon India",
        "cta_line": "Save those 10 morning minutes — say BREW for the pour-over set.",
        "hero_photo": "assets/editorial/kettle/mood_1.jpg",
        "reveal_photo": "assets/editorial/kettle/mood_2.jpg",
        "detail_photo": "assets/editorial/kettle/mood_3.jpg",
        "a1_fa": (0.50, 0.44), "a2_fb": (0.50, 0.52), "a1_za": 1.32, "a2_zb": 1.02,
        "a3_fa": (0.48, 0.42), "a3_fb": (0.50, 0.48), "a3_za": 1.04, "a3_zb": 1.15,
        "a4_fa": (0.52, 0.52), "a4_fb": (0.46, 0.54), "a4_za": 1.14, "a4_zb": 1.02,
        "a5_fa": (0.50, 0.50), "a5_za": 1.03,
        "spot_cx": 0.46, "spot_cy": 0.52,
        "proof_pill": "4.4 ★ · 304 steel + lid gauge",
        "audio": {
            "music_file": "mk-443_serene_view.wav",
            "music_offset": 0.0,
            "cues": [
                {"file": "mk-1133_shutter_click.wav", "at": 0.16, "db": -17.0},
                {"file": "mk-1104_page_turn.wav", "at": 8.20, "db": -14.0},
                {"file": "mk-1318_water_pour_light.wav", "at": 14.8, "trim_start": 2.0, "trim_end": 7.0, "db": -11.5, "duck": True},
                {"file": "mk-1530_paper_slide.wav", "at": 21.0, "db": -14.5},
            ],
        },
        "beats": [
            {"t0": 0.25, "t1": 3.55, "text": "Your morning coffee tastes harsh for one 10-second reason.", "sub": "even with freshly roasted beans"},
            {"t0": 3.85, "t1": 7.90, "text": "Rolling-boil splashes scald half the sweetness out.", "sub": "wide spouts dump fast before grounds bloom"},
            {"t0": 8.60, "t1": 14.1, "text": "Watch the lid gauge settle—then pour a silver thread.", "sub": "HASTHIP 1.2L kettle with built-in thermometer"},
            {"t0": 15.1, "t1": 20.1, "text": "Steady gooseneck flow transforms 7 AM extraction.", "sub": "tier-ribbed 304 steel built for stovetops"},
        ],
    },
    {
        "filename": "story_04_the_table_swap.mp4",
        "kicker": "ACT 04 · TACTILE CARRY",
        "card_title": "ZOUK Handmade Woven Jute Wallet",
        "card_proof": "4.6 ★ (155 ratings) · Under ₹1,000 on Amazon India",
        "cta_line": "Upgrade what lands beside your coffee — say CARRY for the ZOUK link.",
        "hero_photo": "assets/editorial/zouk/mood_1.jpg",
        "reveal_photo": "assets/editorial/zouk/mood_2.jpg",
        "detail_photo": "assets/editorial/zouk/mood_1.jpg",
        "a1_fa": (0.46, 0.56), "a2_fb": (0.50, 0.52), "a1_za": 1.38, "a2_zb": 1.02,
        "a3_fa": (0.50, 0.56), "a3_fb": (0.50, 0.50), "a3_za": 1.02, "a3_zb": 1.12,
        "a4_fa": (0.44, 0.58), "a4_fb": (0.56, 0.54), "a4_za": 1.56, "a4_zb": 1.32,
        "a5_fa": (0.50, 0.52), "a5_za": 1.04,
        "spot_cx": 0.50, "spot_cy": 0.48,
        "proof_pill": "4.6 ★ · handwoven jute + vegan leather",
        "audio": {
            "music_file": "mk-135_sleepy_cat_lofi.wav",
            "music_offset": 0.0,
            "cues": [
                {"file": "mk-1133_shutter_click.wav", "at": 0.16, "db": -17.0},
                {"file": "mk-1530_paper_slide.wav", "at": 8.20, "db": -13.5, "duck": True},
                {"file": "mk-1104_page_turn.wav", "at": 15.0, "db": -14.0},
                {"file": "mk-1530_paper_slide.wav", "at": 21.0, "db": -14.5},
            ],
        },
        "beats": [
            {"t0": 0.25, "t1": 3.55, "text": "Notice what lands on the table when you sit for coffee.", "sub": "keys, sunglasses, and whatever holds your cards"},
            {"t0": 3.85, "t1": 7.90, "text": "Most wallets feel built to be hidden inside a pocket.", "sub": "cracked vinyl or anonymous black nylon"},
            {"t0": 8.60, "t1": 14.1, "text": "Raw woven jute belongs beside sunlit café linen.", "sub": "ZOUK indigo-coral jacquard + stitched terracotta trim"},
            {"t0": 15.1, "t1": 20.1, "text": "Sized cleanly for your phone, cards and brass keys.", "sub": "crafted hardware that stays neat on timber"},
        ],
    },
    {
        "filename": "story_05_ten_slow_minutes.mp4",
        "kicker": "ACT 05 · ANALOG CRAFT",
        "card_title": "Pilot Kaküno Matte Fountain Pen",
        "card_proof": "4.3 ★ (705 writers) · Under ₹1,000 on Amazon India",
        "cta_line": "Keep ten slow minutes off-screen — say ARCHIVE for the full shelf.",
        "hero_photo": "assets/editorial/kakuno/mood_1.jpg",
        "reveal_photo": "assets/editorial/kakuno/mood_2.jpg",
        "detail_photo": "assets/editorial/kakuno/mood_3.jpg",
        "a1_fa": (0.50, 0.56), "a2_fb": (0.50, 0.50), "a1_za": 1.36, "a2_zb": 1.02,
        "a3_fa": (0.48, 0.46), "a3_fb": (0.52, 0.50), "a3_za": 1.04, "a3_zb": 1.14,
        "a4_fa": (0.64, 0.56), "a4_fb": (0.66, 0.58), "a4_za": 1.48, "a4_zb": 1.60,
        "a5_fa": (0.50, 0.54), "a5_za": 1.03,
        "spot_cx": 0.48, "spot_cy": 0.54,
        "proof_pill": "4.3 ★ · Japanese steel fountain nib",
        "audio": {
            "music_file": "mk-127_valley_sunset.wav",
            "music_offset": 6.0,
            "cues": [
                {"file": "mk-1133_shutter_click.wav", "at": 0.16, "db": -17.0},
                {"file": "mk-1104_page_turn.wav", "at": 8.20, "db": -14.0},
                {"file": "mk-3194_writing_pencil.wav", "at": 15.0, "trim_start": 0.0, "trim_end": 1.85, "db": -11.5, "duck": True},
                {"file": "mk-1530_paper_slide.wav", "at": 21.0, "db": -14.5},
            ],
        },
        "beats": [
            {"t0": 0.25, "t1": 3.55, "text": "I used to open three apps before touching morning coffee.", "sub": "checking boxes before 8:15 AM"},
            {"t0": 3.85, "t1": 7.90, "text": "Everything felt urgent until paper replaced five tabs.", "sub": "one quiet notebook, one balanced pen"},
            {"t0": 8.60, "t1": 14.1, "text": "Not a precious gold status pen—just honest geometry.", "sub": "Pilot Kaküno six-sided grip never rolls off desks"},
            {"t0": 15.1, "t1": 20.1, "text": "A forgiving steel nib that glides on everyday sheets.", "sub": "paired with wooden Book Nooks on our analog shelf"},
        ],
    },
]


def main() -> None:
    print(f"Rendering {len(STORY_SPECS)} 25-second Narrative Story Ads into {OUT_STORY}...")
    for spec in STORY_SPECS:
        out = render_story_ad(spec)
        mb = out.stat().st_size / (1024 * 1024)
        print(f"Rendered {out.name} ({mb:.2f} MB)")


if __name__ == "__main__":
    main()
