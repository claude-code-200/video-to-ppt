"""手元の動画と字幕を読み、場面の一覧を書くための材料を作る。

使い方: uv run tools/split.py work/名前                    動画1つと字幕1つを置いたフォルダを渡す
       uv run tools/split.py work/名前 --zoom 1:20-1:26   動きが細かいところを、0.25秒ごとに見る
できるもの（work/名前/split/）: transcript.md（話した文と画面の番号）、sheet-01.jpg …（変わった画面を時間順に並べたもの）
"""
import argparse
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]
import video as v  # noqa: E402
from parts.deck import SceneError, seconds  # noqa: E402

CUT, GAP, PER = 10, 3, 9       # 場面の切り替わりとみなす変化、切り替わりの最短の間隔（秒）、1枚に並べる数


def pick(path):
    """変わって落ち着いた画面と、場面の切り替わりの時間を選ぶ。"""
    shots, cuts, past, last, end = [], [0.0], [], None, 0
    for t, im in v.frames(path):
        s = v.small(im); end = t
        if last is None:
            shots.append((t, im)); last = s
        else:
            if v.shade(past[0], s) >= CUT and t - cuts[-1] >= GAP:
                cuts.append(t)
            if v.moved(last, s) > 0.01 and (v.moved(past[-1], s) < 0.004 or t - shots[-1][0] >= 2):
                shots.append((t, im)); last = s
        past = (past + [s])[-v.FPS:]
    return shots, cuts, end


def write(folder, cues, shots, cuts, end):
    at = {id(s): i // PER + 1 for i, s in enumerate(shots)}
    ls = ["# 動画の中身（場面の一覧を書くための材料）", "",
          "場面の区切りは、画面が大きく変わったところを機械で拾った候補。話の区切りと合わないところは、直して使う。", ""]
    for i, a in enumerate(cuts):
        b = cuts[i + 1] if i + 1 < len(cuts) else end + 1
        ns = sorted({at[id(s)] for s in shots if a <= s[0] < b})
        ls += [f"## 候補{i + 1}：{v.clock(a)}〜{v.clock(min(b, end))}（sheet {'、'.join(map(str, ns)) or 'なし'}）", ""]
        # 切り替わりの直前に始まった文は、次の場面の文として扱う
        ls += [f"- {v.clock(c[0])} {c[2]}" for c in cues if (a - .8 if i else -1) <= c[0] < (b - .8 if i + 1 < len(cuts) else 1e9)] + [""]
    p = os.path.join(folder, "transcript.md")
    with open(p, "w", encoding="utf-8") as f:
        f.write("\n".join(ls))
    return p


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("folder"); a.add_argument("--zoom", metavar="1:20-1:26")
    a = a.parse_args()
    if not os.path.isdir(a.folder):
        raise SystemExit(f"フォルダがありません：{a.folder}")
    film = v.find(a.folder, v.VIDEO, "動画"); out = os.path.join(a.folder, "split"); os.makedirs(out, exist_ok=True)
    if a.zoom:
        try:
            s, e = [seconds(x) for x in a.zoom.split("-")]
        except (SceneError, ValueError):
            raise SystemExit("--zoom は 1:20-1:26 の形で書く") from None
        if not 0 < e - s <= 15:
            raise SystemExit("--zoom の長さは、1〜15秒にする")
        cells = [(f"{v.clock(t)}.{int(t % 1 * 100):02d}", im) for t, im in v.frames(film, s, e, 4)]
        for k in range(0, len(cells), 12):
            print(v.sheet(cells[k:k + 12], 3, os.path.join(out, f"zoom-{s}-{e}-{k // 12 + 1}.jpg")))
        return
    cues = v.subtitles(v.find(a.folder, v.SUB, "字幕")); shots, cuts, end = pick(film)
    if cues[-1][0] > end + 2:
        print(f"注意：字幕（{v.clock(cues[-1][0])}まで）が、動画（{v.clock(end)}）より長い。組み合わせを確かめてください")
    for k in range(0, len(shots), PER):
        v.sheet([(v.clock(t), im) for t, im in shots[k:k + PER]], 3, os.path.join(out, f"sheet-{k // PER + 1:02d}.jpg"))
    print(f"文と区切り：{write(out, cues, shots, cuts, end)}（文 {len(cues)}、場面の候補 {len(cuts)}）")
    print(f"画面：{out}/sheet-01.jpg 〜 {-(-len(shots) // PER):02d}（{len(shots)}画面。これより後の番号は、前に作った古いもの）")


if __name__ == "__main__":
    main()
