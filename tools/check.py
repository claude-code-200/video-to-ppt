"""できた PPT を計算で調べる。何も出なければ問題なし。

調べること：文字のはみ出し、枠の内側の余白と端のそろい、文字の読みやすさ、字幕の帯と端への重なり、図どうしの重なり、文字に重ねた線、名前の重複、変形の設定
使い方: uv run tools/check.py deck.pptx
"""
import math
import os
import sys
import unicodedata
from collections import Counter

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.oxml.ns import qn

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from parts.theme import contrast  # noqa: E402

E = 914400
FRAME = ("!!board", "!!capbg", "!!caption", "!!title", "!!tag")


def em(ch):
    return 1.0 if unicodedata.east_asian_width(ch) in "WFA" else 0.55


def need_height(sh):
    tf = sh.text_frame; w = (sh.width - tf.margin_left - tf.margin_right) / E; need = 0
    for p in tf.paragraphs:
        if not p.runs:
            continue
        size = max(r.font.size.pt for r in p.runs)
        length = sum(em(c) * r.font.size.pt / 72 for r in p.runs for c in r.text)
        need += max(1, math.ceil(length / w * 1.03)) * size / 72 * 1.5 * (p.line_spacing if isinstance(p.line_spacing, float) else 1)
    return need, (sh.height - tf.margin_top - tf.margin_bottom) / E


def fill(e):
    """その要素のすぐ下にある、塗りの色。"""
    f = e.find(qn("a:solidFill")) if e is not None else None
    c = f.find(qn("a:srgbClr")) if f is not None else None
    return c.get("val") if c is not None else None


def dim_text(sl):
    """背景との差が小さくて、読みにくい文字を探す。"""
    out, below = [], []
    bg = fill(sl._element.find(".//" + qn("p:bgPr"))) or "FFFFFF"
    for s in sl.shapes:
        own = fill(s._element.spPr); x, y = s.left + s.width / 2, s.top + s.height / 2
        back = own or next((c for c, a, b, w, h in reversed(below) if a <= x <= a + w and b <= y <= b + h), bg)
        if own:
            below.append((own, s.left, s.top, s.width, s.height))
        if s.has_text_frame:
            for r in (r for p in s.text_frame.paragraphs for r in p.runs if r.text.strip()):
                pr = r._r.rPr; hl = pr.find(qn("a:highlight")); b = hl[0].get("val") if hl is not None else back
                need = 3 if r.font.size.pt >= 18 or (r.font.bold and r.font.size.pt >= 14) else 4
                if fill(pr) and contrast(fill(pr), b) < need:
                    out.append(f"「{r.text[:15]}」の色が、背景と近くて読みにくい（{contrast(fill(pr), b):.1f}、{need} 以上にする）"); break
    return out


def drawn_strikes(sl):
    """文字の上に重ねた、細い線の図形を探す。PowerPoint での文字の位置と合わず、ずれて見える。"""
    out, words = [], [s for s in sl.shapes if s.has_text_frame and s.text_frame.text.strip()]
    for s in sl.shapes:
        if s.name in FRAME or not s.has_text_frame or s.text_frame.text.strip() or s.height / E > 0.1 or s.width / E < 0.3:
            continue
        for t in words:
            mid, half = (t.top + t.height / 2) / E, need_height(t)[0] / 2 * 0.8
            over = (min(s.left + s.width, t.left + t.width) - max(s.left, t.left)) / E
            if over > 0.3 and abs((s.top + s.height / 2) / E - mid) < half:
                out.append(f"線「{s.name[2:]}」が、文字「{t.text_frame.text[:15]}」に重なっている。取り消し線は、図形を重ねず {{s:…}} と書く"); break
    return out


def check(path):
    out = []
    for i, sl in enumerate(Presentation(path).slides, 1):
        for n, c in Counter(s.name for s in sl.shapes).items():
            if c > 1:
                out.append(f"{i}枚目：名前「{n[2:]}」が{c}つある。変形がずれる")
        if "morph" not in "".join(e.tag + "".join(x.tag for x in e.iter() if isinstance(x.tag, str)) for e in sl._element if isinstance(e.tag, str)):
            out.append(f"{i}枚目：変形の設定がない")
        solid, panels, plain = [], [], set()
        for s in sl.shapes:
            x, y, r, b = s.left / E, s.top / E, (s.left + s.width) / E, (s.top + s.height) / E; n = s.name[2:]
            if s.name not in FRAME and not n.startswith("prog") and (b > 6.12 or r > 12.8 or x < 0.5 or y < 1.5):
                out.append(f"{i}枚目：「{n}」が、図を置ける範囲から出ている（左{x:.2f} 上{y:.2f} 右{r:.2f} 下{b:.2f}）")
            if s.has_text_frame and not s.text_frame.text.strip() and s.name not in FRAME and r - x > 2 and b - y > 0.9:
                panels.append((n, x, y, r, b))
            if s.has_text_frame and s.text_frame.text.strip():
                need, have = need_height(s)
                if need > have * 1.02:
                    out.append(f"{i}枚目：「{s.text_frame.text[:20]}」が、箱に入らない（必要 {need:.2f}、箱 {have:.2f} インチ）")
                if s.shape_type == MSO_SHAPE_TYPE.TEXT_BOX:
                    plain.add(n)
                if s.name not in FRAME:
                    solid.append((n, x, y, r, b))
        out += [f"{i}枚目：{m}" for m in dim_text(sl) + drawn_strikes(sl)]
        for n, x, y, r, b in panels:
            inner = [q for q in solid + panels if q[0] != n and q[0] not in plain and q[1] >= x - .01 and q[2] >= y - .01 and q[3] <= r + .01 and q[4] <= b + .01]
            for side, at in (("左", 1), ("右", 3)):      # 線や塗りのある図の、わずかなずれだけを拾う。大きな差は、わざとずらしたものとみなす
                near = next(((p[0], q[0]) for k, p in enumerate(inner) for q in inner[k + 1:] if 0.015 < abs(p[at] - q[at]) < 0.12), None)
                if near:
                    out.append(f"{i}枚目：枠「{n}」の中で、「{near[0]}」と「{near[1]}」の{side}端が、わずかにずれている")
            for m, x2, y2, r2, b2 in solid:
                gap = min(x2 - x, r - r2, b - b2)
                if x2 >= x - .01 and r2 <= r + .01 and y2 >= y - .01 and b2 <= b + .01 and gap < 0.09:
                    out.append(f"{i}枚目：枠「{n}」と中の「{m}」の間が、せますぎる（{max(0, gap):.2f} インチ）")
        for k, (n, x, y, r, b) in enumerate(solid):
            for m, x2, y2, r2, b2 in solid[k + 1:]:
                ox, oy = min(r, r2) - max(x, x2), min(b, b2) - max(y, y2)
                inside = (x >= x2 - .01 and y >= y2 - .01 and r <= r2 + .01 and b <= b2 + .01) or (x2 >= x - .01 and y2 >= y - .01 and r2 <= r + .01 and b2 <= b + .01)
                if ox > 0.05 and oy > 0.05 and not inside:
                    out.append(f"{i}枚目：「{n}」と「{m}」が重なっている")
    return out


if __name__ == "__main__":
    r = check(sys.argv[1]); print("\n".join(r) or "問題なし"); sys.exit(bool(r))
