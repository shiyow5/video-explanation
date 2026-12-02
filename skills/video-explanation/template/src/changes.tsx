// 変更をくり返す経緯を見せる場面
// chain: 1つの変更を「起きたこと → 読んだ原因 → 出た候補 → 選んだ変更 → 決めた主体と日付」の札で見せる。
//        札は左から順に出て、矢印でつながる。読んでいる文の札は縁取りが太くなる。
//        判断の中身（候補と理由）は、続けて decision の場面で見せると追いやすい。
// changes: 変更の並び。線が伸び、番号の丸・日付・中身・決めた主体の札が順に出る。
import React from "react";
import { AbsoluteFill } from "remotion";
import { FigCard, at0, col, lerp, ramp, shade, useT } from "./kit";
import { AREA, Area, KindProps, Title, useLineIndex, whoColor } from "./layout";
import { C } from "./theme";
import { ChangeKind } from "./types";

const W = AREA.width;

export const Chain: React.FC<KindProps> = ({ scene, at, story }) => {
  const t = useT();
  const items = scene.items ?? [];
  const cur = useLineIndex(at);
  const n = items.length;
  const gap = 46;
  const cw = (W - 40 - gap * (n - 1)) / Math.max(1, n);
  return (
    <AbsoluteFill>
      <Title scene={scene} />
      <Area>
        {items.map((it, i) => {
          // 同じ文で出る札は、少しずつずらして左から出す
          const a = at0(at, it, 0.15 + 0.35 * (i % 2));
          const p = ramp(t, a, 0.6);
          const c = it.who ? whoColor(story, it.who) : col(it.c, C.sub);
          const reading = it.l === cur;
          const x = 20 + i * (cw + gap);
          return (
            <React.Fragment key={i}>
              {i > 0 ? (
                <svg
                  width={gap}
                  height={60}
                  style={{ position: "absolute", left: x - gap, top: 190 }}
                >
                  <path
                    d={`M 4 30 L ${lerp(4, gap - 10, p)} 30`}
                    stroke={C.muted}
                    strokeWidth={6}
                    strokeLinecap="round"
                  />
                  {p > 0.9 ? (
                    <path
                      d={`M ${gap - 20} 18 L ${gap - 6} 30 L ${gap - 20} 42`}
                      fill="none"
                      stroke={C.muted}
                      strokeWidth={6}
                      strokeLinecap="round"
                    />
                  ) : null}
                </svg>
              ) : null}
              <div
                style={{
                  position: "absolute",
                  left: x,
                  top: lerp(40, 10, p),
                  width: cw,
                  height: 420,
                  opacity: p,
                  background: it.chosen ? shade(c, 0.88) : "#fff",
                  border: `${reading || it.chosen ? 6 : 4}px solid ${reading || it.chosen ? c : C.line}`,
                  borderRadius: 24,
                  padding: "18px 18px",
                  boxSizing: "border-box",
                  boxShadow: reading
                    ? `0 10px 0 ${shade(c, 0.6)}`
                    : "0 8px 0 rgba(0,0,0,0.05)",
                }}
              >
                <div
                  style={{
                    fontSize: 22,
                    fontWeight: 800,
                    color: c,
                    marginBottom: 8,
                  }}
                >
                  {it.label}
                </div>
                <div
                  style={{
                    fontSize: 29,
                    fontWeight: 800,
                    color: C.ink,
                    lineHeight: 1.3,
                  }}
                >
                  {it.t}
                </div>
                {it.s ? (
                  <div
                    style={{
                      fontSize: 21,
                      fontWeight: 500,
                      color: C.sub,
                      marginTop: 12,
                      lineHeight: 1.4,
                      opacity: ramp(t, a + 0.4, 0.5),
                    }}
                  >
                    {it.s}
                  </div>
                ) : null}
                {it.date ? (
                  <div
                    style={{
                      display: "inline-block",
                      marginTop: 14,
                      fontSize: 20,
                      fontWeight: 800,
                      color: "#fff",
                      background: c,
                      borderRadius: 12,
                      padding: "2px 12px",
                      opacity: ramp(t, a + 0.4, 0.5),
                    }}
                  >
                    {it.date}
                  </div>
                ) : null}
              </div>
            </React.Fragment>
          );
        })}
      </Area>
    </AbsoluteFill>
  );
};

export const Changes: React.FC<KindProps> = ({ scene, at, story }) => {
  const t = useT();
  const items = scene.items ?? [];
  const n = items.length;
  // 札の幅の半分より内側に端の節を置き、両端の札が枠からはみ出さないようにする
  const w = Math.min(320, (W - 220) / Math.max(1, n - 1) - 12);
  const x0 = Math.max(110, w / 2 + 24);
  const x1 = W - x0;
  const X = (i: number) => (n <= 1 ? (x0 + x1) / 2 : lerp(x0, x1, i / (n - 1)));
  const firstA = n ? at0(at, items[0]) : 0;
  const lastA = n ? at0(at, items[n - 1]) : 0;
  const pl = ramp(t, firstA, Math.max(0.8, lastA - firstA + 0.6));
  const cy = 120;
  return (
    <AbsoluteFill>
      <Title scene={scene} />
      <Area>
        <FigCard tag={scene.axis}>
          <svg
            width={W}
            height={AREA.height}
            style={{ position: "absolute", left: 0, top: 0 }}
          >
            <line
              x1={x0}
              x2={lerp(x0, x1, pl)}
              y1={cy}
              y2={cy}
              stroke={C.muted}
              strokeWidth={8}
              strokeLinecap="round"
            />
          </svg>
          {items.map((it, i) => {
            const a = at0(at, it, 0.1 + (i % 3) * 0.25);
            const p = ramp(t, a, 0.5);
            const c = whoColor(story, it.who);
            return (
              <div
                key={i}
                style={{
                  position: "absolute",
                  left: X(i) - w / 2,
                  top: cy - 34,
                  width: w,
                  opacity: p,
                  textAlign: "center",
                }}
              >
                <div
                  style={{
                    width: 68,
                    height: 68,
                    margin: "0 auto",
                    borderRadius: 34,
                    background: col(it.c, C.blue),
                    color: "#fff",
                    fontSize: 32,
                    fontWeight: 800,
                    lineHeight: "68px",
                    scale: String(lerp(0.4, 1, p)),
                  }}
                >
                  {i + 1}
                </div>
                <div
                  style={{
                    fontSize: 22,
                    fontWeight: 800,
                    color: C.sub,
                    marginTop: 10,
                  }}
                >
                  {it.date}
                </div>
                <div
                  style={{
                    fontSize: 25,
                    fontWeight: 800,
                    color: C.ink,
                    marginTop: 6,
                    lineHeight: 1.3,
                    minHeight: 100,
                  }}
                >
                  {it.t}
                </div>
                {it.who ? (
                  <div
                    style={{
                      display: "inline-block",
                      marginTop: 6,
                      fontSize: 20,
                      fontWeight: 800,
                      color: "#fff",
                      background: c,
                      borderRadius: 12,
                      padding: "2px 12px",
                      opacity: ramp(t, a + 0.4, 0.4),
                    }}
                  >
                    {it.who}
                  </div>
                ) : null}
              </div>
            );
          })}
        </FigCard>
      </Area>
    </AbsoluteFill>
  );
};

export const CHANGE_KINDS: Record<ChangeKind, React.FC<KindProps>> = {
  chain: Chain,
  changes: Changes,
};
