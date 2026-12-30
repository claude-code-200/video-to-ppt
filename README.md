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
| 動画と字幕 → 場面ごとの画面と文 | できる |
| 動画とスライドの見比べ | できる |
| 場面の一覧を書く（SKILL） | できる。動画1本の全編で試した。一から作る確認は、別の動画でこれから |

## 動画から作る

1. 作者の許可を確かめて、動画ファイルと字幕ファイル（.vtt か .srt、UTF-8）を用意する。自分でダウンロードするときは、動画サイトの規約で認められる方法かも確かめる
2. `work/名前/` を作り、動画と字幕を1つずつ置く
3. このフォルダで Claude Code を開き、次のように頼む

> work/名前 の動画から、PPT のひな形を作って。題名は「…」、作者は…、URL は https://… 。作者の許可はもらっています

URL は、出典を書くために使う。URL だけでは作れない。動画から取り出した画面と、字幕の文は、Claude に送られる。社外に出せない動画には使わない。

手順は [SKILL.md](.claude/skills/video-to-ppt/SKILL.md) にある。

## コマンド

[uv](https://docs.astral.sh/uv/) と [ffmpeg](https://ffmpeg.org/) を使う。

```bash
uv sync                                                    # 最初に1回
uv run tools/split.py work/名前                             # 動画と字幕を、場面ごとの画面と文に分ける
uv run tools/split.py work/名前 --zoom 1:20-1:26           # 動きの細かいところを拡大する
uv run tools/compare.py work/名前                           # 動画とスライドを左右に並べる
uv run tools/colors.py work/名前                            # 動画の色を拾い、見た目の案（colors.json）を作る
uv run tools/make.py work/名前/scenes.json work/名前 --theme video   # 見た目だけを変えて、deck-video.pptx を作る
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
| `auto` | この秒数で、自動で次へ進む（続けて動かしたいとき）。`false` なら、必ずクリックを待つ |
| `ms` | 変形にかける時間（ミリ秒） |
| `note` | ノートだけに足す文 |
| `theme` | 見た目。`board`（淡い板に濃い文字。書かなければこれ）、`navy`（紺色）、`video`（動画の色に寄せる） |
| `advance` | `mixed` は、同じ場面で次の変化まで2秒以内なら自動で進み、ほかはクリックを待つ（動画から作るときは、これを使う）。`click` はすべてクリックで進む。`auto` はすべて動画の時間に合わせて進む |

場面が変わると、画面は空から始まる。図は、左 0.6〜12.73、上 1.6〜6.0（インチ）の範囲に置く。

文の一部を強めるときは、`{o:橙}`、`{g:緑}`、`{r:赤}`、`{b:青}`、`{y:金}`、`{m:蛍光ペン}` と書く。

### 見た目を選ぶ

同じ場面の一覧から、どの見た目でも作れる。一覧に `"theme"` を書くか、作るときに `--theme` で選ぶ。`--theme` で作ったものは別の名前になるので、並べて見比べられる。

`video` は、先に `colors.py` を動かす。拾うのは色だけで、絵、映像、ロゴは写さない。`colors.json` の色は、手で直してよい。見た目を似せるほど元の動画に近づくので、人に渡す許可をもらうときは、見た目も寄せていることを伝える。

## フォルダ

| 場所 | 中身 |
|---|---|
| `parts/` | 部品。色と配置は `theme.py`、図の種類は `kinds.py`、組み立ては `deck.py` |
| `.claude/skills/` | 全体の手順をまとめた SKILL |
| `tools/` | `split.py`（動画を分ける）、`compare.py`（見比べ）、`colors.py`（動画の色を拾う）、`video.py`（動画と字幕の読み込み）、`make.py`（PPT を作る）、`check.py`（検査）、`preview.py`（簡易画像） |
| `examples/` | 自作の台本での見本 |
| `tests/` | 道具のテスト |
| `work/` | 動画ごとの作業場所。Git に入れない |

## 知っておくこと

- プレビューは配置を見るためのもの。動きは、PowerPoint のスライドショーで確かめる
- PPT を直接直したあとに作り直すと、直したところは消える。ひな形を受け取ったら、あとは PPT を直接直す
