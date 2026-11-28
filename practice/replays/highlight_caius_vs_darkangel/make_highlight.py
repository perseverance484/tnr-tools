# War highlight GIF: Caius vs DarkAngel (Hyorin vs Tsukimori), battle hPk5YH6TrO3YpJ98osp-A, 2026-11-28 20:24-20:25 UTC.
# Needs only Python 3 + Pillow. Numbers are the game's logged numbers; HP is the running total of logged damage and heals.
import os, re, sys, math, glob
from PIL import Image, ImageDraw, ImageFont, ImageSequence, ImageChops, ImageFilter, ImageEnhance

if len(sys.argv) > 1 and sys.argv[1] == "--vs":
    # --vs DEST FILE...: sort the attached Vs art into DEST as vs_backdrop.png, frame_blue.png, frame_red.png.
    # A card frame is 2:3 with green corners (blue or red border); the backdrop is 2:3 without green. Newest file wins.
    import shutil
    dest, found = sys.argv[2], {}
    for f in sorted(sys.argv[3:], key=lambda f: os.path.getmtime(f)):
        try: im = Image.open(f); im.seek(0); im = im.convert("RGB")
        except Exception: continue
        w, h = im.size
        if w < 400 or abs(h / w - 1.5) > .03: continue
        corners = [im.getpixel(c) for c in ((2, 2), (w - 3, 2), (2, h - 3), (w - 3, h - 3))]
        if all(g > 180 and r < 110 and b < 110 for r, g, b in corners):
            px = [im.getpixel((x, y)) for x in range(int(w * .02), int(w * .07)) for y in range(int(h * .3), int(h * .7), 7)]
            px = [q for q in px if not (q[1] > 180 and q[0] < 110 and q[2] < 110)]
            role = "frame_blue" if sum(q[2] for q in px) > sum(q[0] for q in px) else "frame_red"
        else: role = "vs_backdrop"
        found[role] = f
    os.makedirs(dest, exist_ok=True)
    for role in ("vs_backdrop", "frame_blue", "frame_red"):
        if role in found: shutil.copy(found[role], os.path.join(dest, role + os.path.splitext(found[role])[1].lower()))
        print(role + ":", found.get(role, "NOT FOUND"))
    sys.exit(0)
ROOT = sys.argv[1] if len(sys.argv) > 1 else "practice/images"
OUT = sys.argv[2] if len(sys.argv) > 2 else "highlight_caius_vs_darkangel.gif"
LIMIT = 7.8 * 1024 * 1024

