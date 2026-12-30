"""場面の一覧を確かめて、PPT にする。"""
import copy
import json
import os

from lxml import etree
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE as S
from pptx.util import Inches

from . import draw, kinds, theme
from .kinds import SceneError
from .theme import AREA, CAPTION, CAPTION_CHARS, SLIDE_H, SLIDE_W

META = {"title", "subtitle", "caption", "source", "advance", "theme"}
SOURCE = {"title", "author", "url", "own"}
SCENE = {"section", "title", "steps"}
NEAR, SPEED = 2, 7        # mixed：次の変化までこの秒数以内なら自動で進む。字幕は、1秒にこの字数で読めるだけ待つ
STEP = {"t", "caption", "note", "ms", "auto", "add", "set", "remove"}


def seconds(t):
    try:
        v = 0
        for p in str(t).split(":"):
            v = v * 60 + int(p)
        return v
    except ValueError:
        raise SceneError(f"時間「{t}」が読めません。「1:23」の形で書く") from None


def width(s):
    return sum(1 if ord(c) > 255 else 0.55 for c in s)


def wrap(c):
    """1行に入らない字幕を、文の切れ目（なければ読点）で2行に分ける。"""
    if width(c) <= CAPTION_CHARS:
        return [c]
    for mark in "。、":
        cuts = [i + 1 for i, ch in enumerate(c[:-1]) if ch == mark and max(width(c[:i + 1]), width(c[i + 1:])) <= CAPTION_CHARS]
        if cuts:
            k = min(cuts, key=lambda i: abs(i - len(c) / 2))
            return [c[:k], c[k:]]
    raise SceneError(f"字幕が2行に入りません。短くするか、コマを分ける：「{c[:30]}…」")


def _keys(d, ok, need, where):
    if not isinstance(d, dict):
        raise SceneError(f"{where}：{{ }} の形で書く")
    bad, lack = set(d) - set(ok), set(need) - set(d)
    if bad:
        raise SceneError(f"{where}：知らない項目 {'、'.join(sorted(bad))}。使えるもの：{'、'.join(sorted(ok))}")
    if lack:
        raise SceneError(f"{where}：足りない項目 {'、'.join(sorted(lack))}")


def _element(el, where):
    if not isinstance(el, dict) or "id" not in el or "kind" not in el:
        raise SceneError(f"{where}：図には id と kind が必要")
    if el["kind"] not in kinds.KINDS:
        raise SceneError(f"{where}：図の種類「{el['kind']}」はありません。使えるもの：{'、'.join(kinds.KINDS)}")
    p = kinds.params(el["kind"])
    _keys(el, {"id", "kind", *p}, [k for k, must in p.items() if must], f"{where} の「{el['id']}」（{el['kind']}）")


