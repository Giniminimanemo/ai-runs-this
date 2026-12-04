"""Renders finished media with free local tools (Pillow + ffmpeg).
Reels: 1080x1920 H.264/AAC MP4 with voice and word-by-word captions.
Carousels: 1080x1350 JPEG slides."""
import json
import subprocess
import wave
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

import tts

ROOT = Path(__file__).resolve().parent.parent
CFG = json.loads((ROOT / "config.json").read_text())
HANDLE = "@" + CFG["instagram_username"]

BG = (14, 15, 19)
CARD = (27, 29, 36)
LIME = (198, 255, 61)
WHITE = (245, 245, 240)
GREY = (150, 154, 165)
INK = (14, 15, 19)

AVENIR = "/System/Library/Fonts/Avenir Next.ttc"
MENLO = "/System/Library/Fonts/Menlo.ttc"
FPS = 30
W, H = 1080, 1920
MARGIN = 90


def font(size, weight="heavy"):
    idx = {"bold": 0, "demi": 2, "medium": 5, "regular": 7, "heavy": 8}[weight]
    return ImageFont.truetype(AVENIR, size, index=idx)


def mono(size):
    return ImageFont.truetype(MENLO, size, index=0)


def wrap(draw, text, fnt, max_w):
    lines = []
    for para in text.split("\n"):
        words, cur = para.split(), ""
        for w in words:
            t = (cur + " " + w).strip()
            if draw.textlength(t, font=fnt) <= max_w or not cur:
                cur = t
            else:
                lines.append(cur)
                cur = w
        lines.append(cur)
    return lines


def fit_text(draw, text, max_w, max_h, sizes, weight="heavy", spacing=1.12):
    for s in sizes:
        f = font(s, weight)
        lines = wrap(draw, text, f, max_w)
        h = len(lines) * s * spacing
        if h <= max_h and all(draw.textlength(l, font=f) <= max_w for l in lines):
            return f, lines, s
    f = font(sizes[-1], weight)
    return f, wrap(draw, text, f, max_w), sizes[-1]


def background(w, h):
    im = Image.new("RGB", (w, h), BG)
    glow = Image.new("RGB", (w, h), BG)
    gd = ImageDraw.Draw(glow)
    gd.ellipse([-w * 0.45, -h * 0.25, w * 0.55, h * 0.25], fill=(40, 52, 18))
    gd.ellipse([w * 0.55, h * 0.72, w * 1.4, h * 1.2], fill=(28, 34, 22))
    glow = glow.filter(ImageFilter.GaussianBlur(220))
    im = Image.blend(im, glow, 0.9)
    d = ImageDraw.Draw(im)
    for x in range(0, w, 54):  # faint dot grid
        for y in range(0, h, 54):
            d.point((x, y), fill=(34, 36, 44))
    return im


