# 専用の場面を作る

用意した場面の種類で表せない図（その案件だけの図解、特別な比較、モデルの構造など）は、専用の場面として作る。台本では`"kind": "custom:<名前>"`と書く。見本は`src/custom/UnitGrid.tsx`（10個のマスが順に埋まって割合を見せる）。

## 手順

1. Remotionの公式スキルremotion-markupを読む（アニメーションは`useCurrentFrame`と`interpolate`・`spring`で作り、CSSのtransitionやanimationは使わない）。
2. `src/custom/<名前>.tsx`を作る。`KindProps`（`scene`・`at`・`story`）を受け取るReactの部品にする。
3. `src/custom/index.ts`の`CUSTOM_KINDS`に名前を登録する（台本の点検は、登録されていない名前をエラーにする）。
4. 台本に場面を書き、`check_script.py`と`motion_check.py --only <id>`で確かめる。

## 決まり

- 見出しは`<Title scene={scene} />`、内容は`<Area>`の中（1680 x 445）に置く。上の進み具合・右上の出典・下の字幕と重ならない。
- 動きは読み上げに合わせる。`at[i]`がi番目の文の始まる秒なので、項目は`lineAt(at, it.l)`の時刻に出す。文より先に答えを見せない。
- 少なくとも1つ、読み上げの途中で変わる動きを入れる（数え上げ、伸びる棒、線を引く、強調の移動など）。止まった絵だけの場面にしない。
- 色は`theme.ts`の`C`と`colorOf`を使い、ほかの場面とそろえる。アイコンは`Icon`を使う。
- 顔・キャラクターに見える絵は描かない。
- 数値は台本の`items`から読み、部品の中に書き込まない（ファクトチェックの対象を台本に集めるため）。
- 例の値で動かす模式図には、場面の`axis`に`模式図・例の値（実験の値ではない）`と書き、図の枠の左上に出す（`FigCard`の`tag`）。
- 項目の役割は`key`で分ける（式の説明の場面なら`eq`・`sym`・`val`）。グラフの軸の名前などは場面の欄（`axis`）に書く。

## 共通の道具（src/kit.tsx）

| 名前 | 役目 |
|---|---|
| `useT()` | 場面の頭からの秒 |
| `ramp(t, a, dur)` | 秒aからdur秒かけて 0から 1へ進む値（イージングつき） |
| `at0(at, it, plus)` | 項目を出す秒（その項目の文の頭 + plus） |
| `ofKey(items, k)` | `key`がkの項目だけを取り出す |
| `countText(v, p)` | 数え上げの表示。途中は元の値と同じ桁、終わったら元の値をそのまま出す |
| `FigCard` | 図の枠。左上に図の札（模式図の断りなど）、右下に読み値 |
| `Txt` | SVGの文字。`bg`を付けると地の色で縁取りし、下を通る線に消されない |
| `Arrow` | SVGの矢印 |
| `SCHEMATIC` | 模式図の札の文言 |

式と動く図で語を説明する場面は、`src/explain.tsx`の`ExplainShell`を使う。作り方は`formula-scenes.md`。

## 見た目で実際に直したもの

静止画を見て、次のような重なりと切れを直した。新しい場面を作ったら、同じところを見る。

| 起きたこと | 直し方 |
|---|---|
| 図の中の札が枠からはみ出す | 札を枠の内側へ寄せる。読み値は図の右上など空いた所へ移す |
| 基準の破線が値の文字に重なる | 破線を先に描き、値の文字に地の色の背景か縁取り（`Txt`の`bg`）を付ける |
| 軸の説明が、図の見出しや上端の目盛りと重なる | 図の見出しと上端を下げる |
| 数え上げが0.072500や12.00のように0で埋まる | 終わったら元の値をそのまま出す（`countText`）。桁は項目ごとに決める |
| スタンプや出典が、値や見出しに重なる | スタンプを小さくして上へ移す。出典は短くする |
| 期間の帯や表のセルの文字が切れる | 文字を短くする。札は白地の枠つきにして読める大きさを保つ |
| 行が多い図で、値と区間の文字が重なる | 値と区間を横に並べる。補足は札へ移す |
| 用語の札（terms）が図の下端に重なる | 図の下 48pxを空ける（`ExplainShell`は空けてある） |

## 部品の雛形

```tsx
import React from "react";
import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { Area, KindProps, Title, lineAt } from "../layout";

export const MyScene: React.FC<KindProps> = ({ scene, at }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const it = scene.items?.[0];
  if (!it) return null;
  const t = lineAt(at, it.l); // この項目を読み始める秒
  const p = interpolate(frame, [t * fps, (t + 1) * fps], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  return (
    <AbsoluteFill>
      <Title scene={scene} />
      <Area>{/* p を使って動かす */}</Area>
    </AbsoluteFill>
  );
};
```
