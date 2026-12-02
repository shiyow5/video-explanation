// 式と動く図で語を説明する場面の見本（台本では "kind": "custom:ExplainRate"）。
// 短縮率 r = (a − b) / a を、2本の棒と、その差の部分で見せる。
// 式の色（台本の \textcolor）と図の色をそろえる: a は灰、b は緑、差と r は赤。
// 例の値は台本の items（key "val"、label が a か b、v が値）から読む。部品に値を書き込まない。
import React from "react";
import { ExplainShell, FigProps } from "../explain";
import { Txt, countText, lerp, ofKey, ramp } from "../kit";
import { KindProps } from "../layout";
import { C, COLORS } from "../theme";

const GRAY = COLORS.gray;
const GREEN = C.accentDark;
const RED = C.red;

const RateFig: React.FC<FigProps> = ({ t, at, items, w, h }) => {
  const vals = ofKey(items, "val");
  const va = vals.find((v) => v.label === "a");
  const vb = vals.find((v) => v.label === "b");
  if (!va || !vb || !va.v || vb.v === undefined) return null;
  const a = va.v;
  const b = vb.v;
  const x0 = 260;
  const len = w - x0 - 360;
  const pa = ramp(t, at[va.l] ?? 0, 1.0);
  const pb = ramp(t, at[vb.l] ?? 0, 1.0);
  // 差と r は、最後の文（r を読み上げる文）で出す
  const pr = ramp(t, at[at.length - 1] ?? 0, 1.0);
  const r = Math.round(((a - b) / a) * 1000) / 1000;
  const ya = h * 0.1;
  const yb = h * 0.46;
  const bh = 52;
  const xb = x0 + len * (b / a);
  return (
    <svg width={w} height={h}>
      <Txt x={x0 - 30} y={ya + 38} a="end" s={30} c={GRAY}>
        a
      </Txt>
      <rect x={x0} y={ya} width={len * pa} height={bh} rx={10} fill={GRAY} />
      <Txt x={x0 + len * pa + 16} y={ya + 38} a="start" s={28} o={pa}>
        {countText(a, pa)}
      </Txt>
      <Txt x={x0 - 30} y={yb + 38} a="end" s={30} c={GREEN}>
        b
      </Txt>
      <rect
        x={x0}
        y={yb}
        width={len * (b / a) * pb}
        height={bh}
        rx={10}
        fill={GREEN}
      />
      {/* 減った分（a − b）を赤で示す。破線を先に描き、文字はあとから地の色の縁取りつきで描く */}
      <rect
        x={xb}
        y={yb}
        width={lerp(0, len - len * (b / a), pr)}
        height={bh}
        rx={10}
        fill="none"
        stroke={RED}
        strokeWidth={5}
        strokeDasharray="12 8"
      />
      <Txt
        x={x0 + len * (b / a) * pb - 14}
        y={yb + 38}
        a="end"
        s={28}
        c="#fff"
        o={pb}
      >
        {countText(b, pb)}
      </Txt>
      <Txt
        x={(xb + x0 + len) / 2}
        y={yb + bh + 32}
        s={26}
        c={RED}
        o={pr}
        bg="#fff"
      >
        a − b
      </Txt>
      <Txt x={w - 60} y={h * 0.42} a="end" s={44} c={RED} o={pr}>
        r = {countText(r, pr)}
      </Txt>
    </svg>
  );
};

export const ExplainRate: React.FC<KindProps> = (props) => (
  <ExplainShell {...props} Fig={RateFig} />
);
