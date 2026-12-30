"""場面の一覧に書ける図の種類。

基本の図は位置を自分で決める。まとまった図は、項目を並べると位置が自動で決まる。
新しい種類は、関数を作って KINDS に足す。関数の引数が、そのまま書ける項目になる。
"""
import inspect
import math

from . import draw, theme
from .theme import AREA

AX, AY, AW, AH = AREA
_max = max


class SceneError(Exception):
    pass


def tone(t):
    if t not in theme.TONES:
        raise SceneError(f"色の役割「{t}」はありません。使えるもの：{'、'.join(theme.TONES)}")
    return theme.TONES[t]


def label(main, sub=None, size=18, color=None, sub_size=None):
    ps = [[(l, {"size": size, "color": color})] for l in str(main).split("\n")]
    if sub:
        ps += [[(l, {"size": sub_size or max(12, size - 4), "bold": False, "color": theme.SUB})] for l in str(sub).split("\n")]
    return ps


# ---------- 基本の図 ----------
def box(s, id, st, x, y, w, h, text="", sub=None, tone_="plain", shape="round", size=18, align="center", solid=False,
        dash=False, dim=False, rot=0):
    c, bg = tone(tone_)
    if shape not in draw.SHAPES:
        raise SceneError(f"形「{shape}」はありません。使えるもの：{'、'.join(draw.SHAPES)}")
    if dim:
        c, bg = theme.LINE, theme.CARD
    b = draw.shape(s, id, x, y, w, h, c if solid else bg, c, kind=draw.SHAPES[shape], dash=dash, rot=rot, align=align,
                   pad=0.1 if align == "center" else 0.25,
                   paras=label(text, sub, size, theme.SOLID if solid else (theme.MUTED if dim else theme.TXT)) if text or sub else None)
    if shape.startswith("bubble"):
        b.adjustments[0], b.adjustments[1] = (-0.58 if shape == "bubble-left" else 0.58), 0.1


def text(s, id, st, x, y, w, h, text, size=18, tone_=None, bold=False, align="left"):
    draw.text(s, id, x, y, w, h, str(text).split("\n"), size, tone(tone_)[0] if tone_ else theme.TXT, bold, align)


def person(s, id, st, x, y, scale=1.6, tone_="gold", label=None):
    draw.person(s, id, x, y, scale, tone(tone_)[0])
    if label:
        draw.text(s, id + ".label", x - 0.3, y + 0.78 * scale, 0.6 * scale + 0.6, 0.35, label, 14, tone(tone_)[0], True, "center")


def robot(s, id, st, x, y, scale=1.6, tone_="green", label=None):
    draw.robot(s, id, x, y, scale, tone(tone_)[0])
    if label:
        draw.text(s, id + ".label", x - 0.3, y + 0.78 * scale, 0.6 * scale + 0.6, 0.35, label, 14, tone(tone_)[0], True, "center")


def arrow(s, id, st, x, y, w=0.6, h=0.4, dir="right", tone_="gold", rot=0):
    if dir not in draw.ARROWS:
        raise SceneError(f"矢印の向き「{dir}」はありません。使えるもの：{'、'.join(draw.ARROWS)}")
    draw.shape(s, id, x, y, w, h, tone(tone_)[0], kind=draw.ARROWS[dir], rot=rot)