def expand(data):
    """差分で書かれた一覧を、コマごとの全体の状態に直す。書き間違いは、ここで止める。"""
    _keys(data, {"meta", "scenes"}, {"meta", "scenes"}, "いちばん外側")
    m = data["meta"]
    _keys(m, META, {"title", "source"}, "meta"); _keys(m["source"], SOURCE, {"title"}, "meta.source")
    if not m["source"].get("own") and not (m["source"].get("author") and m["source"].get("url")):
        raise SceneError("meta.source：動画の author と url が必要（自作の台本なら own を true にする）")
    if m.get("advance", "click") not in ("click", "auto", "mixed"):
        raise SceneError("meta.advance は click、auto、mixed のどれか")
    out, last = [], 0
    for i, sc in enumerate(data["scenes"], 1):
        _keys(sc, SCENE, SCENE, f"場面{i}")
        state = {}
        for j, st in enumerate(sc["steps"], 1):
            w = f"場面{i}「{sc['title']}」のコマ{j}"
            _keys(st, STEP, {"t", "caption"}, w)
            t = seconds(st["t"])
            if t < last:
                raise SceneError(f"{w}：時間 {st['t']} が、前のコマより早い")
            last = t; state = copy.deepcopy(state)
            for r in st.get("remove", []):
                if r not in state:
                    raise SceneError(f"{w}：remove の「{r}」が、画面にない")
                del state[r]
            for k, ch in st.get("set", {}).items():
                if k not in state:
                    raise SceneError(f"{w}：set の「{k}」が、画面にない")
                state[k].update(copy.deepcopy(ch)); _element(state[k], w)
            for el in st.get("add", []):
                _element(el, w)
                if el["id"] in state:
                    raise SceneError(f"{w}：「{el['id']}」は、もう画面にある。変えるなら set を使う")
                state[el["id"]] = copy.deepcopy(el)
            out.append({"section": sc["section"], "title": sc["title"], "first": j == 1, "t": t, "caption": st["caption"],
                        "note": st.get("note"), "ms": st.get("ms"), "auto": st.get("auto"), "state": state, "where": w})
    if not out:
        raise SceneError("コマが1つもありません")
    if m.get("advance") == "auto":
        for a, b in zip(out, out[1:]):
            if a["auto"] is None:
                a["auto"] = max(0.1, b["t"] - a["t"] - (b["ms"] or 1000) / 1000)
    if m.get("advance") == "mixed":            # 場面の終わりでは、必ずクリックを待つ
        for a, b in zip(out, out[1:]):
            if a["auto"] is None and not b["first"] and b["t"] - a["t"] <= NEAR:
                read = len(a["caption"]) / SPEED if a["caption"] != b["caption"] else 0
                a["auto"] = round(max(0.3, b["t"] - a["t"] - (b["ms"] or 1000) / 1000, read - (a["ms"] or 1000) / 1000), 1)
    for s in out:
        if s["auto"] is False:                 # auto を false と書いたコマは、いつもクリックを待つ
            s["auto"] = None
    return out


def _look(spec):
    try:
        theme.use(spec)
    except theme.ThemeError as e:
        raise SceneError(f"meta.theme：{e}") from None


def _transition(ms, auto):
    adv = f' advTm="{int(auto * 1000)}"' if auto is not None else ""
    P = 'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"'
    return etree.fromstring(
        '<mc:AlternateContent xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006">'
        '<mc:Choice xmlns:p159="http://schemas.microsoft.com/office/powerpoint/2015/09/main" Requires="p159">'
        f'<p:transition {P} xmlns:p14="http://schemas.microsoft.com/office/powerpoint/2010/main" spd="slow"{adv} p14:dur="{ms}">'
        '<p159:morph option="byObject"/></p:transition></mc:Choice>'
        f'<mc:Fallback><p:transition {P} spd="slow"{adv}><p:fade/></p:transition></mc:Fallback></mc:AlternateContent>')


def _slide(prs, sections, section, title, caption, ms, auto, note=None, cover=False):
    s = prs.slides.add_slide(prs.slide_layouts[5])
    s.background.fill.solid(); s.background.fill.fore_color.rgb = draw.rgb(theme.BG)
    if theme.BOARD:
        draw.shape(s, "board", 0.3, 0.2, SLIDE_W - 0.6, 5.9, theme.BOARD, theme.EDGE, width=2.5, radius=0.03)
        s.shapes._spTree.insert(2, s.shapes[-1]._element)      # いちばん後ろに置く
    if section:
        draw.shape(s, "tag", 0.6, 0.32, 0.4 + 0.19 * max(3, width(section)), 0.32, theme.TAG, paras=section, size=11, color=theme.SOLID, radius=0.5)
        for i, x in enumerate(sections):
            draw.shape(s, f"prog{i}", 12.73 - 0.26 * (len(sections) - i) + 0.06, 0.45, 0.2, 0.07, theme.TONES["gold"][0] if x == section else theme.LINE, kind=S.RECTANGLE)
    t = s.shapes.title
    t.left, t.top, t.width, t.height = [Inches(v) for v in ((3.9, 2.5, 8.8, 1.0) if cover else (0.6, 0.72, 12.1, 0.75))]
    tf = t.text_frame; tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    draw.fill_text(tf, title, 38 if cover else 28, theme.TXT, True, "left"); t.name = "!!title"
    x, y, w, h = CAPTION
    draw.shape(s, "capbg", x, y, w, h, theme.CAPBG, radius=0.2)
    draw.text(s, "caption", x + 0.25, y, w - 0.5, h, wrap(caption), 17, theme.CAPTXT, align="center")
    s.notes_slide.notes_text_frame.text = caption + (f"\n\n{note}" if note else "")
    s._element.append(_transition(ms, auto))
    return s


