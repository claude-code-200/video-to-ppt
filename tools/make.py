"""場面の一覧から、PPT、一覧表、プレビューを作り、検査までまとめて行う。

使い方: uv run tools/make.py scenes.json [出力先フォルダ]    出力先を省くと、一覧と同じ場所
       uv run tools/make.py scenes.json 出力先 --theme board   見た目を選ぶ（navy、board、video）。deck-board.pptx のように、別の名前で作る
       uv run tools/make.py --kinds                       書ける図の種類と項目を表示する
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]
from check import check  # noqa: E402
from parts import deck, kinds, theme  # noqa: E402
from preview import preview  # noqa: E402


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    if sys.argv[1] == "--kinds":
        for k, f in kinds.KINDS.items():
            print(f"{k}：{(f.__doc__ or '').strip()}\n    " + "、".join(n + ("（必須）" if must else "") for n, must in kinds.params(k).items()))
        return
    args = sys.argv[1:]; look = None
    if "--theme" in args:
        i = args.index("--theme"); look = args[i + 1] if i + 1 < len(args) else ""; del args[i:i + 2]
        if look not in (*theme.THEMES, "video"):
            raise SystemExit(f"--theme は {'、'.join(theme.THEMES)}、video のどれか")
    if not args:
        raise SystemExit(__doc__)
    src = args[0]; out = args[1] if len(args) > 1 else os.path.dirname(os.path.abspath(src))
    os.makedirs(out, exist_ok=True); name = f"-{look}" if look else ""; ppt = os.path.join(out, f"deck{name}.pptx")
    try:
        data = deck.load(src, look); n, steps = deck.build(data, ppt)
    except deck.SceneError as e:
        raise SystemExit(f"場面の一覧を直してください\n  {e}")
    with open(os.path.join(out, "outline.md"), "w", encoding="utf-8") as f:
        f.write(deck.outline(data))
    bad = check(ppt); shots = preview(ppt, os.path.join(out, "preview" + name))
    print(f"PPT：{ppt}（{n}枚、クリック {sum(s['auto'] is None for s in steps) + 1}回）\n一覧表：{os.path.join(out, 'outline.md')}\nプレビュー：{os.path.dirname(shots[0])}（{len(shots)}枚）")
    print("検査：" + ("問題なし" if not bad else f"{len(bad)}件\n  " + "\n  ".join(bad)))
    sys.exit(bool(bad))


main()
