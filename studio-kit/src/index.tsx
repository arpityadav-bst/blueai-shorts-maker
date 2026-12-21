import React from "react";
import { AbsoluteFill, Composition, registerRoot, useCurrentFrame } from "remotion";
import { ThreeCanvas } from "@remotion/three";
import { FontGate, TopText } from "./text";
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
const Root: React.FC = () => (<>{LIST.map(([id, C, n]) => <Composition key={id} id={id} component={() => <FontGate><C /></FontGate>} durationInFrames={n} fps={30} width={W} height={H} />)}</>);
registerRoot(Root);
