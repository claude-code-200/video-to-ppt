"""色、書体、配置。見た目を変えたいときは、ここを直す。"""
FONT = "Meiryo"
SLIDE_W, SLIDE_H = 13.333, 7.5
BG, CARD, CARD2, LINE, CAPBG = "0E1726", "18243A", "22324F", "33476B", "0A111D"
TXT, SUB, MUTED = "FFFFFF", "B4BFD0", "8592A8"
# 役割: (線と文字の色, 塗りの色)
TONES = {
    "blue": ("5AA9FF", "1A3150"),
    "green": ("3DD68C", "16362C"),
    "orange": ("F28C38", "3A2A1C"),
    "red": ("F2665F", "3B1F25"),
    "gold": ("F5C451", "3A321C"),
    "gray": ("8592A8", "18243A"),
    "plain": ("33476B", "18243A"),
}
# 図を置ける範囲（インチ）。字幕の帯とタイトルには重ねない
AREA = (0.6, 1.6, 12.13, 4.4)          # x, y, w, h
CAPTION = (0.9, 6.2, 11.53, 0.78)
CAPTION_CHARS = 45                     # 字幕1行に入る全角の文字数
