# 台本JSONの書き方

台本は`scripts/<名前>.json`に置き、`src/stories.ts`に登録する。見本は`template/scripts/narration.json`（架空のプロジェクト）。

## 全体

| 欄 | 内容 |
|---|---|
| speaker | VOICEVOXの話者番号。ずんだもん（ノーマル）は3 |
| speedScale | 話す速さ。1.1が聞き取りやすかった |
| stages | 上部の進み具合に出す段階の名前。4〜6個 |
| actors | 作成者・決めた主体ごとの色（`dark` `blue` `orange` `purple` `green` `red` `gray`） |
| credits | 最後の場面に出すクレジット。「ナレーション：VOICEVOX:ずんだもん」は必須 |
| scenes | 場面の並び（historyは時間の順） |
| mode | `history`（経緯・既定）か`paper`（論文の解説）。paperでは時点の点検をせず、進み具合の名前をすべて見せる |
| paper | paperのとき必須。`title`・`authors`・`url`（・`venue`） |
| revealStages | trueなら、historyでも進み具合の名前をすべて見せる |
| glossary | 専門用語 → 説明（40字まで）。`terms-and-names.md` |
| names | 固有名詞 → `what`（何の名前か）と`desc`（説明） |
| readings | その動画だけの読み（`[元の語, 読み]`の並び） |

## 場面に共通の欄

| 欄 | 内容 |
|---|---|
| id | 一意の名前。音声のファイル名にも使う |
| stage | 何段目の場面か。0は進み具合を出さない（表紙など） |
| asof | その場面の情報がいつの時点のものか（YYYY-MM）。前の場面より戻してはいけない |
| retrospective | まとめなど、終わった時点から振り返る場面はtrue。asofの点検から外れる |
| kind | 下の表の種類のどれか |
| label | 見出しの上の小さな札（時期など） |
| title | 見出し。22字まで |
| owner | 個人の作業なら担当者名。見出しの横に「担当：〇〇」と出る |
| source | 右上に出す出典。数字や日付のある場面には必ず付ける |
| lines | 読み上げる文。`text`が字幕、`say`があれば読みはそちらを使う。1文80字まで |
| items | 画面の項目。`l`はその項目を出す文の番号（linesの添字） |
| terms | この場面で初めて出る専門用語・固有名詞。字幕の上に説明の札が出る（2つまで） |
| interpretation | trueなら著者の主張ではなく解説する側の見方。見出しに「解説者の見方」の札が出る |
| remind | 前の場面で説明した語・記号の短い言い換え（「記号：言い換え」）。見出しの右下に小さな札で出る。2つまで、1つ30字まで |
| axis | 図の枠の左上の札。例の値で動かす模式図には「模式図・例の値（実験の値ではない）」と書く |

## 項目（items）に共通の欄

| 欄 | 内容 |
|---|---|
| l | その項目を出す文の番号 |
| c | 色（`dark` `blue` `orange` `purple` `green` `red` `gray`） |
| icon | アイコンの名前（Lucideの表記、または`custom:<名前>`）。探し方と作り方は`diagrams-and-icons.md` |
| motion | アイコンの動き（`draw` `pop` `pulse` `spin` `bounce` `none`。既定は`draw`） |
| key | 専用の場面で項目の役割を分ける名前（式の説明の場面なら`eq` 式、`sym` 記号の札、`val` 例の値） |

## 18種類の場面と専用の場面

| kind | 使う欄 | 項目数の上限 | 使いどころ |
|---|---|---|---|
| cover | label, title, note | なし | 表紙。noteは2文目で出る補足 |
| chapter | label, title, period | なし | 章の扉 |
| bullets | items[].t, items[].c, credits | 5 | 箇条の説明。読んでいる文の項目が強調される |
| stats | items[].v/d/pre/suf/label/c, note | 4 | 大きな数字。vを0から数え上げる。dは小数の桁 |
| bars | unit, max, suffix, items[].label/v/c | 7 | 横棒の比較。棒の長さはv / max |
| flow | items[].t/s | 4 | 処理の流れ。箱から箱へ点が動く |
| decision | question, items[].t/s/chosen, reason, by, rl | 5 | 判断。問い→候補→採用の印→理由と決めた主体。rlは理由を読む文の番号で、その文で採用の印が出る |
| docs | items[].date/t/who/s | 5 | 成果物の年表。whoで色が変わる |
| diagram | items[].t/s/g/to/icon | 12（1列4個） | フロー図・構成図。gは列（0〜3）、toはつなぎ先の項目の番号 |
| ratio | items[].v（0〜100）/d/suf/label/s/c | 3 | 割合の円。円が満ちて数字が数え上がる |
| compare | items（前・後の2つ）[].label/s/v/d/suf/icon, stamp, rl | 2 | 前後の比較。後の棒が前の長さから変わり、rlの文でstampを押す |
| timeline | from, to, items[].t/start/end/plan/s/icon | 6 | 期間の帯（YYYY-MM）。planはその時点ではまだ予定の帯（斜線）。asofの位置に「この時点」の線 |
| icons | items[].icon/t/s/c/motion | 6 | 人・道具・概念の紹介。大きなアイコンが描かれる |
| equation | tex, items[].tex/t | 4 | 数式。式が左から現れ、各項（LaTeX）が説明つきで出る。KaTeXで描く |
| table | columns, items[].cells/chosen, rl | 6 | 結果の表。行が順に出て、rlの文で最良の行（chosen）を強調 |
| figure | image, credit, license, items[].box/t/c | 4 | 論文などの図。注目する部分（box: [左, 上, 幅, 高さ]を0〜100で）に枠。図の下に出典とライセンス |
| chain | items[].label/t/s/chosen/who/date | 5 | 1つの変更の型。「起きたこと → 読んだ原因 → 出た候補 → 選んだ変更 → 決めた主体と日付」の札が左から順に出る。whoとdateのある札（決めた主体と日付）が必須 |
| changes | items[].date/t/who/c | 8 | 変更の並び。線が伸び、番号・日付・中身・決めた主体の札が順に出る |
| custom:<名前> | 部品しだい | 部品しだい | `src/custom/`に作った専用の場面。作り方は`custom-scenes.md`。式と動く図の説明は`formula-scenes.md` |

## 書き方の決まり

- 文は説明の調子で書く。「〜のだ」などのキャラクターの口調は使わない（点検でエラーになる）。
- 日付は「10月24日」と書く。「10/24」は分数に読まれる。
- 英字の略語は`scripts/readings.json`に読みを足すか、その文に`say`を書く。
- decisionで資料に理由や主体が無いときは、`reason`や`by`に「記録なし」と書く。空にしない。
- 1つの場面に詰め込みすぎない。項目が上限を超えるときは場面を分ける。
- 文字の箇条（bullets）を続けない。流れ・割合・前後・期間・役割は、それぞれの図の場面で見せる。
- timelineの帯は、その場面のasofより後まで伸ばさない（その時点の予定ならplanにする。点検でエラーになる）。
- 変更をくり返した経緯は、変更ごとに`chain`（型）と`decision`（候補と理由）を組にし、全体の並びを`changes`で見せる。
- 題材だけの記号や指標は、初めて要る章の直前か中で、式と動く図の説明の場面を置く（`formula-scenes.md`）。後の場面では`remind`で言い換える。
- 短編はおよそ10場面（約3分）、長編は章ごとに10〜20場面（40分前後でも可）が目安。長さは、字幕の字数から`preview_manifest.py`で見込む。
