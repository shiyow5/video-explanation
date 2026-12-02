// 式と動く図で語を説明する場面の共通の枠。上に色つきの式と記号の札、下に動く図を置く。
// 台本の items のうち key "eq" が式（tex、v は文字の大きさ）、key "sym" が記号の札（tex と t）。
// それ以外の項目と時刻は、図の部品（Fig）にそのまま渡す。
// 式の各部分の色（台本の \textcolor{#...}{...}）と、図の対応する部分の色を同じにする。
// 使い方は references/formula-scenes.md、見本は src/custom/ExplainRate.tsx。
import React from "react";
import { AbsoluteFill } from "remotion";
import { FigCard, at0, ofKey, ramp, useT } from "./kit";
import { AREA, Area, KindProps, Title } from "./layout";
import { TeX, useMathFonts } from "./paper";
import { C } from "./theme";
import { Item } from "./types";

export type FigProps = {
  t: number; // 場面の頭からの秒
  at: number[];
  items: Item[];
  w: number;
  h: number;
};

// 下の 48px は用語の札（terms）と重なりやすいので、図を置かない
const TERM_NOTE_SPACE = 48;

export const ExplainShell: React.FC<
  KindProps & { Fig: React.FC<FigProps> }
> = ({ scene, at, Fig }) => {
  useMathFonts();
  const t = useT();
  const items = scene.items ?? [];
  const eqs = ofKey(items, "eq");
  const syms = ofKey(items, "sym");
  const eqH = eqs.length ? 96 : 0;
  const symH = syms.length ? 40 : 0;
  const symTop = eqs.length ? 30 + eqH : 50;
  const figTop = eqs.length || syms.length ? symTop + symH + 6 : 40;
  const figH = AREA.height - figTop - TERM_NOTE_SPACE;
  return (
    <AbsoluteFill>
      <Title scene={scene} />
      <Area>
        <FigCard tag={scene.axis}>
          {eqs.length ? (
            <div
              style={{
                position: "absolute",
                left: 0,
                right: 0,
                top: 30,
                height: eqH,
                display: "flex",
                justifyContent: "center",
                alignItems: "center",
                gap: 70,
              }}
            >
              {eqs.map((e, i) => (
                <div key={i} style={{ opacity: ramp(t, at0(at, e, 0), 0.6) }}>
                  <TeX tex={e.tex ?? ""} size={e.v ?? 38} />
                </div>
              ))}
            </div>
          ) : null}
          {syms.length ? (
            // 記号の定義は画面の中に必ず置く（読み上げだけにしない）
            <div
              style={{
                position: "absolute",
                left: 20,
                right: 20,
                top: symTop,
                height: symH,
                display: "flex",
                justifyContent: "center",
                gap: 14,
              }}
            >
              {syms.map((s, i) => (
                <div
                  key={i}
                  style={{
                    opacity: ramp(t, at0(at, s, 0.2), 0.5),
                    display: "flex",
                    alignItems: "center",
                    gap: 6,
                    background: "#f6f1e7",
                    borderRadius: 12,
                    padding: "2px 12px",
                    fontSize: 20,
                    fontWeight: 800,
                    color: C.sub,
                    whiteSpace: "nowrap",
                  }}
                >
                  <TeX tex={s.tex ?? ""} size={22} />
                  <span>{s.t}</span>
                </div>
              ))}
            </div>
          ) : null}
          <div
            style={{
              position: "absolute",
              left: 0,
              top: figTop,
              width: AREA.width,
              height: figH,
            }}
          >
            <Fig t={t} at={at} items={items} w={AREA.width} h={figH} />
          </div>
        </FigCard>
      </Area>
    </AbsoluteFill>
  );
};
