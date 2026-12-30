"""uv run python -m unittest discover tests"""
import copy
import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]
from pptx import Presentation  # noqa: E402

from check import check  # noqa: E402
from parts import deck, kinds, theme  # noqa: E402

BOX = {"id": "a", "kind": "box", "x": 1, "y": 2, "w": 3, "h": 1, "text": "箱"}
BASE = {"meta": {"title": "題", "source": {"title": "台本", "own": True}},
        "scenes": [{"section": "区分", "title": "場面", "steps": [{"t": "0:01", "caption": "字幕", "add": [BOX]}]}]}


def base(**step):
    d = copy.deepcopy(BASE)
    if step:
        d["scenes"][0]["steps"].append({"t": "0:05", "caption": "次", **step})
    return d


class Case(unittest.TestCase):
    def make(self, d):
        p = os.path.join(tempfile.mkdtemp(), "d.pptx"); deck.build(d, p)
        return p

    def bad(self, d, word):
        with self.assertRaises(deck.SceneError) as e:
            self.make(d)
        self.assertIn(word, str(e.exception))

    def test_mistakes_are_explained(self):
        self.bad(base(set={"zzz": {"x": 1}}), "画面にない")
        self.bad(base(remove=["zzz"]), "画面にない")
        self.bad(base(add=[BOX]), "もう画面にある")
        self.bad(base(add=[{**BOX, "id": "b", "kind": "boxx"}]), "図の種類")
        self.bad(base(set={"a": {"colour": "red"}}), "知らない項目")
        self.bad(base(set={"a": {"tone": "pink"}}), "色の役割")
        self.bad(base(add=[{"id": "l", "kind": "link", "from": "a", "to": "zzz"}]), "zzz")
        self.bad(base(add=[{"id": "b", "kind": "bars", "items": [{"text": "値なし"}]}]), "図の書き方")
        d = base(); d["scenes"][0]["steps"].append({"t": "0:00", "caption": "戻る"}); self.bad(d, "前のコマより早い")
        d = base(); d["scenes"][0]["steps"][0]["caption"] = "あ" * 100; self.bad(d, "2行に入りません")

    def test_source_is_required_and_shown(self):
        d = base(); d["meta"]["source"] = {"title": "動画"}; self.bad(d, "author と url")
        d["meta"]["source"] = {"title": "動画", "author": "作者名", "url": "https://example.com/v"}
        s = Presentation(self.make(d)).slides[-1]
        t = "".join(x.text_frame.text for x in s.shapes if x.has_text_frame)
        for w in ("作者名", "https://example.com/v", "個人の手元用", "許可"):
            self.assertIn(w, t)

    def test_diff_moves_the_same_shape(self):
        sl = Presentation(self.make(base(set={"a": {"x": 6}}))).slides
        a, b = [next(x for x in sl[i].shapes if x.name == "!!a") for i in (1, 2)]
        self.assertNotEqual(a.left, b.left); self.assertEqual(a.top, b.top)

    def test_auto_advance_follows_video_time(self):
        d = base(set={"a": {"x": 6}}); d["meta"]["advance"] = "auto"
        self.assertEqual(deck.expand(d)[0]["auto"], 3)
        self.assertIsNone(deck.expand(base(set={"a": {"x": 6}}))[0]["auto"])

    def test_mixed_advance_joins_short_gaps(self):
        d = base(); d["meta"]["advance"] = "mixed"; sc = d["scenes"][0]
        cap = "あ" * 21
        sc["steps"] = [{"t": "0:01", "caption": "短い"}, {"t": "0:03", "caption": cap}, {"t": "0:04", "caption": "次"}, {"t": "0:09", "caption": "先"},
                       {"t": "0:10", "caption": "待つ", "auto": False}, {"t": "0:11", "caption": "終わり"}]
        d["scenes"].append({"section": "区分", "title": "次の場面", "steps": [{"t": "0:12", "caption": "次"}]})
        self.assertEqual([s["auto"] for s in deck.expand(d)], [1, 2, None, 0.3, None, None, None])

    def test_checker_finds_problems(self):
        self.assertEqual(check(self.make(base())), [])
        self.assertIn("重なっている", "".join(check(self.make(base(add=[{**BOX, "id": "b", "x": 2.5, "y": 2.5}])))))
        self.assertIn("箱に入らない", "".join(check(self.make(base(set={"a": {"text": "長い文" * 20}})))))
        self.assertIn("範囲から出ている", "".join(check(self.make(base(set={"a": {"x": 11}})))))

    def test_checker_finds_tight_frames(self):
        inner = lambda x: base(add=[{"id": "w", "kind": "window", "x": 5, "y": 2, "w": 5, "h": 3, "text": "題"}, {**BOX, "id": "b", "x": x, "y": 3}])
        self.assertIn("せますぎる", "".join(check(self.make(inner(5.05))))); self.assertEqual(check(self.make(inner(5.25))), [])

    def test_checker_finds_uneven_edges(self):
        pair = lambda x: base(add=[{"id": "w", "kind": "window", "x": 5, "y": 2, "w": 5, "h": 3.5, "text": "題"},
                                   {**BOX, "id": "b", "x": 5.25, "y": 2.8}, {**BOX, "id": "c", "x": x, "y": 4}])
        self.assertIn("わずかにずれている", "".join(check(self.make(pair(5.3)))))
        for x in (5.25, 6):
            self.assertEqual(check(self.make(pair(x))), [])

    def test_every_icon_draws_cleanly(self):
        names = kinds.icon.__doc__.split("name は ")[1].split("。")[0].split("、")
        for i, n in enumerate(names):
            with self.subTest(n):
                self.assertEqual(check(self.make(base(add=[{"id": "i", "kind": "icon", "x": 6, "y": 2, "name": n, "scale": 1 + i % 2}]))), [])
        self.bad(base(add=[{"id": "i", "kind": "icon", "x": 6, "y": 2, "name": "logo"}]), "絵")

    def test_look_can_be_chosen(self):
        bg = lambda d: str(Presentation(self.make(d)).slides[1].background.fill.fore_color.rgb)
        a = bg(base()); d = base(); d["meta"]["theme"] = {"base": "board", "bg": "FFEEDD"}
        self.assertEqual(a, theme.THEMES["board"]["bg"]); self.assertEqual(bg(d), "FFEEDD"); self.assertEqual(bg(base()), a)      # 前の見た目が残らない
        for t in ("pink", {"base": "board", "bgg": "FFEEDD"}, {"base": "board", "bg": "red"}):
            d["meta"]["theme"] = t; self.bad(d, "meta.theme")
        with tempfile.TemporaryDirectory() as f:
            p = os.path.join(f, "scenes.json")
            with open(p, "w", encoding="utf-8") as o:
                json.dump(base(), o)
            with self.assertRaises(deck.SceneError) as e:
                deck.load(p, "video")
            self.assertIn("colors.json", str(e.exception)); self.assertEqual(deck.load(p, "board")["meta"]["theme"], "board")

    def test_accents_color_part_of_a_text(self):
        s = Presentation(self.make(base(set={"a": {"text": "約7割{m:減らした}実績 {x:1}"}}))).slides[2]
        r = next(x for x in s.shapes if x.name == "!!a").text_frame.paragraphs[0].runs
        self.assertEqual([x.text for x in r], ["約7割", "減らした", "実績 {x:1}"]); self.assertIn("highlight", r[1]._r.xml)

    def test_strike_is_part_of_the_text(self):
        p = self.make(base(set={"a": {"text": "全部を\n{s:AI任せ}にする"}})); s = Presentation(p).slides[2]
        r = [x for q in next(x for x in s.shapes if x.name == "!!a").text_frame.paragraphs for x in q.runs]
        self.assertEqual([(x.text, x._r.rPr.get("strike")) for x in r], [("全部を", None), ("AI任せ", "sngStrike"), ("にする", None)])
        self.assertEqual(check(p), [])

    def test_checker_finds_line_over_text(self):
        line = lambda y: base(add=[{**BOX, "id": "s", "x": 1.5, "y": y, "w": 2, "h": 0.05, "text": "", "shape": "rect", "solid": True}])
        self.assertIn("{s:…}", "".join(check(self.make(line(2.5))))); self.assertEqual(check(self.make(line(3.3))), [])

    def test_checker_finds_dim_text(self):
        d = base(); d["meta"]["theme"] = {"base": "board", "txt": "E8E4DC"}
        self.assertIn("読みにくい", "".join(check(self.make(d))))

    def test_every_kind_draws_cleanly(self):
        it = [{"text": "一", "sub": "説明", "value": 3}, {"text": "二", "sub": "説明", "value": 1}, {"text": "三", "sub": "説明", "value": 2}]
        side = {"text": "見出し", "items": ["一", "二"]}
        samples = {
            "box": {"x": 1, "y": 2, "w": 3, "h": 1, "text": "箱"}, "text": {"x": 1, "y": 2, "w": 3, "h": 1, "text": "文字"},
            "person": {"x": 1, "y": 2, "label": "人"}, "robot": {"x": 1, "y": 2, "label": "AI"}, "arrow": {"x": 1, "y": 2},
            "window": {"x": 1, "y": 2, "w": 5, "h": 3, "text": "題"},
            "icon": {"x": 1, "y": 2, "name": "doc"},
            "code": {"lines": ["a = 1", "", "b = 2"], "mark": [2]}, "flow": {"items": it, "active": 1}, "cards": {"items": it}, "rows": {"items": it},
            "compare": {"left": side, "right": side}, "bars": {"items": it}, "ring": {"items": it, "runner": 2, "center": "robot"},
            "quiz": {"question": "問い", "options": ["あ", "い"], "answer": 0, "reveal": True}, "note": {"text": "まとめ"}}
        self.assertEqual(set(samples) | {"link"}, set(kinds.KINDS))
        for k, v in samples.items():
            with self.subTest(k):
                for look in theme.THEMES:
                    d = base(); d["meta"]["theme"] = look; d["scenes"][0]["steps"][0]["add"] = [{"id": "e", "kind": k, **v}]
                    self.assertEqual(check(self.make(d)), [], look)
        for n in (3, 4, 5, 6):
            for r in range(n):
                with self.subTest(ring=n, runner=r):
                    d = base(); d["scenes"][0]["steps"][0]["add"] = [{"id": "e", "kind": "ring", "items": ["項目"] * n, "runner": r, "bw": 1.5, "bh": 0.6}]
                    self.assertEqual(check(self.make(d)), [])


if __name__ == "__main__":
    unittest.main()