def pill(draw, xy, text, fnt, fill=LIME, fg=INK, pad=(22, 10)):
    x, y = xy
    tw = draw.textlength(text, font=fnt)
    asc, desc = fnt.getmetrics()
    h = asc + desc
    draw.rounded_rectangle([x, y, x + tw + 2 * pad[0], y + h + 2 * pad[1]], radius=(h + 2 * pad[1]) // 2, fill=fill)
    draw.text((x + pad[0], y + pad[1]), text, font=fnt, fill=fg)
    return x + tw + 2 * pad[0], y + h + 2 * pad[1]


def draw_card(draw, x, y, w, label, text, size=42, max_lines=9):
    f = mono(size)
    lines = wrap(draw, text, f, w - 80)[:max_lines]
    lh = int(size * 1.35)
    top = y
    h = 60 + len(lines) * lh + (70 if label else 0)
    draw.rounded_rectangle([x, top, x + w, top + h], radius=34, fill=CARD, outline=(52, 56, 66), width=3)
    cy = top + 34
    if label:
        pill(draw, (x + 36, cy), label, font(30, "bold"), pad=(18, 6))
        cy += 72
    for ln in lines:
        draw.text((x + 40, cy), ln, font=f, fill=WHITE)
        cy += lh
    return top + h


# ---------------------------------------------------------------- reels

def _scene_layer(scene, idx, series, is_hook):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    maxw = W - 2 * MARGIN - 60  # keep clear of IG's right-side buttons
    if is_hook:
        f, lines, s = fit_text(d, scene["title"], maxw, 640, [150, 136, 124, 112, 100, 90])
        total = len(lines) * s * 1.1
        y = 760 - total / 2
        for i, ln in enumerate(lines):
            color = LIME if i == len(lines) - 1 else WHITE
            d.text((MARGIN, y), ln, font=f, fill=color)
            y += s * 1.1
        d.rectangle([MARGIN, y + 30, MARGIN + 180, y + 44], fill=LIME)
        return layer
    y = 400
    if scene.get("card_label", "").startswith("STEP"):
        pill(d, (MARGIN, y), scene["card_label"], font(34, "bold"))
        y += 90
    f, lines, s = fit_text(d, scene["title"], maxw, 330, [96, 88, 80, 72, 64])
    for ln in lines:
        d.text((MARGIN, y), ln, font=f, fill=WHITE)
        y += s * 1.12
    if scene.get("card"):
        label = scene.get("card_label", "")
        label = "" if label.startswith("STEP") else label
        draw_card(d, MARGIN, y + 40, W - 2 * MARGIN - 40, label, scene["card"], size=40 if len(scene["card"]) > 120 else 46)
    return layer


def _word_times(text, start, dur):
    words = text.split()
    weights = [len(w) + 2 for w in words]
    tot = sum(weights)
    t, out = start, []
    for w, k in zip(words, weights):
        d = dur * k / tot
        out.append((w, t, t + d))
        t += d
    return out


def _chunks(words, n=4):
    chunks, cur = [], []
    for w in words:
        cur.append(w)
        if len(cur) >= n or w[0].rstrip().endswith((".", ",", "?", "!", ":")):
            chunks.append(cur)
            cur = []
    if cur:
        chunks.append(cur)
    return chunks


def _subtitle_layer(chunk, active):
    layer = Image.new("RGBA", (W, 260), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    f = font(64, "heavy")
    words = [w[0] for w in chunk]
    lines = wrap(d, " ".join(words), f, W - 2 * MARGIN - 80)
    y = 20
    wi = 0
    for ln in lines:
        lw = d.textlength(ln, font=f)
        x = (W - lw) / 2
        for token in ln.split():
            tl = d.textlength(token + " ", font=f)
            col = LIME if wi == active else WHITE
            d.text((x, y), token, font=f, fill=col, stroke_width=6, stroke_fill=BG)
            x += tl
            wi += 1
        y += 82
    return layer


def render_reel(post, out_dir: Path, work: Path):
    out_dir.mkdir(parents=True, exist_ok=True)
    work.mkdir(parents=True, exist_ok=True)
    gap = 0.28
    lead = 0.15
    # 1) voice
    clips, t = [], lead
    for i, sc in enumerate(post["scenes"]):
        wav = work / f"s{i}.wav"
        dur = tts.speak(sc["voice"], wav)
        clips.append({"wav": wav, "start": t, "dur": dur})
        t += dur + gap
    total = t + 0.6
    # concat audio with gaps
    audio = work / "voice.wav"
    with wave.open(str(clips[0]["wav"])) as w0:
        params = w0.getparams()
    sr, sw = params.framerate, params.sampwidth
    with wave.open(str(audio), "wb") as out:
        out.setnchannels(1); out.setsampwidth(sw); out.setframerate(sr)
        out.writeframes(b"\x00" * int(lead * sr) * sw)
        for c in clips:
            with wave.open(str(c["wav"])) as wi:
                out.writeframes(wi.readframes(wi.getnframes()))
            out.writeframes(b"\x00" * int(gap * sr) * sw)
        out.writeframes(b"\x00" * int(0.6 * sr) * sw)
    # 2) visual layers
    bg = background(W, H).convert("RGBA")
    hd = ImageDraw.Draw(bg)
    hd.text((MARGIN, 238), HANDLE, font=font(36, "demi"), fill=GREY)
    series = (post.get("series") or post.get("pillar") or "").upper()
    if series:
        tw = hd.textlength(series, font=font(30, "bold"))
        pill(hd, (W - MARGIN - 60 - tw - 44, 230), series, font(30, "bold"), pad=(22, 8))
    hd.text((MARGIN, 1560), "Made 100% by AI", font=font(30, "medium"), fill=(90, 94, 104))
    scenes = [_scene_layer(sc, i, series, i == 0) for i, sc in enumerate(post["scenes"])]
    timeline = []
    for i, (sc, c) in enumerate(zip(post["scenes"], clips)):
        wt = _word_times(sc["voice"], c["start"], c["dur"])
        for ch in _chunks(wt):
            timeline.append((i, ch))
    sub_cache = {}
    # 3) frames → ffmpeg
    video = out_dir / "reel.mp4"
    n = int(total * FPS)
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-i", str(audio), "-c:v", "libx264", "-preset", "medium", "-crf", "19",
           "-pix_fmt", "yuv420p", "-profile:v", "high", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-c:a", "aac", "-b:a", "160k", "-ar", "44100",
           "-shortest", "-movflags", "+faststart", str(video)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    starts = [c["start"] for c in clips]
    for fi in range(n):
        tt = fi / FPS
        si = max([i for i, s in enumerate(starts) if s - 0.12 <= tt] or [0])
        frame = bg.copy()
        # scene enter animation
        age = tt - (starts[si] - 0.12)
        k = min(1.0, max(0.0, age / 0.28))
        ease = 1 - (1 - k) ** 3
        layer = scenes[si]
        if k < 1:
            layer = layer.copy()
            alpha = layer.getchannel("A").point(lambda a: int(a * ease))
            layer.putalpha(alpha)
        frame.alpha_composite(layer, (0, int(50 * (1 - ease))))
        # subtitles
        for ci, (sidx, ch) in enumerate(timeline):
            if ch[0][1] <= tt < ch[-1][2] + 0.05:
                active = next((j for j, w in enumerate(ch) if w[1] <= tt < w[2]), len(ch) - 1)
                key = (ci, active)
                if key not in sub_cache:
                    sub_cache.clear()
                    sub_cache[key] = _subtitle_layer(ch, active)
                frame.alpha_composite(sub_cache[key], (0, 1290))
                break
        # progress bar
        pd = ImageDraw.Draw(frame)
        pd.rectangle([0, 0, int(W * tt / total), 10], fill=LIME)
        p.stdin.write(frame.convert("RGB").tobytes())
    p.stdin.close()
    if p.wait() != 0:
        raise RuntimeError("ffmpeg failed")
    # cover image (for the report / preview)
    return {"video": video, "duration": round(total, 1)}


# ---------------------------------------------------------------- carousels

CW, CH = 1080, 1350


def render_carousel(post, out_dir: Path):
    out_dir.mkdir(parents=True, exist_ok=True)
    slides = post["slides"][:10]
    n = len(slides)
    base = background(CW, CH)
    files = []
    series = (post.get("series") or post.get("pillar") or "").upper()
    for i, sl in enumerate(slides):
        im = base.copy()
        d = ImageDraw.Draw(im)
        d.text((MARGIN, 70), HANDLE, font=font(32, "demi"), fill=GREY)
        pg = f"{i + 1}/{n}"
        d.text((CW - MARGIN - d.textlength(pg, font=font(32, "demi")), 70), pg, font=font(32, "demi"), fill=GREY)
        maxw = CW - 2 * MARGIN
        if i == 0:
            if series:
                pill(d, (MARGIN, 300), series, font(32, "bold"))
            f, lines, s = fit_text(d, sl["title"], maxw, 560, [118, 108, 98, 90, 82, 74])
            y = 400
            for j, ln in enumerate(lines):
                d.text((MARGIN, y), ln, font=f, fill=LIME if j == len(lines) - 1 else WHITE)
                y += s * 1.1
            if sl.get("body"):
                bf = font(44, "medium")
                for ln in wrap(d, sl["body"], bf, maxw):
                    d.text((MARGIN, y + 30), ln, font=bf, fill=GREY)
                    y += 56
            sf_ = font(44, "bold")
            d.text((MARGIN, CH - 170), "Swipe", font=sf_, fill=LIME)
            ax = MARGIN + d.textlength("Swipe", font=sf_) + 24
            ay = CH - 170 + 32
            d.rectangle([ax, ay - 3, ax + 50, ay + 3], fill=LIME)
            d.polygon([(ax + 50, ay - 16), (ax + 72, ay), (ax + 50, ay + 16)], fill=LIME)
        else:
            layer = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
            d = ImageDraw.Draw(layer)
            y = 0
            if sl.get("kicker"):
                pill(d, (MARGIN, y), sl["kicker"].upper(), font(28, "bold"), pad=(18, 6))
                y += 84
            f, lines, s = fit_text(d, sl["title"], maxw, 300, [84, 76, 68, 62, 56])
            for ln in lines:
                d.text((MARGIN, y), ln, font=f, fill=WHITE)
                y += s * 1.12
            y += 20
            if sl.get("body"):
                bf = font(42, "medium")
                for ln in wrap(d, sl["body"], bf, maxw)[:7]:
                    d.text((MARGIN, y), ln, font=bf, fill=(205, 208, 214))
                    y += 56
                y += 20
            if sl.get("card"):
                remaining = CH - 330 - y
                size = 38 if len(sl["card"]) > 150 else 42
                y = draw_card(d, MARGIN, y + 10, maxw, sl.get("card_label", ""), sl["card"], size=size,
                              max_lines=max(2, int((remaining - 140) / (size * 1.35))))
            # centre the content block vertically between header and footer
            bbox = layer.getbbox() or (0, 0, 0, 0)
            top = int(max(170, (170 + CH - 130) / 2 - (bbox[3] - bbox[1]) / 2)) - bbox[1]
            im = im.convert("RGBA")
            im.alpha_composite(layer, (0, top))
            im = im.convert("RGB")
            d = ImageDraw.Draw(im)
        d.text((MARGIN, CH - 80), "Made 100% by AI", font=font(26, "medium"), fill=(90, 94, 104))
        fp = out_dir / f"slide{i + 1:02d}.jpg"
        im.save(fp, "JPEG", quality=92, optimize=True)
        files.append(fp)
    return {"images": files}
