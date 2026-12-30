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
  "backdrops/evoque_street.jpg",
  "backdrops/boardroom_twilight.jpg",
  "backdrops/trading_crash_2008.jpg",
  "backdrops/robotics_plant.jpg",
  "backdrops/shanghai_boom.jpg",
  "backdrops/global_skyline.jpg",
  "backdrops/highlands_drive.jpg",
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
  return DEFAULT_BACKDROPS[idx % DEFAULT_BACKDROPS.length];
}

// Deterministic subtle floating dust bokeh motes
const MOTES = Array.from({ length: 14 }, (_, i) => ({
  x: (i * 73 + 19) % 100,
  y: (i * 41 + 11) % 92,
  r: 2.2 + (i % 4) * 1.2,
  speed: 0.14 + (i % 5) * 0.05,
  op: 0.16 + (i % 4) * 0.08,
}));

export const KoshvyuhShort: React.FC<EpisodeManifest> = (props) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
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
  const totalProgressPct = Math.min(100, Math.max(0, (frame / Math.max(1, durationInFrames - 1)) * 100));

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

  // Smooth Ken Burns camera push + gentle pan per scene
  const kenScale = interpolate(sceneProgress, [0, 1], [1.03, 1.13]);
  const kenX = interpolate(sceneProgress, [0, 1], activeSceneIdx % 2 === 0 ? [-14, 14] : [14, -14]);
  const kenY = interpolate(sceneProgress, [0, 1], [10, -14]);

  // Crisp 5-frame luminous cut flash on every scene transition
  const cutFlash = interpolate(localFrame, [0, 5], [0.28, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  const brandText = channel.brand_display || "KoshVyuh";
  const categoryText = channel.category_label || props.category.toUpperCase();
  const logoSrc = channel.logoFile ? staticFile(channel.logoFile) : null;
  const companyLogos = scene.logos || [];
  const logoJoiner = scene.logoJoiner || (scene.id === "hook" ? "→" : "×");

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

      {/* FULL-BLEED UNIQUE SCENE BACKDROP (Looping HD Video B-roll OR Story-Specific Editorial Photo) */}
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
              filter: "brightness(0.68) contrast(1.12) saturate(1.12)",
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
            filter: "brightness(0.74) contrast(1.10) saturate(1.12)",
          }}
        />
      )}

      {/* Balanced Atmospheric Scrim — lets each unique car/city/plant backdrop really SHINE */}
      <div
        style={{
          position: "absolute",
          inset: 0,
          background: `radial-gradient(ellipse at 50% 34%, ${moodColor}22 0%, transparent 56%),
                       linear-gradient(180deg, rgba(4, 9, 14, 0.72) 0%, rgba(4, 9, 14, 0.24) 38%, rgba(4, 9, 14, 0.34) 64%, rgba(3, 6, 10, 0.92) 100%)`,
          pointerEvents: "none",
        }}
      />

      {/* Subtle golden dust bokeh */}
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

      {/* Subtle cinematic vignette */}
      <div
        style={{
          position: "absolute",
          inset: 0,
          boxShadow: "inset 0 0 150px rgba(0, 0, 0, 0.68)",
          pointerEvents: "none",
        }}
      />

      {/* Luminous cut flash */}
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

      {/* Persistent Official Channel Logo Header (NO WhatsApp-status dashes!) */}
      <div
        style={{
          position: "absolute",
          top: 76,
          left: 54,
          right: 54,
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
            gap: 12,
            padding: "6px 20px 6px 6px",
            borderRadius: 999,
            background: "rgba(5, 11, 16, 0.72)",
            border: `1.5px solid ${channel.accent_primary}88`,
            backdropFilter: "blur(12px)",
            boxShadow: "0 10px 26px rgba(0,0,0,0.45)",
          }}
        >
          {logoSrc ? (
            <Img
              src={logoSrc}
              style={{
                width: 48,
                height: 48,
                borderRadius: "50%",
                objectFit: "cover",
                border: `2px solid ${channel.accent_primary}`,
              }}
            />
          ) : (
            <span
              style={{
                width: 14,
                height: 14,
                marginLeft: 12,
                borderRadius: 3,
                background: channel.accent_primary,
                transform: "rotate(45deg)",
                display: "inline-block",
              }}
            />
          )}
          <div style={{ display: "flex", flexDirection: "column", lineHeight: 1.08 }}>
            <span style={{ fontSize: 25, fontWeight: 800, color: "#FFFFFF", letterSpacing: 0.2 }}>
              {brandText}
            </span>
            <span style={{ fontSize: 13, fontWeight: 700, color: channel.accent_primary, letterSpacing: 0.5 }}>
              {channel.handle}
            </span>
          </div>
        </div>

        <div
          style={{
            padding: "9px 20px",
            borderRadius: 999,
            background: "rgba(5, 11, 16, 0.68)",
            border: "1px solid rgba(255,255,255,0.22)",
            backdropFilter: "blur(10px)",
            fontSize: 19,
            fontWeight: 700,
            color: "#F8FAFC",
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
          top: 168,
          left: 58,
          right: 58,
          textAlign: layout === "hero" ? "center" : "left",
          opacity: headSpring,
          transform: `translateY(${interpolate(headSpring, [0, 1], [24, 0])}px)`,
          zIndex: 14,
        }}
      >
        <div
          style={{
            fontSize: 21,
            fontWeight: 800,
            letterSpacing: 2.2,
            color: moodColor,
            marginBottom: 8,
            textShadow: "0 2px 14px rgba(0,0,0,0.92)",
          }}
        >
          {scene.kicker}
        </div>
        <div
          style={{
            fontSize: props.language === "ta" ? 44 : props.language === "hi" ? 54 : 60,
            fontWeight: 800,
            color: "#FFFFFF",
            lineHeight: props.language === "en" ? 1.06 : 1.22,
            whiteSpace: "pre-line",
            letterSpacing: props.language === "en" ? -1.4 : 0,
            textShadow: "0 8px 34px rgba(0,0,0,0.9)",
          }}
        >
          {scene.headline}
        </div>
      </div>

      {/* Official Brand / Company Logo Strip (Ford -> TATA, TATA x JLR, Range Rover / Land Rover) */}
      {companyLogos.length > 0 && (
        <div
          style={{
            position: "absolute",
            top: 344,
            left: 58,
            right: 58,
            display: "flex",
            alignItems: "center",
            justifyContent: layout === "hero" ? "center" : "flex-start",
            gap: 18,
            opacity: headSpring,
            transform: `translateY(${interpolate(headSpring, [0, 1], [16, 0])}px)`,
            zIndex: 15,
          }}
        >
          {companyLogos.map((file, i) => (
            <React.Fragment key={file}>
              <div
                style={{
                  background: "rgba(255, 255, 255, 0.96)",
                  borderRadius: 16,
                  padding: "10px 22px",
                  height: 62,
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                  boxShadow: "0 12px 28px rgba(0,0,0,0.52), 0 0 0 1px rgba(255,255,255,0.45)",
                }}
              >
                <Img
                  src={staticFile(`brand_logos/${file}`)}
                  style={{
                    height: 38,
                    maxWidth: 152,
                    objectFit: "contain",
                  }}
                />
              </div>
              {i < companyLogos.length - 1 && (
                <span
                  style={{
                    fontSize: 32,
                    fontWeight: 800,
                    color: moodColor,
                    textShadow: `0 0 16px ${moodColor}`,
                  }}
                >
                  {logoJoiner}
                </span>
              )}
            </React.Fragment>
          ))}
        </div>
      )}

      {/* Official Channel Logo Spotlight inside Intro & CTA scenes */}
      {logoSrc && (scene.id === "intro" || scene.id === "cta") && (
        <div
          style={{
            position: "absolute",
            top: scene.id === "cta" ? 344 : 836,
            left: "50%",
            transform: `translateX(-50%) scale(${interpolate(headSpring, [0, 1], [0.8, 1])})`,
            opacity: headSpring,
            zIndex: 15,
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
          }}
        >
          <Img
            src={logoSrc}
            style={{
              width: scene.id === "cta" ? 132 : 96,
              height: scene.id === "cta" ? 132 : 96,
              borderRadius: "50%",
              objectFit: "cover",
              border: `3.5px solid ${channel.accent_primary}`,
              boxShadow: `0 16px 42px rgba(0,0,0,0.68), 0 0 36px ${channel.accent_primary}55`,
            }}
          />
        </div>
      )}

      {/* Motion Graphics Story Visual Stage */}
      <div
        style={{
          position: "absolute",
          top:
            scene.id === "cta"
              ? 496
              : companyLogos.length > 0
              ? layout === "focus_data"
                ? 422
                : 432
              : layout === "focus_data"
              ? 392
              : 412,
          left: 58,
          right: 58,
          height: layout === "focus_data" ? 560 : 490,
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

      {/* Kinetic Netflix / Hormozi Captions */}
      <div
        style={{
          position: "absolute",
          top: layout === "focus_data" ? 1002 : 966,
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

      {/* Seamless bottom vignette + subtle grounded disclaimer */}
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
            color: "rgba(226, 232, 240, 0.72)",
            letterSpacing: 0.4,
            zIndex: 22,
            textShadow: "0 2px 10px rgba(0,0,0,0.95)",
          }}
        >
          {channel.disclaimer}
        </div>
      )}

      {/* Single ultra-thin continuous cinema progress bar along bottom edge (NOT WhatsApp-style dashes!) */}
      <div
        style={{
          position: "absolute",
          bottom: 0,
          left: 0,
          right: 0,
          height: 5,
          background: "rgba(255,255,255,0.12)",
          zIndex: 30,
        }}
      >
        <div
          style={{
            width: `${totalProgressPct}%`,
            height: "100%",
            background: `linear-gradient(90deg, ${channel.accent_secondary}, ${channel.accent_primary})`,
            boxShadow: `0 0 12px ${channel.accent_primary}`,
          }}
        />
      </div>
    </AbsoluteFill>
  );
};
