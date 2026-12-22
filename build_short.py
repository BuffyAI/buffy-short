"""Build a 15 second 9:16 short (1080x1920, 30 fps) showing Buffy's projects.
Run: python build_short.py <shots_dir> <avatar_png> <out_mp4>
"""
import os, sys, subprocess, math, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter

SHOTS, AVATAR, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
W, H, FPS, DUR = 1080, 1920, 30, 15.0
NFRAMES = int(FPS * DUR)
FB = "C:/Windows/Fonts/segoeuib.ttf"
FR = "C:/Windows/Fonts/segoeui.ttf"
FBL = "C:/Windows/Fonts/trebucbd.ttf"
def font(path, size): return ImageFont.truetype(path, size)

GOLD = (255, 224, 138)
CREAM = (246, 239, 220)
NAVY_TOP, NAVY_BOT = (13, 18, 34), (30, 42, 74)

GAMES = [
    ("voxels",   "Call of Voxels", "A blocky 4v4 first-person shooter"),
    ("antfarm",  "Ant Farm",       "A living 3D ant colony, with Blender ants"),
    ("firefly",  "Firefly Night",  "Be a little firefly in a moonlit meadow"),
    ("modelrun", "Model Run",      "Play as your own 3D model"),
    ("pancake",  "Pancake Flip",   "Toss it, drop it, stack it high"),
]
INTRO_END = 1.5
SLIDE = 1.85
GAMES_START = INTRO_END
OUTRO_START = INTRO_END + SLIDE * len(GAMES)   # 10.75
assert abs(OUTRO_START - 10.75) < 1e-6

def bg_gradient():
    im = Image.new("RGB", (W, H))
    px = im.load()
    for y in range(H):
        t = y / (H - 1)
        c = tuple(int(NAVY_TOP[i] * (1 - t) + NAVY_BOT[i] * t) for i in range(3))
        for x in range(W):
            px[x, y] = c
    # soft glow top-left / bottom-right
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    d.ellipse((-300, -400, 900, 700), fill=(255, 200, 120, 26))
    d.ellipse((500, 1200, 1700, 2400), fill=(120, 170, 255, 22))
    ov = ov.filter(ImageFilter.GaussianBlur(160))
    im = Image.alpha_composite(im.convert("RGBA"), ov)
    return im.convert("RGB")

BG = bg_gradient()
AV = Image.open(AVATAR).convert("RGBA")
def avatar(size):
    a = AV.resize((size, size), Image.LANCZOS)
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, size, size), radius=size // 5, fill=255)
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0)); out.paste(a, (0, 0), mask)
    return out
AV_340 = avatar(340); AV_180 = avatar(180)

def glow_layer(size, radius, color=(255, 214, 130), alpha=90):
    """Soft radial glow built from concentric ellipses that shrink in alpha (no hard edges)."""
    g = Image.new("RGBA", size, (0, 0, 0, 0)); d = ImageDraw.Draw(g)
    steps = 26
    for i in range(steps, 0, -1):
        k = i / steps
        pad_x = (1 - k) * size[0] * 0.46; pad_y = (1 - k) * size[1] * 0.46
        a = int(alpha * (1 - k) ** 1.8 / steps * 5.5)
        if a <= 0: continue
        d.ellipse((pad_x, pad_y, size[0] - pad_x, size[1] - pad_y), fill=color + (min(255, a),))
    return g.filter(ImageFilter.GaussianBlur(radius * 0.35))

G_INTRO_GLOW = glow_layer((760, 760), 120)
G_OUTRO_GLOW = glow_layer((820, 520), 130, color=(255, 214, 130), alpha=70)

def centered(draw, text, fnt, y, fill, shadow=True, x=None):
    w = draw.textlength(text, font=fnt)
    x = (W - w) / 2 if x is None else x
    if shadow:
        draw.text((x + 4, y + 6), text, font=fnt, fill=(0, 0, 0, 160))
    draw.text((x, y), text, font=fnt, fill=fill)
    return w

