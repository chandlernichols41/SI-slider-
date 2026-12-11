"""
build_frames.py -- turns the adjnorm stimulus images into slider frame sequences.

Each scale becomes a folder of numbered JPEG frames (f000.jpg, f001.jpg, ...)
ordered from the low end of the scale to the high end, plus a meta.json that
records where the original neutral / weak / strong images fall on the slider.

Usage:  python build_frames.py <folder with the adjnorm_*.png images> <out dir>
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SRC = Path(sys.argv[1])
OUT = Path(sys.argv[2])
OUT_W, OUT_H = 480, 720          # display frames (2:3); shown ~380 px wide on a laptop
JPEG_Q = 82


def load(name):
    return Image.open(SRC / name).convert("RGB")


def save_frames(scale, frames, meta):
    d = OUT / scale
    d.mkdir(parents=True, exist_ok=True)
    for i, im in enumerate(frames):
        im.resize((OUT_W, OUT_H), Image.LANCZOS).save(d / f"f{i:03d}.jpg", quality=JPEG_Q)
    meta["n_frames"] = len(frames)
    (d / "meta.json").write_text(json.dumps(meta, indent=2))
    print(scale, len(frames), "frames")


# --------------------------------------------------------------------------
# 1. VOLUME  (one car display, 0-10 lit segments; used for loud/deafening and
#    quiet/inaudible).  Base = the 'deafening' image, where all 10 are lit.
# --------------------------------------------------------------------------
def build_volume():
    base = np.asarray(load("adjnorm_strong_deafening_car_display_volume_pic_PC4.png")).astype(float)
    xs = [333, 381, 430, 479, 527, 577, 626, 676, 726, 777]
    ws = [30, 30, 30, 30, 32, 31, 32, 31, 32, 32]
    y0, y1 = 656, 738
    padx, pady = 7, 12

    # an "unlit" version of every segment: erase it, then draw a thin outline
    unlit = base.copy()
    rng = np.random.default_rng(1)
    for x, w in zip(xs, ws):
        a, b = x - padx, x + w + padx
        top, bot = y0 - pady, y1 + pady
        above = base[top - 3:top, a:b].mean(0)
        below = base[bot:bot + 3, a:b].mean(0)
        t = np.linspace(0, 1, bot - top)[:, None, None]
        patch = above[None] * (1 - t) + below[None] * t
        patch += rng.normal(0, 1.2, patch.shape)
        unlit[top:bot, a:b] = patch
    unlit_im = Image.fromarray(np.clip(unlit, 0, 255).astype(np.uint8))
    dr = ImageDraw.Draw(unlit_im)
    for i, (x, w) in enumerate(zip(xs, ws)):
        c = base[y0 + 20:y1 - 20, x + 6:x + w - 6].reshape(-1, 3).mean(0)
        c = tuple(int(v * (0.62 if i >= 5 else 0.70)) for v in c)
        dr.rectangle([x + 1, y0 + 1, x + w - 2, y1 - 2], outline=c, width=3)
    unlit = np.asarray(unlit_im).astype(float)

    frames = []
    for k in range(11):                       # k segments lit
        f = unlit.copy()
        for i, (x, w) in enumerate(zip(xs, ws)):
            if i < k:
                a, b = x - padx, x + w + padx
                f[y0 - pady:y1 + pady, a:b] = base[y0 - pady:y1 + pady, a:b]
        frames.append(Image.fromarray(np.clip(f, 0, 255).astype(np.uint8)))
    meta = {
        "label_low": "silent", "label_high": "maximum volume",
        "unit": "lit_segments", "values": list(range(11)),
        # where the normed images sit (frame index = number of lit bars)
        "anchors": {
            "loud":    {"neutral": 5, "weak": 7, "strong": 10},
            "quiet":   {"neutral": 5, "weak": 2, "strong": 0},
        },
    }
    save_frames("volume", frames, meta)


# --------------------------------------------------------------------------
# helper: cut a circular sprite with a soft edge
# --------------------------------------------------------------------------
def circle_sprite(img, cx, cy, r, feather=2.5):
    box = (int(cx - r - 4), int(cy - r - 4), int(cx + r + 4), int(cy + r + 4))
    crop = img.crop(box)
    m = Image.new("L", crop.size, 0)
    ImageDraw.Draw(m).ellipse([4, 4, 4 + 2 * r, 4 + 2 * r], fill=255)
    m = m.filter(ImageFilter.GaussianBlur(feather))
    crop.putalpha(m)
    return crop          # sprite is (2r+8) square, circle centred


def paste_ball(bg, sprite, src_r, cx, cy, r, shadow=None):
    """bg: RGB PIL. Paste sprite scaled to radius r centred at (cx, cy)."""
    out = bg.copy()
    if shadow:
        sx, sy, sw, sh, alpha = shadow
        sh_layer = Image.new("L", out.size, 0)
        ImageDraw.Draw(sh_layer).ellipse([sx - sw, sy - sh, sx + sw, sy + sh], fill=alpha)
        sh_layer = sh_layer.filter(ImageFilter.GaussianBlur(float(max(2, sh * 0.6))))
        dark = Image.new("RGB", out.size, (40, 30, 25))
        out = Image.composite(dark, out, sh_layer)
    k = r / src_r
    size = max(4, int(round(sprite.size[0] * k)))
    sp = sprite.resize((size, size), Image.LANCZOS)
    out.paste(sp, (int(round(cx - size / 2)), int(round(cy - size / 2))), sp)
    return out


# --------------------------------------------------------------------------
# 2. BASEBALL in a hand (small / tiny).  Background = the 'tiny' image with
#    its ball painted out; sprite = the regular baseball from the neutral image.
# --------------------------------------------------------------------------
def build_baseball():
    tiny = load("adjnorm_strong_tiny_ball_pic_PC3.png")
    arr = np.asarray(tiny)
    # cover the tiny ball with real palm texture from just above it
    mask = np.zeros(arr.shape[:2], np.uint8)
    cv2.circle(mask, (548, 801), 52, 255, -1)
    dx, dy = 0, -120
    src = np.ascontiguousarray(np.roll(np.roll(arr, -dy, 0), -dx, 1))
    bg = Image.fromarray(cv2.seamlessClone(src, arr, mask, (548, 801), cv2.NORMAL_CLONE))

    neutral = load("adjnorm_neutral_tiny_small_ball_pic_PC3.png")
    src_r = 248                     # ball fitted at (532, 709), r = 251; cut just inside the edge
    sprite = circle_sprite(neutral, 532, 709, src_r)

    contact_y, cx = 838, 548         # where a ball rests on the palm
    # radii of the three normed images (full-res px)
    r_strong, r_weak, r_neutral = 39, 80, 251
    rs = np.linspace(20, r_neutral, 41)
    frames = []
    for r in rs:
        cy = contact_y - r * 0.92
        sh = (cx + r * 0.10, contact_y + r * 0.02, r * 0.85, r * 0.22, 120)
        frames.append(paste_ball(bg, sprite, src_r, cx, cy, r, shadow=sh))

    def idx(r):
        return int(np.argmin(np.abs(rs - r)))
    meta = {
        "label_low": "smallest", "label_high": "largest",
        "unit": "ball_diameter_px_fullres", "values": [round(2 * r, 1) for r in rs],
        "anchors": {"small": {"neutral": idx(r_neutral), "weak": idx(r_weak), "strong": idx(r_strong)}},
    }
    save_frames("baseball", frames, meta)


# --------------------------------------------------------------------------
# 3. BASKETBALL by a door (big / enormous).  Background = neutral image with
#    the ball replaced by the mirror image of the other side of the door.
# --------------------------------------------------------------------------
def build_basketball():
    neutral = load("adjnorm_neutral_enormous_big_ball_doorway_pic_PC.png")
    arr = np.asarray(neutral).astype(float)
    H, W = arr.shape[:2]
    # Fill the hole left by the ball. Wall, baseboard and floor run horizontally, so
    # extend them sideways from the clean strip right of the ball (reflect-tiled).
    # The door trim runs vertically, so extend it down from just above the ball.
    m = np.zeros((H, W), np.uint8)
    cv2.circle(m, (848, 1237), 112, 255, -1)
    cv2.ellipse(m, (850, 1338), (138, 28), 0, 0, 360, 255, -1)   # contact shadow
    m[1100:1302, 695:792] = 255                 # the ball's shadow on the door edge and trim
    ys, xs = np.where(m > 0)
    x_lo, x_hi = 966, 1022                     # clean strip right of the ball
    span = x_hi - x_lo
    def refl(v, lo, n):                        # reflect-tile v into [lo, lo+n)
        k = (v - lo) % (2 * n)
        return lo + np.where(k < n, k, 2 * n - 1 - k)
    fill = arr.copy()
    fill[ys, xs] = arr[ys, refl(xs, x_lo, span)]
    floor_top = 1302
    # light falls off toward the door: match brightness column by column, using the
    # clean wall just above the hole and the clean floor just below it
    cols = np.arange(W)
    def col_gain(r0, r1):
        tgt = arr[r0:r1].mean(0)
        srcm = arr[r0:r1][:, refl(cols, x_lo, span)].mean(0)
        g = tgt / (srcm + 1e-6)
        return cv2.GaussianBlur(g[None], (0, 0), sigmaX=6, sigmaY=0.1)[0]
    g_wall, g_floor = col_gain(1092, 1112), col_gain(1374, 1392)
    up = ys < floor_top
    fill[ys[up], xs[up]] *= g_wall[xs[up]]
    fill[ys[~up], xs[~up]] *= g_floor[xs[~up]]
    trim = (xs >= 695) & (xs <= 791) & (ys < floor_top)
    fill[ys[trim], xs[trim]] = arr[refl(ys[trim], 1030, 55), xs[trim]]
    # the trim darkens toward the floor; match the rows just above the hole
    g_trim = arr[1086:1099].mean(0) / (arr[1030:1085].mean(0) + 1e-6)
    fill[ys[trim], xs[trim]] *= g_trim[xs[trim]]
    mf = cv2.GaussianBlur(m.astype(float), (0, 0), 2.0)[..., None] / 255.0
    bg = arr * (1 - mf) + fill * mf
    bg = Image.fromarray(np.clip(bg, 0, 255).astype(np.uint8))

    # sprite from the 'enormous' image: a big, sharp ball that only ever gets shrunk
    big = load("adjnorm_strong_enormous_ball_doorway_pic_PC2.png")
    src_r = 363
    sprite = circle_sprite(big, 652, 884, src_r, feather=2.5)

    floor_y = 1340
    r_neutral, r_weak, r_strong = 104, 150, 365
    rs = np.linspace(70, 380, 41)
    frames = []
    for r in rs:
        # right edge drifts from 950 toward the frame edge as the ball grows
        right = min(950 + (r - r_neutral) * 1.15, 1018) if r > r_neutral else 950 - (r_neutral - r) * 0.4
        cx = right - r
        cy = floor_y - r
        sh = (cx + r * 0.05, floor_y + 2, r * 0.95, max(5, r * 0.10), 150)
        frames.append(paste_ball(bg, sprite, src_r, cx, cy, r, shadow=sh))

    def idx(r):
        return int(np.argmin(np.abs(rs - r)))
    meta = {
        "label_low": "smallest", "label_high": "largest",
        "unit": "ball_diameter_px_fullres", "values": [round(2 * r, 1) for r in rs],
        "anchors": {"big": {"neutral": idx(r_neutral), "weak": idx(r_weak), "strong": idx(r_strong)}},
    }
    save_frames("basketball", frames, meta)


# --------------------------------------------------------------------------
# 4. BUILDING (large / gigantic).  The neutral building is cut into a roof
#    cap, one 60-px floor, and a lobby, then rebuilt with N floors.  The
#    camera pulls back once the tower would leave the frame (as in the
#    'gigantic' image), over a rebuilt sky / tree line / parking lot.
# --------------------------------------------------------------------------
def build_building():
    src = np.asarray(load("adjnorm_neutral_gigantic_large_building_pic_PC3.png")).astype(float)
    H, W = src.shape[:2]
    bx0, bx1 = 312, 714
    cap = src[477:547, bx0:bx1]
    floor = src[787:847, bx0:bx1]
    base = src[1147:1268, bx0:bx1]          # ends at the ground line
    horizon = 1267
    FLOOR_H = 60

    side = np.concatenate([src[:, 0:300], src[:, 730:1024]], axis=1)
    sky_rows = np.median(side[:horizon - 45], axis=1)      # (rows, 3) cloud-free gradient
    sky_rows = cv2.GaussianBlur(sky_rows[:, None, :], (0, 0), sigmaX=0.1, sigmaY=25)[:, 0, :]
    trees = src[horizon - 45:horizon, 0:300]
    ground = src[horizon:H, 0:300]

    def tile_h(strip, width):
        reps = int(np.ceil(width / strip.shape[1])) + 1
        parts = [strip if i % 2 == 0 else strip[:, ::-1] for i in range(reps)]
        return np.concatenate(parts, axis=1)[:, :width]

    def tile_v(strip, height):
        reps = int(np.ceil(height / strip.shape[0])) + 1
        parts = [strip if i % 2 == 0 else strip[::-1] for i in range(reps)]
        return np.concatenate(parts, axis=0)[:height]

    floors_list = list(range(5, 71))
    margin_top = 0.10
    frames, s_list = [], []
    rng = np.random.default_rng(3)
    for n in floors_list:
        bh = cap.shape[0] + n * FLOOR_H + base.shape[0]
        s = min(1.0, horizon * (1 - margin_top) / bh)
        vw, vh = int(np.ceil(W / s)), int(np.ceil(H / s))
        hz = int(round(horizon / s))                    # horizon row in world crop
        world = np.zeros((vh, vw, 3))
        # sky: gradient indexed by height above horizon
        hgt = hz - np.arange(hz - 45)                   # height above horizon for each sky row
        src_idx = horizon - 45 - hgt + 45
        g = np.clip(src_idx, 0, horizon - 46)
        top_col = sky_rows[0]
        sky = sky_rows[g]
        over = (src_idx < 0)
        if over.any():                                   # extend: drift slightly deeper blue
            t = np.clip(-src_idx[over] / (horizon * 2.5), 0, 1)[:, None]
            sky[over] = top_col * (1 - 0.25 * t) + np.array([40, 95, 190]) * 0.25 * t
        world[:hz - 45] = sky[:, None, :]
        world[:hz - 45] += rng.normal(0, 0.8, world[:hz - 45].shape)
        world[hz - 45:hz] = tile_h(trees, vw)
        gpatch = Image.fromarray(np.clip(tile_h(ground, int(np.ceil(W))), 0, 255).astype(np.uint8))
        world[hz:] = np.asarray(gpatch.resize((vw, vh - hz), Image.BILINEAR)).astype(float)
        # building, centred like the original
        cx = int(round((bx0 + bx1) / 2 / W * vw))
        x0 = cx - (bx1 - bx0) // 2
        tower = np.concatenate([cap] + [floor] * n + [base], axis=0)
        world[hz - tower.shape[0]:hz, x0:x0 + (bx1 - bx0)] = tower
        im = Image.fromarray(np.clip(world, 0, 255).astype(np.uint8)).resize((W, H), Image.LANCZOS)
        frames.append(im)
        s_list.append(round(s, 3))

    def idx(n):
        return floors_list.index(n)
    meta = {
        "label_low": "shortest", "label_high": "tallest",
        "unit": "floors", "values": floors_list, "zoom": s_list,
        "anchors": {"large": {"neutral": idx(10), "weak": idx(18), "strong": idx(53)}},
    }
    save_frames("building", frames, meta)



# --------------------------------------------------------------------------
# 5. THERMOMETER (cool / cold).  The liquid column is redrawn at any height.
#    Empty tube comes from the 'cold' image (images are aligned to <1 px).
# --------------------------------------------------------------------------
def build_thermometer():
    neu = np.asarray(load("adjnorm_neutral_cool_cold_thermometer_pic_PC3.png")).astype(float)
    cold = np.asarray(load("adjnorm_strong_cold_thermometer_pic_PC3.png")).astype(float)
    x0, x1 = 510, 533                 # tube columns
    bulb_top = 1185                   # below this the bulb is always full
    empty = neu.copy()
    empty[200:1040, x0:x1] = cold[200:1040, x0:x1]
    # rows 1040..bulb_top are red in every source: fill with empty tube from above
    n = bulb_top - 1040
    src_rows = 1040 - 140 + (np.arange(n) % 140)
    empty[1040:bulb_top, x0:x1] = cold[src_rows, x0:x1]
    red_tile = neu[740:900, x0:x1]    # a clean stretch of the neutral's column
    cap = neu[684:700, x0:x1]         # rounded top of the column
    tops = np.linspace(1160, 260, 46).round().astype(int)
    frames = []
    for top in tops:
        f = empty.copy()
        h = bulb_top - top
        rows = np.arange(h) % red_tile.shape[0]
        f[top:bulb_top, x0:x1] = red_tile[rows]
        # soft rounded cap: blend the cap over the top few rows
        ch = cap.shape[0]
        a = np.linspace(0, 1, ch)[:, None, None]
        f[top - ch // 2: top - ch // 2 + ch, x0:x1] = (
            cap * a + empty[top - ch // 2: top - ch // 2 + ch, x0:x1] * (1 - a))
        f[top:top + 6, x0:x1] = red_tile[:6]
        frames.append(Image.fromarray(np.clip(f, 0, 255).astype(np.uint8)))
    # scale runs low -> high temperature, so reverse (frame 0 = lowest column)
    frames = frames                      # tops go from low column to high column already
    level = [int(bulb_top - t) for t in tops]

    def idx(top):
        return int(np.argmin(np.abs(tops - top)))
    meta = {
        "label_low": "coldest", "label_high": "hottest",
        "unit": "column_height_px_fullres", "values": level,
        "anchors": {"cool": {"neutral": idx(690), "weak": idx(916), "strong": idx(1048)}},
    }
    save_frames("thermometer", frames, meta)


# --------------------------------------------------------------------------
# Blended scales: steam, glow and frosting are see-through, so on aligned
# photos a blend neutral -> weak -> strong looks like the effect growing.
# The weak image is placed along the path in proportion to how far it is
# from each neighbour (mean pixel difference), so steps are roughly even.
# --------------------------------------------------------------------------
def aligned(ref, img):
    g1 = cv2.cvtColor(ref.astype(np.float32), cv2.COLOR_RGB2GRAY)
    g2 = cv2.cvtColor(img.astype(np.float32), cv2.COLOR_RGB2GRAY)
    (dx, dy), _ = cv2.phaseCorrelate(g1, g2)
    M = np.float32([[1, 0, -dx], [0, 1, -dy]])
    out = cv2.warpAffine(img.astype(np.float32), M, (img.shape[1], img.shape[0]),
                         borderMode=cv2.BORDER_REPLICATE)
    return out, (round(dx, 1), round(dy, 1))


def build_blend(scene, files, anchor_key, labels, n=31, align=False, extra_meta=None, radial=None):
    imgs = [np.asarray(load(f)).astype(np.float32) for f in files]
    H, W = imgs[0].shape[:2]
    imgs = [cv2.resize(im, (W, H), interpolation=cv2.INTER_LANCZOS4) if im.shape[:2] != (H, W) else im
            for im in imgs]
    shifts = []
    if align:
        imgs[1], s1 = aligned(imgs[0], imgs[1])
        imgs[2], s2 = aligned(imgs[0], imgs[2])
        shifts = [s1, s2]
    a, b, c = imgs
    d1, d2 = np.abs(a - b).mean(), np.abs(b - c).mean()
    pw = d1 / (d1 + d2)
    frames, ts = [], np.linspace(0, 1, n)
    for t in ts:
        if t <= pw:
            u = t / pw if pw > 0 else 1
            f = a * (1 - u) + b * u
        else:
            u = (t - pw) / (1 - pw)
            if radial:                     # light spreads outward: centre first, rays last
                cx, cy, k = radial
                yy, xx = np.mgrid[0:H, 0:W]
                d = np.hypot(xx - cx, yy - cy) / np.hypot(W, H) * 2
                um = np.clip(u * (1 + k) - k * d, 0, 1)[..., None]
                f = b * (1 - um) + c * um
            else:
                f = b * (1 - u) + c * u
        frames.append(Image.fromarray(np.clip(f, 0, 255).astype(np.uint8)))
    meta = {
        "label_low": labels[0], "label_high": labels[1],
        "unit": "blend_position_0_1", "values": [round(float(t), 3) for t in ts],
        "anchors": {anchor_key: {"neutral": 0, "weak": int(round(pw * (n - 1))), "strong": n - 1}},
        "weak_position": round(float(pw), 3), "alignment_shift_px": shifts,
    }
    if extra_meta:
        meta.update(extra_meta)
    save_frames(scene, frames, meta)


def build_mug():
    build_blend("mug", ["adjnorm_neutral_hot_warm_mug_pic_PS2.png", "adjnorm_weak_warm_mug_pic_PS2.png",
                        "adjnorm_strong_hot_mug_pic_PS2.png"], "warm", ("no steam", "most steam"), align=True)


def build_pan():
    build_blend("pan", ["adjnorm_neutral_scalding_hot_pan_pic_PS2.png", "adjnorm_weak_hot_pan_pic_PC.png",
                        "adjnorm_strong_scalding_pan_pic_PC.png"], "hot", ("burner off", "hottest"), align=True)


def build_glass():
    build_blend("glass", ["adjnorm_neutral_crystal_transparent_glass_pic_PC4.png",
                          "adjnorm_weak_transparent_glass_pic_PC4.png",
                          "adjnorm_strong_crystal_clear_glass_pic_PC4.png"], "transparent",
                ("frosted", "clearest"), align=True)


def build_bulb():
    build_blend("bulb", ["adjnorm_neutral_blinding_bright_bulb_pic_PC.png", "adjnorm_weak_bright_bulb_pic_PS2.png",
                         "adjnorm_strong_blinding_bulb_pic_PC.png"], "bright", ("off", "brightest"), align=True,
                radial=(512, 640, 1.6))


# --------------------------------------------------------------------------
# 6. STREET POLE (askew / bent).  The pole is cut out of the neutral image and
#    tilted about the top of its base plate. The camera pulls back as needed
#    to keep the lamp in frame; the scene's edges are stretched outward to fill.
# --------------------------------------------------------------------------
def build_pole():
    img = np.asarray(load("adjnorm_neutral_bent_askew_rod_pic_PC2.png")).astype(np.float32)
    H, W = img.shape[:2]
    r, g, b = img[..., 0], img[..., 1], img[..., 2]
    px, py = 474, 1279                     # pivot: top of the base plate
    from scipy import ndimage
    m = np.zeros((H, W), bool)
    notsky = (b - r) < 55                    # sky is ~90; the pole's sky-lit edges are ~30
    dark = img.max(2) < 165                  # clouds are brighter than any part of the pole
    m[95:1150, 440:725] = (notsky & dark)[95:1150, 440:725]
    m[100:165, 560:715] |= notsky[100:165, 560:715]      # lamp head, including its pale lens
    m[1140:py, 452:498] = True                           # lower cylinder down to the base plate
    lab, n = ndimage.label(m)
    sizes = ndimage.sum(m, lab, range(1, n + 1))
    m = lab == (np.argmax(sizes) + 1)
    m = ndimage.binary_fill_holes(ndimage.binary_closing(m, iterations=2))
    alpha = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 0.8)

    # background without the pole: sky rows by straight left-right interpolation
    # (no grass bleeding up), grass rows by copying grass from beside the pole
    hole = ndimage.binary_dilation(m, iterations=6)
    bg = img.copy()
    grass_top = 1192
    for y in range(90, grass_top):
        xs = np.where(hole[y])[0]
        if len(xs) == 0:
            continue
        x0, x1 = xs.min() - 1, xs.max() + 1
        t = np.linspace(0, 1, x1 - x0 + 1)[:, None]
        bg[y, x0:x1 + 1] = img[y, x0] * (1 - t) + img[y, x1] * t
    shifted = np.roll(img, 80, axis=1)
    gh = hole.copy(); gh[:grass_top] = False; gh[py:] = False
    bg[gh] = shifted[gh]
    bg = cv2.GaussianBlur(bg, (0, 0), 0.6) * hole[..., None] + bg * (~hole[..., None])
    bg[py:] = img[py:]                     # base plate and road untouched

    # world: mirror-tile sideways, extend sky up and road down
    s_min = 0.42
    top_pad = int(py / s_min) - py + 10
    bot_pad = int((H - py) / s_min) - (H - py) + 10
    sky_top = bg[:40].mean(axis=(0, 1))
    top = np.tile(sky_top, (top_pad, 1, 1))
    t = np.linspace(0, 1, top_pad)[:, None]
    top = top * (1 - 0.12 * (1 - t))[..., None] + np.array([60, 110, 200]) * 0.12 * (1 - t)[..., None]
    top = np.repeat(top[:, :1, :], W, axis=1)
    bottom = np.asarray(Image.fromarray(np.clip(bg[H - 120:], 0, 255).astype(np.uint8))
                        .resize((W, bot_pad + 120), Image.BILINEAR)).astype(np.float32)[120:]
    col = np.concatenate([top, bg, bottom], axis=0)
    def stretch(strip):
        return np.asarray(Image.fromarray(np.clip(strip, 0, 255).astype(np.uint8))
                          .resize((W, strip.shape[0]), Image.BILINEAR)).astype(np.float32)
    def stretch_to(strip, width):
        return np.asarray(Image.fromarray(np.clip(strip, 0, 255).astype(np.uint8))
                          .resize((width, strip.shape[0]), Image.BILINEAR)).astype(np.float32)
    E = 220   # the outer 220 columns on each side are stretched to fill the extension too
    world = np.concatenate([stretch_to(col[:, :E], W + E), col[:, E:W - E],
                            stretch_to(col[:, W - E:], W + E)], axis=1)
    ox, oy = W, top_pad                     # where the original image sits in the world
    WH, WW = world.shape[:2]

    sprite = np.dstack([img, alpha * 255])
    sprite[py:, :, 3] = 0                   # base plate stays put
    angles = np.arange(0, 86, 2.5)
    frames = []
    for ang in angles:
        M = cv2.getRotationMatrix2D((px, py), -ang, 1.0)   # clockwise: top leans right
        M[0, 2] += ox; M[1, 2] += oy
        rot = cv2.warpAffine(sprite, M, (WW, WH), flags=cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0))
        a = rot[..., 3:4] / 255.0
        comp = world * (1 - a) + rot[..., :3] * a
        ys, xs = np.where(rot[..., 3] > 20)
        wpx, wpy = px + ox, py + oy
        mg = 60
        need_w = xs.max() - min(xs.min(), wpx - 200) + 2 * mg
        need_up = wpy - ys.min() + mg
        sc = min(1.0, W / need_w, py / need_up)
        vw, vh = W / sc, H / sc
        left = wpx - px / sc
        left = min(left, xs.min() - mg)
        left = max(left, xs.max() + mg - vw)
        topy = wpy - py / sc
        crop = comp[int(topy):int(topy + vh), int(left):int(left + vw)]
        frames.append(Image.fromarray(np.clip(crop, 0, 255).astype(np.uint8)).resize((W, H), Image.LANCZOS))

    def idx(a):
        return int(np.argmin(np.abs(angles - a)))
    meta = {
        "label_low": "straight", "label_high": "most tilted",
        "unit": "tilt_degrees", "values": [float(a) for a in angles],
        "anchors": {"askew": {"neutral": 0, "weak": idx(9.8), "strong": idx(77)}},
    }
    save_frames("pole", frames, meta)


# --------------------------------------------------------------------------
# 7. RIVER (dirty / filthy).  Built on the aligned weak + strong images
#    (341x512 originals). First half: the water goes from clear to muddy
#    (weak image recoloured toward the neutral's clean water). Second half:
#    the strong image's floating trash appears one piece at a time.
#    The 'neutral' anchor is the clear-water frame (the neutral photo itself
#    is a different stretch of river, so it can't be blended in).
# --------------------------------------------------------------------------
def build_river():
    from scipy import ndimage
    w = np.asarray(load("adjnorm_weak_dirty_river_pic.png")).astype(np.float32)
    st = np.asarray(load("adjnorm_strong_filthy_river_pic.png")).astype(np.float32)
    neu = np.asarray(load("adjnorm_neutral_dirty_filthy_river_pic.png").resize((w.shape[1], w.shape[0]))).astype(np.float32)
    hsv = cv2.cvtColor(w.astype(np.uint8), cv2.COLOR_RGB2HSV).astype(int)
    water = (hsv[..., 0] >= 10) & (hsv[..., 0] <= 28) & (hsv[..., 1] > 90) & (hsv[..., 2] > 60)
    water = ndimage.binary_opening(water, iterations=2)
    water = ndimage.binary_fill_holes(ndimage.binary_closing(water, iterations=6))
    lab, k = ndimage.label(water)
    water = lab == (np.argmax(ndimage.sum(water, lab, range(1, k + 1))) + 1)
    # add the sky reflection (pale, low-saturation) and edge strips inside the water's hull
    pts = np.column_stack(np.where(water)[::-1]).astype(np.int32)
    hull = np.zeros(water.shape, np.uint8)
    cv2.fillConvexPoly(hull, cv2.convexHull(pts), 1)
    reflect = (hsv[..., 1] < 95) & (hsv[..., 2] > 110)
    water_all = (hull > 0) & (water | reflect | (hsv[..., 0] <= 30) & (hsv[..., 1] > 60))
    water_all = ndimage.binary_fill_holes(ndimage.binary_closing(water_all, iterations=3))
    water_all[:, :12] |= water[:, 12:13]       # far-left strip continues the water

    # remove the weak image's own few bits of trash for the clear-water start
    whsv = hsv
    own = water & (whsv[..., 2] > 170) & (whsv[..., 1] < 80)
    own = ndimage.binary_dilation(own, iterations=2).astype(np.uint8) * 255
    w_clean = cv2.inpaint(w.astype(np.uint8), own, 3, cv2.INPAINT_TELEA).astype(np.float32)

    # recolour water toward the neutral's clear water (Lab: chroma + lightness)
    nh = cv2.cvtColor(neu.astype(np.uint8), cv2.COLOR_RGB2HSV).astype(int)
    nwater = np.zeros(water.shape, bool); nwater[260:500, 20:220] = True
    lab_w = cv2.cvtColor(w_clean.astype(np.uint8), cv2.COLOR_RGB2LAB).astype(np.float32)
    lab_n = cv2.cvtColor(neu.astype(np.uint8), cv2.COLOR_RGB2LAB).astype(np.float32)
    tgt = lab_n[nwater].mean(0)
    src = lab_w[water].mean(0)
    clear = lab_w.copy()
    clear[..., 0] = (lab_w[..., 0] - src[0]) * 1.1 + tgt[0]
    clear[..., 1] = (lab_w[..., 1] - src[1]) * 0.5 + tgt[1]
    clear[..., 2] = (lab_w[..., 2] - src[2]) * 0.5 + tgt[2]
    clear = cv2.cvtColor(np.clip(clear, 0, 255).astype(np.uint8), cv2.COLOR_LAB2RGB).astype(np.float32)
    wm = cv2.GaussianBlur(water_all.astype(np.float32), (0, 0), 2.0)[..., None]
    clear_img = w_clean * (1 - wm) + clear * wm

    # strong image's trash, as separate pieces
    d = np.abs(st - w).sum(2)
    trash = (d > 60) & water
    trash = ndimage.binary_opening(trash, iterations=1)
    lab_t, kt = ndimage.label(trash)
    sizes = ndimage.sum(trash, lab_t, range(1, kt + 1))
    keep = [i + 1 for i, sz in enumerate(sizes) if sz >= 8]
    rng = np.random.default_rng(7)
    rng.shuffle(keep)

    nA, nB = 15, 16
    frames = []
    for i in range(nA):                       # clear -> muddy (weak's own trash fades in too)
        u = i / nA
        frames.append(clear_img * (1 - u) + w * u)
    cur = w.copy()
    per = int(np.ceil(len(keep) / nB))
    frames.append(cur.copy())                 # exact weak image
    for j in range(nB - 1):
        ids = keep[j * per:(j + 1) * per]
        mk = np.isin(lab_t, ids)
        mk = cv2.GaussianBlur(ndimage.binary_dilation(mk, iterations=1).astype(np.float32), (0, 0), 0.7)[..., None]
        cur = cur * (1 - mk) + st * mk
        frames.append(cur.copy())
    frames[-1] = st.copy()                    # exact strong image at the end
    W2, H2 = 1024, 1536
    frames = [Image.fromarray(np.clip(f, 0, 255).astype(np.uint8)).resize((W2, H2), Image.LANCZOS) for f in frames]
    meta = {
        "label_low": "clear", "label_high": "filthiest",
        "unit": "step (0-14 water colour, 15-30 trash pieces)", "values": list(range(len(frames))),
        "anchors": {"dirty": {"neutral": 0, "weak": nA, "strong": len(frames) - 1}},
        "note": "neutral anchor = clear-water frame; neutral photo is a different scene",
    }
    save_frames("river", frames, meta)


# --------------------------------------------------------------------------
# 8. CARPET (damp / wet).  Built on the aligned weak + strong images
#    (344x512). Start: dry carpet (the weak image with its stain patched with
#    colour-matched carpet from the neutral). The damp patch then spreads out
#    from the centre to the weak image, and the strong image's wet area and
#    puddle spread out from there. A small corner watermark is painted out.
# --------------------------------------------------------------------------
def build_carpet():
    from scipy import ndimage
    sz = (344, 512)
    R = lambda f: np.asarray(load(f).resize(sz, Image.LANCZOS)).astype(np.float32)
    n = R("adjnorm_neutral_wet_damp_carpet_pic.png")
    w = R("adjnorm_weak_damp_carpet_pic.png")
    st = R("adjnorm_strong_wet_carpet_pic.png")
    # corner watermark: cover with carpet from just to its left, feathered
    cm = np.zeros((sz[1], sz[0]), np.float32); cm[466:, 306:] = 1
    cm = cv2.GaussianBlur(cm, (0, 0), 3)[..., None]
    w = w * (1 - cm) + np.roll(w, 60, axis=1) * cm
    st = st * (1 - cm) + np.roll(st, 60, axis=1) * cm

    gray = lambda a: cv2.cvtColor(a, cv2.COLOR_RGB2GRAY)
    ref = np.median(gray(w), axis=1)[:, None] * np.ones((1, sz[0]), np.float32)
    ref = cv2.GaussianBlur(ref, (0, 0), 5)
    def biggest(m):
        lab, k = ndimage.label(m)
        return lab == (np.argmax(ndimage.sum(m, lab, range(1, k + 1))) + 1)
    Lw = cv2.GaussianBlur(gray(w), (0, 0), 5)
    Ls = cv2.GaussianBlur(gray(st), (0, 0), 5)
    Mw = biggest(ndimage.binary_fill_holes(ndimage.binary_opening(Lw < ref - 14, iterations=2)))
    Ms = biggest(ndimage.binary_fill_holes(ndimage.binary_closing(
        ndimage.binary_opening(np.abs(Ls - ref) > 16, iterations=2), iterations=4)))
    Ms |= Mw

    # dry start: patch the weak stain with colour-matched neutral carpet
    hole = ndimage.binary_dilation(Mw, iterations=6)
    ring = ndimage.binary_dilation(hole, iterations=10) & ~hole
    patch = n.copy()
    for c in range(3):
        patch[..., c] = (n[..., c] - n[..., c][ring].mean()) / (n[..., c][ring].std() + 1e-6) \
                        * w[..., c][ring].std() + w[..., c][ring].mean()
    hm = cv2.GaussianBlur(ndimage.binary_dilation(hole, iterations=4).astype(np.float32), (0, 0), 7)[..., None]
    dry = w * (1 - hm) + patch * hm

    cy, cx = [v.mean() for v in np.where(Mw)]
    yy, xx = np.mgrid[0:sz[1], 0:sz[0]]
    dist = np.hypot(xx - cx, yy - cy)
    tw = dist / dist[Mw].max()                 # 0 at centre, 1 at the weak stain's edge
    # the wet area grows in the shape of the real puddle: interior first, edges last
    dt = ndimage.distance_transform_edt(Ms)
    ts = 1 - dt / dt.max()
    ts[~Ms] = 2
    soft = 0.10
    nA, nB = 12, 19
    frames = []
    for i in range(nA):
        u = i / nA * (1 + soft)
        a = (np.clip((u - tw) / soft, 0, 1) * Mw)[..., None]
        a = cv2.GaussianBlur(a, (0, 0), 1.5)[..., None] if a.ndim == 2 else cv2.GaussianBlur(a[..., 0], (0, 0), 1.5)[..., None]
        frames.append(dry * (1 - a) + w * a)
    frames.append(w.copy())                   # exact weak image
    softB = 0.30
    for j in range(1, nB):
        u = j / nB * (1 + softB)
        a = np.clip((u - ts) / softB, 0, 1) * Ms
        a = cv2.GaussianBlur(a.astype(np.float32), (0, 0), 1.5)[..., None]
        frames.append(w * (1 - a) + st * a)
    frames[-1] = st.copy()
    frames = [Image.fromarray(np.clip(f, 0, 255).astype(np.uint8)).resize((1024, 1536), Image.LANCZOS)
              for f in frames]
    meta = {
        "label_low": "dry", "label_high": "wettest",
        "unit": "step (0-11 damp patch spreads, 12-30 wet area and puddle spread)",
        "values": list(range(len(frames))),
        "anchors": {"damp": {"neutral": 0, "weak": nA, "strong": len(frames) - 1}},
        "note": "neutral anchor = dry-carpet frame built from the weak scene",
    }
    save_frames("carpet", frames, meta)

if __name__ == "__main__":
    which = sys.argv[3:] or ["volume", "baseball", "basketball", "building"]
    for w in which:
        globals()["build_" + w]()
