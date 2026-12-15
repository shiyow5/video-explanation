# 音声と書き出し

## 音声の前に見た目を確かめる（仮の音声の一覧）

音声を作る前に、仮の秒数と無音の音声で音声の一覧を作ると、音声エンジンを待たずに新しい場面の静止画を確かめられる。

```bash
python3 scripts/preview_manifest.py scripts/narration.json src/voice-manifest.json --ratio 0.18
python3 scripts/motion_check.py ProjectStory src/voice-manifest.json out/preview --only s05c,s06a
```

- 各文の仮の秒数は「字幕の字数 × `--ratio`」（1秒より短くしない）。`--ratio`は前の動画の実績（音声の合計秒数 ÷ 字幕の字数）から決める。2本の実績はおよそ0.17〜0.19だった。
- 動画の長さの見込みも出る。長すぎるときは`workflow-and-delegation.md`の縮め方で直す。
- 直しの版（v2など）では、`--existing`に前の版の音声の一覧を渡す。文が変わっていない所は本物の秒数と音声を使い、新しい文だけが仮になる。
- 仮の一覧は、`gen_voice.py`が本物を書くと上書きされる。無音のフォルダ`public/voice_preview`は、書き出しの前に`python3 scripts/preview_manifest.py --clean`で消す。

## 読み上げ（VOICEVOX ENGINE）

```bash
bash scripts/setup_voicevox.sh install      # 初回だけ。GitHub の公式リリースから CPU 版を取得
bash scripts/setup_voicevox.sh start        # 127.0.0.1:50021 で待ち受ける（バックグラウンドで実行）
python3 scripts/gen_voice.py --dry scripts/narration.json          # 読みだけ確かめる
python3 scripts/gen_voice.py scripts/narration.json src/voice-manifest.json voice
bash scripts/setup_voicevox.sh stop
```

エンジンの起動は常駐プロセスを立てる操作なので、サブエージェントの中では自動の許可判定に拒否されることがある。拒否されたら迂回せず、依頼者の許可を得て進行役が起動する（`workflow-and-delegation.md`）。止めたあとは、`curl -s 127.0.0.1:50021/version`が応答しないことを確かめる。

`gen_voice.py`の動きは次のとおり。

- 接続先が127.0.0.1 / localhost以外なら止まる（台本を外部に送らないため）。
- 文ごとに`public/<フォルダ>/<場面id>_<番号>.wav`を作り、平均-18dBに一律で増幅する（ピークは-1dBまで）。
- 読みが前回と同じ文は作り直さない（`_cache.json`）。長編で台本を少し直したときに速い。
- 文の秒数を音声の一覧（manifest）に書く。場面の長さと各文の出るタイミングは、この秒数から決まる。

読み替え表`scripts/readings.json`は`[元の語, 読み]`の並び。長い語から順に当てるので、並べる順は気にしなくてよい。プロジェクト固有の語（製品名など）は、そのプロジェクトのreadings.jsonに足す。

## 読み上げを聞き直す（Whisper）

VOICEVOXは、漢字の読み、英字の語、数字を、字幕と違う読みで読むことがある。音声を作ったら、書き出しの前に全部の文を手元のWhisperで書き起こし、字幕と突き合わせる。

```bash
uv run scripts/check_voice.py scripts/narration.json src/voice-manifest.json                 # 全部の文
uv run scripts/check_voice.py scripts/narration.json src/voice-manifest.json --only s05c,s06a  # 直した場面だけ
```

- `uv run`が、ファイルの頭に書いた依存（faster-whisper 1.2.1、ctranslate2 4.9.3、pyopenjtalk-plus 0.4.1.post10）を専用の環境に入れて動かす。グローバルには入れない。uvが無い所では、仮想環境にこの3つを同じ版で入れて`python3 scripts/check_voice.py ...`で動かす。
- 音声も台本も外部に送らない。初回だけ、WhisperのモデルをHugging Faceから取得する（smallで約0.5GB、`~/.cache/huggingface`に置かれる）。取得できない所では、取得済みのモデルのフォルダを`--model`に渡す。
- 既定はモデル`small`、`int8`、CPUの全スレッド。GPUは使わない。手元のPC（WSL、8スレッド）で、音声22秒の5文に約40秒かかった（モデルの読み込み約15秒は別）。`medium`は同じ5文に約220秒、`large-v3-turbo`は約165秒かかり、この5文では聞き違いに差が出なかったので、既定はsmallにした。長編は音声の長さの2倍前後かかる見込みなので、直しの版では`--only`で直した場面だけを聞く。
- 聞いた結果は`out/voicecheck/_cache.json`に音声の中身ごとに残り、同じ音声は聞き直さない。
- 要確認の文が1件でもあれば終了コード1を返す。