# ---------------------------------------------------------------- data (from the battle log)
BLUE, RED, GOLD, INK, MUTE = (79, 172, 255), (255, 84, 84), (231, 195, 90), (236, 238, 243), (154, 160, 176)
A = dict(name="Caius", level=83, village="Hyorin", bloodline="Vaporia", rank="A", maxhp=4200, col=BLUE, art="Caius")
B = dict(name="DarkAngel", level=84, village="Tsukimori", bloodline="Blue Blade Eyes", rank="S", maxhp=4250, col=RED, art="DarkAngel")
START = (4200.0, 2950.41)   # DarkAngel came in hurt from their fight 5 minutes earlier: the log's hits on them add up to 2950.41
# each play: section, round, actor, action, icon, hp before (Caius, DarkAngel), hp after, logged lines, fx list (sheet, frames, on)
PLAYS = [
 ("BEST PLAY", 1, "Caius", "Surfing Strike", "surfing_strike", (4200.00, 2950.41), (4143.00, 2234.15),
  ["Caius damage taken [all damage] is decreased by up to 30% for the next 2 rounds", "DarkAngel takes 716.26 damage", "Caius takes 57.00 reflect damage"],
  [("fanfx2_wind_spell_large_blue", 31, "target"), ("fx2_bubble_large_blue_appear", 9, "self"), ("fx2_bubble_large_blue_loop", 7, "self-loop")]),
 ("THE FINISH", 2, "Caius", "Azure Dragon Palm", "azure_dragon_palm", (3484.06, 2234.15), (3432.06, 1582.45),
  ["Caius will heal for the next 2 rounds", "DarkAngel takes 651.70 damage", "Caius takes 52.00 reflect damage"],
  [("fx3_splatter_small_blue", 10, "target")]),
 (None, 2, "Caius", "Bloodthorn Kunai", "bloodthorn_kunai", (3432.06, 1582.45), (3399.06, 1160.35),
  ["DarkAngel will take 63.00 wound damage for the next 2 rounds", "DarkAngel takes 422.10 damage", "Caius takes 33.00 reflect damage"],
  [("fx2_slash_large_red", 9, "target"), ("fanfx2_absorb_small_red", 31, "target-loop")]),
 (None, 2, "DarkAngel", "Blade Resonance", "blade_resonance", (3399.06, 1160.35), (2897.30, 1160.35),
  ["Caius damage taken [Earth, Ice, None, Water, Wind damage] is increased by up to 34.6% for the next 2 rounds", "Caius takes 501.76 damage"],
  [("fx2_slash_small_white", 9, "target")]),
 (None, 2, "DarkAngel", "Arctic Frost", "arctic_frost", (2897.30, 1160.35), (2897.30, 1160.35),
  ["DarkAngel damage given [Earth, Ice, None, Water, Wind damage] is increased by up to 33.8% for the next 2 rounds",
   "Caius damage taken [all damage] is increased by up to 33.8% for the next 2 rounds", "DarkAngel will steal 38.8% damage as health for the next 2 rounds"],
  [("scifx1_zap_B_small_blue", 8, "self")]),
 (None, 3, "Caius", "Scorch Break", "scorch_break", (2897.30, 1160.35), (3055.30, 0.00),
  ["Caius will reflect 40% damage for the next 2 rounds", "DarkAngel takes 1160.35 damage", "Caius takes 92.00 reflect damage", "Caius heals 250 HP"],
  [("fx2_fire_burst_large_orange", 16, "target"), ("fx2_bubble_large_orange_appear", 9, "self"), ("fx2_bubble_large_orange_loop", 7, "self-loop")]),
]

# ---------------------------------------------------------------- files
FILES = {}
for p in glob.glob(os.path.join(ROOT, "**", "*"), recursive=True):
    if os.path.isfile(p):
        st = os.path.splitext(os.path.basename(p))[0]
        if st not in FILES or "caius_vs_darkangel" in p: FILES[st] = p
missing = [s for s in ["Caius", "DarkAngel"] + [p[4] for p in PLAYS] + [f[0] for p in PLAYS for f in p[8]] if s not in FILES]
print("art found:", len(FILES), "| missing:", ", ".join(missing) or "none")
VS_ART = [s for s in ("vs_backdrop", "frame_blue", "frame_red") if s in FILES]
print("painted Vs art:", "using " + ", ".join(FILES[s] for s in VS_ART) if len(VS_ART) == 3 else "not all found (" + (", ".join(VS_ART) or "none") + "), using the drawn Vs intro")

FONTS = [f for f in glob.glob("/usr/share/fonts/**/*.ttf", recursive=True) + glob.glob("/usr/share/fonts/**/*.otf", recursive=True)]
def pick_font(words):
    for w in words:
        for f in FONTS:
            if w.lower() in os.path.basename(f).lower(): return f
    return FONTS[0] if FONTS else None
FB = pick_font(["Inter-BlackItalic", "DejaVuSans-BoldOblique", "LiberationSans-BoldItalic", "Bold"])
FR = pick_font(["Inter-Bold", "DejaVuSans-Bold", "LiberationSans-Bold", "Bold"])
FN = pick_font(["Inter-Regular", "DejaVuSans.ttf", "LiberationSans-Regular", "Regular"])
_fc = {}
def font(kind, s):
    k = (kind, int(s))
    if k not in _fc:
        path = {"black": FB, "bold": FR, "reg": FN}[kind]
        _fc[k] = ImageFont.truetype(path, int(s)) if path else ImageFont.load_default(size=int(s))
    return _fc[k]

