// 専用の場面や図の場面が共通で使う小さな道具（時刻、イージング、色、図の枠、SVG の文字と矢印、数え上げ）
import React from "react";
import { Easing, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { C, colorOf } from "./theme";
import { Item } from "./types";

// 模式図に必ず出す札。例の値で動かした図を、実験や資料の値と取り違えさせない
export const SCHEMATIC = "模式図・例の値（実験の値ではない）";

// 場面の頭からの秒
export const useT = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return frame / fps;
};

// t が a から dur 秒かけて 0→1
export const ramp = (t: number, a: number, dur = 0.8) =>
  interpolate(t, [a, a + dur], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.out(Easing.cubic),
  });

export const lerp = (a: number, b: number, p: number) => a + (b - a) * p;

export const col = (c?: string, fb: string = C.blue) => colorOf(c, fb);

// 項目を出す時刻（その項目の文の頭 + 少し）
export const at0 = (at: number[], it?: Item, plus = 0.2) =>
  (at[it?.l ?? 0] ?? 0) + plus;

// 項目のうち、役割の名前（key）が k のもの
export const ofKey = (items: Item[] | undefined, k: string) =>
  (items ?? []).filter((it) => it.key === k);

// 色を明るく（f > 0）・暗く（f < 0）する（#rrggbb）
export const shade = (hex: string, f: number) => {
  const n = parseInt(hex.slice(1), 16);
  const ch = [(n >> 16) & 255, (n >> 8) & 255, n & 255].map((v) =>
    Math.round(f >= 0 ? v + (255 - v) * f : v * (1 + f)),
  );
  return `rgb(${ch[0]},${ch[1]},${ch[2]})`;
};

// 数え上げの表示。途中は元の値と同じ桁で丸め、終わったら元の値をそのまま出す
// （toFixed で桁を決め打ちすると 0.0725 が 0.072500、12 が 12.00 のように 0 で埋まる）
export const countText = (v: number, p: number) => {
  if (p >= 1) return String(v);
  const digits = (String(v).split(".")[1] ?? "").length;
  return (v * p).toFixed(digits);
};

// 図の枠。左上に図の札（模式図の断りなど）、右下に読み値
export const FigCard: React.FC<{
  tag?: string;
  readout?: React.ReactNode;
  children: React.ReactNode;
  style?: React.CSSProperties;
}> = ({ tag, readout, children, style }) => (
  <div
    style={{
      position: "relative",
      width: "100%",
      height: "100%",
      background: "rgba(255,255,255,0.93)",
      border: `4px solid ${C.line}`,
      borderRadius: 26,
      boxShadow: "0 10px 0 rgba(0,0,0,0.06)",
      ...style,
    }}
  >
    {tag ? (
      <div
        style={{
          position: "absolute",
          left: 22,
          top: 12,
          fontSize: 22,
          fontWeight: 800,
          color: C.sub,
        }}
      >
        {tag}
      </div>
    ) : null}
    {children}
    {readout ? (
      <div
        style={{
          position: "absolute",
          right: 22,
          bottom: 12,
          fontSize: 26,
          fontWeight: 800,
          color: C.ink,
          background: "#f6f1e7",
          borderRadius: 14,
          padding: "4px 16px",
        }}
      >
        {readout}
      </div>
    ) : null}
  </div>
);

// SVG の文字。値の文字は bg を付けると、下を通る線（基準の破線など）に消されない
export const Txt: React.FC<{
  x: number;
  y: number;
  s?: number;
  c?: string;
  a?: "start" | "middle" | "end";
  w?: number;
  o?: number;
  bg?: string;
  children: React.ReactNode;
}> = ({
  x,
  y,
  s = 22,
  c = C.ink,
  a = "middle",
  w = 800,
  o = 1,
  bg,
  children,
}) => (
  <text
    x={x}
    y={y}
    fontSize={s}
    fontWeight={w}
    fill={c}
    textAnchor={a}
    opacity={o}
    // 地の色の縁取りを先に塗り、その上に文字を描く
    stroke={bg}
    strokeWidth={bg ? 8 : 0}
    strokeLinejoin="round"
    paintOrder="stroke"
  >
    {children}
  </text>
);

// 矢印（線と三角）
export const Arrow: React.FC<{
  x1: number;
  y1: number;
  x2: number;
  y2: number;
  c: string;
  w?: number;
  dash?: string;
  o?: number;
}> = ({ x1, y1, x2, y2, c, w = 5, dash, o = 1 }) => {
  const ang = Math.atan2(y2 - y1, x2 - x1);
  const len = Math.hypot(x2 - x1, y2 - y1);
  if (len < 1) return null;
  const hx = x2 - 16 * Math.cos(ang);
  const hy = y2 - 16 * Math.sin(ang);
  const px = 8 * Math.cos(ang + Math.PI / 2);
  const py = 8 * Math.sin(ang + Math.PI / 2);
  return (
    <g opacity={o}>
      <line
        x1={x1}
        y1={y1}
        x2={hx}
        y2={hy}
        stroke={c}
        strokeWidth={w}
        strokeDasharray={dash}
        strokeLinecap="round"
      />
      <polygon
        points={`${x2},${y2} ${hx + px},${hy + py} ${hx - px},${hy - py}`}
        fill={c}
      />
    </g>
  );
};
