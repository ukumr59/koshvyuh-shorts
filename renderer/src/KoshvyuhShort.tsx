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
  if (mood === "crimson") return "#E05252";
  if (mood === "cyan") return "#2BA6CB";
  if (mood === "emerald") return accentSecondary;
  if (mood === "gold") return "#E6B44C";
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
    config: { damping: 18, stiffness: 155, mass: 0.8 },
  });

  // Subtle natural documentary camera drift (no dizzying zoom)
  const kenScale = interpolate(sceneProgress, [0, 1], [1.02, 1.09]);
  const kenX = interpolate(sceneProgress, [0, 1], activeSceneIdx % 2 === 0 ? [-10, 10] : [10, -10]);
  const kenY = interpolate(sceneProgress, [0, 1], [6, -10]);

  // Subtle matte 5-frame cross-fade settle on scene cuts (no sci-fi flash!)
  const cutDark = interpolate(localFrame, [0, 5], [0.45, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  const brandText = channel.brand_display || "KoshVyuh";
  const categoryText = channel.category_label || props.category.toUpperCase();
  const logoSrc = channel.logoFile ? staticFile(channel.logoFile) : null;
  const companyLogos = scene.logos || [];
  const logoJoiner = scene.logoJoiner || (scene.id === "hook" ? "→" : "×");

  const deskLabel =
    props.language === "hi"
      ? "कुबेर • स्ट्रैटेजी डेस्क"
      : props.language === "ta"
      ? "குபேர் • வணிக ஆய்வு"
      : "KUBER • STRATEGY DESK";

  const originalsLabel =
    props.language === "hi"
      ? "कोषव्यूह ओरिजिनल्स"
      : props.language === "ta"
      ? "கோஷ்வியூஹ் ஒரிஜினல்ஸ்"
      : "KOSHVYUH ORIGINALS";

  return (
    <AbsoluteFill
      style={{
        backgroundColor: "#0B1015",
        fontFamily,
        overflow: "hidden",
      }}
    >
      {props.audioFile ? <Audio src={staticFile(props.audioFile)} /> : null}

      {/* FULL-BLEED UNIQUE SCENE BACKDROP — natural filmic editorial grading (zero AI neon) */}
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
              filter: "brightness(1.03) contrast(1.06) saturate(1.15)",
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
            filter: "brightness(1.06) contrast(1.06) saturate(1.18)",
          }}
        />
      )}

      {/* Light, tasteful cinema readability scrim — lets the vivid photography shine through! */}
      <div
        style={{
          position: "absolute",
          inset: 0,
          background:
            "linear-gradient(180deg, rgba(10, 18, 28, 0.52) 0%, rgba(10, 18, 28, 0.20) 26%, rgba(10, 18, 28, 0.06) 54%, rgba(10, 18, 28, 0.18) 80%, rgba(7, 12, 18, 0.68) 100%)",
          pointerEvents: "none",
        }}
      />

      {/* Subtle warm editorial color wash tied to scene mood (non-AI, lifts flat shadows) */}
      <div
        style={{
          position: "absolute",
          inset: 0,
          background: `radial-gradient(ellipse at 50% 42%, ${moodColor}24 0%, rgba(0,0,0,0) 68%)`,
          pointerEvents: "none",
        }}
      />

      {/* Clean matte transition dip */}
      {cutDark > 0.01 && (
        <div
          style={{
            position: "absolute",
            inset: 0,
            backgroundColor: "#070B10",
            opacity: cutDark,
            pointerEvents: "none",
            zIndex: 24,
          }}
        />
      )}

      {/* STRONG PERSISTENT BROADCAST MASTHEAD — unmistakable KoshVyuh identity on EVERY frame */}
      <div
        style={{
          position: "absolute",
          top: 0,
          left: 0,
          right: 0,
          height: 152,
          padding: "56px 48px 16px",
          background: "linear-gradient(90deg, #0B2E2B 0%, #0F3B36 52%, #0C2533 100%)",
          borderBottom: `3px solid ${channel.accent_primary}`,
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          boxSizing: "border-box",
          zIndex: 30,
          boxShadow: "0 8px 24px rgba(0,0,0,0.45)",
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: 16 }}>
          {logoSrc ? (
            <Img
              src={logoSrc}
              style={{
                width: 68,
                height: 68,
                borderRadius: "50%",
                objectFit: "cover",
                border: `2.5px solid ${channel.accent_primary}`,
              }}
            />
          ) : null}
          <div style={{ display: "flex", flexDirection: "column", lineHeight: 1.06 }}>
            <span style={{ fontSize: 34, fontWeight: 800, color: "#FFFFFF", letterSpacing: 0.2 }}>
              {brandText}
            </span>
            <span style={{ fontSize: 16, fontWeight: 700, color: channel.accent_primary, letterSpacing: 0.6 }}>
              {channel.handle}
            </span>
          </div>
        </div>

        <div
          style={{
            padding: "8px 18px",
            borderRadius: 4,
            background: "rgba(255,255,255,0.08)",
            borderLeft: `4px solid ${channel.accent_secondary}`,
            fontSize: 18,
            fontWeight: 800,
            color: "#F8FAFC",
            letterSpacing: 1.0,
          }}
        >
          {categoryText}
        </div>
      </div>

      {/* Editorial Kicker + Crisp Headline */}
      <div
        style={{
          position: "absolute",
          top: 182,
          left: 54,
          right: 54,
          textAlign: layout === "hero" ? "center" : "left",
          opacity: headSpring,
          transform: `translateY(${interpolate(headSpring, [0, 1], [18, 0])}px)`,
          zIndex: 14,
        }}
      >
        <div
          style={{
            fontSize: 20,
            fontWeight: 800,
            letterSpacing: 2.2,
            color: moodColor,
            marginBottom: 8,
            textShadow: "0 2px 10px rgba(0,0,0,0.92)",
          }}
        >
          {scene.kicker}
        </div>
        <div
          style={{
            fontSize: props.language === "ta" ? 36 : props.language === "hi" ? 44 : 50,
            fontWeight: 800,
            color: "#FFFFFF",
            lineHeight: props.language === "en" ? 1.08 : 1.24,
            whiteSpace: "pre-line",
            letterSpacing: props.language === "en" ? -1.2 : 0,
            textShadow: "0 4px 20px rgba(0,0,0,0.88)",
          }}
        >
          {scene.headline}
        </div>
      </div>

      {/* Company Logos Strip (editorial white badges — Ford, TATA, JLR, Land Rover, Range Rover) */}
      {companyLogos.length > 0 && (
        <div
          style={{
            position: "absolute",
            top: 358,
            left: 54,
            right: 54,
            display: "flex",
            alignItems: "center",
            justifyContent: layout === "hero" ? "center" : "flex-start",
            gap: 16,
            opacity: headSpring,
            zIndex: 15,
          }}
        >
          {companyLogos.map((file, i) => (
            <React.Fragment key={file}>
              <div
                style={{
                  background: "rgba(255, 255, 255, 0.97)",
                  borderRadius: 8,
                  padding: "8px 20px",
                  height: 58,
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                  boxShadow: "0 6px 18px rgba(0,0,0,0.45)",
                }}
              >
                <Img
                  src={staticFile(`brand_logos/${file}`)}
                  style={{ height: 34, maxWidth: 146, objectFit: "contain" }}
                />
              </div>
              {i < companyLogos.length - 1 && (
                <span style={{ fontSize: 30, fontWeight: 800, color: moodColor }}>{logoJoiner}</span>
              )}
            </React.Fragment>
          ))}
        </div>
      )}

      {/* Hero Koshvyuh Brand Crest on Intro & Closing End-Card */}
      {logoSrc && (scene.id === "intro" || scene.id === "cta") && (
        <div
          style={{
            position: "absolute",
            top: scene.id === "cta" ? 340 : 750,
            left: "50%",
            transform: "translateX(-50%)",
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
            gap: 10,
            opacity: headSpring,
            zIndex: 15,
          }}
        >
          <Img
            src={logoSrc}
            style={{
              width: scene.id === "cta" ? 168 : 148,
              height: scene.id === "cta" ? 168 : 148,
              borderRadius: "50%",
              objectFit: "cover",
              border: `4px solid ${channel.accent_primary}`,
              boxShadow: "0 14px 36px rgba(0,0,0,0.68)",
            }}
          />
          {scene.id === "intro" && (
            <div
              style={{
                padding: "6px 18px",
                borderRadius: 4,
                background: channel.accent_primary,
                color: "#090E14",
                fontSize: 17,
                fontWeight: 800,
                letterSpacing: 1.6,
              }}
            >
              {originalsLabel}
            </div>
          )}
        </div>
      )}

      {/* Main Editorial Data / Story Visual Stage */}
      <div
        style={{
          position: "absolute",
          top:
            scene.id === "cta"
              ? 534
              : companyLogos.length > 0
              ? layout === "focus_data"
                ? 432
                : 442
              : layout === "focus_data"
              ? 402
              : 422,
          left: 54,
          right: 54,
          height: scene.id === "intro" ? 290 : layout === "focus_data" ? 510 : 468,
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

      {/* Explicit Editorial Source Line directly under Hook/Data scenes (human journalism trust!) */}
      {scene.sourceNote && (
        <div
          style={{
            position: "absolute",
            top: layout === "focus_data" ? 948 : 926,
            left: 54,
            right: 54,
            textAlign: layout === "hero" ? "center" : "left",
            fontSize: 17,
            fontWeight: 600,
            color: "rgba(226, 232, 240, 0.78)",
            letterSpacing: 0.3,
            zIndex: 15,
            textShadow: "0 2px 8px rgba(0,0,0,0.95)",
          }}
        >
          {scene.sourceNote}
        </div>
      )}

      {/* Clean Broadcast Subtitles */}
      <div
        style={{
          position: "absolute",
          top: layout === "focus_data" ? 996 : 982,
          left: 48,
          right: 48,
          display: "flex",
          justifyContent: "center",
          zIndex: 16,
        }}
      >
        <Captions
          words={scene.words}
          theme={channel}
          fontFamily={fontFamily}
          chunkSize={props.language === "ta" ? 3 : 5}
        />
      </div>

      {/* Broadcast Host Lower-Third Nameplate during Intro */}
      {scene.id === "intro" && (
        <div
          style={{
            position: "absolute",
            bottom: 108,
            left: 48,
            background: "rgba(7, 14, 18, 0.92)",
            borderLeft: `5px solid ${channel.accent_primary}`,
            padding: "10px 22px",
            borderRadius: 4,
            zIndex: 20,
            boxShadow: "0 10px 26px rgba(0,0,0,0.55)",
          }}
        >
          <div style={{ fontSize: 22, fontWeight: 800, color: "#FFFFFF", letterSpacing: 0.5 }}>
            {deskLabel}
          </div>
          <div style={{ fontSize: 15, fontWeight: 700, color: channel.accent_secondary, letterSpacing: 0.6 }}>
            {brandText} • {channel.handle}
          </div>
        </div>
      )}

      {/* Camera-Directed Recurring Host (Kuber) */}
      <Mascot
        pose={scene.pose}
        layout={layout}
        sceneStartFrame={sceneStartFrame}
        words={scene.words}
        mouthOpen={props.mouthOpen}
        glowColor={moodColor}
      />

      {/* Solid grounded footer band with Disclaimer + persistent KoshVyuh watermark */}
      <div
        style={{
          position: "absolute",
          bottom: 0,
          left: 0,
          right: 0,
          height: 86,
          padding: "0 48px 10px",
          background: "linear-gradient(180deg, rgba(7, 11, 15, 0) 0%, rgba(7, 11, 15, 0.96) 52%, #070B0F 100%)",
          display: "flex",
          justifyContent: "space-between",
          alignItems: "flex-end",
          boxSizing: "border-box",
          zIndex: 22,
        }}
      >
        <div
          style={{
            fontSize: 16,
            fontWeight: 600,
            color: "rgba(226, 232, 240, 0.72)",
            letterSpacing: 0.2,
          }}
        >
          {props.requiresDisclaimer ? channel.disclaimer : ""}
        </div>
        <div style={{ display: "flex", alignItems: "center", gap: 8, opacity: 0.85 }}>
          {logoSrc ? (
            <Img
              src={logoSrc}
              style={{
                width: 26,
                height: 26,
                borderRadius: "50%",
                objectFit: "cover",
                border: `1.5px solid ${channel.accent_primary}`,
              }}
            />
          ) : null}
          <span style={{ fontSize: 16, fontWeight: 800, color: "#FFFFFF", letterSpacing: 0.3 }}>
            {channel.handle}
          </span>
        </div>
      </div>

      {/* Single razor-thin continuous bottom progress bar */}
      <div
        style={{
          position: "absolute",
          bottom: 0,
          left: 0,
          right: 0,
          height: 5,
          background: "rgba(255,255,255,0.14)",
          zIndex: 32,
        }}
      >
        <div
          style={{
            width: `${totalProgressPct}%`,
            height: "100%",
            background: channel.accent_primary,
          }}
        />
      </div>
    </AbsoluteFill>
  );
};
