import React from "react";
import { AbsoluteFill, Img, staticFile } from "remotion";
import { getFontStack } from "./fonts";

export interface BannerProps {
  lang: "en" | "hi" | "ta";
  title: string;
  tagline: string;
  schedule: string;
  accentPrimary: string;
  accentSecondary: string;
  pose: "explain" | "hook_point" | "win";
}

export const ChannelBanner: React.FC<BannerProps> = ({
  lang,
  title,
  tagline,
  schedule,
  accentPrimary,
  accentSecondary,
  pose,
}) => {
  const fontFamily = getFontStack(lang);

  return (
    <AbsoluteFill
      style={{
        width: 2560,
        height: 1440,
        background: "linear-gradient(135deg, #050E12 0%, #0A2220 48%, #04090C 100%)",
        fontFamily,
        overflow: "hidden",
      }}
    >
      {/* Subtle panoramic fintech grid */}
      <div
        style={{
          position: "absolute",
          inset: 0,
          backgroundImage:
            "linear-gradient(rgba(255,255,255,0.032) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,0.032) 1px, transparent 1px)",
          backgroundSize: "76px 76px",
          maskImage: "radial-gradient(ellipse at 50% 50%, black 35%, transparent 92%)",
        }}
      />

      {/* Ambient radial lighting for TV & desktop breadth */}
      <div
        style={{
          position: "absolute",
          left: "16%",
          top: "50%",
          transform: "translateY(-50%)",
          width: 1100,
          height: 1100,
          borderRadius: "50%",
          background: `radial-gradient(circle, ${accentSecondary}24 0%, transparent 64%)`,
        }}
      />
      <div
        style={{
          position: "absolute",
          right: "14%",
          top: "50%",
          transform: "translateY(-50%)",
          width: 1000,
          height: 1000,
          borderRadius: "50%",
          background: `radial-gradient(circle, ${accentPrimary}26 0%, transparent 62%)`,
        }}
      />

      {/* Faint diamond accents framing desktop/TV wings */}
      <div
        style={{
          position: "absolute",
          left: 190,
          top: "50%",
          width: 260,
          height: 260,
          border: `2px solid ${accentPrimary}28`,
          transform: "translateY(-50%) rotate(45deg)",
        }}
      />
      <div
        style={{
          position: "absolute",
          right: 190,
          top: "50%",
          width: 260,
          height: 260,
          border: `2px solid ${accentSecondary}28`,
          transform: "translateY(-50%) rotate(45deg)",
        }}
      />

      {/* Horizontal accent lines defining desktop strip edges */}
      <div
        style={{
          position: "absolute",
          left: 0,
          right: 0,
          top: 508,
          height: 3,
          background: `linear-gradient(90deg, transparent 0%, ${accentPrimary}55 25%, ${accentSecondary}66 75%, transparent 100%)`,
        }}
      />
      <div
        style={{
          position: "absolute",
          left: 0,
          right: 0,
          top: 931,
          height: 3,
          background: `linear-gradient(90deg, transparent 0%, ${accentSecondary}55 25%, ${accentPrimary}66 75%, transparent 100%)`,
        }}
      />

      {/* Official YouTube Mobile-Safe Zone (1546 x 423 centered: x=507..2053, y=508..931) */}
      <div
        style={{
          position: "absolute",
          left: 507,
          top: 508,
          width: 1546,
          height: 423,
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          padding: "0 44px 0 46px",
          boxSizing: "border-box",
        }}
      >
        {/* Left Copy Block */}
        <div style={{ maxWidth: 1030, display: "flex", flexDirection: "column", gap: 18 }}>
          {/* Brand Chip */}
          <div style={{ display: "flex", alignItems: "center", gap: 14 }}>
            <div
              style={{
                display: "inline-flex",
                alignItems: "center",
                gap: 12,
                padding: "8px 22px",
                borderRadius: 999,
                background: "rgba(6, 17, 20, 0.85)",
                border: `1.5px solid ${accentPrimary}99`,
              }}
            >
              <span
                style={{
                  width: 14,
                  height: 14,
                  borderRadius: 3,
                  background: accentPrimary,
                  transform: "rotate(45deg)",
                  display: "inline-block",
                }}
              />
              <span
                style={{
                  fontSize: 22,
                  fontWeight: 800,
                  letterSpacing: 1.8,
                  color: "#FFFFFF",
                }}
              >
                KOSHVYUH
              </span>
              <span
                style={{
                  fontSize: 19,
                  fontWeight: 800,
                  color: accentSecondary,
                  paddingLeft: 10,
                  borderLeft: "1px solid rgba(255,255,255,0.22)",
                }}
              >
                {lang.toUpperCase()}
              </span>
            </div>
          </div>

          {/* Channel Name */}
          <div
            style={{
              fontSize: lang === "ta" ? 56 : lang === "hi" ? 72 : 80,
              fontWeight: 800,
              color: "#FFFFFF",
              lineHeight: 1.12,
              letterSpacing: lang === "en" ? -1.5 : 0,
              textShadow: "0 8px 30px rgba(0,0,0,0.5)",
              whiteSpace: "nowrap",
            }}
          >
            {title}
          </div>

          {/* Tagline */}
          <div
            style={{
              fontSize: lang === "ta" ? 24 : 29,
              fontWeight: 600,
              color: accentPrimary,
              lineHeight: 1.3,
              letterSpacing: 0.2,
            }}
          >
            {tagline}
          </div>

          {/* Schedule & Host Line */}
          <div
            style={{
              display: "inline-flex",
              alignItems: "center",
              gap: 10,
              fontSize: 22,
              fontWeight: 600,
              color: "rgba(226, 232, 240, 0.88)",
              marginTop: 4,
            }}
          >
            <span>{schedule}</span>
          </div>
        </div>

        {/* Right Kuber Portrait */}
        <div
          style={{
            position: "relative",
            width: 440,
            height: 423,
            display: "flex",
            alignItems: "flex-end",
            justifyContent: "center",
          }}
        >
          <div
            style={{
              position: "absolute",
              bottom: 18,
              width: 340,
              height: 340,
              borderRadius: "50%",
              background: `radial-gradient(circle, ${accentSecondary}55 0%, ${accentPrimary}18 45%, transparent 72%)`,
              filter: "blur(6px)",
            }}
          />
          <Img
            src={staticFile(`character/${pose}.png`)}
            style={{
              width: 420,
              height: 420,
              objectFit: "contain",
              objectPosition: "bottom center",
              filter: "drop-shadow(0 16px 28px rgba(0,0,0,0.55))",
            }}
          />
        </div>
      </div>
    </AbsoluteFill>
  );
};
