"""Narrated story shorts ("tales"): a first-person narrator explains one silly rule of their
Minecraft-style village and the camera cuts between the people it affects, every ~2 s, with
the spoken words as big captions. Inspired by the "my world has a weird rule" Roblox stories.

    uv run --no-project tools/tale.py breakfast [--draft-voice]
    cargo run --release -- story story/breakfast/script.json      # -> out/story/breakfast.mp4

Timing comes from the narrator: every beat lasts as long as its spoken line (see `voice.py`),
so changing a line or the voice re-times the whole short. `--draft-voice` uses macOS `say`
(free) while iterating on shots.
"""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from story import B, Story, LEAVES, LEAVES_D, LOG, PATH, world_oak, world_birch  # noqa: E402
from vox import Canvas  # noqa: E402

# ------------------------------------------------------------------ people
SKIN = {"light": "#f1c49b", "tan": "#d9a27a", "brown": "#a86b45", "dark": "#7a4a2c"}
ME = dict(skin=SKIN["light"], hair="#6b3e1f", shirt="#ff8a2a", pants="#3b5bb5", shoes="#eeeeee", beard=False)
MOM = dict(skin=SKIN["tan"], hair="#2a1a12", shirt="#e85d9e", pants="#3a3a6e", shoes="#f2f2f2", long_hair=True,
           beard=False, long_sleeves=True, iris="#3a6a3a")
BRO = dict(skin=SKIN["light"], hair="#f2c94c", shirt="#e53935", pants="#2e5aa8", shoes="#333333", beard=False, iris="#3a6ad0")
GRANDPA = dict(skin="#e6b48f", hair="#e8e8e8", mouth="#f4f4f4", beard=True, shirt="#7d8a99", pants="#5b4630",
               long_sleeves=True, shoes="#3a2a1a")
KIDS = [
    dict(skin=SKIN["brown"], hair="#1a1a1a", shirt="#2fb36b", pants="#333a55", beard=False),
    dict(skin=SKIN["light"], hair="#c0392b", shirt="#8e5bd6", pants="#2e2e2e", beard=False, long_hair=True),
    dict(skin=SKIN["dark"], hair="#111111", shirt="#f4d03f", pants="#3b5bb5", beard=False),
    dict(skin=SKIN["tan"], hair="#5a3a1a", shirt="#3aa0e0", pants="#6b4a2a", beard=False, long_hair=True),
    dict(skin=SKIN["light"], hair="#e8c070", shirt="#ff6f91", pants="#444444", beard=False),
]

# ------------------------------------------------------------------ house parts
DOOR, DOOR_D, KNOB = "#7a4a26", "#5a3418", "#ffd23f"
GLASS, FRAME = "#bfe6f5", "#f4f1ea"


