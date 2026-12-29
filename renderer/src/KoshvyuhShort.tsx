import React from "react";
import {
  AbsoluteFill,
  Audio,
  Img,
  Loop,
  OffthreadVideo,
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
import type { EpisodeManifest, RenderedScene } from "./types";

const DEFAULT_BACKDROPS = [
  "backdrops/hook_suv.jpg",
  "backdrops/victory_studio.jpg",
  "backdrops/crash_2008.jpg",
  "backdrops/factory.jpg",
  "backdrops/global_skyline.jpg",
];

function getMoodColor(
  mood: RenderedScene["mood"],
  accentPrimary: string,
  accentSecondary: string
): string {
  if (mood === "crimson") return "#F87171";
  if (mood === "cyan") return "#38BDF8";
  if (mood === "emerald") return accentSecondary;
  if (mood === "gold") return "#FCD34D";
  return accentPrimary;
}

function getAutoLayout(scene: RenderedScene): "hero" | "split_left" | "split_right" | "focus_data" {
  if (scene.layout) return scene.layout;
  if (scene.visual.type === "bars") return "focus_data";
  if (scene.visual.type === "timeline") return "split_right";
  if (scene.visual.type === "steps") return "split_left";
  if (scene.visual.type === "comparison") return "split_right";
  return "hero";
}

function getAutoBackdrop(scene: RenderedScene, idx: number): string {
  if (scene.backdrop) return `backdrops/${scene.backdrop}`;
  if (scene.id === "hook") return "backdrops/hook_suv.jpg";
  if (scene.id === "intro" || scene.id === "cta") return "backdrops/victory_studio.jpg";
  if (scene.id === "context") return "backdrops/crash_2008.jpg";
  if (scene.id === "strategy" || scene.id === "lesson") return "backdrops/factory.jpg";
  if (scene.id === "data") return "backdrops/global_skyline.jpg";
  return DEFAULT_BACKDROPS[idx % DEFAULT_BACKDROPS.length];
}

// Deterministic floating dust bokeh motes (zero flicker across renders)
const MOTES = Array.from({ length: 16 }, (_, i) => ({
  x: (i * 73 + 19) % 100,
  y: (i * 41 + 11) % 92,
  r: 2.5 + (i % 4) * 1.4,
  speed: 0.14 + (i % 5) * 0.05,
  op: 0.18 + (i % 4) * 0.09,
}));

export const KoshvyuhShort: React.FC<EpisodeManifest> = (props) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  const fontFamily = getFontStack(props.language);
  const { channel, scenes } = props;

  let activeSceneIdx = scenes.findIndex((s) => t >= s.startSec && t < s.endSec);
  if (activeSceneIdx === -1) activeSceneIdx = scenes.length - 1;
  const scene = scenes[activeSceneIdx];
  const sceneStartFrame = Math.floor(scene.startSec * fps);
  const sceneEndFrame = Math.ceil(scene.endSec * fps);
  const sceneDurationFrames = Math.max(1, sceneEndFrame - sceneStartFrame);
  const localFrame = Math.max(0, frame - sceneStartFrame);
  const sceneProgress = Math.min(1, localFrame / sceneDurationFrames);

  const moodColor = getMoodColor(
    scene.mood || (scene.id === "context" ? "crimson" : scene.id === "strategy" ? "cyan" : "amber"),
    channel.accent_primary,
    channel.accent_secondary
  );
  const layout = getAutoLayout(scene);
  const backdropFile = getAutoBackdrop(scene, activeSceneIdx);

  const headSpring = spring({
    frame: localFrame,
    fps,
    config: { damping: 16, stiffness: 145, mass: 0.8 },
  });

  // Smooth Ken Burns camera push + subtle pan per scene
  const kenScale = interpolate(sceneProgress, [0, 1], [1.03, 1.15]);
  const kenX = interpolate(sceneProgress, [0, 1], activeSceneIdx % 2 === 0 ? [-14, 14] : [14, -14]);
  const kenY = interpolate(sceneProgress, [0, 1], [10, -14]);

  // Crisp 5-frame luminous cut flash on every scene transition
  const cutFlash = interpolate(localFrame, [0, 5], [0.32, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  const brandText = channel.brand_display || "KoshVyuh";
  const categoryText = channel.category_label || props.category.toUpperCase();

  return (
    <AbsoluteFill
      style={{
        backgroundColor: "#04080C",
        fontFamily,
        overflow: "hidden",
      }}
    >
      {/* Audio Track */}
      {props.audioFile ? <Audio src={staticFile(props.audioFile)} /> : null}

      {/* FULL-BLEED CINEMATIC BACKDROP (Looping HD Video B-roll when available, else editorial JPG + Ken Burns) */}
      {scene.backdropVideo ? (
        <Loop durationInFrames={fps * 10}>
          <OffthreadVideo
            src={staticFile(scene.backdropVideo)}
            muted
            style={{
              position: "absolute",
              inset: -24,
              width: "calc(100% + 48px)",
              height: "calc(100% + 48px)",
              objectFit: "cover",
              transform: `scale(${kenScale * 0.98})`,
              filter: "brightness(0.54) contrast(1.14) saturate(1.08)",
            }}
          />
        </Loop>
      ) : (
        <Img
          src={staticFile(backdropFile)}
          style={{
            position: "absolute",
            inset: -24,
            width: "calc(100% + 48px)",
            height: "calc(100% + 48px)",
            objectFit: "cover",
            transform: `scale(${kenScale}) translate(${kenX}px, ${kenY}px)`,
            filter: "brightness(0.62) contrast(1.12) saturate(1.08)",
          }}
        />
      )}

      {/* Cinematic Mood Tint + Readability Scrims */}
      <div
        style={{
          position: "absolute",
          inset: 0,
          background: `radial-gradient(ellipse at 50% 34%, ${moodColor}28 0%, transparent 56%),
                       linear-gradient(180deg, rgba(4, 9, 13, 0.78) 0%, rgba(4, 9, 13, 0.36) 36%, rgba(4, 9, 13, 0.52) 66%, rgba(3, 6, 10, 0.96) 100%)`,
          pointerEvents: "none",
        }}
      />

      {/* Subtle atmospheric golden bokeh particles */}
      <div style={{ position: "absolute", inset: 0, pointerEvents: "none", overflow: "hidden" }}>
        {MOTES.map((m, i) => {
          const py = ((m.y - t * m.speed * 18) % 100 + 100) % 100;
          const px = m.x + Math.sin(t * 0.6 + i) * 2.5;
          return (
            <div
              key={i}
              style={{
                position: "absolute",
                left: `${px}%`,
                top: `${py}%`,
                width: m.r * 2,
                height: m.r * 2,
                borderRadius: "50%",
                background: i % 3 === 0 ? "#FFFFFF" : moodColor,
                opacity: m.op,
                filter: "blur(1.2px)",
              }}
            />
          );
        })}
      </div>

      {/* Vignette edge frame */}
      <div
        style={{
          position: "absolute",
          inset: 0,
          boxShadow: "inset 0 0 180px rgba(0, 0, 0, 0.78)",
          pointerEvents: "none",
        }}
      />

      {/* Luminous cut-transition pulse */}
      {cutFlash > 0.01 && (
        <div
          style={{
            position: "absolute",
            inset: 0,
            background: `radial-gradient(circle at 50% 45%, ${moodColor} 0%, transparent 72%)`,
            opacity: cutFlash,
            mixBlendMode: "screen",
            pointerEvents: "none",
            zIndex: 25,
          }}
        />
      )}

      {/* Instagram-Stories-style segmented scene progress bar (centered safe margin) */}
      <div
        style={{
          position: "absolute",
          top: 72,
          left: 58,
          right: 58,
          display: "flex",
          gap: 8,
          zIndex: 20,
        }}
      >
        {scenes.map((_, idx) => {
          const fill = idx < activeSceneIdx ? 100 : idx === activeSceneIdx ? sceneProgress * 100 : 0;
          return (
            <div
              key={idx}
              style={{
                flex: 1,
                height: 5,
                borderRadius: 999,
                background: "rgba(255, 255, 255, 0.22)",
                overflow: "hidden",
              }}
            >
              <div
                style={{
                  width: `${fill}%`,
                  height: "100%",
                  borderRadius: 999,
                  background: `linear-gradient(90deg, ${themeOrMood(idx, activeSceneIdx, channel.accent_secondary)}, ${moodColor})`,
                  boxShadow: idx === activeSceneIdx ? `0 0 10px ${moodColor}` : "none",
                }}
              />
            </div>
          );
        })}
      </div>

      {/* Minimal 100% Localized Broadcast Header */}
      <div
        style={{
          position: "absolute",
          top: 102,
          left: 58,
          right: 58,
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          zIndex: 20,
        }}
      >
        <div
          style={{
            display: "flex",
            alignItems: "center",
            gap: 11,
            padding: "8px 20px",
            borderRadius: 999,
            background: "rgba(5, 11, 16, 0.65)",
            border: `1px solid ${channel.accent_primary}66`,
            backdropFilter: "blur(10px)",
          }}
        >
          <span
            style={{
              width: 12,
              height: 12,
              borderRadius: 3,
              background: channel.accent_primary,
              transform: "rotate(45deg)",
              display: "inline-block",
              boxShadow: `0 0 12px ${channel.accent_primary}`,
            }}
          />
          <span style={{ fontSize: 23, fontWeight: 800, color: "#FFFFFF", letterSpacing: 0.3 }}>
            {brandText}
          </span>
        </div>

        <div
          style={{
            padding: "8px 18px",
            borderRadius: 999,
            background: "rgba(5, 11, 16, 0.60)",
            border: "1px solid rgba(255,255,255,0.18)",
            backdropFilter: "blur(10px)",
            fontSize: 19,
            fontWeight: 700,
            color: "#F1F5F9",
            letterSpacing: 0.8,
          }}
        >
          {categoryText}
        </div>
      </div>

      {/* Editorial Kicker + Bold Hook Headline */}
      <div
        style={{
          position: "absolute",
          top: 186,
          left: 58,
          right: 58,
          textAlign: layout === "hero" ? "center" : "left",
          opacity: headSpring,
          transform: `translateY(${interpolate(headSpring, [0, 1], [28, 0])}px)`,
          zIndex: 14,
        }}
      >
        <div
          style={{
            fontSize: 22,
            fontWeight: 800,
            letterSpacing: 2.2,
            color: moodColor,
            marginBottom: 8,
            textShadow: "0 2px 14px rgba(0,0,0,0.85)",
          }}
        >
          {scene.kicker}
        </div>
        <div
          style={{
            fontSize: props.language === "ta" ? 46 : props.language === "hi" ? 56 : 62,
            fontWeight: 800,
            color: "#FFFFFF",
            lineHeight: props.language === "en" ? 1.06 : 1.22,
            whiteSpace: "pre-line",
            letterSpacing: props.language === "en" ? -1.5 : 0,
            textShadow: "0 8px 32px rgba(0,0,0,0.85)",
          }}
        >
          {scene.headline}
        </div>
      </div>

      {/* Motion Graphics Story Visual Stage (Full balanced width!) */}
      <div
        style={{
          position: "absolute",
          top: layout === "focus_data" ? 372 : 396,
          left: 58,
          right: 58,
          height: layout === "focus_data" ? 580 : 520,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          zIndex: 12,
        }}
      >
        <SceneVisualCard
          visual={scene.visual}
          sceneStartFrame={sceneStartFrame}
          sceneDurationFrames={sceneDurationFrames}
          moodColor={moodColor}
          theme={channel}
          fontFamily={fontFamily}
          layout={layout}
        />
      </div>

      {/* Kinetic Netflix / Hormozi Captions (Clean, bold, zero chunky capsule!) */}
      <div
        style={{
          position: "absolute",
          top: layout === "focus_data" ? 992 : 956,
          left: 52,
          right: 52,
          display: "flex",
          justifyContent: "center",
          zIndex: 16,
        }}
      >
        <Captions
          words={scene.words}
          theme={channel}
          fontFamily={fontFamily}
          chunkSize={props.language === "ta" ? 3 : 4}
        />
      </div>

      {/* Camera-Directed Recurring Character (Kuber) */}
      <Mascot
        pose={scene.pose}
        layout={layout}
        sceneStartFrame={sceneStartFrame}
        words={scene.words}
        mouthOpen={props.mouthOpen}
        glowColor={moodColor}
      />

      {/* Clean seamless bottom vignette + discreet grounded disclaimer */}
      <div
        style={{
          position: "absolute",
          bottom: 0,
          left: 0,
          right: 0,
          height: 170,
          background: "linear-gradient(180deg, transparent 0%, rgba(3, 6, 10, 0.94) 100%)",
          pointerEvents: "none",
          zIndex: 18,
        }}
      />
      {props.requiresDisclaimer && (
        <div
          style={{
            position: "absolute",
            bottom: 34,
            left: 58,
            right: 58,
            textAlign: "center",
            fontSize: 18,
            fontWeight: 600,
            color: "rgba(226, 232, 240, 0.65)",
            letterSpacing: 0.4,
            zIndex: 22,
            textShadow: "0 2px 10px rgba(0,0,0,0.95)",
          }}
        >
          {channel.disclaimer}
        </div>
      )}
    </AbsoluteFill>
  );
};

function themeOrMood(idx: number, activeIdx: number, secondary: string): string {
  return idx < activeIdx ? "#FFFFFF" : secondary;
}
