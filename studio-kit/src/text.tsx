import React, { useEffect, useState } from "react";
import { AbsoluteFill, OffthreadVideo, Sequence, useCurrentFrame, continueRender, delayRender, staticFile } from "remotion";
/** load the font before any frame is drawn (the painted labels need it too) */
export const FontGate: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [h] = useState(() => delayRender("font")), [ok, set] = useState(false);
  useEffect(() => { new FontFace("BalooL", `url(${staticFile("baloo-latin-800.woff2")})`, { weight: "800" }).load().then((x) => { document.fonts.add(x); set(true); continueRender(h); }); }, [h]);
  return ok ? <>{children}</> : null;
};
/** one line of game-dev style text, still for the whole video, inside the safe area */
export const TopText: React.FC<{ text: string }> = ({ text }) => (
  <AbsoluteFill style={{ top: 225, left: 100, right: 100, width: 880, height: 260, textAlign: "center", fontFamily: "BalooL", fontWeight: 800, fontSize: 78, lineHeight: 1.0, color: "#fff", whiteSpace: "pre-line", WebkitTextStroke: "16px #141414", paintOrder: "stroke fill", letterSpacing: -1 }}>{text}</AbsoluteFill>
);
type C = { a: number; b: number; w: (string | number)[][]; who: string };
/** spoken words, a few at a time, the word being said in yellow; characters' own lines sit in a blue tint */
export const Caps: React.FC<{ list: C[] }> = ({ list }) => {
  const f = useCurrentFrame(), c = list.find((x) => f >= x.a && f < x.b);
  if (!c) return null;
  const s = 0.9 + 0.1 * Math.min(1, (f - c.a) / 4);
  return <AbsoluteFill style={{ top: 235, height: 240, textAlign: "center", padding: "0 90px", fontFamily: "BalooL", fontWeight: 800, fontSize: 96, lineHeight: 1.02, WebkitTextStroke: "17px #141414", paintOrder: "stroke fill", transform: `scale(${s})`, transformOrigin: "50% 60px", display: "block" }}>
    {c.w.map((w, i) => { const on = f >= (w[1] as number) && (i === c.w.length - 1 || f < (c.w[i + 1][1] as number)); return <span key={i} style={{ color: on ? "#FFD83F" : "#fff" }}>{w[0]} </span>; })}</AbsoluteFill>;
};
/** the optional product ending: about 2 s of REAL product footage after the story, with the name or logo on it; "[Name], a [kind]" only when the footage does not show what it is (brand-integration knowledge/WHAT-IT-IS.md) and Appy has said yes to that line for the brand (SKILL.md, house rules). Clip in public/, from = the frame it starts, at = which part of a wide clip stays in view. No footage: leave this out. */
export const ProductEnding: React.FC<{ file: string; from: number; text: string; startAt?: number; at?: string }> = ({ file, from, text, startAt = 0, at = "50% 50%" }) => (
  <Sequence from={from}>
    <AbsoluteFill style={{ background: "#000" }}><OffthreadVideo muted src={staticFile(file)} trimBefore={startAt} style={{ width: "100%", height: "100%", objectFit: "cover", objectPosition: at }} /></AbsoluteFill>
    <TopText text={text} />
  </Sequence>
);
