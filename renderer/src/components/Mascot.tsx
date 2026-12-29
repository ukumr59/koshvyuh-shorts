import React from "react";
import { Img, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import type { WordTiming } from "../types";

interface Props {
  pose: "explain" | "hook_point" | "think" | "shocked" | "win";
  sceneStartFrame: number;
  words: WordTiming[];
  mouthOpen?: number[];
  glowColor: string;
}

export const Mascot: React.FC<Props> = ({ pose, sceneStartFrame, words, mouthOpen, glowColor }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  const localFrame = Math.max(0, frame - sceneStartFrame);

  // Check if character is actively speaking right now
  const wordActive = words.some((w) => t >= w.startSec && t <= w.endSec);
  // Real 30fps audio-energy lip-sync flag (fallback to syllabic pulse if missing)
  const isMouthOpen =
    mouthOpen && mouthOpen.length > frame
      ? mouthOpen[frame] === 1
      : wordActive && Math.sin(frame * 0.85) > 0.05;

  const isSpeaking = wordActive || isMouthOpen;

  const entrance = spring({
    frame: localFrame,
    fps,
    config: { damping: 14, stiffness: 120, mass: 0.85 },
  });

  // Gentle alive breathing + speech-synced micro-bounce
  const breathe = 1 + Math.sin(frame / 22) * 0.012;
  const speakBounce = isSpeaking ? Math.abs(Math.sin(frame * 0.55)) * 5 : 0;
  const tilt = isSpeaking ? Math.sin(frame * 0.16) * 0.85 : Math.sin(frame * 0.06) * 0.35;

  const translateY = interpolate(entrance, [0, 1], [48, 0]) - speakBounce;
  const scale = interpolate(entrance, [0, 1], [0.93, 1.0]) * breathe;

  const closedSrc = staticFile(`character/${pose}.png`);
  const openSrc = staticFile(`character/${pose}_talk.png`);

  return (
    <div
      style={{
        position: "absolute",
        bottom: -8,
        left: "50%",
        transform: "translateX(-50%)",
        width: 740,
        height: 740,
        pointerEvents: "none",
        display: "flex",
        alignItems: "flex-end",
        justifyContent: "center",
      }}
    >
      {/* Subtle studio rim glow behind Kuber */}
      <div
        style={{
          position: "absolute",
          bottom: 50,
          width: 560,
          height: 560,
          borderRadius: "50%",
          background: `radial-gradient(circle, ${glowColor}55 0%, ${glowColor}16 45%, transparent 72%)`,
          filter: "blur(10px)",
        }}
      />
      {/* Render both frames stacked and toggle opacity instantly so images stay decoded (zero flicker) */}
      <div
        style={{
          position: "relative",
          width: 730,
          height: 730,
          transformOrigin: "bottom center",
          transform: `translateY(${translateY}px) scale(${scale}) rotate(${tilt}deg)`,
          filter: "drop-shadow(0 20px 38px rgba(0, 0, 0, 0.58))",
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