### 比べ方

字幕と聞き取りの両方を、pyopenjtalk（VOICEVOXと同じOpenJTalkの読み）でカタカナの読みに直して比べる。漢字の書き分け（「文」と「分」）、数字の書き方（「0.72」と「れいてんななに」）、長音（「セイ」と「セー」）は違いに数えない。字幕と、VOICEVOXに渡した読み（`say`、読み替え表を当てた文）の近い方と比べる。読みの違う字の割合（字の違い率）が0.08以上の文を「要確認」、0より大きく0.08より小さい文を「小さな違い」にする（`--threshold`で変えられる）。

### 報告の読み方と直し方

`out/voicecheck/report.md`（人が読む表）と`report.json`（同じ中身。`clips`に文ごとの結果、`suggestions`に読み替え表の候補）ができる。要確認の文ごとに、違った語、その語の辞書の読み、聞こえた語と読みが並ぶ。

```
| s1_0 | 0.30 | 2025年4月、検索手法のQuickRankを試しました。 | 2025年4月 検索手法のクイックランクを試しました | 「QuickRank」キューユーアイシーケーアールエーエヌケー → 「クイックランク」クイックランク |
| s3_0 | 0.11 | 生物学の論文から、重要な単語を抜き出しました。 | 生物学の論文から重要な端簿を抜き出しました | 「単語」タンゴ → 「端簿」ハシボ |
```

違いは次の3つに分けて直す。

1. VOICEVOXの読み誤り。聞こえた読みが誤りなら、正しい読みを`[語, 読み]`で`scripts/readings.json`に足す（その動画だけの語は台本の`readings`、その文だけなら`say`）。`gen_voice.py`をやり直し、`--only`でその場面を聞き直す。
2. 辞書の読みのほうがおかしいだけ。英字の語は辞書が1字ずつ読む（上の「QuickRank」）。聞こえた読みが正しければ、音声は直さなくてよい。読みを固定したいときは、聞こえた読みを読み替え表に足す。
3. Whisperの聞き違い。上の「単語」→「端簿」はこれに当たる。迷うときは`--model medium --only <場面>`で聞き直すか、音声を聞く。

数字や別の語に聞こえたとき（例: 字幕「0.81」、聞き取り「0.72」）は、音声が台本より古い。台本を直したのに`gen_voice.py`をやり直していないので、音声を作り直す。

報告の「読み替え表の候補」は、要確認の文の違いから、英字・数字・漢字を含む語を集めた表。正しい読みを決めないまま足さない。

Whisperは文脈で言葉を補うので、VOICEVOXが漢字を別の読みで読んでも、正しい漢字で書き起こして違いが出ないことがある。聞き直しで要確認が0件でも、読みの誤りが無いとは言い切れない。通しで聞いていないなら、報告でそう言う。

## BGM

`python3 scripts/make_bgm.py public/bgm.wav <秒数>`で、外部の素材を使わずに合成する（116 BPM、C-G-Am-F）。秒数は動画より少し長くする。音量は`stories.ts`の`bgmVolume`（0.14で声が聞き取りやすかった）。

## 書き出し

```bash
bash scripts/render.sh ProjectStory out/short.mp4          # 短編
bash scripts/render.sh ProjectStoryLong out/long.mp4 4     # 長編（4分割）
```

`render.sh`は総フレーム数を読み、指定の数に分けて書き出し、ffmpegでつないでから`finalize_audio.sh`で音量をそろえる（コンプレッサーと2回測るloudnormで-16 LUFS、TP -1.5dB）。最後に表示される`I:`が-16.0 LUFS前後なら正常。分割のつなぎ目の前後で音量を測り、途切れていないことも確かめる。

かかる時間の目安は、手元のCPUで短編（約3分）が数分、長編（約45分）が1時間以上。

## 書き出した動画を確かめる

静止画で確かめても、書き出した動画が同じ見た目になっているとは限らない。書き出したら、場面ごとに1コマを抜き出して一覧の画像にし、新しい場面と直した場面は全部、ほかも数か所を見る。

```bash
python3 scripts/frame_sheet.py out/long.mp4 src/voice-manifest.json out/framecheck --only s05c,s06a
```

`--at`で場面の中のどこを抜くか（0が頭、1が終わり、既定 0.85）を選ぶ。通しで再生して見ていないなら、報告でそう言う。

## 見た目の確かめ方

```bash
npx tsc --noEmit
npx remotion still ProjectStory out/check_0100.png --frame=100
```

場面ごとに、項目が出そろったあとのフレームを1枚ずつ出して見る。見ること: 見出しと内容の重なり、数字のはみ出し、字幕の折り返し、まだ来ていない段階の名前が伏せてあるか、出典と担当者の表示。
