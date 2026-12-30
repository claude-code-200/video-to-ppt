# video-to-ppt

解説動画の流れと動きを、PowerPoint のスライドショーで再現する。できあがるのは、ひな形。自分の事情に合わせた直しは、そのあと各自が行う。

- 個人が、自分の手元で使うための道具
- 動画をダウンロードする機能はない。動画と字幕は、自分で用意する
- できた PPT を人に渡すときは、動画の作者の許可が要る。最後のスライドに、出典と一緒に自動で入る

## いまの状態

| 段階 | 状態 |
|---|---|
| 場面の一覧 → PPT | できる |
| 検査とプレビュー | できる |
| 動画 → 場面の一覧（道具と SKILL） | まだない |

## 使い方

[uv](https://docs.astral.sh/uv/) を使う。

```bash
uv sync                                                    # 最初に1回
uv run tools/make.py examples/index/scenes.json work/index # PPT、一覧表、プレビューを作り、検査する
uv run tools/make.py --kinds                               # 書ける図の種類と項目
uv run python -m unittest discover tests                   # 道具のテスト
```

`examples/index/` は、自作の短い台本で作った見本。

## 場面の一覧（scenes.json）

1つのコマが、1枚のスライドになる。**前のコマから変わったことだけを書く。** 同じ id の図は、変形（Morph）でつながり、動いて見える。

```json
{
  "meta": {
    "title": "題名",
    "source": {"title": "動画の題名", "author": "作者", "url": "https://…"},
    "advance": "click"
  },
  "scenes": [
    {"section": "区分名", "title": "スライドの題", "steps": [
      {"t": "0:10", "caption": "字幕の帯に出す文",
       "add": [{"id": "a", "kind": "box", "x": 1, "y": 2, "w": 3, "h": 1, "text": "箱", "tone": "blue"}]},
      {"t": "0:15", "caption": "箱が右へ動く", "set": {"a": {"x": 8}}},
      {"t": "0:20", "caption": "箱が消える", "remove": ["a"]}
    ]}
  ]
}
```

| 項目 | 意味 |
|---|---|
| `t` | 動画の中の時間 |
| `caption` | 字幕の帯とノートに入る文。2行まで |
| `add`、`set`、`remove` | 図を出す、変える、消す |
| `auto` | この秒数で、自動で次へ進む（続けて動かしたいとき） |
| `ms` | 変形にかける時間（ミリ秒） |
| `note` | ノートだけに足す文 |
| `advance` | `click` はクリックで進む。`auto` は動画の時間に合わせて進む |

場面が変わると、画面は空から始まる。図は、左 0.6〜12.73、上 1.6〜6.0（インチ）の範囲に置く。

## フォルダ

| 場所 | 中身 |
|---|---|
| `parts/` | 部品。色と配置は `theme.py`、図の種類は `kinds.py`、組み立ては `deck.py` |
| `tools/` | `make.py`（まとめて実行）、`check.py`（検査）、`preview.py`（簡易画像） |
| `examples/` | 自作の台本での見本 |
| `tests/` | 道具のテスト |
| `work/` | 動画ごとの作業場所。Git に入れない |

## 知っておくこと

- プレビューは配置を見るためのもの。動きは、PowerPoint のスライドショーで確かめる
- PPT を直接直したあとに作り直すと、直したところは消える。ひな形を受け取ったら、あとは PPT を直接直す
