"""できた PPT の簡易プレビュー。9枚ずつ並べた PNG を作る。配置を見るためのもので、動きは見られない。

使い方: uv run tools/preview.py deck.pptx 出力先フォルダ
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont
from pptx import Presentation
from pptx.oxml.ns import qn

K, E = 60, 914400
FONTS = [("/Applications/Microsoft PowerPoint.app/Contents/Resources/DFonts/meiryo.ttc", "/Applications/Microsoft PowerPoint.app/Contents/Resources/DFonts/meiryob.ttc"),
         ("C:/Windows/Fonts/meiryo.ttc", "C:/Windows/Fonts/meiryob.ttc"),
         ("/System/Library/Fonts/ヒラギノ角ゴシック W3.ttc", "/System/Library/Fonts/ヒラギノ角ゴシック W6.ttc")]
FONT = next((f for f in FONTS if all(map(os.path.exists, f))), None)


def color(e):
    c = e.find(".//" + qn("a:srgbClr")) if e is not None else None
    return "#" + c.get("val") if c is not None else None


def arrow(g, x, y, w, h):
    """矢印の形。頭の長さは、PowerPoint の初期値（短い辺の半分）に合わせる。"""
    flat = g in ("rightArrow", "leftArrow"); L, T = (w, h) if flat else (h, w); a = min(L, min(w, h) / 2)
    p = [(0, T / 4), (L - a, T / 4), (L - a, 0), (L, T / 2), (L - a, T), (L - a, T * 3 / 4), (0, T * 3 / 4)]
    if g in ("leftArrow", "upArrow"):
        p = [(L - u, v) for u, v in p]
    return [(x + (u if flat else v), y + (v if flat else u)) for u, v in p]


def render(slide):
    im = Image.new("RGB", (800, 450), color(slide._element.find(".//" + qn("p:bg"))) or "#FFFFFF")
    for sh in slide.shapes:
        x, y, w, h = [v / E * K for v in (sh.left, sh.top, sh.width, sh.height)]
        lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay); sp = sh._element.spPr
        fill = color(sp.find(qn("a:solidFill"))); ln = sp.find(qn("a:ln")); lc = color(ln)
        lw = max(1, round(int(ln.get("w", 12700)) / 12700 * K / 72)) if lc else 0
        g = sp.find(qn("a:prstGeom")); g = g.get("prst") if g is not None else ""; b = (x, y, x + w, y + h)
        if g == "arc":
            a = [int(q.get("fmla").split()[1]) / 60000 for q in sp.iter(qn("a:gd"))]; d.arc(b, a[0], a[1], fill=lc, width=lw)
        elif g.endswith("Arrow"):
            d.polygon(arrow(g, x, y, w, h), fill=fill)
        elif g == "flowChartMerge":
            d.polygon([(x, y), (x + w, y), (x + w / 2, y + h)], fill=fill)
        elif g == "ellipse":
            d.ellipse(b, fill=fill, outline=lc, width=lw)
        elif fill or lc:
            d.rounded_rectangle(b, radius=4 if "ound" in g else 0, fill=fill, outline=lc, width=lw)
        if sh.has_text_frame and sh.text_frame.text.strip():
            tf = sh.text_frame; ml = tf.margin_left / E * K; mw = w - 2 * ml; L = []
            for p in tf.paragraphs:
                cur, cw, hh = [], 0, 0
                for r in p.runs:
                    px = r.font.size.pt * K / 72; f = ImageFont.truetype(FONT[bool(r.font.bold)], max(6, round(px)))
                    hh = max(hh, px * 1.5 * (p.line_spacing if isinstance(p.line_spacing, float) else 1))
                    for ch in r.text:
                        a = f.getlength(ch)
                        if cw + a > mw + 1:
                            L.append((cur, cw, hh, p.alignment)); cur, cw = [], 0
                        cur.append((ch, f, "#" + str(r.font.color.rgb), a, color(r._r.rPr.find(qn("a:highlight"))), r._r.rPr.get("strike") == "sngStrike")); cw += a
                L.append((cur, cw, hh or 12, p.alignment))
            ty = y + (h - sum(l[2] for l in L)) / 2
            for cur, cw, hh, al in L:
                tx = x + ml + ((mw - cw) / 2 if al == 2 else mw - cw if al == 3 else 0)
                for ch, f, c, a, m, st in cur:
                    if m:
                        d.rectangle((tx, ty + hh * .12, tx + a, ty + hh * .88), fill=m)
                    d.text((tx, ty + hh * .15), ch, font=f, fill=c)
                    if st:
                        d.line((tx, ty + hh * .52, tx + a, ty + hh * .52), fill=c, width=max(1, round(f.size / 14)))
                    tx += a
                ty += hh
        if sh.rotation:
            lay = lay.rotate(-sh.rotation, center=(x + w / 2, y + h / 2), resample=3)
        im.paste(lay, (0, 0), lay)
    return im


def preview(path, out):
    if not FONT:
        raise SystemExit("日本語の書体が見つからず、プレビューを作れません（PPT は使えます）")
    os.makedirs(out, exist_ok=True); ims = [render(s) for s in Presentation(path).slides]; made = []
    for k in range(0, len(ims), 9):
        sheet = Image.new("RGB", (2412, 1362), "white")
        for j, im in enumerate(ims[k:k + 9]):
            sheet.paste(im, (j % 3 * 806, j // 3 * 456))
        made.append(os.path.join(out, f"p{k // 9 + 1:02d}.png")); sheet.save(made[-1])
    return made


if __name__ == "__main__":
    print("\n".join(preview(sys.argv[1], sys.argv[2])))