def link(s, id, st, from_, to, tone_="gold"):
    """2つの図の間に矢印を置く。相手が動けば、矢印も付いてくる。"""
    def rect(i):
        e = st.get(i)
        if not e or any(k not in e for k in "xywh"):
            raise SceneError(f"「{i}」がないか、位置（x y w h）を持たない図です")
        return e["x"], e["y"], e["w"], e["h"]
    ax, ay, aw, ah = rect(from_); bx, by, bw, bh = rect(to)
    dx, dy = (bx + bw / 2) - (ax + aw / 2), (by + bh / 2) - (ay + ah / 2)
    gapx = (bx - ax - aw) if dx > 0 else (ax - bx - bw)
    gapy = (by - ay - ah) if dy > 0 else (ay - by - bh)
    if max(gapx, gapy) < 0.3:
        raise SceneError(f"「{from_}」と「{to}」の間がせまく、矢印を置けません（0.3 インチ以上あける）")
    if gapx >= gapy:
        x0 = ax + aw if dx > 0 else bx + bw
        cy = (max(ay, by) + min(ay + ah, by + bh)) / 2
        arrow(s, id, st, x0 + 0.08, cy - 0.17, gapx - 0.16, 0.34, "right" if dx > 0 else "left", tone_)
    else:
        y0 = ay + ah if dy > 0 else by + bh
        cx = (max(ax, bx) + min(ax + aw, bx + bw)) / 2
        arrow(s, id, st, cx - 0.17, y0 + 0.08, 0.34, gapy - 0.16, "down" if dy > 0 else "up", tone_)


def code(s, id, st, lines, x=AX, y=AY, w=AW, h=3.6, mark=(), size=16, tone_="plain"):
    draw.shape(s, id, x, y, w, h, theme.CODE, tone(tone_)[0], radius=0.03)
    draw.text(s, id + ".text", x + 0.3, y + 0.1, w - 0.6, h - 0.2,
              [[(l or " ", {"color": theme.CODEMARK if i in mark else theme.CODETXT, "bold": i in mark})] for i, l in enumerate(lines)], size)


def window(s, id, st, x, y, w, h, text="", tone_="blue", size=14):
    """題の付いた枠。先に書き、中の図は、左右と下を 0.25、上を 0.6 インチ以上あけて置く。h を変えると、開いて見える。"""
    c = tone(tone_)[0]
    if theme.BAR:                                # 題の帯を塗る見た目では、枠の線も帯の色にそろえる
        c = theme.BAR
    draw.shape(s, id, x, y, w, h, theme.CARD, c, radius=min(0.5, 0.1 / min(w, h)))
    if theme.BAR:
        b = draw.shape(s, id + ".bar", x, y, w, 0.48, c, c, kind=draw.S.ROUND_2_SAME_RECTANGLE); b.adjustments[0] = 0.1 / 0.48
    for i, t in enumerate(("FF6B5E", "FFC53D", "3DD68C")):
        draw.shape(s, f"{id}.dot{i}", x + 0.25 + i * 0.17, y + 0.2, 0.1, 0.1, t, kind=draw.S.OVAL)
    draw.text(s, id + ".name", x + 0.85, y + 0.05, w - 1.1, 0.4, text, size, "FFFFFF" if theme.BAR else c, True)
    draw.shape(s, id + ".line", x, y + 0.48, w, 0.015, c, kind=draw.S.RECTANGLE)


