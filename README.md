# video-explanation

プロジェクトの概要・進捗・これまでの経緯や、論文の中身を、解説動画にするClaude Codeのスキルです。台本をJSONで書くと、Remotionのひな形が場面を組み立てます。場面には、フロー図、割合の円、前後の比較、期間の帯、判断の候補と採用の印、成果物の年表、線を描くように現れるアイコンなどの動きが付きます。読み上げは手元で動かすVOICEVOX ENGINEで作り、BGMはプログラムで合成します。

A Claude Code skill that turns a project's history and progress, or a research paper, into a narrated explainer video with animated infographics, flow diagrams, equations and icons (Remotion + local VOICEVOX + synthesized BGM). Japanese only.

## 中身

```
skills/video-explanation/
  SKILL.md                 スキル本体（守ること、二段階の手順、完了条件、落とし穴）
  references/              台本の書き方、図とアイコン、専用の場面の作り方、式と動く図での用語の説明、経緯の調べ方、
                           進め方と任せ方、音声と書き出し、ファクトチェックの項目
  template/                Remotion のひな形（見本の台本は架空のプロジェクト）
    src/                   場面の部品（18種類）、アイコン、式の説明の枠（explain.tsx）、共通の道具（kit.tsx）、専用の場面（custom/）
    scripts/               台本の点検、用語の総点検、アイコン探し、仮の音声の一覧、音声の生成、読み上げの聞き直し、BGM の合成、動きの確認、
                           書き出し、書き出した動画のコマの一覧、VOICEVOX の準備
    tests/                 点検・用語・読み替え・仮の音声・聞き直し・動きとコマの確認のテスト（pytest）
```

## 入れ方

```bash
git clone https://github.com/shiyow5/video-explanation.git ~/video-explanation
ln -s ~/video-explanation/skills/video-explanation ~/.claude/skills/video-explanation
```

## ひな形だけを試す

