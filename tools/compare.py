"""元の動画と、できたスライドを並べて、同じ流れになっているかを見る。

使い方: uv run tools/compare.py work/名前 [--theme video]      先に make.py で deck.pptx を作っておく
できるもの（work/名前/compare/）: c01.jpg …（左が動画、右がスライド）
"""
import os
import re
import sys
from difflib import SequenceMatcher

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]
from pptx import Presentation  # noqa: E402

import video as v  # noqa: E402
from parts import deck  # noqa: E402
from preview import render  # noqa: E402

BUSY = 4                        # クリックの間隔の平均が、この秒数より短ければ知らせる
QUIET, SAME, MANY = 15, 30, 5   # 画面が変わらない秒数、字幕と続けて同じ字数、一度に出る図の数。超えたら知らせる


def bare(s):
    return re.sub(r"[\s、。「」『』・，．,.!?！？]", "", s)


def notes(steps, cues):
    """時間の空きと、字幕の写しすぎを探す。"""
    out = []; ts = [s["t"] for s in steps] + [cues[-1][0]]
    if ts[0] - cues[0][0] > QUIET:
        out.append(f"{v.clock(cues[0][0])}〜{v.clock(ts[0])}：始まりが抜けている")
    for a, b in zip(ts, ts[1:]):
        if b - a > QUIET:
            out.append(f"{v.clock(a)}〜{v.clock(b)}：{b - a:.0f}秒、画面が変わらない。動画のとおりか、抜けかを見る")
    said = bare("".join(c[2] for c in cues))
    for c in dict.fromkeys(s["caption"] for s in steps):
        b = bare(c); m = SequenceMatcher(None, b, said, autojunk=False).find_longest_match(0, len(b), 0, len(said))
        if m.size >= SAME:
            out.append(f"字幕の写しが長い（{m.size}字）。短く言い直す：「{c[:30]}…」")
    return out


def sudden(scenes):
    """図がまとめて出るところを探す。"""
    return [f"「{s['title']}」のコマ{j}（{st['t']}）で、図が一度に{len(st['add'])}個出る。枠から順に出す"
            for s in scenes for j, st in enumerate(s["steps"], 1) if len(st.get("add", [])) >= MANY]


def busy(steps):
    """クリックが多すぎないかを見る。"""
    n = sum(s["auto"] is None for s in steps); span = steps[-1]["t"] - steps[0]["t"]
    return [f"クリックが{n}回で、平均{span / n:.1f}秒に1回。meta.advance を mixed にするか、続く動きを auto でつなぐ"] if n > 5 and span / n < BUSY else []


def main():
    a = sys.argv[1:]
    if len(a) not in (1, 3) or (len(a) == 3 and a[1] != "--theme"):
        raise SystemExit(__doc__)
    d = a[0]; ppt = os.path.join(d, f"deck-{a[2]}.pptx" if len(a) == 3 else "deck.pptx")
    if not os.path.exists(ppt):
        raise SystemExit(f"{os.path.basename(ppt)} がありません。先に make.py を動かしてください")
    try:
        data = deck.load(os.path.join(d, "scenes.json")); steps = deck.expand(data)
    except deck.SceneError as e:
        raise SystemExit(f"場面の一覧を直してください\n  {e}")
    slides = list(Presentation(ppt).slides)[1:-1]
    if len(slides) != len(steps):
        raise SystemExit("deck.pptx が、いまの scenes.json から作られていません。make.py を動かし直してください")
    # コマが終わる直前の画面を比べる。変化が終わった姿どうしになる
    want = [max(s["t"], (n["t"] if n else s["t"] + 4) - 1) for s, n in zip(steps, steps[1:] + [None])]
    got, im = {}, None
    for t, im in v.frames(v.find(d, v.VIDEO, "動画"), end=max(want) + 1):
        if t in want:
            got[t] = im
    out = os.path.join(d, "compare"); os.makedirs(out, exist_ok=True)
    cells = []
    for i, (s, t, sl) in enumerate(zip(steps, want, slides), 2):
        cells += [(f"動画 {v.clock(t)}", got.get(t, im)), (f"スライド {i}枚目（{v.clock(s['t'])}）", render(sl).resize((v.W, v.H)))]
    for k in range(0, len(cells), 8):
        v.sheet(cells[k:k + 8], 2, os.path.join(out, f"c{k // 8 + 1:02d}.jpg"))
    r = busy(steps) + sudden(data["scenes"]) + notes(steps, v.subtitles(v.find(d, v.SUB, "字幕")))
    print(f"見比べる画像：{out}/c01.jpg 〜 {-(-len(cells) // 8):02d}（これより後の番号は、前に作った古いもの）\n気になるところ：" + ("なし" if not r else f"{len(r)}件\n  " + "\n  ".join(r)))


if __name__ == "__main__":
    main()