def icon(s, id, st, x, y, name, scale=1.0, tone_="green"):
    """小さな絵。name は doc、chat、chart、folder、building、clock、person、people、list、search、flag、table、mail、check、cross。大きさは約 0.5 インチ × scale。"""
    c = tone(tone_)[0]; k = 0.5 * scale; R, O = draw.S.RECTANGLE, draw.S.OVAL
    part = lambda n, a, b, w, h, f, kind=R: draw.shape(s, f"{id}.{n}", x + a * k, y + b * k, w * k, h * k, f, kind=kind)
    if name == "doc":
        part("body", 0.12, 0, 0.76, 1, c, draw.S.ROUNDED_RECTANGLE)
        for i, w in enumerate((0.48, 0.48, 0.28)):
            part(f"l{i}", 0.26, 0.24 + i * 0.22, w, 0.08, theme.SOLID)
    elif name == "chat":
        part("body", 0, 0.05, 1, 0.72, c, draw.S.ROUNDED_RECTANGLE); part("tail", 0.18, 0.7, 0.24, 0.26, c, draw.S.FLOWCHART_MERGE)
        for i in range(3):
            part(f"d{i}", 0.2 + i * 0.24, 0.35, 0.12, 0.12, theme.SOLID, O)
    elif name == "chart":
        for i, h in enumerate((0.45, 0.7, 1)):
            part(f"b{i}", 0.05 + i * 0.32, 1 - h, 0.24, h, c)
    elif name == "folder":
        part("tab", 0, 0.1, 0.45, 0.25, c, draw.S.ROUNDED_RECTANGLE); part("body", 0, 0.22, 1, 0.68, c, draw.S.ROUNDED_RECTANGLE)
    elif name == "building":
        part("body", 0.15, 0, 0.7, 1, c)
        for i in range(6):
            part(f"w{i}", 0.27 + i % 2 * 0.28, 0.14 + i // 2 * 0.26, 0.18, 0.14, theme.SOLID)
    elif name == "clock":
        part("body", 0, 0, 1, 1, c, O); part("h", 0.46, 0.2, 0.09, 0.36, theme.SOLID); part("m", 0.46, 0.47, 0.3, 0.09, theme.SOLID)
    elif name in ("person", "people"):
        for i, (a, z) in enumerate(((0.05, 0.9),) if name == "person" else ((0, 0.47), (0.53, 0.47))):
            part(f"h{i}", a + 0.29 * z, 1 - z, 0.42 * z, 0.42 * z, c, O); part(f"b{i}", a, 1 - 0.5 * z, z, 0.5 * z, c, draw.S.ROUND_2_SAME_RECTANGLE)
    elif name == "list":
        for i in range(3):
            part(f"d{i}", 0, 0.08 + i * 0.32, 0.2, 0.2, c, O); part(f"l{i}", 0.3, 0.11 + i * 0.32, 0.7, 0.14, c)
    elif name == "search":
        draw.shape(s, id + ".grip", x + 0.56 * k, y + 0.74 * k, 0.46 * k, 0.15 * k, c, rot=45); part("ring", 0, 0, 0.78, 0.78, c, O)
        part("glass", 0.14, 0.14, 0.5, 0.5, theme.SOLID, O)
    elif name == "flag":
        part("pole", 0.12, 0, 0.1, 1, c); part("cloth", 0.22, 0.05, 0.7, 0.5, c)
    elif name == "table":
        part("body", 0, 0.08, 1, 0.84, c, draw.S.ROUNDED_RECTANGLE)
        for i in range(4):
            part(f"c{i}", 0.1 + i % 2 * 0.43, 0.36 + i // 2 * 0.26, 0.37, 0.2, theme.SOLID)
    elif name == "mail":
        part("body", 0, 0.12, 1, 0.76, c, draw.S.ROUNDED_RECTANGLE); part("flap", 0.12, 0.2, 0.76, 0.4, theme.SOLID, draw.S.FLOWCHART_MERGE)
    elif name in ("check", "cross"):
        draw.shape(s, id, x, y, k, k, c, kind=O, paras="✓" if name == "check" else "×", size=round(20 * scale), color=theme.SOLID, pad=0)
    else:
        raise SceneError(f"絵「{name}」はありません。使えるもの：{icon.__doc__.split('name は ')[1].split('。')[0]}")


# ---------- まとまった図（show で出す数、active で目立たせる番号。番号は 0 から） ----------
def _items(items):
    return [i if isinstance(i, dict) else {"text": i} for i in items]


def _shown(items, show):
    return len(items) if show is None else show


def flow(s, id, st, items, show=None, active=None, x=AX, y=2.6, w=AW, h=1.3, tone_="green", size=18):
    """左から右への流れ。"""
    it = _items(items); n = len(it); g = 0.5; bw = (w - g * (n - 1)) / n
    for i, d in enumerate(it[:_shown(it, show)]):
        bx = x + i * (bw + g)
        box(s, f"{id}.{i}", st, bx, y, bw, h, d.get("text", ""), d.get("sub"), d.get("tone", tone_), size=size,
            dim=active is not None and active != i)
        if i:
            arrow(s, f"{id}.a{i}", st, bx - g + 0.1, y + h / 2 - 0.15, g - 0.2, 0.3, "right", "gray")


def cards(s, id, st, items, show=None, active=None, cols=None, x=AX, y=AY, w=AW, h=AH, tone_="blue", size=20):
    """同じ大きさの札を並べる。"""
    it = _items(items); n = len(it); cols = cols or min(n, 4); rows = math.ceil(n / cols); g = 0.25
    bw, bh = (w - g * (cols - 1)) / cols, (h - g * (rows - 1)) / rows
    for i, d in enumerate(it[:_shown(it, show)]):
        box(s, f"{id}.{i}", st, x + i % cols * (bw + g), y + i // cols * (bh + g), bw, bh, d.get("text", ""), d.get("sub"),
            d.get("tone", tone_), size=size, dim=active is not None and active != i)


def rows(s, id, st, items, show=None, active=None, x=AX, y=AY, w=AW, h=AH, head=2.9, tone_="green", size=17):
    """見出しと説明の行。"""
    it = _items(items); g = 0.14; bh = min(0.95, (h - g * (len(it) - 1)) / len(it))
    for i, d in enumerate(it[:_shown(it, show)]):
        by = y + i * (bh + g); dim = active is not None and active != i; t = d.get("tone", tone_)
        box(s, f"{id}.{i}.h", st, x, by, head, bh, d.get("text", ""), None, t, size=size, dim=dim)
        box(s, f"{id}.{i}.t", st, x + head + 0.15, by, w - head - 0.15, bh, d.get("sub", ""), None, "plain", size=size - 1, align="left", dim=dim)


def compare(s, id, st, left, right, show_left=None, show_right=None, x=AX, y=AY, w=AW, h=AH, size=17):
    """左右の比較。left と right は {text, tone, items}。0 なら見出しだけ、-1 なら出さない。"""
    bw = (w - 0.3) / 2; n = max(len(left["items"]), len(right["items"])); g = 0.15; bh = min(1.0, (h - 0.7 - g * n) / n)
    for k, (d, sh, t) in enumerate(((left, show_left, "orange"), (right, show_right, "green"))):
        if sh == -1:
            continue
        bx = x + k * (bw + 0.3); t = d.get("tone", t)
        draw.shape(s, f"{id}.{k}.h", bx, y, bw, 0.7, tone(t)[1], tone(t)[0], paras=label(d["text"], size=19, color=tone(t)[0]))
        for i, v in enumerate(d["items"][:_shown(d["items"], sh)]):
            box(s, f"{id}.{k}.{i}", st, bx, y + 0.7 + g + i * (bh + g), bw, bh, v, None, t, size=size)


def bars(s, id, st, items, max=None, show=None, x=AX, y=AY, w=AW, h=AH, head=2.6, tone_="blue", size=17):
    """横棒。items は {text, value, sub, tone}。value を変えると、棒が伸び縮みする。"""
    it = _items(items); top = max or _max(d["value"] for d in it); g = 0.3
    bh = min(0.9, (h - g * (len(it) - 1)) / len(it)); full = w - head - 2.3
    for i, d in enumerate(it[:_shown(it, show)]):
        by = y + i * (bh + g); c = tone(d.get("tone", tone_))[0]; bw = _max(0.06, full * d["value"] / top)
        draw.text(s, f"{id}.{i}.name", x, by, head - 0.2, bh, d.get("text", ""), size, theme.TXT, True, "right")
        draw.shape(s, f"{id}.{i}.bar", x + head, by, bw, bh, c, kind=draw.S.RECTANGLE)
        draw.text(s, f"{id}.{i}.val", x + head + bw + 0.2, by, 2.0, bh, d.get("sub", str(d["value"])), size + 2, c, True)


def ring(s, id, st, items, center=None, runner=None, active=None, x=3.65, y=3.8, r=1.75, bw=2.0, bh=0.72, tone_="green", size=16):
    """輪。runner に番号を入れると、その項目から次の項目へ矢印が回る。x と y は中心。"""
    it = _items(items); n = len(it)
    if not 3 <= n <= 6:
        raise SceneError("輪の項目は 3〜6 個にする")
    ang = [-90 + 360 / n * i for i in range(n)]
    pos = [(x + r * math.cos(math.radians(a)), y + r * math.sin(math.radians(a))) for a in ang]
    draw.shape(s, f"{id}.line", x - r, y - r, r * 2, r * 2, None, theme.LINE, kind=draw.S.OVAL, width=4)
    if runner is not None:
        gaps = []
        for i in range(n):
            free = [a for a in (ang[i] + d for d in range(int(360 / n) + 1))
                    if all(abs(x + r * math.cos(math.radians(a)) - px) > bw / 2 + 0.06 or abs(y + r * math.sin(math.radians(a)) - py) > bh / 2 + 0.06
                           for px, py in pos)]
            if len(free) < 12:
                raise SceneError("輪の項目どうしが近く、矢印を置けません（r を大きくするか、bw を小さくする）")
            gaps.append((free[0], free[-1]))
        mid = [(a + b) / 2 for a, b in gaps]; half = min(b - a for a, b in gaps) / 2
        k = runner % n
        draw.arc(s, f"{id}.runner", x, y, r, mid[0] - half, mid[0] + half, theme.TONES["gold"][0], (mid[k] - mid[0]) % 360)
    for i, d in enumerate(it):
        box(s, f"{id}.{i}", st, pos[i][0] - bw / 2, pos[i][1] - bh / 2, bw, bh, d.get("text", ""), None, d.get("tone", tone_),
            size=size, dim=active is not None and active != i)
    if center == "person":
        draw.person(s, f"{id}.center", x - 0.42, y - 0.55, 1.4, theme.TONES["gold"][0])
    elif center == "robot":
        draw.robot(s, f"{id}.center", x - 0.42, y - 0.55, 1.4, theme.TONES["green"][0])
    elif center:
        draw.text(s, f"{id}.center", x - 0.8, y - 0.4, 1.6, 0.8, str(center).split("\n"), 18, theme.TXT, True, "center")


def quiz(s, id, st, question, options, answer, reveal=False, x=AX, y=AY, w=AW, size=20):
    """予想を聞く問い。reveal を true にすると、答えが光る。answer は 0 から。"""
    if not 0 <= answer < len(options):
        raise SceneError("answer は、options の番号（0 から）にする")
    draw.shape(s, f"{id}.q", x, y, w, 1.1, theme.CARD2, None, paras=question, size=size + 2)
    n = len(options); bw = (w - 0.3 * (n - 1)) / n
    for i, o in enumerate(options):
        hit = reveal and i == answer
        box(s, f"{id}.{i}", st, x + i * (bw + 0.3), y + 1.5, bw, 1.4, f"{'ABCDEF'[i]}　{o}", None, "gold" if hit else "blue",
            size=size, dim=reveal and not hit)


def note(s, id, st, text, y=5.1, h=0.85, tone_="gold", size=22):
    """場面のまとめの帯。"""
    box(s, id, st, AX, y, AW, h, text, None, tone_, size=size)


KINDS = {f.__name__: f for f in (box, text, person, robot, arrow, link, window, icon, code, flow, cards, rows, compare, bars, ring, quiz, note)}
RENAME = {"tone": "tone_", "from": "from_"}


def params(kind):
    """その種類に書ける項目。{名前: 必須か}"""
    ps = list(inspect.signature(KINDS[kind]).parameters.values())[3:]
    back = {v: k for k, v in RENAME.items()}
    return {back.get(p.name, p.name): p.default is inspect.Parameter.empty for p in ps}


def render(s, el, state):
    KINDS[el["kind"]](s, el["id"], state, **{RENAME.get(k, k): v for k, v in el.items() if k not in ("id", "kind")})