Node.js 20以上、Python 3.10以上、numpy、Pillow、ffmpegが必要です。読み上げの聞き直しには[uv](https://docs.astral.sh/uv/)も使います（Whisperなどの依存はuvが専用の環境に入れます）。

```bash
cp -r ~/video-explanation/skills/video-explanation/template my-video && cd my-video
npm i
python3 scripts/check_script.py scripts/narration.json     # 台本の点検
python3 scripts/check_terms.py scripts/narration.json      # 用語の総点検の表
python3 scripts/preview_manifest.py scripts/narration.json src/voice-manifest.json   # 音声の前に、仮の秒数で見た目を確かめる
python3 scripts/find_icon.py データ --sheet out/icons.png    # アイコンの候補を探して並べる
bash scripts/setup_voicevox.sh install                     # 初回だけ
bash scripts/setup_voicevox.sh start &                     # 127.0.0.1 だけで待ち受ける
python3 scripts/preview_manifest.py --clean                # 仮の音声を消す
python3 scripts/gen_voice.py scripts/narration.json src/voice-manifest.json voice
uv run scripts/check_voice.py scripts/narration.json src/voice-manifest.json   # 読み上げを手元の Whisper で聞き直し、字幕と突き合わせる
python3 scripts/make_bgm.py public/bgm.wav 220
python3 scripts/motion_check.py ProjectStory src/voice-manifest.json out/check   # 全場面の動きを確かめる
# 論文の見本: scripts/paper_sample.json → src/voice-manifest-paper.json、composition は PaperSample
bash scripts/render.sh ProjectStory out/sample.mp4
python3 scripts/frame_sheet.py out/sample.mp4 src/voice-manifest.json out/framecheck   # 書き出した動画のコマを並べる
bash scripts/setup_voicevox.sh stop
```

見本は19場面です。仮の秒数で見込むと、約4.7分の動画になります。

## 2つの作り方

台本の`mode`で切り替えます。`history`（既定）はプロジェクトの経緯を時間の順に、各場面の時点（`asof`）を守って見せます。`paper`は論文の解説で、落合式の6つの問い（どんなもの・どこがすごい・手法のキモ・どう検証・議論・次に読む）の順に、論文の節・式・表・図を出典に示します。著者の主張と解説者の見方は札で分けます。見本は`scripts/narration.json`（経緯、架空）と`scripts/paper_sample.json`（論文、架空）です。

どちらでも、専門用語は言い換えずにそのまま使い、初めて出たところで説明の札を出します。固有名詞（手法・モデル・データセットなどの名前）は置き換えず、出てくるすべての文で「検索手法のQuickRank」のように何の名前かを添えます。台本の点検で、この決まりが守られているかを確かめます。

## 作り方の流れ

二段階で作ります。前半で調査から台本、用語の総点検、台本の点検、新しい場面の静止画の確認までを行い、別の担当が台本を一次資料と突き合わせてから、後半で音声、BGM、動きの確認、書き出しへ進みます。書き出したあとで誤りが見つかると作り直しに時間がかかるためです。

その題材だけの記号や呼び名は、色つきの式と、同じ色で動く図で説明し、後の場面では見出しの近くに短い言い換えの札を出せます。変更をくり返した経緯は、変更ごとに「起きたこと → 読んだ原因 → 出た候補 → 選んだ変更 → 決めた主体と日付」の5枚の札で見せる場面（chain）を用意しました。

## 場面の種類

| 見せたいこと | kind |
|---|---|
| 表紙・章の扉 | cover, chapter |
| 箇条・大きな数字・棒グラフ | bullets, stats, bars |
| 処理の流れ・フロー図・構成図 | flow, diagram |
| 割合・前後の比較・期間 | ratio, compare, timeline |
| 人・道具・概念の紹介（アイコン） | icons |
| 判断・成果物の年表 | decision, docs |
| 変更の型・変更の並び | chain, changes |
| 数式・結果の表・論文などの図 | equation, table, figure |
| その案件だけの図、式と動く図での用語の説明 | custom:<名前>（`src/custom/`に作る。説明の場面は`src/explain.tsx`の枠を使う） |

アイコンはLucideの約1,900種から名前で選べます。合うものが無いときは、`src/custom-icons.tsx`に線で描いて足せます。どのアイコンにも、線を描く・ふわっと出る・脈打つ・回る・弾むのいずれかの動きを付けられます。

## 台本の点検でわかること

`check_script.py`は、音声を作る前に次の点を確かめます。

- その場面の時点（`asof`）より後の年月や期間の帯が出ていないか（未来の情報を先に出さない）
- キャラクターの口調（「〜のだ」）や、顔・生き物に見えるアイコンが無いか
- 判断の場面に、問い・理由・決めた主体・採用した候補があるか
- 専門用語と固有名詞の初出に説明があるか、固有名詞に何の名前かが添えてあるか
- 語を説明する文より先に、表や図の札でその語を見せていないか、言い換えの札が説明より後にあるか
- 変更の型の場面に、決めた主体と日付の札があるか
- 論文の解説で、出典（節・式・表・図）があるか、数式がKaTeXで書けるか、図のライセンスで転載してよいか
- アイコンの名前と専用の場面が実在するか、図のつなぎ先が正しいか
- 読み方の分からない英字や、分数に読まれる日付（「10/24」）が無いか、伏せる語が出ていないか
- 項目の数や字幕の長さが画面に収まるか、数字のある場面に出典があるか

## ライセンス

このリポジトリで書いたコードと文書は [MIT](LICENSE)です。Remotion、VOICEVOX ENGINE、音声ライブラリ「ずんだもん」、Lucide、KaTeX、フォントなどの依存物は、それぞれのライセンスと利用規約に従います。特に注意が要るのは2点で、Remotionは従業員4人以上の営利組織では会社ライセンスが必要になり、ずんだもんの声を使った動画には「VOICEVOX:ずんだもん」のクレジットが必要です。詳しくは [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md)を読んでください。