def build(data, out):
    steps = expand(data); m = data["meta"]; _look(m.get("theme")); src = m["source"]
    prs = Presentation(); prs.slide_width, prs.slide_height = Inches(SLIDE_W), Inches(SLIDE_H)
    prs.core_properties.author = prs.core_properties.last_modified_by = ""
    prs.core_properties.title = m["title"]
    sections = list(dict.fromkeys(st["section"] for st in steps)); auto = m.get("advance") == "auto"
    s = _slide(prs, sections, None, m["title"], m.get("caption", m["title"]), 700, 3 if auto else None, cover=True)
    draw.person(s, "cover.person", 0.95, 2.45, 2.3, theme.TONES["gold"][0]); draw.robot(s, "cover.robot", 2.45, 2.75, 1.9, theme.TONES["green"][0])
    if m.get("subtitle"):
        draw.text(s, "cover.sub", 3.9, 3.55, 8.8, 0.6, m["subtitle"], 22, theme.SUB)
    for st in steps:
        try:
            s = _slide(prs, sections, st["section"], st["title"], st["caption"], st["ms"] or (700 if st["first"] else 1000), st["auto"], st["note"])
            for el in st["state"].values():
                kinds.render(s, el, st["state"])
        except (SceneError, KeyError, TypeError, AttributeError, IndexError, ZeroDivisionError) as e:
            raise SceneError(f"{st['where']}：{e if isinstance(e, SceneError) else f'図の書き方が違います（{type(e).__name__}: {e}）'}") from e
    if src.get("own"):
        cap, ls = "この台本は、自作のものです", [f"台本：{src['title']}（自作）"]
    else:
        cap = "個人の手元用のひな形です。ほかの人に渡すときは、動画の作者の許可が要ります"
        ls = [f"元の動画：{src['title']}", f"作者：{src['author']}", f"URL：{src['url']}", "",
              "このスライドは、上の動画の流れと動きを、図に置き換えて再現した、個人の手元用のひな形です。",
              "配布、公開、発表に使うときは、先に、動画の作者の許可を得てください。"]
    s = _slide(prs, sections, None, "出典と、使える範囲", cap, 700, None)
    draw.text(s, "source", AREA[0], 1.75, AREA[2], 3.4, ls, 17, theme.SUB, line=1.3)
    prs.save(out)
    return len(prs.slides), steps


def outline(data):
    """人が確かめるための、場面の一覧の表。"""
    ls = [f"# 場面の一覧：{data['meta']['title']}", "", "| 時間 | 場面 | 話すこと | 画面の変化 |", "|---|---|---|---|"]
    for sc in data["scenes"]:
        for j, st in enumerate(sc["steps"]):
            ch = [f"出す：{'、'.join(e['id'] + '（' + e['kind'] + '）' for e in st['add'])}"] if st.get("add") else []
            ch += [f"変える：{'、'.join(st['set'])}"] if st.get("set") else []
            ch += [f"消す：{'、'.join(st['remove'])}"] if st.get("remove") else []
            ls.append(f"| {st['t']} | {sc['title'] if j == 0 else '〃'} | {st['caption'].replace('|', '｜')} | {'／'.join(ch) or 'そのまま'} |")
    return "\n".join(ls) + "\n"


def load(path, look=None):
    """一覧を読む。look を渡すと、一覧に書かれた見た目より優先する。video なら、同じ場所の colors.json を使う。"""
    def read(p):
        try:
            with open(p, encoding="utf-8") as f:
                return json.load(f)
        except json.JSONDecodeError as e:
            raise SceneError(f"{os.path.basename(p)} が JSON として読めません（{e.lineno}行{e.colno}字：{e.msg}）") from None
    data = read(path); m = data.get("meta") if isinstance(data, dict) else None
    if isinstance(m, dict):
        if look:
            m["theme"] = look
        if m.get("theme") == "video":
            p = os.path.join(os.path.dirname(os.path.abspath(path)), "colors.json")
            if not os.path.exists(p):
                raise SceneError("動画の色の案（colors.json）がありません。先に tools/colors.py を動かしてください")
            m["theme"] = read(p)
    return data
