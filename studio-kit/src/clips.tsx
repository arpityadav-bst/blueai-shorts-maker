import React from "react";
import { AbsoluteFill, OffthreadVideo, Sequence, staticFile, useCurrentFrame } from "remotion";
import { Caps } from "./text";

/** A film from moving clips: one short clip for every beat, cut hard from one to the next, the narrator's captions on top.
 *  The clips are bought in the look the user chose (references/bought-looks.md); this file only plays them. It takes no still pictures: every film moves. */
export type Shot = { a: number; b: number; file: string; rate: number };
type Film = { frames: number; shots: Shot[] };

export const show = (data: Film, voice: { caps: unknown[] }) => {
  const at = (f: number) => { const i = data.shots.findIndex((s) => f < s.b); return i < 0 ? data.shots.length - 1 : i; };
  const Scene: React.FC = () => {
    const s = data.shots[at(useCurrentFrame())];
    return <AbsoluteFill style={{ background: "#000", overflow: "hidden" }}>
      <Sequence key={s.file} from={s.a} layout="none">
        <OffthreadVideo muted src={staticFile(s.file)} playbackRate={s.rate} style={{ width: "100%", height: "100%", objectFit: "cover" }} />
      </Sequence>
      <Caps list={voice.caps as any} />
    </AbsoluteFill>;
  };
  return { Scene };
};
