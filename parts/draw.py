"""いちばん小さい図形。名前の頭に !! を付け、スライドをまたいで同じ図形として動かす。"""
import re

from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE
from pptx.enum.shapes import MSO_SHAPE as S
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

from . import theme
from .theme import FONT

ALIGN = {"left": PP_ALIGN.LEFT, "center": PP_ALIGN.CENTER, "right": PP_ALIGN.RIGHT}
SHAPES = {"round": S.ROUNDED_RECTANGLE, "rect": S.RECTANGLE, "oval": S.OVAL, "doc": S.FOLDED_CORNER,
          "bubble-left": S.ROUNDED_RECTANGULAR_CALLOUT, "bubble-right": S.ROUNDED_RECTANGULAR_CALLOUT}
ARROWS = {"right": S.RIGHT_ARROW, "left": S.LEFT_ARROW, "up": S.UP_ARROW, "down": S.DOWN_ARROW}


def rgb(h):
    return RGBColor.from_string(h)


def _font(run, size, color, bold, mark=None, strike=False):
    f = run.font
    f.size, f.bold, f.name = Pt(size), bold, FONT
    f.color.rgb = rgb(color or theme.TXT)
    pr = run._r.get_or_add_rPr()
    if strike:                                   # 文字の書式の取り消し線。文字と一緒に動くので、ずれない
        pr.set("strike", "sngStrike")
    if mark:                                     # 文字の下に引く、蛍光ペンの色
        hl = pr.makeelement(qn("a:highlight"), {}); hl.append(hl.makeelement(qn("a:srgbClr"), {"val": mark}))
        pr.find(qn("a:solidFill")).addnext(hl)
    for tag in ("a:ea", "a:cs"):
        el = pr.find(qn(tag))
        if el is None:
            el = pr.makeelement(qn(tag), {}); pr.append(el)
        el.set("typeface", FONT)


ACCENT = re.compile(r"\{(\w+):([^{}]*)\}")
ROLES = {"g": "green", "o": "orange", "r": "red", "b": "blue", "y": "gold", "m": "orange"}


def accents(t, o):
    """文の中の {o:強調} を、色の付いた文字に分ける。{m:…} は蛍光ペンを、{s:…} は取り消し線を引く。"""
    out, at = [], 0
    for m in ACCENT.finditer(t):
        if m[1] == "s":
            out += [(t[at:m.start()], o), (m[2], {**o, "color": theme.TONES["gray"][0], "strike": True})]
            at = m.end()
        if m[1] in ROLES:
            c, mark = theme.TONES[ROLES[m[1]]][0], theme.MARK if m[1] == "m" else None
            out += [(t[at:m.start()], o), (m[2], {**o, "color": theme.readable(c, mark, 3.2) if mark else c, "bold": True, "mark": mark})]
            at = m.end()
    return [x for x in out + [(t[at:], o)] if x[0]] or [(t, o)]


def fill_text(tf, paras, size, color, bold, align, line=None):
    """paras: 文字列、または段落のリスト。段落は文字列か [(文字, {size, color, bold})]。"""
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    for i, p in enumerate([paras] if isinstance(paras, str) else paras):
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        para.alignment = ALIGN[align]
        if line:
            para.line_spacing = line
        for t, o in [x for q in ([(p, {})] if isinstance(p, str) else p) for x in accents(*q)]:
            r = para.add_run(); r.text = t
            _font(r, o.get("size", size), o.get("color", color), o.get("bold", bold), o.get("mark"), o.get("strike"))


def shape(s, name, x, y, w, h, fill=None, line=None, kind=S.ROUNDED_RECTANGLE, paras=None, size=16, color=None,
          bold=True, align="center", pad=0.1, width=1.5, dash=False, rot=0, radius=0.1):
    b = s.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill:
        b.fill.solid(); b.fill.fore_color.rgb = rgb(fill)
    else:
        b.fill.background()
    if line:
        b.line.color.rgb = rgb(line); b.line.width = Pt(width)
        if dash:
            b.line.dash_style = MSO_LINE.DASH
    else:
        b.line.fill.background()
    b.shadow.inherit = False
    if kind == S.ROUNDED_RECTANGLE:
        b.adjustments[0] = radius
    b.rotation = rot
    b.name = "!!" + name
    if paras is not None:
        tf = b.text_frame
        tf.margin_left = tf.margin_right = Inches(pad)
        tf.margin_top = tf.margin_bottom = Inches(0.03)
        fill_text(tf, paras, size, color, bold, align)
    return b


def text(s, name, x, y, w, h, paras, size=16, color=None, bold=False, align="left", line=None):
    t = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = t.text_frame
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    fill_text(tf, paras, size, color, bold, align, line)
    t.name = "!!" + name
    return t


def person(s, name, x, y, k, color):
    shape(s, name + ".head", x + 0.15 * k, y, 0.3 * k, 0.3 * k, color, kind=S.OVAL)
    shape(s, name + ".body", x, y + 0.35 * k, 0.6 * k, 0.4 * k, color, kind=S.ROUND_2_SAME_RECTANGLE)


def robot(s, name, x, y, k, color):
    shape(s, name + ".antenna", x + 0.27 * k, y, 0.06 * k, 0.15 * k, color, kind=S.RECTANGLE)
    shape(s, name + ".face", x, y + 0.13 * k, 0.6 * k, 0.62 * k, color, radius=0.25)
    for i, ex in enumerate((0.14, 0.36)):
        shape(s, f"{name}.eye{i}", x + ex * k, y + 0.35 * k, 0.1 * k, 0.12 * k, theme.SOLID, kind=S.OVAL)


def arc(s, name, cx, cy, r, a0, a1, color, rot):
    """円周の一部。同じ形のまま回転だけを変えると、円に沿って動いて見える。"""
    b = shape(s, name, cx - r, cy - r, r * 2, r * 2, None, color, kind=S.ARC, width=8, rot=rot)
    av = b._element.spPr.find(qn("a:prstGeom")).find(qn("a:avLst"))
    for g in list(av):
        av.remove(g)
    for n, a in (("adj1", a0), ("adj2", a1)):
        av.append(av.makeelement(qn("a:gd"), {"name": n, "fmla": f"val {int((a % 360) * 60000)}"}))
    ln = b._element.spPr.find(qn("a:ln"))
    ln.append(ln.makeelement(qn("a:tailEnd"), {"type": "triangle"}))
