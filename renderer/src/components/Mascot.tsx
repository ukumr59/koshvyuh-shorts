import React from "react";
import { Img, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import type { WordTiming } from "../types";

interface Props {
  pose: "explain" | "hook_point" | "think" | "shocked" | "win";
  layout?: "hero" | "split_left" | "split_right" | "focus_data";
  sceneStartFrame: number;
  words: WordTiming[];
  mouthOpen?: number[];
  glowColor: string;
}

const LAYOUT_TARGET = {
  hero: { x: 0, size: 790, bottom: -10 },
  split_right: { x: 185, size: 675, bottom: -12 },
  split_left: { x: -185, size: 675, bottom: -12 },
  focus_data: { x: 225, size: 590, bottom: -14 },
};

export const Mascot: React.FC<Props> = ({
  pose,
  layout = "hero",
  sceneStartFrame,
  words,
  mouthOpen,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  const localFrame = Math.max(0, frame - sceneStartFrame);

  const wordActive = words.some((w) => t >= w.startSec && t <= w.endSec);
  const isMouthOpen =
    mouthOpen && mouthOpen.length > frame
      ? mouthOpen[frame] === 1
      : wordActive && Math.sin(frame * 0.85) > 0.05;

  const isSpeaking = wordActive || isMouthOpen;

  const entrance = spring({
    frame: localFrame,
    fps,
    config: { damping: 16, stiffness: 135, mass: 0.85 },
  });

  const target = LAYOUT_TARGET[layout] || LAYOUT_TARGET.hero;
  const breathe = 1 + Math.sin(frame / 22) * 0.01;
  const speakBounce = isSpeaking ? Math.abs(Math.sin(frame * 0.50)) * 4.5 : 0;
  const tilt = isSpeaking ? Math.sin(frame * 0.16) * 0.75 : Math.sin(frame * 0.06) * 0.3;

  const translateY = interpolate(entrance, [0, 1], [40, 0]) - speakBounce;
  const scale = interpolate(entrance, [0, 1], [0.94, 1.0]) * breathe;

  const closedSrc = staticFile(`character/${pose}.png`);
  const openSrc = staticFile(`character/${pose}_talk.png`);

  return (
    <div
      style={{
        position: "absolute",
        bottom: target.bottom,
        left: "50%",
        transform: `translateX(calc(-50% + ${target.x}px))`,
        width: target.size,
        height: target.size,
        pointerEvents: "none",
        display: "flex",
        alignItems: "flex-end",
        justifyContent: "center",
        zIndex: 8,
      }}
    >
      {/* Clean natural soft key-light shadow behind host (no neon halo orb) */}
      <div
        style={{
          position: "relative",
          width: target.size,
          height: target.size,
          transformOrigin: "bottom center",
          transform: `translateY(${translateY}px) scale(${scale}) rotate(${tilt}deg)`,
          filter: "drop-shadow(0 18px 34px rgba(0, 0, 0, 0.65))",
        }}
      >
        <Img
          src={closedSrc}
          style={{
            position: "absolute",
            inset: 0,
            width: "100%",
            height: "100%",
            objectFit: "contain",
            objectPosition: "bottom center",
            opacity: isMouthOpen ? 0 : 1,
          }}
        />
        <Img
          src={openSrc}
          style={{
            position: "absolute",
            inset: 0,
            width: "100%",
            height: "100%",
            objectFit: "contain",
            objectPosition: "bottom center",
            opacity: isMouthOpen ? 1 : 0,
          }}
        />
      </div>
    </div>
  );
};