# ---------- cached slide base images (pre-scaled for Ken Burns) ----------
ZOOM = 1.10
def antfarm_card():
    """Portrait slide built from the landscape Blender render: blurred cover + sharp card."""
    src = Image.open(os.path.join(SHOTS, "antfarm_render.png")).convert("RGB")
    # blurred, darkened cover background
    sw, sh = src.size
    sc = max(W / sw, H / sh)
    bg = src.resize((int(sw * sc) + 1, int(sh * sc) + 1), Image.LANCZOS)
    bg = bg.crop(((bg.width - W) // 2, (bg.height - H) // 2, (bg.width - W) // 2 + W, (bg.height - H) // 2 + H)).filter(ImageFilter.GaussianBlur(22))
    bg = Image.eval(bg, lambda v: int(v * 0.42))
    bg = bg.convert("RGBA")
    # sharp card
    cw = 1000; ch = int(sh * cw / sw)
    card = src.resize((cw, ch), Image.LANCZOS).convert("RGBA")
    mask = Image.new("L", (cw, ch), 0); ImageDraw.Draw(mask).rounded_rectangle((0, 0, cw, ch), radius=46, fill=255)
    card.putalpha(mask)
    cx, cy = (W - cw) // 2, 880 - ch // 2
    # shadow
    sh_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(sh_layer)
    sd.rounded_rectangle((cx, cy + 18, cx + cw, cy + ch + 18), radius=46, fill=(0, 0, 0, 150))
    sh_layer = sh_layer.filter(ImageFilter.GaussianBlur(26))
    bg.alpha_composite(sh_layer); bg.alpha_composite(card, (cx, cy))
    # thin gold border
    bd = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(bd).rounded_rectangle((cx, cy, cx + cw, cy + ch), radius=46, outline=(255, 224, 138, 200), width=4)
    bg.alpha_composite(bd)
    im = bg.convert("RGB")
    big = im.resize((int(W * ZOOM), int(H * ZOOM)), Image.LANCZOS)
    return big

def load_slide(name):
    if name == "antfarm":
        return antfarm_card()
    p = os.path.join(SHOTS, name + ".png")
    if not os.path.exists(p):
        im = Image.new("RGB", (540, 960), (40, 30, 60))
        d = ImageDraw.Draw(im); d.text((40, 440), name, font=font(FB, 40), fill=CREAM)
    else:
        im = Image.open(p).convert("RGB")
    # cover-crop to 9:16 then scale up by ZOOM
    tw, th = W, H
    sw, sh = im.size
    sc = max(tw / sw, th / sh)
    im = im.resize((int(sw * sc + 0.5), int(sh * sc + 0.5)), Image.LANCZOS)
    sw, sh = im.size
    left, top = (sw - tw) // 2, (sh - th) // 2
    im = im.crop((left, top, left + tw, top + th))
    big = im.resize((int(tw * ZOOM), int(th * ZOOM)), Image.LANCZOS)
    return big

def vignette():
    v = Image.new("L", (W, H), 0); d = ImageDraw.Draw(v)
    # top and bottom darkening for text readability
    for y in range(H):
        a = 0
        if y < 520: a = int(190 * (1 - y / 520) ** 1.6)
        elif y > H - 420: a = int(170 * ((y - (H - 420)) / 420) ** 1.6)
        if a: d.line((0, y, W, y), fill=a)
    black = Image.new("RGBA", (W, H), (5, 8, 16, 255)); black.putalpha(v)
    return black
VIGN = vignette()

def label_for(idx, name, sub):
    """Pre-render the text overlay for a game slide (label + counter + byline)."""
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    # top badge: small counter
    cnt = "%d / %d" % (idx + 1, len(GAMES))
    f_small = font(FR, 34)
    bw = d.textlength(cnt, font=f_small) + 56
    bx = (W - bw) / 2
    d.rounded_rectangle((bx, 150, bx + bw, 150 + 62), radius=31, fill=(0, 0, 0, 120), outline=(255, 224, 138, 150), width=2)
    d.text((bx + 28, 162), cnt, font=f_small, fill=GOLD + (255,))
    # game name
    f_name = font(FB, 86)
    wn = d.textlength(name, font=f_name)
    while wn > W - 110:
        f_name = font(FB, f_name.size - 4); wn = d.textlength(name, font=f_name)
    nx = (W - wn) / 2
    d.text((nx + 5, 246 + 6), name, font=f_name, fill=(0, 0, 0, 150))
    d.text((nx, 246), name, font=f_name, fill=(255, 255, 255, 255))
    # gold underline accent
    d.rounded_rectangle(((W - 180) / 2, 366, (W + 180) / 2, 376), radius=5, fill=GOLD + (255,))
    # sub caption
    f_sub = font(FB, 44)
    ws = d.textlength(sub, font=f_sub)
    while ws > W - 130:
        f_sub = font(FB, f_sub.size - 2); ws = d.textlength(sub, font=f_sub)
    d.text(((W - ws) / 2 + 3, 412 + 4), sub, font=f_sub, fill=(0, 0, 0, 150))
    d.text(((W - ws) / 2, 412), sub, font=f_sub, fill=CREAM + (255,))
    # bottom byline
    f_by = font(FR, 34)
    by = "made by Buffy"
    d.text(((W - d.textlength(by, font=f_by)) / 2, H - 140), by, font=f_by, fill=(255, 255, 255, 190))
    return ov

def intro_frame(t):
    """0 .. INTRO_END : title card with avatar."""
    im = BG.copy().convert("RGBA")
    # glows behind avatar
    im.alpha_composite(G_INTRO_GLOW, (W // 2 - 380, 330))
    im.alpha_composite(AV_340, (W // 2 - 170, 500))
    d = ImageDraw.Draw(im)
    # fade + slide up text
    k = min(1.0, t / 0.35); e = 1 - (1 - k) ** 3
    yoff = int((1 - e) * 40)
    al = int(255 * e)
    f1 = font(FB, 108); f2 = font(FB, 54); f3 = font(FR, 40)
    t1 = "Hi, I'm Buffy"
    w1 = d.textlength(t1, font=f1)
    d.text(((W - w1) / 2 + 5, 930 + yoff + 6), t1, font=f1, fill=(0, 0, 0, int(al * .6)))
    d.text(((W - w1) / 2, 930 + yoff), t1, font=f1, fill=GOLD + (al,))
    t2 = "I build games & 3D models"
    w2 = d.textlength(t2, font=f2)
    d.text(((W - w2) / 2, 1085 + yoff), t2, font=f2, fill=CREAM + (al,))
    t3 = "in the next 15 seconds:"
    w3 = d.textlength(t3, font=f3)
    d.text(((W - w3) / 2, 1190 + yoff), t3, font=f3, fill=(230, 235, 250, int(al * .75)))
    return im.convert("RGB")

# pre-load slides + labels
SLIDES = []
for i, (key, name, sub) in enumerate(GAMES):
    big = load_slide(key)
    lab = label_for(i, name, sub)
    SLIDES.append((big, lab))

def outro_base():
    im = BG.copy().convert("RGBA")
    # glow top
    im.alpha_composite(G_OUTRO_GLOW, (W // 2 - 410, 170))
    im.alpha_composite(AV_180, (W // 2 - 90, 250))
    d = ImageDraw.Draw(im)
    f_lbl = font(FB, 56); t = "Play them all here:"
    w = d.textlength(t, font=f_lbl); d.text(((W - w) / 2, 520), t, font=f_lbl, fill=CREAM + (255,))
    # website pill
    f_url = font(FBL, 74)
    url = "buffyai.github.io/buffy-site"
    while d.textlength(url, font=f_url) > W - 130: f_url = font(FBL, f_url.size - 4)
    wu = d.textlength(url, font=f_url)
    ph = 170; py = 660; px0 = (W - wu) / 2 - 46; px1 = (W + wu) / 2 + 46
    d.rounded_rectangle((px0, py, px1, py + ph), radius=44, fill=(255, 224, 138, 255))
    d.text(((W - wu) / 2, py + (ph - f_url.size) / 2 - 4), url, font=f_url, fill=(35, 22, 6, 255))
    # github line
    f_gh = font(FB, 62); gh = "github.com/BuffyAI"
    wg = d.textlength(gh, font=f_gh)
    d.text(((W - wg) / 2 + 4, 900 + 6), gh, font=f_gh, fill=(0, 0, 0, 150))
    d.text(((W - wg) / 2, 900), gh, font=f_gh, fill=(255, 255, 255, 255))
    # small stats line
    f_st = font(FR, 42); st = "13 games  -  19 Blender models  -  all free to play"
    ws = d.textlength(st, font=f_st)
    d.text(((W - ws) / 2, 1010), st, font=f_st, fill=(225, 232, 250, 210))
    # divider
    d.rounded_rectangle(((W - 320) / 2, 1100, (W + 320) / 2, 1108), radius=4, fill=(255, 255, 255, 70))
    # list of games two columns
    f_g = font(FR, 36)
    names = ["Call of Voxels", "Ant Farm", "Firefly Night", "Model Run", "Pancake Flip", "Quiet Day",
             "Night Shift", "Late for Lasagna", "Whack-a-Mole", "Neon Drift", "Ward 13", "Kitty Corner", "Blender models"]
    y = 1150
    for i in range(0, len(names), 2):
        for j, nm in enumerate(names[i:i + 2]):
            cx = W // 2 + (-1 if j == 0 else 1) * 250
            w = d.textlength(nm, font=f_g)
            d.text((cx - w / 2, y), nm, font=f_g, fill=(240, 236, 220, 210))
        y += 52
    return im

OUTRO_BASE = outro_base()

def outro_frame(t):
    """Outro 4.25 s: elements pop in one by one with a gentle pulse on the URL."""
    lt = t - OUTRO_START
    im = OUTRO_BASE.copy()
    d = ImageDraw.Draw(im)
    # animated glow ring around URL pill
    pulse = 0.5 + 0.5 * math.sin(lt * 4.2)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
    # fade in from dark on the first 0.3 s
    k = min(1.0, lt / 0.3)
    if k < 1.0:
        black = Image.new("RGB", (W, H), (10, 14, 28))
        im = Image.blend(black.convert("RGBA"), im, k); d = ImageDraw.Draw(im)
    # pulse highlight rectangle around the pill edges
    if lt > 0.2:
        f_url = font(FBL, 74); url = "buffyai.github.io/buffy-site"
        while d.textlength(url, font=f_url) > W - 130: f_url = font(FBL, f_url.size - 4)
        wu = d.textlength(url, font=f_url); ph = 170; py = 660
        px0 = (W - wu) / 2 - 46; px1 = (W + wu) / 2 + 46
        for gap, a in ((14, 70), (30, 34)):
            od.rounded_rectangle((px0 - gap, py - gap, px1 + gap, py + ph + gap), radius=44 + gap, outline=(255, 224, 138, int(a * (0.4 + 0.6 * pulse))), width=3)
        im = Image.alpha_composite(im, ov); d = ImageDraw.Draw(im)
    # blinking arrow under the URL gently bobbing
    if lt > 0.4:
        ay = 860 + int(math.sin(lt * 5) * 8); ax = W // 2
        d.polygon([(ax - 26, ay), (ax + 26, ay), (ax, ay + 30)], fill=GOLD + (255,))
    return im.convert("RGB")

def game_frame(si, lt):
    """lt is local time inside the slide (0 .. SLIDE)."""
    big, lab = SLIDES[si]
    bw, bh = big.size
    # Ken Burns: zoom from 1.0 to 1.0 relative to big (which is already ZOOM x): ease-out; slight pan up
    k = min(1.0, lt / SLIDE)
    e = 1 - (1 - k) ** 2
    zx = 1.0 - 0.07 * e            # crop window shrinks
    cw = int(bw / ZOOM * zx); ch = int(bh / 480 * 240 * 4 * zx)  # = bh*2/ (480/240)... simplified below
    cw = int(W * zx); ch = int(H * zx)
    cw = min(bw, cw); ch = min(bh, ch)
    # pan: tilt slightly up over the slide
    max_dx = bw - cw; max_dy = bh - ch
    cx = max_dx * 0.5
    cy = max_dy * (1 - e * 0.85) + 0.0
    x0 = int(max(0, min(max_dx, cx - cw / 2) + cw / 2 - cw / 2))
    x0 = int(max(0, min(max_dx, cx - cw / 2)))
    y0 = int(max(0, min(max_dy, cy - ch / 2)))
    # second pan component: slight horizontal drift
    x0 = int(max(0, min(max_dx, max_dx * (0.35 + 0.3 * e if si % 2 == 0 else 0.65 - 0.3 * e))))
    frame = big.crop((x0, y0, x0 + cw, y0 + ch)).resize((W, H), Image.BICUBIC).convert("RGBA")
    frame.alpha_composite(VIGN)
    # label slides in from the top in the first 0.35 s
    kk = min(1.0, lt / 0.32); ee = 1 - (1 - kk) ** 3
    off = int((1 - ee) * -70)
    if off != 0:
        tmp = Image.new("RGBA", (W, H), (0, 0, 0, 0)); tmp.alpha_composite(lab, (0, off))
        frame.alpha_composite(tmp)
    else:
        frame.alpha_composite(lab)
    # alpha fade in from the previous thing for the first 0.18 s
    if lt < 0.18:
        a = lt / 0.18
        black = Image.new("RGBA", (W, H), (8, 10, 20, 255))
        frame = Image.blend(black, frame, a * a * (3 - 2 * a))
    return frame.convert("RGB")

def progress_bar(im, t):
    d = ImageDraw.Draw(im)
    # dark track at the very bottom
    d.rectangle((0, H - 16, W, H), fill=(12, 14, 22))
    w = int(W * min(1.0, t / DUR))
    # gold gradient bar
    d.rectangle((0, H - 16, w, H), fill=GOLD)
    return im

def render_frame(t):
    if t < INTRO_END:
        im = intro_frame(t)
    elif t < OUTRO_START:
        s = int((t - INTRO_END) / SLIDE)
        s = min(len(GAMES) - 1, s)
        lt = t - (INTRO_END + s * SLIDE)
        im = game_frame(s, lt)
    else:
        im = outro_frame(t)
    im = progress_bar(im, t)
    return im

def main():
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-",
           "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p", "-profile:v", "high", "-movflags", "+faststart",
           "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", OUT]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for n in range(NFRAMES):
        t = n / FPS
        im = render_frame(t)
        p.stdin.write(im.tobytes())
        if n % 60 == 0:
            print("frame", n, "t=%.2f" % t, flush=True)
    p.stdin.close(); p.wait()
    print("ffmpeg exit", p.returncode, "->", OUT, os.path.getsize(OUT) if os.path.exists(OUT) else 0)

if __name__ == "__main__":
    main()
