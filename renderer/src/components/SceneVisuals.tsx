import React from "react";
import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import type { ChannelTheme, SceneVisual } from "../types";

interface Props {
  visual: SceneVisual;
  sceneStartFrame: number;
  sceneDurationFrames: number;
  moodColor: string;
  theme: ChannelTheme;
  fontFamily: string;
  layout?: "hero" | "split_left" | "split_right" | "focus_data";
}

// Sharp, matte broadcast editorial panel (no puffy neon glass bubbles)
const panelStyle: React.CSSProperties = {
  background: "rgba(10, 16, 22, 0.82)",
  border: "1px solid rgba(255, 255, 255, 0.14)",
  boxShadow: "0 14px 36px rgba(0, 0, 0, 0.45)",
  borderRadius: 10,
  boxSizing: "border-box",
};

export const SceneVisualCard: React.FC<Props> = ({
  visual,
  sceneStartFrame,
  sceneDurationFrames,
  moodColor,
  theme,
  fontFamily,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const localFrame = Math.max(0, frame - sceneStartFrame);
  const progress = Math.min(1, Math.max(0, localFrame / Math.max(1, sceneDurationFrames)));

  const enter = spring({
    frame: localFrame,
    fps,
    config: { damping: 18, stiffness: 150, mass: 0.85 },
  });

  // 1. BIG STAT — Crisp Financial Times / Bloomberg editorial figure (zero neon shockwaves)
  if (visual.type === "big_stat") {
    const isCount =
      typeof visual.count_from === "number" && typeof visual.count_to === "number";
    const countEase = interpolate(
      localFrame,
      [4, Math.min(46, Math.max(20, sceneDurationFrames * 0.32))],
      [0, 1],
      { extrapolateLeft: "clamp", extrapolateRight: "clamp" }
    );
    const smoothCount = 1 - Math.pow(1 - countEase, 3);
    const displayValue = isCount
      ? `${visual.count_prefix || ""}${(
          visual.count_from! +
          (visual.count_to! - visual.count_from!) * smoothCount
        ).toFixed(1)}${visual.count_suffix || ""}`
      : visual.value;

    const isBrandLockup = visual.value.includes("×");

    return (
      <div
        style={{
          width: "100%",
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          textAlign: "center",
          fontFamily,
          transform: `translateY(${interpolate(enter, [0, 1], [22, 0])}px)`,
          opacity: enter,
        }}
      >
        <div
          style={{
            display: "inline-block",
            padding: "7px 20px",
            borderRadius: 4,
            background: moodColor,
            color: "#090E14",
            fontSize: 20,
            fontWeight: 800,
            letterSpacing: 1.8,
            marginBottom: 18,
          }}
        >
          {visual.badge}
        </div>

        <div
          style={{
            fontSize: isBrandLockup ? 96 : visual.value.length > 7 ? 104 : 156,
            fontWeight: 800,
            lineHeight: 0.98,
            letterSpacing: isBrandLockup ? 1.5 : -3.5,
            color: "#FFFFFF",
            fontVariantNumeric: "tabular-nums",
            textShadow: "0 8px 30px rgba(0,0,0,0.75)",
          }}
        >
          {displayValue}
        </div>

        {/* Crisp solid editorial rule */}
        <div
          style={{
            width: `${interpolate(enter, [0, 1], [0, 220])}px`,
            height: 4,
            margin: "16px auto 18px",
            background: moodColor,
          }}
        />

        <div
          style={{
            fontSize: theme.code === "ta" ? 26 : 31,
            fontWeight: 700,
            color: "#F8FAFC",
            lineHeight: 1.28,
            maxWidth: 940,
            whiteSpace: "pre-line",
            textShadow: "0 4px 18px rgba(0,0,0,0.88)",
          }}
        >
          {visual.label}
        </div>
        {visual.sub && (
          <div
            style={{
              fontSize: 22,
              fontWeight: 600,
              color: "#CBD5E1",
              marginTop: 10,
              textShadow: "0 2px 12px rgba(0,0,0,0.92)",
            }}
          >
            {visual.sub}
          </div>
        )}
      </div>
    );
  }

  // 2. TIMELINE — Sharp editorial chronology with solid left progress line (no laser glow)
  if (visual.type === "timeline") {
    const n = visual.items.length;
    const activeIdx = Math.min(n - 1, Math.floor(progress * n * 1.15));
    const railPct = Math.min(100, Math.max(8, progress * 125));

    return (
      <div style={{ width: "100%", position: "relative", fontFamily, opacity: enter }}>
        <div style={{ display: "flex", flexDirection: "column", gap: 18, position: "relative", paddingLeft: 6 }}>
          <div
            style={{
              position: "absolute",
              left: 64,
              top: 28,
              bottom: 28,
              width: 3,
              background: "rgba(255,255,255,0.18)",
            }}
          />
          <div
            style={{
              position: "absolute",
              left: 64,
              top: 28,
              height: `calc((100% - 56px) * ${railPct / 100})`,
              width: 3,
              background: moodColor,
            }}
          />
          {visual.items.map((item, idx) => {
            const revealAt = Math.floor((idx / n) * sceneDurationFrames * 0.56);
            const s = spring({
              frame: Math.max(0, localFrame - revealAt),
              fps,
              config: { damping: 18, stiffness: 150 },
            });
            const isActive = idx === activeIdx;
            return (
              <div
                key={idx}
                style={{
                  ...panelStyle,
                  display: "flex",
                  alignItems: "center",
                  gap: 20,
                  padding: "18px 22px",
                  borderLeft: `4px solid ${isActive ? moodColor : "rgba(255,255,255,0.18)"}`,
                  opacity: Math.max(0.28, s),
                  transform: `translateX(${interpolate(s, [0, 1], [-28, 0])}px)`,
                }}
              >
                <div
                  style={{
                    minWidth: 102,
                    padding: "8px 12px",
                    borderRadius: 4,
                    background: isActive ? moodColor : "rgba(255,255,255,0.10)",
                    color: isActive ? "#090E14" : "#E2E8F0",
                    fontSize: 24,
                    fontWeight: 800,
                    textAlign: "center",
                    fontVariantNumeric: "tabular-nums",
                  }}
                >
                  {item.year}
                </div>
                <div
                  style={{
                    fontSize: 27,
                    fontWeight: isActive ? 700 : 600,
                    color: "#F8FAFC",
                    lineHeight: 1.26,
                  }}
                >
                  {item.label}
                </div>
              </div>
            );
          })}
        </div>
      </div>
    );
  }

  // 3. STEPS — Clean editorial route diagram (no sci-fi glow) + structured numbered cards
  if (visual.type === "steps") {
    const n = visual.items.length;
    const arcProg = Math.min(1, Math.max(0, localFrame / Math.max(18, sceneDurationFrames * 0.45)));
    const arcLen = 420;
    const p0x = 560, p0y = 96, p1x = 375, p1y = -8, p2x = 190, p2y = 96;
    const dx = (1 - arcProg) * (1 - arcProg) * p0x + 2 * (1 - arcProg) * arcProg * p1x + arcProg * arcProg * p2x;
    const dy = (1 - arcProg) * (1 - arcProg) * p0y + 2 * (1 - arcProg) * arcProg * p1y + arcProg * arcProg * p2y;

    return (
      <div style={{ width: "100%", fontFamily, opacity: enter }}>
        {visual.show_map_route && (
          <div style={{ marginBottom: 14, position: "relative", height: 128 }}>
            <svg viewBox="0 0 760 140" style={{ width: "100%", height: "100%", overflow: "visible" }}>
              <line x1="60" y1="96" x2="700" y2="96" stroke="rgba(255,255,255,0.12)" strokeDasharray="5 7" />
              <path
                d="M 560 96 Q 375 -8 190 96"
                fill="none"
                stroke="rgba(255,255,255,0.20)"
                strokeWidth="2.5"
                strokeDasharray="7 7"
              />
              <path
                d="M 560 96 Q 375 -8 190 96"
                fill="none"
                stroke={moodColor}
                strokeWidth="4"
                strokeLinecap="round"
                strokeDasharray={arcLen}
                strokeDashoffset={arcLen * (1 - arcProg)}
              />
              <circle cx={dx} cy={dy} r="6.5" fill="#FFFFFF" stroke={moodColor} strokeWidth="2.5" />
              <circle cx="560" cy="96" r="6" fill={theme.accent_primary} />
              <text x="560" y="130" fill="#F8FAFC" fontSize="18" fontWeight="800" textAnchor="middle" letterSpacing="1.6">
                {visual.route_from || "INDIA"}
              </text>
              <circle cx="190" cy="96" r="6" fill={moodColor} />
              <text x="190" y="130" fill="#F8FAFC" fontSize="18" fontWeight="800" textAnchor="middle" letterSpacing="1.6">
                {visual.route_to || "UK"}
              </text>
              <rect x="294" y="14" width="164" height="30" rx="4" fill="rgba(10,16,22,0.92)" stroke={moodColor} strokeWidth="1.5" />
              <text x="376" y="35" fill="#FFFFFF" fontSize="15" fontWeight="800" textAnchor="middle" letterSpacing="1">
                {(visual as { route_badge?: string }).route_badge || "2012 CHERY JV"}
              </text>
            </svg>
          </div>
        )}

        <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
          {visual.items.map((item, idx) => {
            const revealAt = Math.floor((idx / n) * sceneDurationFrames * 0.56);
            const s = spring({
              frame: Math.max(0, localFrame - revealAt),
              fps,
              config: { damping: 18, stiffness: 150 },
            });
            const isActive = idx === Math.min(n - 1, Math.floor(progress * n * 1.15));
            return (
              <div
                key={idx}
                style={{
                  ...panelStyle,
                  display: "flex",
                  alignItems: "center",
                  gap: 20,
                  padding: "16px 22px",
                  borderLeft: `5px solid ${isActive ? moodColor : "rgba(255,255,255,0.22)"}`,
                  opacity: Math.max(0.24, s),
                  transform: `translateY(${interpolate(s, [0, 1], [20, 0])}px)`,
                }}
              >
                <div
                  style={{
                    fontSize: 30,
                    fontWeight: 800,
                    color: isActive ? moodColor : "rgba(255,255,255,0.52)",
                    minWidth: 48,
                    fontVariantNumeric: "tabular-nums",
                  }}
                >
                  {item.num}
                </div>
                <div style={{ flex: 1 }}>
                  <div style={{ fontSize: 27, fontWeight: 800, color: "#FFFFFF", lineHeight: 1.18 }}>
                    {item.title}
                  </div>
                  <div
                    style={{
                      fontSize: 21,
                      fontWeight: 500,
                      color: "#CBD5E1",
                      marginTop: 4,
                      lineHeight: 1.28,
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

  // 4. BARS — Financial Times crisp data chart (straight stamp, consistent units, zero neon)
  if (visual.type === "bars") {
    const maxVal = Math.max(...visual.items.map((i) => i.value), 1);
    const curveProg = Math.min(1, Math.max(0, localFrame / Math.max(24, sceneDurationFrames * 0.48)));
    const stampSpring = spring({
      frame: Math.max(0, localFrame - 14),
      fps,
      config: { damping: 16, stiffness: 170 },
    });

    const curvePath = "M 32 158 C 165 152, 260 108, 370 76 C 460 50, 565 28, 692 18";
    const areaPath = `${curvePath} L 692 178 L 32 178 Z`;
    const curveLen = 780;

    return (
      <div style={{ width: "100%", fontFamily, opacity: enter, position: "relative" }}>
        <div
          style={{
            ...panelStyle,
            padding: "16px 22px 10px",
            marginBottom: 14,
            position: "relative",
          }}
        >
          {visual.hero_ratio && (
            <div
              style={{
                position: "absolute",
                top: 16,
                left: 22,
                padding: "6px 18px",
                borderRadius: 4,
                background: moodColor,
                color: "#090E14",
                fontSize: 34,
                fontWeight: 800,
                letterSpacing: -0.5,
                opacity: stampSpring,
                fontVariantNumeric: "tabular-nums",
              }}
            >
              {visual.hero_ratio}
            </div>
          )}
          <svg viewBox="0 0 724 188" style={{ width: "100%", height: 148 }}>
            <defs>
              <linearGradient id="kvFlatArea" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor={moodColor} stopOpacity="0.28" />
                <stop offset="100%" stopColor={moodColor} stopOpacity="0.02" />
              </linearGradient>
            </defs>
            {[46, 94, 142].map((y) => (
              <line key={y} x1="20" y1={y} x2="704" y2={y} stroke="rgba(255,255,255,0.10)" strokeWidth="1" />
            ))}
            <path d={areaPath} fill="url(#kvFlatArea)" opacity={curveProg} />
            <path
              d={curvePath}
              fill="none"
              stroke={moodColor}
              strokeWidth="4.5"
              strokeLinecap="round"
              strokeDasharray={curveLen}
              strokeDashoffset={curveLen * (1 - curveProg)}
            />
            <circle cx="32" cy="158" r="6" fill={theme.accent_secondary} />
            <circle cx="692" cy="18" r="7" fill="#FFFFFF" stroke={moodColor} strokeWidth="3" opacity={curveProg > 0.9 ? 1 : 0} />
            <text x="32" y="185" fill="#94A3B8" fontSize="16" fontWeight="700">
              2008
            </text>
            <text x="692" y="185" fill={moodColor} fontSize="16" fontWeight="800" textAnchor="end">
              FY24
            </text>
          </svg>
        </div>

        <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
          {visual.items.map((item, idx) => {
            const prog = spring({
              frame: Math.max(0, localFrame - idx * 10),
              fps,
              config: { damping: 18, stiffness: 120 },
            });
            const pct = Math.max(6, (item.value / maxVal) * 100) * prog;
            const isPrimary = item.color === "primary";
            return (
              <div
                key={idx}
                style={{
                  ...panelStyle,
                  padding: "14px 20px",
                  borderLeft: `4px solid ${isPrimary ? moodColor : theme.accent_secondary}`,
                }}
              >
                <div
                  style={{
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "baseline",
                    marginBottom: 8,
                    gap: 12,
                  }}
                >
                  <span style={{ fontSize: 24, fontWeight: 700, color: "#E2E8F0" }}>{item.label}</span>
                  <span
                    style={{
                      fontSize: isPrimary ? 32 : 28,
                      fontWeight: 800,
                      color: isPrimary ? moodColor : "#FFFFFF",
                      whiteSpace: "nowrap",
                      fontVariantNumeric: "tabular-nums",
                    }}
                  >
                    {item.display}
                  </span>
                </div>
                <div
                  style={{
                    width: "100%",
                    height: 18,
                    borderRadius: 3,
                    background: "rgba(255,255,255,0.10)",
                    overflow: "hidden",
                  }}
                >
                  <div
                    style={{
                      width: `${pct}%`,
                      height: "100%",
                      background: isPrimary ? moodColor : theme.accent_secondary,
                    }}
                  />
                </div>
              </div>
            );
          })}
        </div>
        {visual.note && (
          <div
            style={{
              fontSize: 18,
              fontWeight: 600,
              color: "#CBD5E1",
              marginTop: 10,
              textAlign: "right",
              textShadow: "0 2px 10px rgba(0,0,0,0.9)",
            }}
          >
            {visual.note}
          </div>
        )}
      </div>
    );
  }

  // 5. COMPARISON — Clean magazine side-by-side table
  if (visual.type === "comparison") {
    return (
      <div style={{ display: "flex", gap: 16, width: "100%", fontFamily, opacity: enter }}>
        <div
          style={{
            flex: 1,
            ...panelStyle,
            borderTop: "4px solid #EF4444",
            padding: "24px 20px",
          }}
        >
          <div style={{ fontSize: 21, fontWeight: 800, color: "#FCA5A5", letterSpacing: 0.8, marginBottom: 16 }}>
            ✕ {visual.left_title}
          </div>
          <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
            {visual.left_points.map((pt, i) => (
              <div key={i} style={{ fontSize: 23, fontWeight: 600, color: "#F1F5F9", lineHeight: 1.3 }}>
                • {pt}
              </div>
            ))}
          </div>
        </div>
        <div
          style={{
            flex: 1,
            ...panelStyle,
            borderTop: `4px solid ${theme.accent_secondary}`,
            padding: "24px 20px",
          }}
        >
          <div style={{ fontSize: 21, fontWeight: 800, color: theme.accent_secondary, letterSpacing: 0.8, marginBottom: 16 }}>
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

  // 6. CTA — Clean authoritative Koshvyuh end card
  return (
    <div
      style={{
        width: "100%",
        textAlign: "center",
        fontFamily,
        transform: `translateY(${interpolate(enter, [0, 1], [18, 0])}px)`,
        opacity: enter,
      }}
    >
      <div
        style={{
          fontSize: 44,
          fontWeight: 800,
          color: "#FFFFFF",
          lineHeight: 1.18,
          marginBottom: 12,
          textShadow: "0 4px 22px rgba(0,0,0,0.85)",
        }}
      >
        {visual.title}
      </div>
      <div
        style={{
          fontSize: 25,
          color: "#E2E8F0",
          fontWeight: 600,
          marginBottom: 28,
          textShadow: "0 3px 14px rgba(0,0,0,0.85)",
        }}
      >
        {visual.subtitle}
      </div>
      <div
        style={{
          display: "inline-block",
          padding: "16px 40px",
          borderRadius: 6,
          background: theme.accent_primary,
          color: "#090E14",
          fontSize: 28,
          fontWeight: 800,
          letterSpacing: 1.0,
          boxShadow: "0 12px 28px rgba(0,0,0,0.45)",
        }}
      >
        {theme.cta_badge}
      </div>
    </div>
  );
};
