import React from "react";
import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import type { ChannelTheme, SceneVisual } from "../types";

interface Props {
  visual: SceneVisual;
  sceneStartFrame: number;
  theme: ChannelTheme;
  fontFamily: string;
}

const cardStyle: React.CSSProperties = {
  width: "100%",
  background: "linear-gradient(160deg, rgba(16, 36, 42, 0.90) 0%, rgba(8, 19, 24, 0.94) 100%)",
  border: "1.5px solid rgba(255, 255, 255, 0.13)",
  borderRadius: 32,
  padding: "36px 38px",
  boxShadow: "0 24px 60px rgba(0, 0, 0, 0.45), inset 0 1px 0 rgba(255, 255, 255, 0.10)",
  backdropFilter: "blur(14px)",
  boxSizing: "border-box",
};

export const SceneVisualCard: React.FC<Props> = ({
  visual,
  sceneStartFrame,
  theme,
  fontFamily,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const localFrame = Math.max(0, frame - sceneStartFrame);

  const cardSpring = spring({
    frame: localFrame,
    fps,
    config: { damping: 16, stiffness: 120, mass: 0.9 },
  });

  const baseTransform = `translateY(${interpolate(cardSpring, [0, 1], [34, 0])}px) scale(${interpolate(
    cardSpring,
    [0, 1],
    [0.95, 1]
  )})`;

  if (visual.type === "big_stat") {
    const pulse = 1 + Math.sin(localFrame / 10) * 0.015;
    return (
      <div
        style={{
          ...cardStyle,
          transform: baseTransform,
          opacity: cardSpring,
          textAlign: "center",
          position: "relative",
          overflow: "hidden",
          padding: "46px 36px",
        }}
      >
        <div
          style={{
            position: "absolute",
            inset: "-40% -20%",
            background: `radial-gradient(circle at 50% 45%, ${theme.accent_primary}28 0%, transparent 58%)`,
            pointerEvents: "none",
          }}
        />
        <div
          style={{
            display: "inline-block",
            padding: "8px 20px",
            borderRadius: 999,
            background: `${theme.accent_secondary}22`,
            border: `1px solid ${theme.accent_secondary}66`,
            color: theme.accent_secondary,
            fontSize: 22,
            fontWeight: 700,
            letterSpacing: 1.5,
            fontFamily,
            marginBottom: 22,
            position: "relative",
          }}
        >
          {visual.badge}
        </div>
        <div
          style={{
            fontSize: visual.value.length > 7 ? 88 : 122,
            fontWeight: 800,
            lineHeight: 1.02,
            color: theme.accent_primary,
            letterSpacing: -2,
            fontFamily,
            transform: `scale(${pulse})`,
            textShadow: `0 8px 34px ${theme.accent_primary}45`,
            position: "relative",
          }}
        >
          {visual.value}
        </div>
        <div
          style={{
            fontSize: 32,
            fontWeight: 700,
            color: "#F8FAFC",
            marginTop: 18,
            lineHeight: 1.28,
            fontFamily,
            position: "relative",
          }}
        >
          {visual.label}
        </div>
        {visual.sub && (
          <div
            style={{
              fontSize: 23,
              fontWeight: 500,
              color: "#94A3B8",
              marginTop: 12,
              fontFamily,
              position: "relative",
            }}
          >
            {visual.sub}
          </div>
        )}
      </div>
    );
  }

  if (visual.type === "timeline") {
    return (
      <div style={{ ...cardStyle, transform: baseTransform, opacity: cardSpring, fontFamily }}>
        <div style={{ display: "flex", flexDirection: "column", gap: 26, position: "relative" }}>
          <div
            style={{
              position: "absolute",
              left: 58,
              top: 26,
              bottom: 26,
              width: 3,
              background: `linear-gradient(180deg, ${theme.accent_secondary}, ${theme.accent_primary})`,
              opacity: 0.55,
            }}
          />
          {visual.items.map((item, idx) => {
            const s = spring({
              frame: Math.max(0, localFrame - idx * 10),
              fps,
              config: { damping: 16, stiffness: 130 },
            });
            return (
              <div
                key={idx}
                style={{
                  display: "flex",
                  alignItems: "center",
                  gap: 22,
                  opacity: s,
                  transform: `translateX(${interpolate(s, [0, 1], [-28, 0])}px)`,
                }}
              >
                <div
                  style={{
                    minWidth: 118,
                    padding: "10px 14px",
                    borderRadius: 16,
                    background:
                      idx === visual.items.length - 1
                        ? theme.accent_primary
                        : "rgba(16, 185, 129, 0.16)",
                    border:
                      idx === visual.items.length - 1
                        ? "none"
                        : `1.5px solid ${theme.accent_secondary}80`,
                    color: idx === visual.items.length - 1 ? "#071115" : "#E2FCEF",
                    fontSize: 23,
                    fontWeight: 800,
                    textAlign: "center",
                    zIndex: 1,
                    boxShadow:
                      idx === visual.items.length - 1
                        ? `0 6px 24px ${theme.accent_primary}50`
                        : "none",
                  }}
                >
                  {item.year}
                </div>
                <div style={{ fontSize: 27, fontWeight: 600, color: "#F1F5F9", lineHeight: 1.3 }}>
                  {item.label}
                </div>
              </div>
            );
          })}
        </div>
      </div>
    );
  }

  if (visual.type === "steps") {
    return (
      <div style={{ ...cardStyle, transform: baseTransform, opacity: cardSpring, fontFamily }}>
        <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
          {visual.items.map((item, idx) => {
            const s = spring({
              frame: Math.max(0, localFrame - idx * 10),
              fps,
              config: { damping: 16, stiffness: 130 },
            });
            return (
              <div
                key={idx}
                style={{
                  display: "flex",
                  alignItems: "flex-start",
                  gap: 20,
                  padding: "18px 20px",
                  borderRadius: 20,
                  background: "rgba(255, 255, 255, 0.04)",
                  border: "1px solid rgba(255, 255, 255, 0.08)",
                  opacity: s,
                  transform: `translateY(${interpolate(s, [0, 1], [20, 0])}px)`,
                }}
              >
                <div
                  style={{
                    minWidth: 58,
                    height: 58,
                    borderRadius: 16,
                    background: `${theme.accent_primary}20`,
                    border: `1.5px solid ${theme.accent_primary}80`,
                    color: theme.accent_primary,
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "center",
                    fontSize: 24,
                    fontWeight: 800,
                  }}
                >
                  {item.num}
                </div>
                <div style={{ flex: 1 }}>
                  <div style={{ fontSize: 28, fontWeight: 800, color: "#FFFFFF", lineHeight: 1.2 }}>
                    {item.title}
                  </div>
                  <div
                    style={{
                      fontSize: 22,
                      fontWeight: 500,
                      color: "#CBD5E1",
                      marginTop: 4,
                      lineHeight: 1.3,
                    }}
                  >
                    {item.detail}
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    );
  }

  if (visual.type === "bars") {
    const maxVal = Math.max(...visual.items.map((i) => i.value), 1);
    const barColor = (c?: string) => {
      if (c === "primary") return `linear-gradient(90deg, ${theme.accent_primary}, #FDE68A)`;
      if (c === "secondary") return `linear-gradient(90deg, ${theme.accent_secondary}, #6EE7B7)`;
      if (c === "accent") return "linear-gradient(90deg, #38BDF8, #7DD3FC)";
      return "linear-gradient(90deg, #64748B, #94A3B8)";
    };
    return (
      <div style={{ ...cardStyle, transform: baseTransform, opacity: cardSpring, fontFamily }}>
        <div style={{ display: "flex", flexDirection: "column", gap: 26 }}>
          {visual.items.map((item, idx) => {
            const prog = spring({
              frame: Math.max(0, localFrame - idx * 8),
              fps,
              config: { damping: 18, stiffness: 90 },
            });
            const pct = Math.max(8, (item.value / maxVal) * 100) * prog;
            return (
              <div key={idx}>
                <div
                  style={{
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "baseline",
                    marginBottom: 10,
                    gap: 12,
                  }}
                >
                  <span style={{ fontSize: 25, fontWeight: 600, color: "#E2E8F0" }}>
                    {item.label}
                  </span>
                  <span
                    style={{
                      fontSize: 30,
                      fontWeight: 800,
                      color: item.color === "primary" ? theme.accent_primary : "#FFFFFF",
                      whiteSpace: "nowrap",
                    }}
                  >
                    {item.display}
                  </span>
                </div>
                <div
                  style={{
                    width: "100%",
                    height: 26,
                    borderRadius: 999,
                    background: "rgba(255, 255, 255, 0.08)",
                    overflow: "hidden",
                  }}
                >
                  <div
                    style={{
                      width: `${pct}%`,
                      height: "100%",
                      borderRadius: 999,
                      background: barColor(item.color),
                      boxShadow:
                        item.color === "primary" ? `0 0 24px ${theme.accent_primary}55` : "none",
                    }}
                  />
                </div>
              </div>
            );
          })}
        </div>
        {visual.note && (
          <div style={{ fontSize: 19, color: "#94A3B8", marginTop: 22, textAlign: "right" }}>
            {visual.note}
          </div>
        )}
      </div>
    );
  }

  if (visual.type === "comparison") {
    return (
      <div
        style={{
          display: "flex",
          gap: 18,
          width: "100%",
          transform: baseTransform,
          opacity: cardSpring,
          fontFamily,
        }}
      >
        <div
          style={{
            flex: 1,
            background: "rgba(45, 18, 22, 0.85)",
            border: "1.5px solid rgba(248, 113, 113, 0.35)",
            borderRadius: 28,
            padding: "28px 22px",
          }}
        >
          <div
            style={{
              fontSize: 22,
              fontWeight: 800,
              color: "#FCA5A5",
              letterSpacing: 0.8,
              marginBottom: 18,
            }}
          >
            ✕ {visual.left_title}
          </div>
          <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
            {visual.left_points.map((pt, i) => (
              <div key={i} style={{ fontSize: 23, fontWeight: 600, color: "#FDE8E8", lineHeight: 1.3 }}>
                • {pt}
              </div>
            ))}
          </div>
        </div>
        <div
          style={{
            flex: 1,
            background: "rgba(9, 43, 35, 0.90)",
            border: `1.5px solid ${theme.accent_secondary}70`,
            borderRadius: 28,
            padding: "28px 22px",
            boxShadow: `0 14px 40px ${theme.accent_secondary}1F`,
          }}
        >
          <div
            style={{
              fontSize: 22,
              fontWeight: 800,
              color: theme.accent_secondary,
              letterSpacing: 0.8,
              marginBottom: 18,
            }}
          >
            ✓ {visual.right_title}
          </div>
          <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
            {visual.right_points.map((pt, i) => (
              <div key={i} style={{ fontSize: 23, fontWeight: 600, color: "#ECFDF5", lineHeight: 1.3 }}>
                • {pt}
              </div>
            ))}
          </div>
        </div>
      </div>
    );
  }

  // cta_card
  return (
    <div
      style={{
        ...cardStyle,
        transform: baseTransform,
        opacity: cardSpring,
        textAlign: "center",
        padding: "48px 36px",
        border: `2px solid ${theme.accent_primary}80`,
        background: `linear-gradient(155deg, rgba(16, 48, 42, 0.95), rgba(10, 20, 26, 0.96))`,
        fontFamily,
      }}
    >
      <div
        style={{
          fontSize: 42,
          fontWeight: 800,
          color: "#FFFFFF",
          lineHeight: 1.2,
          marginBottom: 16,
        }}
      >
        {visual.title}
      </div>
      <div style={{ fontSize: 26, color: "#CBD5E1", fontWeight: 500, marginBottom: 30 }}>
        {visual.subtitle}
      </div>
      <div
        style={{
          display: "inline-block",
          padding: "18px 38px",
          borderRadius: 999,
          background: `linear-gradient(90deg, ${theme.accent_primary}, #FCD34D)`,
          color: "#071316",
          fontSize: 28,
          fontWeight: 800,
          letterSpacing: 0.8,
          boxShadow: `0 12px 34px ${theme.accent_primary}55`,
          transform: `scale(${1 + Math.sin(localFrame / 9) * 0.035})`,
        }}
      >
        {theme.cta_badge}
      </div>
    </div>
  );
};
