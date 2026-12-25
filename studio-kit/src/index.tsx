import React from "react";
import { AbsoluteFill, Composition, getInputProps, registerRoot, Sequence, useCurrentFrame } from "remotion";
import { ThreeCanvas } from "@remotion/three";
import { FontGate, TopText } from "./text";
import { Twos } from "./looks";
import { G, H, Lights, Part, Rig, W } from "./core";

/** Starter scene, only to prove the setup works. Replace it: one file per video, and register each one in LIST. */
const Starter: React.FC = () => {
  const f = useCurrentFrame();
  return (
    <AbsoluteFill style={{ background: "#9FD4F5" }}>
      <ThreeCanvas width={W} height={H} shadows>
        <Rig cam={{ pos: [0, 4, 14], at: [0, 1, 0] }} />
        <Lights />
        <Part g={G.ball} c="#FFC93C" p={[0, 1 + Math.abs(Math.sin(f / 8)), 0]} />
        <Part g={G.cyl} c="#7CC04B" p={[0, -0.5, 0]} s={[6, 1, 6]} />
      </ThreeCanvas>
      <TopText text="starter" />
    </AbsoluteFill>
  );
};
/** id, scene, length in frames (a voiced one: the "end" in its vo_<name>.json) */
const LIST: [string, React.FC, number][] = [["starter", Starter, 60]];
const Root: React.FC = () => (<>{LIST.map(([id, C, n]) => <React.Fragment key={id}>
  <Composition id={id} component={() => <FontGate><Twos><C /></Twos></FontGate>} durationInFrames={n} fps={30} width={W} height={H} />
  {LOOK.length ? <Composition id={id + "-look"} component={() => <FontGate><Look C={C} /></FontGate>} durationInFrames={LOOK.length} fps={30} width={W} height={H} /> : null}
</React.Fragment>)}</>);
/** The frames a look sheet asks for (stills.mjs passes them), as a short film of their own: the scene is loaded once and stepped through them, not loaded anew for every picture. */
const LOOK = (((getInputProps() as { look?: number[] }).look) || []).map(Number);
const Look: React.FC<{ C: React.FC }> = ({ C }) => { const f = useCurrentFrame(); return <Sequence from={f - (LOOK[f] ?? f)} layout="none"><Twos><C /></Twos></Sequence>; };  // inside, the scene's clock reads the wanted frame
registerRoot(Root);