def door(c: Canvas, cx, zf, y0=0, w=10, h=22, col=DOOR, frame=None):
    """Door slab standing proud of the front surface at z = zf."""
    frame = frame or DOOR_D
    c.box((cx - w // 2 - 1, y0, zf), (cx + w // 2 + 1, y0 + h + 1, zf), frame)
    c.box((cx - w // 2, y0, zf + 1), (cx + w // 2, y0 + h, zf + 1), col)
    for y in (y0 + 6, y0 + 15):  # panels
        c.box((cx - w // 2 + 2, y, zf + 2), (cx + w // 2 - 2, y, zf + 2), DOOR_D)
    c.set((cx + w // 2 - 2, y0 + 11, zf + 2), KNOB)


def window(c: Canvas, cx, cy, zf, w=8, h=8, frame=FRAME):
    c.box((cx - w // 2 - 1, cy - h // 2 - 1, zf), (cx + w // 2 + 1, cy + h // 2 + 1, zf), frame)
    c.box((cx - w // 2, cy - h // 2, zf + 1), (cx + w // 2, cy + h // 2, zf + 1), GLASS)
    c.box((cx, cy - h // 2, zf + 1), (cx, cy + h // 2, zf + 1), frame)
    c.box((cx - w // 2, cy, zf + 1), (cx + w // 2, cy, zf + 1), frame)


def front_z(c: Canvas, x, y):
    """Frontmost voxel (max z) of column (x, y), to stick doors/windows on curved fronts."""
    zs = [k[2] for k in c.v if k[0] == x and k[1] == y]
    return max(zs) if zs else None


# ------------------------------------------------------------------ the houses
def pancake_house():
    c = Canvas("pancake_house", seed=3)
    R, cx, cz = 27, 30, 30
    y = 0
    wob = random.Random(2)
    for i in range(7):
        # each pancake a little off-centre and a different size: a wobbly stack, not a barrel
        r = R - (i % 2) * 2.0 - (i == 6) * 1.5
        ox, oz = (wob.uniform(-1.5, 1.5), wob.uniform(-1.2, 1.2)) if i else (0, 0)
        p = (cx + ox, y, cz + oz)
        c.cyl(p, r, 6, "#b8732a", hollow=True)  # browned edge
        c.cyl(p, r - 0.2, 1, "#d6a050", hollow=True)  # soft underside
        c.cyl((p[0], y + 5, p[2]), r, 1, "#f2c46e")  # fluffy top (shows as a lip under a smaller one)
        y += 6
    top = y
    # butter pat roof, melting a little
    c.box((cx - 9, top, cz - 9), (cx + 9, top + 5, cz + 9), "#ffe680")
    c.box((cx - 9, top + 5, cz - 9), (cx + 9, top + 5, cz + 9), "#fff2b0")
    c.box((cx - 11, top, cz - 11), (cx + 11, top, cz + 11), "#ffe680")
    # syrup on top and dripping down the sides
    c.cyl((cx, top - 1, cz), R - 4, 1, "#a8541a")
    rng = random.Random(5)
    for k in range(26):
        a = k / 26 * math.tau + rng.random() * 0.2
        x, z = cx + math.cos(a) * (R + 0.6), cz + math.sin(a) * (R + 0.6)
        if z > cz + R * 0.7 and abs(x - cx) < 10:
            continue  # keep the door clear
        n = rng.randint(4, 18)
        c.box((x, top - n, z), (x, top - 1, z), "#a8541a")
    zf = cz + R + 1
    door(c, cx, zf, y0=0)
    for wx in (cx - 15, cx + 15):
        window(c, wx, 27, front_z(c, wx, 27) + 0 if front_z(c, wx, 27) else zf, w=6, h=6)
    window(c, cx, 33, zf, w=8, h=6)
    return c


def melon_house():
    c = Canvas("melon_house", seed=4)
    R, D, cx = 30, 44, 31
    rng = random.Random(4)
    for z in range(D):
        face = z in (0, 1, D - 1, D - 2)
        for x in range(cx - R, cx + R + 1):
            for y in range(0, R + 1):
                r = math.hypot(x - cx, y)
                if r > R:
                    continue
                if not face and r < R - 2.5:
                    continue
                if r > R - 2.2:
                    a = math.atan2(y, x - cx)
                    col = "#2f7d2e" if int(a / 0.16) % 2 else "#4caf50"
                elif r > R - 3.6:
                    col = "#d8f0b0"
                else:
                    col = "#f0444f"
                c.set((x, y, z), col)
    # seeds on the cut faces
    for z in (D - 1, 0):
        for _ in range(48):
            a = rng.uniform(0.15, math.pi - 0.15)
            r = rng.uniform(8, R - 7)
            x, y = round(cx + math.cos(a) * r), round(math.sin(a) * r)
            if abs(x - cx) < 8 and y < 25:
                continue
            c.set((x, y, z), "#1a1a1a")
            c.set((x, y + 1, z), "#1a1a1a")
    door(c, cx, D, y0=0, col="#b02a35", frame="#2f7d2e")
    window(c, cx - 16, 16, D, w=6, h=6, frame="#2f7d2e")
    window(c, cx + 16, 16, D, w=6, h=6, frame="#2f7d2e")
    return c


def bread_house(bitten=False):
    c = Canvas("bread_house_bitten" if bitten else "bread_house", seed=5)
    W, D, H, cx = 54, 44, 24, 27
    crust, crust_d, crumb = "#c98b45", "#9a5a22", "#f3dca8"
    c.box((0, 0, 0), (W - 1, H, D - 1), crust, hollow=True)
    # domed top: half-ellipse over the width, along z
    for x in range(W):
        top = H + round(16 * math.sqrt(max(0.0, 1 - ((x - cx + 0.5) / (W / 2)) ** 2)))
        for z in range(D):
            for y in range(H, top + 1):
                if y == top or z in (0, D - 1) or x in (0, W - 1):
                    c.set((x, y, z), "#b8742f")
    # score marks across the top
    for k in range(4):
        z0 = 6 + k * 10
        for x in range(10, W - 10):
            top = H + round(16 * math.sqrt(max(0.0, 1 - ((x - cx + 0.5) / (W / 2)) ** 2)))
            z = z0 + (x - 10) // 8
            c.set((x, top, z), crust_d)
    # cut end at the front: crumb with a crust rim
    for x in range(W):
        top = H + round(16 * math.sqrt(max(0.0, 1 - ((x - cx + 0.5) / (W / 2)) ** 2)))
        for y in range(0, top + 1):
            rim = x < 2 or x > W - 3 or y > top - 2
            c.set((x, y, D - 1), crust if rim else crumb)
    rng = random.Random(9)
    for _ in range(40):  # air holes in the crumb
        x, y = rng.randint(4, W - 5), rng.randint(2, H + 10)
        c.set((x, y, D - 1), "#e6c88a")
    door(c, cx, D, col=DOOR)
    window(c, cx - 16, 16, D)
    window(c, cx + 16, 16, D)
    window(c, cx, 32, D, w=6, h=6)
    if bitten:
        # the chickens have been at the bottom corners
        for (bx, by, bz, r) in [(0, 3, D - 6, 6), (W - 1, 2, D - 10, 7), (4, 0, D - 1, 5), (W - 6, 1, D - 1, 4)]:
            for k in list(c.v):
                if math.dist(k, (bx, by, bz)) < r:
                    del c.v[k]
        c.scatter(((0, D), (W, D + 10)), 30, crumb)
    return c


def cookie_house():
    c = Canvas("cookie_house", seed=6)
    W, D, H, cx = 50, 42, 30, 25
    dough, dough_d, chip = "#d09a55", "#b98040", "#4a2a14"
    c.box((0, 0, 0), (W - 1, H, D - 1), dough, hollow=True)
    rng = random.Random(6)
    for k in list(c.v):
        if rng.random() < 0.18:
            c.v[k] = dough_d
    for _ in range(90):  # chocolate chips on the walls
        side = rng.choice(["f", "f", "l", "r"])
        y = rng.randint(1, H - 2)
        if side == "f":
            x = rng.randint(1, W - 3)
            if abs(x - cx) < 8 and y < 25:
                continue
            c.box((x, y, D - 1), (x + 1, y + 1, D), chip)
        else:
            z = rng.randint(1, D - 3)
            x = -1 if side == "l" else W
            c.box((x, y, z), (x, y + 1, z + 1), chip)
    # roof: a giant cookie
    c.cyl((cx, H + 1, D // 2), 32, 4, dough)
    c.cyl((cx, H + 4, D // 2), 31, 1, dough_d)
    for _ in range(40):
        a, r = rng.uniform(0, math.tau), rng.uniform(0, 28)
        x, z = cx + math.cos(a) * r, D // 2 + math.sin(a) * r
        c.box((x, H + 5, z), (x + 1, H + 5, z + 1), chip)
    # chimney: a little cookie stack
    for i in range(3):
        c.cyl((cx + 14, H + 5 + i * 2, D // 2 - 8), 4, 2, dough if i % 2 == 0 else dough_d)
    door(c, cx, D, col="#f4f1ea", frame=chip)
    window(c, cx - 15, 17, D, frame=chip)
    window(c, cx + 15, 17, D, frame=chip)
    return c


def broccoli_house():
    c = Canvas("broccoli_house", seed=7)
    W, D, H, cx = 40, 34, 26, 20
    stalk, stalk_d = "#9ccc65", "#7cb342"
    c.box((0, 0, 0), (W - 1, H, D - 1), stalk, hollow=True)
    for k in list(c.v):
        if k[0] % 6 == 0 or k[2] % 6 == 0:
            c.v[k] = stalk_d
    rng = random.Random(7)
    for _ in range(26):  # florets
        x, z = rng.uniform(-6, W + 6), rng.uniform(-4, D + 2)
        y = H + rng.uniform(4, 14)
        r = rng.uniform(7, 11)
        col = rng.choice(["#2e7d32", "#388e3c", "#43a047", "#1b5e20"])
        c.sphere((x, y, z), r, col, hollow=True)
    door(c, cx, D, col="#6d8f3a", frame="#33691e")
    window(c, cx - 12, 16, D, w=6, h=6, frame="#33691e")
    window(c, cx + 12, 16, D, w=6, h=6, frame="#33691e")
    return c


def toast_house():
    c = Canvas("toast_house", seed=8)
    W, D, H, cx = 52, 34, 36, 26
    crust, toast, toast_d = "#8a4a1c", "#d99a4e", "#c4843a"
    rng = random.Random(8)
    for x in range(W):
        bump = round(14 * math.sqrt(max(0.0, 1 - ((x - cx + 0.5) / (W / 2 + 2)) ** 2)))
        top = H + bump
        for z in range(D):
            for y in range(top + 1):
                edge = x < 3 or x > W - 4 or y > top - 3
                face = z in (0, D - 1)
                if not (face or edge or y == top or x in (0, W - 1)):
                    continue
                if face and not edge:
                    col = toast_d if rng.random() < 0.25 else toast
                else:
                    col = crust
                c.set((x, y, z), col)
    # butter melting on the top
    c.box((cx - 8, H + 15, D // 2 - 6), (cx + 8, H + 18, D // 2 + 6), "#ffe680")
    c.box((cx - 10, H + 14, D // 2 - 8), (cx + 10, H + 14, D // 2 + 8), "#fff2b0")
    door(c, cx, D, col="#f4f1ea", frame=crust)
    window(c, cx - 15, 17, D, frame=crust)
    window(c, cx + 15, 17, D, frame=crust)
    window(c, cx, 34, D, w=6, h=6, frame=crust)
    return c


def lone_door():
    c = Canvas("lone_door", seed=9)
    door(c, 7, 0, col="#f4f1ea", frame="#8a4a1c")
    c.box((0, 0, -2), (14, 0, 0), "#8a4a1c")  # threshold
    rng = random.Random(9)
    for _ in range(26):  # toast crumbs all over the empty lot
        c.set((rng.randint(-24, 38), 0, rng.randint(-26, 10)), rng.choice(["#d99a4e", "#8a4a1c", "#c4843a"]))
    return c


def cake_house():
    c = Canvas("cake_house", seed=10)
    cx = cz = 32
    pink, pink_d, white = "#ff9ec7", "#f27aae", "#fff4f8"
    tiers = [(31, 20, pink), (23, 16, white), (15, 14, pink)]
    rng = random.Random(10)
    y = 0
    for i, (r, h, col) in enumerate(tiers):
        c.cyl((cx, y, cz), r, h, col, hollow=True)
        c.cyl((cx, y + h - 1, cz), r, 1, col)
        drip = white if col != white else pink_d
        c.cyl((cx, y + h - 1, cz), r + 0.6, 1, drip, hollow=True)
        for k in range(int(r * 1.6)):  # frosting drips
            a = k / int(r * 1.6) * math.tau
            x, z = cx + math.cos(a) * (r + 0.6), cz + math.sin(a) * (r + 0.6)
            n = rng.randint(1, 6)
            c.box((x, y + h - 1 - n, z), (x, y + h - 1, z), drip)
        for _ in range(int(r * 2.5)):  # sprinkles on the ledge
            a, rr = rng.uniform(0, math.tau), rng.uniform(0, r - 1)
            c.set((cx + math.cos(a) * rr, y + h, cz + math.sin(a) * rr), rng.choice(["#e53935", "#3aa0e0", "#ffd23f", "#2fb36b", "#8e5bd6"]))
        y += h
    for k in range(5):  # candles
        a = k / 5 * math.tau
        x, z = cx + math.cos(a) * 9, cz + math.sin(a) * 9
        for j in range(8):
            c.set((x, y + j, z), "#e53935" if j % 2 else "#ffffff")
        c.set((x, y + 8, z), "#ffb300")
        c.set((x, y + 9, z), "#ffe680")
    c.sphere((cx, y + 3, cz), 3.2, "#d81b3c")  # cherry
    c.set((cx, y + 7, cz), "#2f7d2e")
    door(c, cx, cz + 31, col="#ffffff", frame=pink_d)
    window(c, cx - 16, 12, cz + 27, w=6, h=6, frame=pink_d)
    window(c, cx + 16, 12, cz + 27, w=6, h=6, frame=pink_d)
    window(c, cx, 28, cz + 23, w=6, h=6, frame=pink)
    return c


def chicken(peck):
    c = Canvas("chicken_peck" if peck else "chicken")
    c.box((0, 3, 0), (5, 8, 7), "#f4f4f4")
    c.box((1, 9, 0), (4, 9, 1), "#e6e6e6")  # tail
    if peck:
        c.box((1, 1, 7), (4, 5, 10), "#f4f4f4")
        c.box((2, 0, 11), (3, 1, 12), "#ffb300")
        c.box((2, 0, 10), (3, 0, 10), "#e53935")
    else:
        c.box((1, 7, 6), (4, 12, 8), "#f4f4f4")
        c.box((2, 9, 9), (3, 10, 10), "#ffb300")
        c.box((2, 7, 9), (3, 8, 9), "#e53935")
        c.set((1, 11, 8), "#111111")
        c.set((4, 11, 8), "#111111")
    c.box((1, 0, 3), (1, 2, 3), "#ffb300")
    c.box((4, 0, 3), (4, 2, 3), "#ffb300")
    return c


def sign(text, board="#c08552", ink="#3a2010"):
    """Wooden sign on a post with pixel letters (3x5 font)."""
    font = {
        "F": ["###", "#..", "##.", "#..", "#.."], "O": ["###", "#.#", "#.#", "#.#", "###"],
        "R": ["##.", "#.#", "##.", "#.#", "#.#"], "S": ["###", "#..", "###", "..#", "###"],
        "A": ["###", "#.#", "###", "#.#", "#.#"], "L": ["#..", "#..", "#..", "#..", "###"],
        "E": ["###", "#..", "##.", "#..", "###"], " ": ["...", "...", "...", "...", "..."],
    }
    c = Canvas("sign_" + text.replace(" ", "_").lower())
    w = len(text) * 4 + 3
    c.box((w // 2 - 1, 0, 0), (w // 2, 14, 1), "#6e4326")
    c.box((0, 14, 0), (w - 1, 22, 1), board)
    for i, ch in enumerate(text):
        for row, bits in enumerate(font[ch]):
            for col, b in enumerate(bits):
                if b == "#":
                    c.set((2 + i * 4 + col, 20 - row, 2), ink)
    return c


def tumbleweed():
    c = Canvas("tumbleweed", seed=11)
    c.sphere((4, 4, 4), 4.2, "#a1887f", hollow=True, where=lambda x, y, z: (x + y * 2 + z) % 3 != 0)
    return c


# ------------------------------------------------------------------ world
def street_world(seed=12) -> Canvas:
    """A village street along x (block z 22..23) with house lots on its north side, a hedge and
    trees behind the houses and a few trees across the street."""
    w = Canvas("Breakfast street", seed=seed, keep_origin=True)
    rng = random.Random(seed)
    N = 74
    for x in range(N):
        for z in (22, 23):
            w.set((x, 0, z), PATH if rng.random() > 0.12 else "#a88c58")
    for i in range(6):  # garden paths from each door to the street
        x = LOT_X[i]
        for z in range(18, 22):
            w.set((x, 0, z), PATH)
            w.set((x - 1, 0, z), PATH)
    for x in range(N):  # hedge behind the lots
        if rng.random() < 0.92:
            w.set((x, 1, 6), LEAVES_D if rng.random() < 0.4 else LEAVES)
    for k in range(18):
        x = 2 + k * 4 + rng.randint(-1, 1)
        (world_oak if rng.random() < 0.6 else world_birch)(w, rng, x, rng.randint(1, 4))
    for x in (3, 70):  # trees at the ends of the street
        world_oak(w, rng, x, 15)
    for k in range(7):  # trees across the street, well back
        world_oak(w, rng, 5 + k * 10 + rng.randint(-2, 2), 36 + rng.randint(0, 3))
    return w


LOT_X = [8 + i * 11 for i in range(6)]  # block x of each lot's centre


# ------------------------------------------------------------------ the episode
def breakfast():
    s = Story("breakfast", "", "", style="tale", ambience=("birds", "wind"))
    s.world = street_world()
    v = lambda b: b * B
    lot = [v(x + 0.5) for x in LOT_X]
    HZ = v(13)  # house centre z
    FRONT = v(17.2)  # around the front walls
    YARD = v(19.5)  # front yard, where people stand
    STREET = v(23)

    names = ["pancake", "melon", "bread", "cookie", "broccoli", "toast"]
    makers = [pancake_house, melon_house, bread_house, cookie_house, broccoli_house, toast_house]
    houses = {}
    depth = {"pancake": 58, "melon": 44, "bread": 44, "cookie": 42, "broccoli": 34, "toast": 34}
    width = {"pancake": 58, "melon": 62, "bread": 54, "cookie": 50, "broccoli": 40, "toast": 52}
    for i, (n, mk) in enumerate(zip(names, makers)):
        # every house's front wall lines up at FRONT
        z = FRONT - depth[n] / 2
        houses[n] = s.prop(f"{n}_house", mk()).show(0, lot[i], 0, z)
        s.solid(lot[i] - width[n] / 2, FRONT - depth[n], lot[i] + width[n] / 2, FRONT, 60)
    bitten = s.prop("bread_house_bitten", bread_house(True))
    door_only = s.prop("lone_door", lone_door())
    cake = s.prop("cake_house", cake_house())
    sale = s.prop("sign_for_sale", sign("FOR SALE")).show(0, lot[4] + 20, 0, YARD + 2)
    s.solid(lot[4] + 17, YARD + 1, lot[4] + 23, YARD + 3, 22)
    L = dict(zip(names, lot))

    me = s.actor("steve", L["toast"] - 8, YARD, colors=ME, scale=0.8, name="me", speed=11)
    mom = s.actor("alex", L["pancake"] - 6, YARD, colors=MOM, name="mom", speed=9)
    bro = s.actor("steve", L["melon"] + 8, YARD, colors=BRO, scale=0.65, name="brother", speed=10)
    gpa = s.actor("steve", L["bread"] + 10, YARD, colors=GRANDPA, name="grandpa", speed=6)
    nbr = s.actor("steve", L["cookie"] + 2, FRONT + 4, name="neighbor", speed=9)
    # the cookie queue: from the door down the garden path and along the street
    queue_spots = [(L["cookie"] - 1, FRONT + 12), (L["cookie"] - 1, FRONT + 20), (L["cookie"] - 1, STREET - 2),
                   (L["cookie"] + 8, STREET + 2), (L["cookie"] + 17, STREET + 3)]
    kids = [s.actor("steve", x, z, colors=KIDS[k], scale=0.72, name=f"kid{k}", speed=9) for k, (x, z) in enumerate(queue_spots)]
    for k in kids:
        k.face(L["cookie"], FRONT)
    nbr.until(0).face(L["cookie"], YARD + 20)

    # chickens pecking at grandpa's bread house: two frames flipped like a flip-book
    hens = [(L["bread"] - 24, FRONT + 4, 0.0), (L["bread"] - 16, FRONT + 6, 0.13), (L["bread"] + 22, FRONT + 5, 0.27)]
    for (x, z, ph) in hens:
        up, down = s.prop("chicken", chicken(False)), s.prop("chicken_peck", chicken(True))
        t, k = 0.0, 0
        while t < 90:
            on, off = (down, up) if k % 3 == 0 else (up, down)
            on.show(t + ph, x, 0, z, yaw=180)
            off.hide(t + ph)
            t += 0.22
            k += 1
        s.solid(x - 4, z - 6, x + 4, z + 6, 14)

    GAP = 0.28
    beats = []

    def beat(text, gap=GAP):
        t0 = beats[-1][1] if beats else 0.0
        end = s.say(t0, text)
        beats.append((t0, end + gap))
        return t0, end + gap

    cam = s.cam

    # 1. the rule: fly along the street
    t0, t1 = beat("[excited] In my village, your house is made of whatever you ate for breakfast!")
    cam.shot(t0, t1, lambda t: (L["melon"] + 150 * (t - t0) / (t1 - t0), HZ + 10), dist=250, elev_deg=20, yaw0_deg=48, yaw1_deg=34,
             height=22, dist1=230, smooth=1.0)
    mom.until(t0).walk((L["pancake"] - 6, STREET - 4), (L["pancake"] - 14, STREET - 4)).until(t1)

    # 2. mom & pancakes
    t0, t1 = beat("My mom eats pancakes!")
    mom.teleport(t0, L["pancake"] - 10, YARD + 2).face(L["pancake"], YARD + 60)
    mom.act("eat", 1.0, item="pancake").act("wave", t1 - t0 - 1.0).mood(t0, t1, "happy")
    cam.shot(t0, t1, (L["pancake"] - 8, YARD), dist=80, elev_deg=8, yaw0_deg=-8, yaw1_deg=4, height=18, dist1=70, subjects=(mom,))

    # 3. the pancake house, crane up to the butter roof
    t0, t1 = beat("[excited] So she lives in a giant stack of pancakes. With a butter roof!")
    mom.until(t0).act("wave", t1 - t0).mood(t0, t1, "happy")
    cam.shot(t0, t1, (L["pancake"], FRONT - 10), dist=120, elev_deg=8, yaw0_deg=-14, yaw1_deg=8, height=16, height1=46, dist1=118, subjects=(mom,))

    # 4. brother & watermelon
    t0, t1 = beat("My little brother only eats watermelon.")
    bro.teleport(t0, L["melon"] + 10, YARD).face(L["melon"] + 10, YARD + 60)
    bro.act("eat", t1 - t0, item="melon").mood(t0, t1, "happy")
    cam.shot(t0, t1, (L["melon"] + 10, YARD), dist=50, elev_deg=8, yaw0_deg=10, yaw1_deg=-4, height=10, dist1=44, subjects=(bro,))

    # 5. sticky, seeds: he walks to the wall and gets stuck
    t0, t1 = beat("[laughs] His house is sticky! And full of seeds.")
    bro.until(t0).walk((L["melon"] + 18, FRONT + 4)).face(L["melon"] + 18, FRONT - 4)
    bro.act("push", t1 - bro.clock).mood(t0 + 0.8, t1, "shock")
    cam.shot(t0, t1, (L["melon"] + 14, FRONT + 2), dist=64, elev_deg=12, yaw0_deg=24, yaw1_deg=12, height=14, dist1=56, subjects=(bro,))

    # 6. grandpa & bread
    t0, t1 = beat("Grandpa has eaten bread every morning for fifty years.")
    gpa.teleport(t0, L["bread"] + 6, YARD + 2).face(L["bread"] + 6, YARD + 60)
    gpa.act("eat", t1 - t0, item="bread").mood(t0, t1, "happy")
    cam.shot(t0, t1, (L["bread"] + 3, YARD), dist=92, elev_deg=10, yaw0_deg=-8, yaw1_deg=4, height=22, dist1=66, subjects=(gpa,))

    # 7. the chickens love his house (it gets bitten)
    t0, t1 = beat("The chickens love his house. [laughs] Maybe a little too much.")
    houses["bread"].hide(t0)
    bitten.show(t0, L["bread"], 0, FRONT - 22)
    gpa.until(t0).face(L["bread"] - 20, FRONT + 4)
    gpa.act("shock", t1 - t0).mood(t0 + 1.0, t1, "shock")
    cam.shot(t0, t1, (L["bread"] - 12, FRONT + 4), dist=60, elev_deg=14, yaw0_deg=-30, yaw1_deg=-16, height=10, dist1=52, subjects=(gpa,))

    # 8. the neighbor & cookies
    t0, t1 = beat("Our neighbor ate cookies once.")
    nbr.until(t0).act("wave", t1 - t0).mood(t0, t1, "happy")
    cam.shot(t0, t1, (L["cookie"] + 2, FRONT + 4), dist=70, elev_deg=10, yaw0_deg=18, yaw1_deg=6, height=18, subjects=(nbr,))

    # 9. a line outside his door, every day: dolly along the queue
    t0, t1 = beat("[excited] Now there's a line outside his door. Every. Single. Day!")
    for k in kids:
        k.until(t0).mood(t0, t1, "happy")
    nbr.until(t0).act("idle", t1 - t0)
    cam.shot(t0, t1, lambda t: (L["cookie"] + 20 - 26 * (t - t0) / (t1 - t0), STREET - 10), dist=96, elev_deg=20, yaw0_deg=40, yaw1_deg=20, height=12,
             smooth=1.0, subjects=tuple(kids) + (nbr,))

    # 10-11. nobody eats broccoli: an empty lot, a tumbleweed, a FOR SALE sign
    t0, t1 = beat("[whispers] Nobody eats broccoli.")
    s.prop("tumbleweed", tumbleweed()).show(t0, L["broccoli"] - 50, 0, YARD + 6).show(t1 + 2.5, L["broccoli"] + 60, 0, YARD + 10)
    cam.shot(t0, t1, (L["broccoli"], FRONT - 10), dist=120, elev_deg=8, yaw0_deg=4, yaw1_deg=-4, height=24, dist1=112)
    t0, t1 = beat("That's why the broccoli house is always empty.")
    cam.shot(t0, t1, (L["broccoli"] + 20, YARD + 2), dist=70, elev_deg=8, yaw0_deg=-20, yaw1_deg=-8, height=16, dist1=46)

    # 12. me & toast
    t0, t1 = beat("[excited] Me? I eat toast! Crispy, warm, perfect.")
    me.until(t0).face(L["toast"] - 8, YARD + 60)
    me.act("eat", t1 - t0 - 0.9, item="toast").mood(t0, t1, "happy")
    me.act("cheer", 0.9)
    cam.shot(t0, t1, (L["toast"] - 6, YARD), dist=80, elev_deg=8, yaw0_deg=-14, yaw1_deg=4, height=17, dist1=52, subjects=(me,))

    # 13-14. late for school: out of the door and down the street, no breakfast
    t0, t1 = beat("But this morning, I was late for school...")
    me.teleport(t0, L["toast"], FRONT + 5)
    me.walk((L["toast"], STREET), (L["toast"] - 60, STREET), speed=26).mood(t0, t1 + 4, "shock")
    cam.shot(t0, t1, lambda t: me.position_at(t), dist=70, elev_deg=14, yaw0_deg=20, yaw1_deg=-10, height=10, subjects=(me,))
    t0, t1 = beat("[nervous] So I skipped breakfast.")
    me.until(t0).walk((L["toast"] - 140, STREET), speed=26)
    cam.shot(t0, t1, lambda t: me.position_at(t), dist=60, elev_deg=8, yaw0_deg=-60, yaw1_deg=-75, height=10, subjects=(me,))

    # 15-16. home: the house is gone, only the door is left
    t0, t1 = beat("[shocked] When I got home, my house was gone!", gap=0.4)
    houses["toast"].hide(t0)
    door_only.show(t0, L["toast"], 0, FRONT)
    me.teleport(t0, L["toast"] + 16, STREET - 10)
    me.walk((L["toast"] + 12, YARD + 8), speed=14).face(L["toast"], FRONT)
    me.act("shock", t1 - me.clock).mood(me.clock, t1 + 3, "shock")
    cam.shot(t0, t1, (L["toast"] + 6, FRONT + 10), dist=96, elev_deg=12, yaw0_deg=-18, yaw1_deg=-8, height=16, dist1=80, subjects=(me,))
    t0, t1 = beat("[sad] Only the door was left.")
    me.until(t0).act("sad", t1 - t0).mood(t0, t1, "sad")
    cam.shot(t0, t1, (L["toast"] + 6, FRONT + 6), dist=60, elev_deg=6, yaw0_deg=-20, yaw1_deg=-28, height=13, dist1=54, subjects=(me,))

    # 17. sleeping at grandpa's, with the chickens
    t0, t1 = beat("[sighs] So tonight, I'm sleeping at Grandpa's. With the chickens.")
    me.teleport(t0, L["bread"] - 8, YARD).face(L["bread"] - 8, YARD + 60)
    gpa.teleport(t0, L["bread"] + 8, YARD).face(L["bread"] + 8, YARD + 60)
    me.act("sad", t1 - t0).mood(t0, t1, "cry")
    gpa.act("wave", t1 - t0).mood(t0, t1, "happy")
    cam.shot(t0, t1, (L["bread"] - 6, YARD - 2), dist=84, elev_deg=10, yaw0_deg=-10, yaw1_deg=2, height=16, dist1=74, subjects=(me, gpa))

    # 18. but tomorrow... (back at the empty lot, the idea arrives)
    t0, t1 = beat("[mischievously] But tomorrow...", gap=0.2)
    me.teleport(t0, L["toast"] + 6, YARD + 12).face(L["toast"] + 6, YARD + 60)
    me.act("idle", t1 - t0).mood(t0, t1, "sad")
    cam.shot(t0, t1, (L["toast"] + 6, YARD + 12), dist=34, elev_deg=6, yaw0_deg=4, yaw1_deg=0, height=11, dist1=30, subjects=(me,))

    # 19. a whole birthday cake: the cake house builds itself, fanfare
    t0, t1 = beat("[excited] I'm eating a whole birthday cake!", gap=0.0)
    me.until(t0).face(L["toast"], FRONT)
    me.act("cheer", t1 - t0 + 9.0).mood(t0, t1 + 9.0, "happy")
    door_only.hide(t0 + 0.6)
    cake.build(t0 + 0.3, L["toast"], 0, FRONT - 32, secs=2.6)
    s.sfx.append([round(t0 + 3.0, 3), "fanfare"])
    # like & subscribe: the card pops in over the finished cake house, the narrator asks
    cta = t0 + 3.4
    cta_end = s.say(cta + 0.2, "[excited] Like and subscribe for more crazy villages!")
    s.cta = cta
    s.sfx += [[round(cta, 3), "pop"], [round(cta + 0.25, 3), "pop"], [round(cta + 1.0, 3), "bloop"], [round(cta + 1.8, 3), "chime"]]
    end = max(cta_end + 0.8, cta + 3.2)
    cam.shot(t0, end, (L["toast"] + 2, FRONT - 6), dist=150, elev_deg=12, yaw0_deg=14, yaw1_deg=-8, height=30, dist1=140, subjects=(me,))
    s.duration = end
    for a in s.actors:
        a.until(end)
    s.cam.keys.sort(key=lambda k: (k[0], k[7]))
    s.check()
    s.write()


TALES = {"breakfast": breakfast}

if __name__ == "__main__":
    names = [a for a in sys.argv[1:] if not a.startswith("--")]
    for name in names or list(TALES):
        TALES[name]()