def load_still(stem, size):
    p = FILES.get(stem)
    if p:
        im = Image.open(p); im.seek(0); im = im.convert("RGBA")
        s = min(im.size); im = im.crop(((im.width - s) // 2, (im.height - s) // 2, (im.width - s) // 2 + s, (im.height - s) // 2 + s))
        return im.resize((size, size), Image.LANCZOS)
    im = Image.new("RGBA", (size, size), (20, 24, 33, 255)); d = ImageDraw.Draw(im)
    d.text((size / 2, size / 2), stem[:1].upper(), font=font("black", size * .45), fill=GOLD, anchor="mm"); return im

def load_sheet(stem, n):
    p = FILES.get(stem)
    if not p: return []
    im = Image.open(p)
    if getattr(im, "n_frames", 1) > 1: return [f.convert("RGBA") for f in ImageSequence.Iterator(im)]
    im = im.convert("RGBA"); w, h = im.size
    if h >= w:  # vertical strip
        k = n if h % n == 0 else max(1, round(h / w)); fh = h // k
        return [im.crop((0, i * fh, w, (i + 1) * fh)) for i in range(k)]
    k = n if w % n == 0 else max(1, round(w / h)); fw = w // k
    return [im.crop((i * fw, 0, (i + 1) * fw, h)) for i in range(k)]

# ---------------------------------------------------------------- drawing
W, H, FPS = 480, 640, 12
def ease(t): t = max(0, min(1, t)); return 1 - (1 - t) ** 3
def bg(tint=None):
    im = Image.new("RGB", (W, H), (13, 15, 20)); d = ImageDraw.Draw(im)
    for y in range(0, H, 4):
        k = y / H; d.rectangle([0, y, W, y + 4], fill=(int(16 + 10 * k), int(18 + 8 * k), int(26 + 14 * k)))
    if tint:  # diagonal blue / red wash
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
        od.polygon([(0, 0), (W * .62, 0), (W * .38, H), (0, H)], fill=BLUE + (46,))
        od.polygon([(W * .62, 0), (W, 0), (W, H), (W * .38, H)], fill=RED + (46,))
        od.line([(W * .62, 0), (W * .38, H)], fill=(255, 240, 210, 200), width=3)
        im = Image.alpha_composite(im.convert("RGBA"), ov).convert("RGB")
    return im
def shadow_text(d, xy, s, f, fill, anchor="la", sh=2):
    d.text((xy[0] + sh, xy[1] + sh), s, font=f, fill=(0, 0, 0), anchor=anchor); d.text(xy, s, font=f, fill=fill, anchor=anchor)
def fit(d, s, kind, size, maxw):
    while size > 10 and d.textlength(s, font=font(kind, size)) > maxw: size -= 1
    return font(kind, size)
AV = {}
def avatar(who, size):
    k = (who["art"], size)
    if k not in AV: AV[k] = load_still(who["art"], size)
    return AV[k]

def card(im, who, x, y, cw, alpha=1.0):
    d = ImageDraw.Draw(im); col = who["col"]; ch = int(cw * 1.42)
    d.rounded_rectangle([x - 4, y - 4, x + cw + 4, y + ch + 4], 10, fill=(0, 0, 0))
    d.rounded_rectangle([x - 2, y - 2, x + cw + 2, y + ch + 2], 9, fill=col)
    d.rounded_rectangle([x, y, x + cw, y + ch], 8, fill=(18, 20, 27))
    s = cw - 16; im.paste(avatar(who, s), (x + 8, y + 8), avatar(who, s))
    if alpha > 0:
        ty = y + s + 16; cx = x + cw / 2
        shadow_text(d, (cx, ty), who["name"].upper(), fit(d, who["name"].upper(), "black", 30, cw - 12), (255, 255, 255), "ma")
        shadow_text(d, (cx, ty + 36), f"Level {who['level']} · {who['village']}", fit(d, "Level 00 · Tsukimori", "bold", 15, cw - 12), (225, 228, 236), "ma", 1)
        f = fit(d, who["bloodline"], "bold", 14, cw - 50); rw = d.textlength(who["rank"], font=font("black", f.size)) + 12
        tw = rw + 6 + d.textlength(who["bloodline"], font=f); bx = cx - tw / 2; by = ty + 60
        d.rounded_rectangle([bx, by, bx + rw, by + f.size + 8], 4, fill=col)
        d.text((bx + 6, by + 3), who["rank"], font=font("black", f.size), fill=(13, 15, 20))
        d.text((bx + rw + 6, by + 3), who["bloodline"], font=f, fill=col)

def vs_frame(t):
    im = bg(True); d = ImageDraw.Draw(im)
    hd = ease((t - .1) / .3)
    shadow_text(d, (W / 2, 26 - (1 - hd) * 10), "WAR HIGHLIGHT", font("black", 30), GOLD, "ma")
    f = font("bold", 16); s = ["HYORIN", "  VS  ", "TSUKIMORI"]; tw = sum(d.textlength(x, font=f) for x in s); x = W / 2 - tw / 2
    for txt, c in zip(s, [BLUE, INK, RED]): shadow_text(d, (x, 66), txt, f, c, sh=1); x += d.textlength(txt, font=f)
    shake = (int(5 * math.sin(t * 60)), int(4 * math.cos(t * 50))) if .62 < t < .8 else (0, 0)
    cw = 210
    for i, who in enumerate((A, B)):
        p = ease((t - i * .07) / .35); off = int((1 - p) * (cw + 40)) * (-1 if i == 0 else 1)
        x = (12 if i == 0 else W - 12 - cw) + off + shake[0]; y = (104 if i == 0 else 322) + shake[1]
        card(im, who, x, y, cw, ease((t - .55) / .3))
    v = (t - .38) / .3
    if v > 0:
        sc = 2.6 - 1.6 * ease(v / .6) if v < .6 else 1.0
        f = font("black", int(96 * sc)); d = ImageDraw.Draw(im)
        d.text((W / 2 + 5 + shake[0], 262 + 6 + shake[1]), "VS", font=f, fill=(0, 0, 0), anchor="mm")
        d.text((W / 2 + shake[0], 262 + shake[1]), "VS", font=f, fill=(255, 255, 255), anchor="mm", stroke_width=4, stroke_fill=(0, 0, 0))
    return im

# ---------------------------------------------------------------- painted Vs intro (used when vs_backdrop, frame_blue and frame_red are all found)
WIN_REL = (91 / 1024, 153 / 1536, 931 / 1024, 988 / 1536)       # portrait window in the card frame
PLATE_REL = (78 / 1024, 1092 / 1536, 946 / 1024, 1398 / 1536)    # nameplate panel
_art = {}
def key_green(im):
    im = im.convert("RGB"); r, g, b = im.split(); m = ImageChops.lighter(r, b)
    a = ImageChops.subtract(g, m).point(lambda v: 255 if v <= 30 else 0 if v >= 140 else int(255 * (1 - (v - 30) / 110)))
    out = Image.merge("RGB", (r, ImageChops.darker(g, m), b)).convert("RGBA"); out.putalpha(a); return out
def runs(vals):  # transparent runs (start, end) along a line
    out, st = [], None
    for i, v in enumerate(vals + [255]):
        if v < 128 and st is None: st = i
        if v >= 128 and st is not None: out.append((st, i)); st = None
    return out
def frame_art(name):
    if name not in _art:
        fr = key_green(Image.open(FILES[name])); w, h = fr.size; al = fr.split()[3]
        win = [int(WIN_REL[0] * w), int(WIN_REL[1] * h), int(WIN_REL[2] * w), int(WIN_REL[3] * h)]
        rx = [r_ for r_ in runs([al.getpixel((x, int(h * .35))) for x in range(w)]) if r_[0] > 0 and r_[1] < w]
        ry = [r_ for r_ in runs([al.getpixel((w // 2, y)) for y in range(h)]) if r_[0] > 0 and r_[1] < h]
        if rx and ry:
            bx, by = max(rx, key=lambda r_: r_[1] - r_[0]), max(ry, key=lambda r_: r_[1] - r_[0])
            if bx[1] - bx[0] > w * .5 and by[1] - by[0] > h * .3: win = [bx[0], by[0], bx[1], by[1]]
        _art[name] = (fr, win)
    return _art[name]
def glow_of(im, rad, col, strength):
    a = im.split()[3].filter(ImageFilter.GaussianBlur(rad))
    g = Image.new("RGBA", im.size, col + (0,)); g.putalpha(a.point(lambda v: int(min(255, v * strength)))); return g
def back(t): t = max(0, min(1, t)); s = 1.7; return 1 + (s + 1) * (t - 1) ** 3 + s * (t - 1) ** 2
_cards = {}
def art_card(who, cw, text_a):
    fr, win = frame_art("frame_blue" if who is A else "frame_red"); k = cw / fr.width; ch = int(fr.height * k)
    key = (who["name"], cw)
    if key not in _cards:
        base = Image.new("RGBA", (cw, ch), (0, 0, 0, 0)); x0, y0, x1, y1 = [int(v * k) for v in win]
        s = max(x1 - x0, y1 - y0) + 2; av = avatar(who, s).convert("RGBA")
        base.paste(av, (x0 + (x1 - x0 - s) // 2, y0 + (y1 - y0 - s) // 2))
        vg = Image.new("L", (cw, ch), 0); ImageDraw.Draw(vg).rectangle([x0, y0, x1, y1], outline=150, width=max(2, int(30 * k)))
        base.paste((0, 0, 0, 255), (0, 0), vg.filter(ImageFilter.GaussianBlur(max(1, 30 * k))))
        base.alpha_composite(fr.resize((cw, ch), Image.LANCZOS)); _cards[key] = base
    out = _cards[key].copy()
    if text_a > 0:
        px0, py0, px1, py1 = [v * s_ for v, s_ in zip(PLATE_REL, (cw, ch, cw, ch))]; pw = px1 - px0; cx = (px0 + px1) / 2
        tl = Image.new("RGBA", (cw, ch), (0, 0, 0, 0)); d = ImageDraw.Draw(tl); al = int(255 * text_a); col = who["col"]
        ph = py1 - py0; nm = who["name"].upper(); fn = fit(d, nm, "black", max(12, ph * .34), pw - 24); y = py0 + ph * .12
        d.text((cx + 2, y + 3), nm, font=fn, fill=(0, 0, 0, al), anchor="ma"); d.text((cx, y), nm, font=fn, fill=(255, 255, 255, al), anchor="ma")
        y += fn.size * 1.22; sub = f"Level {who['level']} · {who['village']}"; fs = fit(d, sub, "bold", max(10, ph * .17), pw - 24)
        d.text((cx, y), sub, font=fs, fill=(225, 228, 236, int(al * .92)), anchor="ma"); y += fs.size * 1.6
        fb = fit(d, who["bloodline"], "bold", max(10, ph * .16), pw - 60); fk = font("black", fb.size)
        rw = d.textlength(who["rank"], font=fk) + 14; tw = rw + 7 + d.textlength(who["bloodline"], font=fb); bx = cx - tw / 2
        d.rounded_rectangle([bx, y - 2, bx + rw, y + fb.size + 6], 4, fill=col + (al,))
        d.text((bx + 7, y), who["rank"], font=fk, fill=(13, 15, 20, al))
        d.text((bx + rw + 7, y), who["bloodline"], font=fb, fill=col + (al,), stroke_width=1, stroke_fill=(0, 0, 0, al))
        out.alpha_composite(tl)
    return out
def vs_art_frame(t):
    flash = max(0, 1 - abs(t - .62) / .16) * .5 if t > .46 else 0
    bgi = Image.open(FILES["vs_backdrop"]).convert("RGB") if "bgi" not in _art else _art["bgi"]; _art["bgi"] = bgi
    z = 1.0 + .035 * min(1, t / 2.6); sc = max(W / bgi.width, H / bgi.height) * z
    im = bgi.resize((int(bgi.width * sc) + 1, int(bgi.height * sc) + 1), Image.LANCZOS)
    x0, y0 = (im.width - W) // 2, (im.height - H) // 2
    im = ImageEnhance.Brightness(im.crop((x0, y0, x0 + W, y0 + H))).enhance(.62 + .55 * flash).convert("RGBA")
    shake = (0, 0)
    if .62 < t < .82:
        q = (t - .62) / .2; amp = (1 - q) * 6; shake = (int(amp * math.sin(q * 40)), int(amp * .7 * math.cos(q * 33)))
    cw = int(W * .49); ch = int(cw * 1.5); gap = W - 2 * cw; top = int(H * .15); cy = (top + H - 30) / 2
    stag = int(min(215, max(0, (H - 30 - top - ch) / 2))); ta = ease((t - .55) / .3)
    for i, who in enumerate((A, B)):
        c = art_card(who, cw, ta); p = back((t - (0 if i == 0 else .07)) / .42)
        x = (gap // 3 if i == 0 else W - cw - gap // 3) + int((-1 if i == 0 else 1) * (1 - p) * (cw + 60))
        y = int(cy - ch / 2 + (-stag if i == 0 else stag))
        c = c.rotate((-2.2 if i == 0 else 2.2) * min(1, p), resample=Image.BICUBIC, expand=True)
        P = 50; cp = Image.new("RGBA", (c.width + 2 * P, c.height + 2 * P), (0, 0, 0, 0)); cp.paste(c, (P, P)); c = cp
        pos = (x - (c.width - cw) // 2 + shake[0], y - (c.height - ch) // 2 + shake[1])
        im.alpha_composite(glow_of(c, 26, who["col"], .55), pos)
        im.alpha_composite(glow_of(c, 14, (0, 0, 0), .9), (pos[0] + 6, pos[1] + 10)); im.alpha_composite(c, pos)
    hd = ease((t - .15) / .35)
    if hd > 0:
        tl = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(tl); al = int(255 * hd); y1 = int(H * .045) - int((1 - hd) * 14)
        d.text((W / 2 + 2, y1 + 3), "WAR HIGHLIGHT", font=font("black", 30), fill=(0, 0, 0, al), anchor="ma")
        d.text((W / 2, y1), "WAR HIGHLIGHT", font=font("black", 30), fill=GOLD + (al,), anchor="ma")
        f2 = font("bold", 20); parts = [("HYORIN", BLUE), ("  VS  ", (235, 235, 240)), ("TSUKIMORI", RED)]
        x2 = W / 2 - sum(d.textlength(p_, font=f2) for p_, _ in parts) / 2; y2 = y1 + 42
        for txt, col in parts:
            d.text((x2 + 2, y2 + 2), txt, font=f2, fill=(0, 0, 0, al)); d.text((x2, y2), txt, font=f2, fill=col + (al,)); x2 += d.textlength(txt, font=f2)
        im.alpha_composite(tl)
    slam = (t - .38) / .34
    if slam > 0:
        sc = 3 - 2.1 * ease(slam / .6) if slam < .6 else .9 + .1 * ease((slam - .6) / .4); al = int(255 * min(1, slam / .5))
        f = font("black", int(W * .25)); tw = int(f.getlength("VS")) + 80; th = int(f.size * 1.35)
        tl = Image.new("RGBA", (tw, th), (0, 0, 0, 0)); ImageDraw.Draw(tl).text((40, 10), "VS", font=f, fill=(255, 255, 255, al), stroke_width=5, stroke_fill=(0, 0, 0, al))
        sh = Image.new("RGBA", tl.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).text((48, 20), "VS", font=f, fill=(0, 0, 0, int(al * .8)))
        L = Image.new("RGBA", tl.size, (0, 0, 0, 0)); L.alpha_composite(glow_of(tl, 16, (255, 236, 190), 1.6)); L.alpha_composite(sh); L.alpha_composite(tl)
        L = L.resize((max(1, int(tw * sc)), max(1, int(th * sc))), Image.LANCZOS).rotate(10, expand=True, resample=Image.BICUBIC)
        im.alpha_composite(L, (int(W / 2 - L.width / 2) + shake[0], int(cy - stag * .55 - L.height / 2) + shake[1]))
    return im.convert("RGB")

def banner(t, txt):
    im = bg(True); d = ImageDraw.Draw(im); p = ease(t / .3)
    d.rectangle([0, H / 2 - 44, W, H / 2 + 44], fill=(10, 12, 16))
    d.line([(0, H / 2 - 44), (W, H / 2 - 44)], fill=GOLD, width=2); d.line([(0, H / 2 + 44), (W, H / 2 + 44)], fill=GOLD, width=2)
    shadow_text(d, (W / 2 - (1 - p) * 60, H / 2), txt, font("black", 44), GOLD, "mm", 3); return im

def topbar(im, hp):
    d = ImageDraw.Draw(im); d.rectangle([0, 0, W, 92], fill=(10, 12, 16)); d.line([(0, 92), (W, 92)], fill=(44, 48, 60), width=2)
    for i, who in enumerate((A, B)):
        s = 60; x = 12 if i == 0 else W - 12 - s
        d.rectangle([x - 2, 14, x + s + 2, 14 + s + 4], fill=who["col"]); im.paste(avatar(who, s), (x, 16), avatar(who, s))
        bx0 = x + s + 10 if i == 0 else 12 + 0; bx1 = W - 12 - s - 10 if i == 1 else 0
        bw = 150; bx = x + s + 10 if i == 0 else x - 10 - bw
        d.text((bx if i == 0 else bx + bw, 18), who["name"], font=font("black", 17), fill=INK, anchor="la" if i == 0 else "ra")
        d.rounded_rectangle([bx, 44, bx + bw, 58], 5, fill=(44, 48, 60))
        k = max(0, min(1, hp[i] / who["maxhp"]))
        if k > 0:
            if i == 0: d.rounded_rectangle([bx, 44, bx + bw * k, 58], 5, fill=who["col"])
            else: d.rounded_rectangle([bx + bw * (1 - k), 44, bx + bw, 58], 5, fill=who["col"])
        d.text((bx if i == 0 else bx + bw, 62), f"{round(hp[i])} / {who['maxhp']}", font=font("bold", 13), fill=MUTE, anchor="la" if i == 0 else "ra")

def logcard(im, play, alpha):
    _, rnd, actor, action, *_r = play; lines = play[7]
    d = ImageDraw.Draw(im); y0 = 418
    d.rounded_rectangle([12, y0, W - 12, H - 12], 10, fill=(20, 23, 31), outline=(44, 48, 60), width=2)
    who = A if actor == "Caius" else B
    d.text((26, y0 + 12), actor, font=font("black", 18), fill=who["col"])
    d.text((26 + d.textlength(actor, font=font("black", 18)) + 8, y0 + 14), action, font=font("bold", 16), fill=INK)
    d.text((W - 26, y0 + 15), f"Round {rnd}", font=font("bold", 13), fill=MUTE, anchor="ra")
    y = y0 + 46; n = int(len(lines) * min(1, alpha * 1.2) + .999)
    for ln in lines[:n]:
        x = 26; words = re.split(r"(\s+)", ln)
        for w_ in words:
            f = font("bold" if re.search(r"\d", w_) else "reg", 14)
            if x + d.textlength(w_, font=f) > W - 26 and w_.strip(): x = 26; y += 19
            d.text((x, y), w_, font=f, fill=(255, 255, 255) if re.search(r"\d", w_) else (200, 204, 214)); x += d.textlength(w_, font=f)
        y += 24

SHEETS = {}
def sheet(stem, n):
    if stem not in SHEETS: SHEETS[stem] = load_sheet(stem, n)
    return SHEETS[stem]

def play_frame(play, t):
    sec, rnd, actor, action, icon, hp0, hp1, lines, fxs = play
    im = bg(); d = ImageDraw.Draw(im)
    hit = .7; k = ease((t - hit) / .5)
    hp = tuple(hp0[i] + (hp1[i] - hp0[i]) * k for i in range(2))
    topbar(im, hp)
    caster, target = (A, B) if actor == "Caius" else (B, A)
    s = 196; pos = {A["name"]: (28, 158), B["name"]: (W - 28 - s, 158)}
    lunge = math.sin(max(0, min(1, (t - .35) / .5)) * math.pi) * 26
    for who in (A, B):
        x, y = pos[who["name"]]
        if who is caster: x += lunge if who is A else -lunge
        if who is target and hit < t < hit + .3: x += int(6 * math.sin(t * 90))
        d.rectangle([x - 3, y - 3, x + s + 3, y + s + 3], fill=who["col"]); im.paste(avatar(who, s), (int(x), y), avatar(who, s))
        if who is B and hp[1] <= 0.5 and t > hit + .5:
            g = avatar(who, s).convert("L").convert("RGBA"); im.paste(g, (int(x), y), avatar(who, s))
    for stem, n, on in fxs:
        frames = sheet(stem, n)
        if not frames: continue
        who = caster if on.startswith("self") else target; x, y = pos[who["name"]]
        if on.endswith("loop"): idx = int((t - hit) * 20) % len(frames) if t > hit + n * .05 else None
        else: idx = int((t - hit + .1) * 20) if 0 <= int((t - hit + .1) * 20) < len(frames) else None
        if idx is None or t < hit - .1: continue
        fs = int(s * 1.5); fr = frames[idx].resize((fs, fs), Image.LANCZOS)
        im.paste(fr, (int(x + s / 2 - fs / 2), int(y + s / 2 - fs / 2)), fr)
    # damage pop
    dmg = [l for l in lines if re.match(r"^\w+ takes [\d.]+ damage$", l)]
    if dmg and hit < t < hit + 1.4:
        who_n, num = re.match(r"^(\w+) takes ([\d.]+)", dmg[0]).groups(); x, y = pos[who_n]
        rise = (t - hit) * 40; a = 1 if t < hit + 1 else 1 - (t - hit - 1) / .4
        if a > 0: shadow_text(d, (x + s / 2, y + 20 - rise), num, font("black", 34), (255, 107, 112), "mm", 3)
    logcard(im, play, ease((t - hit) / .6))
    return im

def icon_frame(play, t):
    im = bg(True); d = ImageDraw.Draw(im); who = A if play[2] == "Caius" else B
    p = ease(t / .35); s = int(150 + 60 * (1 - p)); ic = load_still(play[4], s)
    d.ellipse([W / 2 - s / 2 - 10, 250 - s / 2 - 10, W / 2 + s / 2 + 10, 250 + s / 2 + 10], fill=who["col"])
    im.paste(ic, (int(W / 2 - s / 2), int(250 - s / 2)), ic)
    shadow_text(d, (W / 2, 370), play[3].upper(), fit(d, play[3].upper(), "black", 34, W - 30), (255, 255, 255), "ma", 3)
    shadow_text(d, (W / 2, 414), play[2], font("bold", 18), who["col"], "ma", 2); return im

def ko_frame(t):
    im = play_frame(PLAYS[-1], 2.4); ov = Image.new("RGBA", (W, H), (0, 0, 0, int(150 * ease(t / .4))))
    im = Image.alpha_composite(im.convert("RGBA"), ov).convert("RGB"); d = ImageDraw.Draw(im)
    sc = 2.2 - 1.2 * ease(t / .35)
    shadow_text(d, (W / 2, 260), "KNOCKOUT", font("black", int(64 * sc)), GOLD, "mm", 4)
    if t > .5: shadow_text(d, (W / 2, 330), "Caius wins in Round 3", font("bold", 22), (255, 255, 255), "mm", 2)
    return im

# ---------------------------------------------------------------- assemble
def frames(fps):
    out = []
    def seg(fn, secs): out.extend(fn(i / fps) for i in range(int(secs * fps)))
    seg(vs_art_frame if len(VS_ART) == 3 else vs_frame, 2.6)
    for p in PLAYS:
        if p[0]: seg(lambda t, s=p[0]: banner(t, s), .9)
        seg(lambda t, p=p: icon_frame(p, t), .7)
        seg(lambda t, p=p: play_frame(p, t), 2.6)
    seg(ko_frame, 2.2)
    return out

def save(fr, fps, width, colors, path):
    if width != W: fr = [f.resize((width, int(H * width / W)), Image.LANCZOS) for f in fr]
    q = [f.quantize(colors=colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for f in fr]
    q[0].save(path, save_all=True, append_images=q[1:], duration=int(1000 / fps), loop=0, optimize=True, disposal=1)
    return os.path.getsize(path)

for fps, width, colors in [(12, 480, 128), (10, 480, 96), (10, 400, 96), (8, 360, 64)]:
    size = save(frames(fps), fps, width, colors, OUT)
    print(f"{fps} fps, {width} px, {colors} colours: {size / 1048576:.2f} MB")
    if size < LIMIT: break
print("saved", OUT)
