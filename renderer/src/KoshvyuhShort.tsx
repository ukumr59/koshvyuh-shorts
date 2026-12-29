import React from "react";
import {
  AbsoluteFill,
  Audio,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { getFontStack } from "./fonts";
import { Captions } from "./components/Captions";
import { Mascot } from "./components/Mascot";
import { SceneVisualCard } from "./components/SceneVisuals";
import type { EpisodeManifest } from "./types";

export const KoshvyuhShort: React.FC<EpisodeManifest> = (props) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const t = frame / fps;
  const fontFamily = getFontStack(props.language);
  const { channel, scenes } = props;

  // Locate current scene cleanly
  let activeSceneIdx = scenes.findIndex((s) => t >= s.startSec && t < s.endSec);
  if (activeSceneIdx === -1) activeSceneIdx = scenes.length - 1;
  const scene = scenes[activeSceneIdx];
  const sceneStartFrame = Math.floor(scene.startSec * fps);
  const localFrame = Math.max(0, frame - sceneStartFrame);

  const headSpring = spring({
    frame: localFrame,
    fps,
    config: { damping: 16, stiffness: 135, mass: 0.85 },
  });

  const progressPct = Math.min(100, Math.max(0, (frame / Math.max(1, durationInFrames - 1)) * 100));
  const bgDriftX = Math.sin(frame / 90) * 30;
  const bgDriftY = Math.cos(frame / 110) * 20;

  return (
    <AbsoluteFill
      style={{
        background: "linear-gradient(180deg, #061015 0%, #0A2120 48%, #04090D 100%)",
        fontFamily,
        overflow: "hidden",
      }}
    >
      {/* Audio Track (when supplied by pipeline) */}
      {props.audioFile ? <Audio src={staticFile(props.audioFile)} /> : null}

      {/* Subtle animated fintech grid */}
      <div
        style={{
          position: "absolute",
          inset: -60,
          backgroundImage:
            "linear-gradient(rgba(255,255,255,0.032) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,0.032) 1px, transparent 1px)",
          backgroundSize: "72px 72px",
          transform: `translate(${bgDriftX}px, ${bgDriftY}px)`,
          maskImage: "radial-gradient(ellipse at 50% 42%, black 20%, transparent 78%)",
        }}
      />

      {/* Ambient top glow */}
      <div
        style={{
          position: "absolute",
          top: -180,
          left: "50%",
          transform: "translateX(-50%)",
          width: 920,
          height: 620,
          borderRadius: "50%",
          background: `radial-gradient(circle, ${channel.accent_secondary}22 0%, transparent 65%)`,
          pointerEvents: "none",
        }}
      />

      {/* Top safe-area retention progress bar */}
      <div
        style={{
          position: "absolute",
          top: 84,
          left: 64,
          right: 136,
          height: 7,
          borderRadius: 999,
          background: "rgba(255, 255, 255, 0.14)",
          overflow: "hidden",
        }}
      >
        <div
          style={{
            width: `${progressPct}%`,
            height: "100%",
            borderRadius: 999,
            background: `linear-gradient(90deg, ${channel.accent_secondary}, ${channel.accent_primary})`,
          }}
        />
      </div>

      {/* Brand Header Row */}
      <div
        style={{
          position: "absolute",
          top: 118,
          left: 64,
          right: 136,
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
        }}
      >
        <div
          style={{
            display: "flex",
            alignItems: "center",
            gap: 12,
            padding: "9px 20px",
            borderRadius: 999,
            background: "rgba(11, 25, 28, 0.85)",
            border: `1.5px solid ${channel.accent_primary}55`,
          }}
        >
          <span
            style={{
              width: 14,
              height: 14,
              borderRadius: 4,
              background: channel.accent_primary,
              transform: "rotate(45deg)",
              display: "inline-block",
            }}
          />
          <span style={{ fontSize: 24, fontWeight: 800, color: "#FFFFFF", letterSpacing: 0.4 }}>
            Koshvyuh
          </span>
          <span
            style={{
              fontSize: 18,
              fontWeight: 700,
              color: channel.accent_secondary,
              paddingLeft: 6,
              borderLeft: "1px solid rgba(255,255,255,0.2)",
            }}
          >
            {channel.code.toUpperCase()}
          </span>
        </div>

        <div
          style={{
            padding: "8px 18px",
            borderRadius: 999,
            background: "rgba(255,255,255,0.08)",
            border: "1px solid rgba(255,255,255,0.14)",
            fontSize: 19,
            fontWeight: 700,
            color: "#E2E8F0",
            letterSpacing: 0.8,
          }}
        >
          {props.category.toUpperCase()}
        </div>
      </div>

      {/* Kicker + Bold Hook Headline */}
      <div
        style={{
          position: "absolute",
          top: 204,
          left: 64,
          right: 136,
          opacity: headSpring,
          transform: `translateY(${interpolate(headSpring, [0, 1], [24, 0])}px)`,
        }}
      >
        <div
          style={{
            fontSize: 23,
            fontWeight: 800,
            letterSpacing: 1.6,
            color: channel.accent_primary,
            marginBottom: 10,
          }}
        >
          {scene.kicker}
        </div>
        <div
          style={{
            fontSize: props.language === "ta" ? 44 : props.language === "hi" ? 54 : 60,
            fontWeight: 800,
            color: "#FFFFFF",
            lineHeight: props.language === "en" ? 1.08 : 1.24,
            whiteSpace: "pre-line",
            letterSpacing: props.language === "en" ? -1.4 : 0,
            textShadow: "0 6px 28px rgba(0,0,0,0.45)",
          }}
        >
          {scene.headline}
        </div>
      </div>

      {/* Animated Hero Data / Story Visual */}
      <div
        style={{
          position: "absolute",
          top: 416,
          left: 64,
          right: 136,
          height: 500,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
        }}
      >
        <SceneVisualCard
          visual={scene.visual}
          sceneStartFrame={sceneStartFrame}
          theme={channel}
          fontFamily={fontFamily}
        />
      </div>

      {/* Word-by-Word Kinetic Subtitles (Cleanly between card and Kuber, above Shorts/Reels UI!) */}
      <div
        style={{
          position: "absolute",
          top: 938,
          left: 64,
          right: 136,
          display: "flex",
          justifyContent: "center",
          zIndex: 10,
        }}
      >
        <Captions
          words={scene.words}
          theme={channel}
          fontFamily={fontFamily}
          chunkSize={props.language === "ta" ? 3 : 4}
        />
      </div>

      {/* Discreet Monetization-Safety Disclaimer (Always visible above platform UI) */}
      {props.requiresDisclaimer && (
        <div
          style={{
            position: "absolute",
            top: 1122,
            left: 64,
            right: 136,
            textAlign: "center",
            fontSize: 19,
            fontWeight: 600,
            color: "rgba(226, 232, 240, 0.72)",
            letterSpacing: 0.4,
            zIndex: 12,
            textShadow: "0 2px 8px rgba(0,0,0,0.7)",
          }}
        >
          {channel.disclaimer}
        </div>
      )}

      {/* Recurring Recognizable Character (Kuber) */}
      <Mascot
        pose={scene.pose}
        sceneStartFrame={sceneStartFrame}
        words={scene.words}
        mouthOpen={props.mouthOpen}
        glowColor={channel.accent_secondary}
      />

      {/* Safe bottom gradient vignette so waist crop blends seamlessly */}
      <div
        style={{
          position: "absolute",
          bottom: 0,
          left: 0,
          right: 0,
          height: 150,
          background: "linear-gradient(180deg, transparent 0%, rgba(4, 9, 13, 0.85) 100%)",
          pointerEvents: "none",
        }}
      />
    </AbsoluteFill>
  );
};
