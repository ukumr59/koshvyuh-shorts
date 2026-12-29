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
  glowColor,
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
    config: { damping: 14, stiffness: 125, mass: 0.82 },
  });

  const target = LAYOUT_TARGET[layout] || LAYOUT_TARGET.hero;
  const breathe = 1 + Math.sin(frame / 22) * 0.013;
  const speakBounce = isSpeaking ? Math.abs(Math.sin(frame * 0.52)) * 5.5 : 0;
  const tilt = isSpeaking ? Math.sin(frame * 0.16) * 0.95 : Math.sin(frame * 0.06) * 0.4;
  // Subtle dramatic camera push during scene
  const camPush = interpolate(localFrame, [0, 180], [1, 1.04], { extrapolateRight: "clamp" });

  const translateY = interpolate(entrance, [0, 1], [54, 0]) - speakBounce;
  const scale = interpolate(entrance, [0, 1], [0.91, 1.0]) * breathe * camPush;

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
      {/* Dynamic mood-lit studio rim halo so Kuber blends physically into the scene lighting */}
      <div
        style={{
          position: "absolute",
          bottom: target.size * 0.08,
          width: target.size * 0.82,
          height: target.size * 0.82,
          borderRadius: "50%",
          background: `radial-gradient(circle, ${glowColor}66 0%, ${glowColor}1E 44%, transparent 70%)`,
          filter: "blur(18px)",
        }}
      />
      <div
        style={{
          position: "relative",
          width: target.size,
          height: target.size,
          transformOrigin: "bottom center",
          transform: `translateY(${translateY}px) scale(${scale}) rotate(${tilt}deg)`,
          filter: `drop-shadow(0 24px 44px rgba(0, 0, 0, 0.72)) drop-shadow(0 -2px 18px ${glowColor}28)`,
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
