"""動画の画面から主な色を拾い、見た目の案（colors.json）を作る。絵や映像は写さず、色だけを使う。

使い方: uv run tools/colors.py work/名前      できた colors.json は、手で直してよい
使うとき: scenes.json の meta に "theme": "video" と書く。または make.py に --theme video を付ける
"""
import colorsys
import json
import os
import subprocess
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]
import video as v  # noqa: E402
from parts import theme  # noqa: E402

W, H, SHOTS = 640, 360, 32      # 見る画面の大きさと、動画全体から等間隔で取り出す枚数
CORE = 0.45                    # 図の色とみなす、集まり方の下限


def length(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path], capture_output=True, text=True)
    return float(r.stdout or 0)


def count(path, t):
    """1画面の、べた塗りのところの色を数える。"""
    c = Counter()
    px = [im for _, im in v.frames(path, t, t + 0.4, 10, (W, H))][0].load()
    for y in range(0, H - 2, 2):
        for x in range(0, W - 2, 2):
            p = px[x, y]
            if all(max(abs(a - b) for a, b in zip(p, q)) <= 3 for q in (px[x + 1, y], px[x, y + 1], px[x + 1, y + 1])):
                c[p] += 1
    return c


def flat(path):
    """図に使われている色を、多い順に返す。図の色は同じ値に集まり、写真や映像の色はばらつくので、集まり方で見分ける。"""
    n = length(path); c = Counter()
    with ThreadPoolExecutor(4) as ex:
        for r in ex.map(lambda i: count(path, n * (i + 0.5) / SHOTS), range(SHOTS)):
            c.update(r)
    near = lambda a, b: sum((x - y) ** 2 for x, y in zip(a, b))
    groups = []                                  # [代表の色, 量, 代表とほぼ同じ色の量]
    for p, k in c.most_common(20000):
        g = next((g for g in groups if near(g[0], p) < 900), None)
        if g is None:
            groups.append(g := [p, 0, 0])
        g[1] += k; g[2] += k if near(g[0], p) <= 27 else 0
    total = sum(g[1] for g in groups) or 1
    return [("%02X%02X%02X" % p, k / total, core / k) for p, k, core in sorted(groups, key=lambda g: -g[1]) if k / total > 0.0004]


def rgb(h):
    return [int(h[i:i + 2], 16) for i in (0, 2, 4)]


def propose(found):
    """拾った色を、役割に当てはめる。読みにくい色は、読めるまで濃く（暗い画面なら明るく）する。"""
    found = [f for i, f in enumerate(found) if i == 0 or f[2] >= CORE]      # 映像の色を除く
    board = found[0][0]; light = theme.luminance(board) > 0.4
    base = theme.THEMES["board" if light else "navy"]
    out = {"base": "board" if light else "navy", "board" if light else "bg": board}
    used = {}
    for h, *_ in sorted(found[1:], key=lambda f: -f[1] * f[2] ** 4):          # 広く、同じ値に集まる色から選ぶ
        hue, l, s = colorsys.rgb_to_hls(*[c / 255 for c in rgb(h)]); hue *= 360
        if s < 0.45 or not 0.2 < l < 0.75:
            continue
        role = next((r for r, a, b in (("orange", 15, 48), ("green", 90, 190), ("blue", 190, 260)) if a <= hue < b), None)
        role = role or ("red" if hue < 15 or hue > 340 else None)
        if role and role not in used:
            used[role] = h
    if used:
        out["tones"] = {r: [theme.readable(h, board, 3.2), theme.mix(h, board, 0.12 if light else 0.2)] for r, h in used.items()}
        out["tag"] = theme.readable(next(iter(used.values())), theme.THEMES[out["base"]]["solid"], 4.5)
    dark = next((h for h, *_ in found if theme.contrast(h, board) > 9 and max(rgb(h)) - min(rgb(h)) < 60), None)   # 色みの少ないものだけ
    if dark:
        out["txt"] = dark
        if light:
            out["bar"] = dark
    if light and "orange" in used:                # 板の外は、強調の色をごく薄くした無地にする
        out["bg"] = theme.mix(used["orange"], "FFFFFF", 0.28)
    theme.resolve(out)
    return out


def main():
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    d = sys.argv[1]; found = flat(v.find(d, v.VIDEO, "動画"))
    if not found:
        raise SystemExit("べた塗りの色が見つかりません。navy か board を使ってください")
    t = propose(found); p = os.path.join(d, "colors.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump(t, f, ensure_ascii=False, indent=1)
    print("多い色：" + "、".join(f"{h}（{n:.0%}）" for h, n, k in found if k >= CORE))
    print(f"見た目の案：{p}\n{json.dumps(t, ensure_ascii=False)}")


if __name__ == "__main__":
    main()
