"""色、書体、配置。見た目は THEMES から選ぶ。色を変えたい、見た目を増やしたいときは、ここを直す。

ほかの部品は、必ず theme.TXT のように書いて使う（from で取り込むと、見た目を切り替えても変わらない）。
"""
FONT = "Meiryo"
SLIDE_W, SLIDE_H = 13.333, 7.5
# 図を置ける範囲（インチ）。字幕の帯とタイトルには重ねない
AREA = (0.6, 1.6, 12.13, 4.4)          # x, y, w, h
CAPTION = (0.9, 6.2, 11.53, 0.78)
CAPTION_CHARS = 45                     # 字幕1行に入る全角の文字数

DEFAULT = "board"                      # 何も選ばなかったときの見た目
# tones は、役割: (線と文字の色, 塗りの色)。board と bar は、ない見た目では None
THEMES = {
    "navy": {                          # 紺色の共通デザイン
        "bg": "0E1726", "board": None, "edge": None, "card": "18243A", "card2": "22324F", "line": "33476B",
        "txt": "FFFFFF", "sub": "B4BFD0", "muted": "8592A8", "solid": "0A111D", "mark": "5A4A12",
        "capbg": "0A111D", "captxt": "FFFFFF", "code": "0A111D", "codetxt": "FFFFFF", "codemark": "F5C451", "bar": None, "tag": "5AA9FF",
        "tones": {"blue": ("5AA9FF", "1A3150"), "green": ("3DD68C", "16362C"), "orange": ("F28C38", "3A2A1C"), "red": ("F2665F", "3B1F25"),
                  "gold": ("F5C451", "3A321C"), "gray": ("8592A8", "18243A"), "plain": ("33476B", "18243A")}},
    "board": {                         # 淡い色の板に、濃い文字
        "bg": "F6E3CC", "board": "FDFAF3", "edge": "E3B277", "card": "FFFFFF", "card2": "F3EBDD", "line": "D5CBBB",
        "txt": "1F2D3A", "sub": "4A5764", "muted": "6B7580", "solid": "FFFFFF", "mark": "FFE58A",
        "capbg": "1F2D3A", "captxt": "FFFFFF", "code": "1F2D3A", "codetxt": "FFFFFF", "codemark": "FFD966", "bar": "1F2D3A", "tag": "0F7F74",
        "tones": {"blue": ("2F6690", "E6EFF5"), "green": ("0F7F74", "E1F1EE"), "orange": ("C2600C", "FDEBD9"), "red": ("C93B3B", "FBE6E4"),
                  "gold": ("A86400", "FFF1CC"), "gray": ("5F6B76", "F1EDE6"), "plain": ("C9BFAF", "FFFFFF")}},
}


class ThemeError(Exception):
    pass


def _rgb(h):
    return [int(h[i:i + 2], 16) for i in (0, 2, 4)]


def mix(a, b, k):
    """a を k、b を 1-k の割合で混ぜる。"""
    return "".join(f"{round(x * k + y * (1 - k)):02X}" for x, y in zip(_rgb(a), _rgb(b)))


def luminance(h):
    r, g, b = [(c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4) for c in (v / 255 for v in _rgb(h))]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    """2つの色の見分けやすさ。1（同じ）〜21（白と黒）。"""
    hi, lo = sorted((luminance(a), luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def readable(h, back, need):
    """back の上で読めるまで、色みを保って濃くする（back が暗ければ明るくする）。"""
    to = "000000" if luminance(back) > 0.4 else "FFFFFF"
    return next((c for c in (mix(h, to, 1 - i / 20) for i in range(20)) if contrast(c, back) >= need), to)


def resolve(spec):
    """名前、または {base, 色…} を、全部の色がそろった形にする。"""
    spec = DEFAULT if spec is None else spec
    if isinstance(spec, str):
        if spec not in THEMES:
            raise ThemeError(f"見た目「{spec}」はありません。使えるもの：{'、'.join(THEMES)}、video")
        return THEMES[spec]
    if not isinstance(spec, dict) or spec.get("base") not in THEMES:
        raise ThemeError(f"見た目の base は {'、'.join(THEMES)} のどれかにする")
    base = THEMES[spec["base"]]; own = {k: v for k, v in spec.items() if k != "base"}; tones = own.get("tones", {})
    bad = (set(own) - set(base)) | (set(tones) - set(base["tones"]))
    if bad:
        raise ThemeError(f"見た目に知らない項目：{'、'.join(sorted(bad))}")
    for c in [v for k, v in own.items() if k != "tones" and v] + [c for t in tones.values() for c in t]:
        if len(c) != 6 or set(c.upper()) - set("0123456789ABCDEF"):
            raise ThemeError(f"色「{c}」が読めません。0F7F74 の形で書く")
    return {**base, **own, "tones": {**base["tones"], **{k: tuple(v) for k, v in tones.items()}}}


def use(spec=None):
    """見た目を切り替える。BG、TXT、TONES などの値が入れ替わる。"""
    globals().update({k.upper(): v for k, v in resolve(spec).items()})


use()
