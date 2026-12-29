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

const glassStripStyle: React.CSSProperties = {
  background: "linear-gradient(135deg, rgba(10, 20, 26, 0.72) 0%, rgba(6, 12, 18, 0.56) 100%)",
  border: "1px solid rgba(255, 255, 255, 0.14)",
  boxShadow: "0 18px 42px rgba(0, 0, 0, 0.45), inset 0 1px 0 rgba(255, 255, 255, 0.12)",
  backdropFilter: "blur(14px)",
  boxSizing: "border-box",
};

export const SceneVisualCard: React.FC<Props> = ({
  visual,
  sceneStartFrame,
  sceneDurationFrames,
  moodColor,
  theme,
  fontFamily,
  layout = "hero",
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const localFrame = Math.max(0, frame - sceneStartFrame);
  const progress = Math.min(1, Math.max(0, localFrame / Math.max(1, sceneDurationFrames)));

  const enter = spring({
    frame: localFrame,
    fps,
    config: { damping: 16, stiffness: 135, mass: 0.85 },
  });

  // 1. BIG STAT — Edge-less floating cinema typography + animated count-up + shockwave ring
  if (visual.type === "big_stat") {
    const isCount =
      typeof visual.count_from === "number" && typeof visual.count_to === "number";
    const countEase = interpolate(localFrame, [4, Math.min(48, Math.max(20, sceneDurationFrames * 0.35))], [0, 1], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    });
    const smoothCount = 1 - Math.pow(1 - countEase, 3);
    const displayValue = isCount
      ? `${visual.count_prefix || ""}${(
          visual.count_from! +
          (visual.count_to! - visual.count_from!) * smoothCount
        ).toFixed(1)}${visual.count_suffix || ""}`
      : visual.value;

    const ringScale = interpolate(localFrame, [0, 42], [0.45, 1.55], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    });
    const ringOpacity = interpolate(localFrame, [0, 12, 42], [0, 0.55, 0], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    });
    const sheenX = interpolate(localFrame % 95, [0, 55], [-120, 220], {
      extrapolateRight: "clamp",
    });
    const isBrandLockup = visual.value.includes("×");

    return (
      <div
        style={{
          width: "100%",
          textAlign: "center",
          position: "relative",
          fontFamily,
          transform: `translateY(${interpolate(enter, [0, 1], [32, 0])}px) scale(${interpolate(
            enter,
            [0, 1],
            [0.92, 1]
          )})`,
          opacity: enter,
        }}
      >
        {/* Expanding radial shockwave ring */}
        <div
          style={{
            position: "absolute",
            left: "50%",
            top: "44%",
            width: 360,
            height: 360,
            marginLeft: -180,
            marginTop: -180,
            borderRadius: "50%",
            border: `2.5px solid ${moodColor}`,
            opacity: ringOpacity,
            transform: `scale(${ringScale})`,
            boxShadow: `0 0 40px ${moodColor}88`,
            pointerEvents: "none",
          }}
        />
        {/* Subtle permanent halo behind crest */}
        {isBrandLockup && (
          <div
            style={{
              position: "absolute",
              left: "50%",
              top: "42%",
              width: 330,
              height: 330,
              marginLeft: -165,
              marginTop: -165,
              borderRadius: "50%",
              border: `1.5px solid ${moodColor}44`,
              boxShadow: `inset 0 0 60px ${moodColor}24, 0 0 70px ${moodColor}26`,
              transform: `rotate(${localFrame * 0.4}deg)`,
              pointerEvents: "none",
            }}
          />
        )}

        {/* Eyebrow pill */}
        <div
          style={{
            display: "inline-flex",
            alignItems: "center",
            gap: 10,
            padding: "8px 22px",
            borderRadius: 999,
            background: "rgba(6, 14, 20, 0.72)",
            border: `1px solid ${moodColor}99`,
            color: moodColor,
            fontSize: 22,
            fontWeight: 800,
            letterSpacing: 2.0,
            marginBottom: 20,
            boxShadow: `0 8px 28px rgba(0,0,0,0.45)`,
          }}
        >
          <span
            style={{
              width: 8,
              height: 8,
              borderRadius: "50%",
              background: moodColor,
              boxShadow: `0 0 12px ${moodColor}`,
            }}
          />
          {visual.badge}
        </div>

        {/* Hero giant typography with diagonal metallic sheen */}
        <div
          style={{
            position: "relative",
            display: "inline-block",
            overflow: "hidden",
            padding: "4px 18px",
          }}
        >
          <div
            style={{
              fontSize: isBrandLockup ? 104 : visual.value.length > 7 ? 108 : 164,
              fontWeight: 800,
              lineHeight: 0.98,
              letterSpacing: isBrandLockup ? 2 : -4,
              background: `linear-gradient(180deg, #FFFFFF 0%, ${theme.accent_primary} 62%, #D97706 100%)`,
              WebkitBackgroundClip: "text",
              WebkitTextFillColor: "transparent",
              filter: `drop-shadow(0 14px 40px rgba(0,0,0,0.75)) drop-shadow(0 0 38px ${moodColor}50)`,
              transform: `scale(${1 + Math.sin(localFrame / 14) * 0.015})`,
            }}
          >
            {displayValue}
          </div>
          {/* Sheen streak */}
          <div
            style={{
              position: "absolute",
              inset: 0,
              width: 90,
              background:
                "linear-gradient(105deg, transparent 0%, rgba(255,255,255,0.28) 50%, transparent 100%)",
              transform: `translateX(${sheenX}%) skewX(-20deg)`,
              mixBlendMode: "overlay",
              pointerEvents: "none",
            }}
          />
        </div>

        {/* Sweeping gold underline accent */}
        <div
          style={{
            width: `${interpolate(enter, [0, 1], [0, 260])}px`,
            height: 4,
            margin: "18px auto 22px",
            borderRadius: 99,
            background: `linear-gradient(90deg, transparent, ${moodColor}, transparent)`,
            boxShadow: `0 0 18px ${moodColor}aa`,
          }}
        />

        {/* Crisp supporting label */}
        <div
          style={{
            fontSize: 34,
            fontWeight: 800,
            color: "#F8FAFC",
            lineHeight: 1.24,
            maxWidth: 820,
            margin: "0 auto",
            textShadow: "0 4px 20px rgba(0,0,0,0.88)",
          }}
        >
          {visual.label}
        </div>
        {visual.sub && (
          <div
            style={{
              fontSize: 23,
              fontWeight: 600,
              color: "#CBD5E1",
              marginTop: 12,
              textShadow: "0 2px 14px rgba(0,0,0,0.92)",
            }}
          >
            {visual.sub}
          </div>
        )}
      </div>
    );
  }

  // 2. TIMELINE — Dynamic progressive reveal + giant watermark year + growing vertical laser rail
  if (visual.type === "timeline") {
    const n = visual.items.length;
    const activeIdx = Math.min(n - 1, Math.floor(progress * n * 1.15));
    const railPct = Math.min(100, Math.max(8, progress * 125));
    const activeYear = visual.items[activeIdx]?.year ?? "";
    const widthStyle = layout === "split_right" || layout === "split_left" ? "100%" : "100%";

    return (
      <div style={{ width: widthStyle, position: "relative", fontFamily, opacity: enter }}>
        {/* Giant subtle watermark year moving in depth */}
        <div
          style={{
            position: "absolute",
            right: -12,
            top: -54,
            fontSize: 186,
            fontWeight: 800,
            color: "transparent",
            WebkitTextStroke: `2px ${moodColor}28`,
            letterSpacing: -6,
            lineHeight: 1,
            transform: `translateY(${interpolate(progress, [0, 1], [12, -16])}px)`,
            pointerEvents: "none",
          }}
        >
          {activeYear}
        </div>

        <div style={{ display: "flex", flexDirection: "column", gap: 22, position: "relative", paddingLeft: 10 }}>
          {/* Background rail */}
          <div
            style={{
              position: "absolute",
              left: 72,
              top: 30,
              bottom: 30,
              width: 4,
              borderRadius: 99,
              background: "rgba(255,255,255,0.12)",
            }}
          />
          {/* Animated laser progress fill */}
          <div
            style={{
              position: "absolute",
              left: 72,
              top: 30,
              height: `calc((100% - 60px) * ${railPct / 100})`,
              width: 4,
              borderRadius: 99,
              background: `linear-gradient(180deg, ${theme.accent_secondary}, ${moodColor})`,
              boxShadow: `0 0 18px ${moodColor}`,
            }}
          />
          {visual.items.map((item, idx) => {
            const revealAt = Math.floor((idx / n) * sceneDurationFrames * 0.62);
            const s = spring({
              frame: Math.max(0, localFrame - revealAt),
              fps,
              config: { damping: 16, stiffness: 135 },
            });
            const isActive = idx === activeIdx;
            return (
              <div
                key={idx}
                style={{
                  ...glassStripStyle,
                  display: "flex",
                  alignItems: "center",
                  gap: 22,
                  padding: "20px 24px",
                  borderRadius: 22,
                  opacity: Math.max(0.22, s) * (isActive ? 1 : 0.78),
                  borderColor: isActive ? `${moodColor}aa` : "rgba(255,255,255,0.12)",
                  transform: `translateX(${interpolate(s, [0, 1], [-40, isActive ? 10 : 0])}px) scale(${
                    isActive ? 1.025 : 0.98
                  })`,
                  boxShadow: isActive
                    ? `0 20px 44px rgba(0,0,0,0.58), 0 0 28px ${moodColor}30`
                    : "0 10px 24px rgba(0,0,0,0.32)",
                }}
              >
                <div
                  style={{
                    minWidth: 108,
                    padding: "10px 14px",
                    borderRadius: 14,
                    background: isActive ? moodColor : "rgba(255,255,255,0.08)",
                    color: isActive ? "#081014" : "#E2E8F0",
                    fontSize: 25,
                    fontWeight: 800,
                    textAlign: "center",
                    zIndex: 1,
                    boxShadow: isActive ? `0 6px 20px ${moodColor}66` : "none",
                  }}
                >
                  {item.year}
                </div>
                <div
                  style={{
                    fontSize: 28,
                    fontWeight: isActive ? 800 : 600,
                    color: "#F8FAFC",
                    lineHeight: 1.25,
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

  // 3. STEPS — Animated glowing India <-> UK SVG deal arc + sequential frosted glass playbook strips
  if (visual.type === "steps") {
    const n = visual.items.length;
    const arcProg = Math.min(1, Math.max(0, localFrame / Math.max(18, sceneDurationFrames * 0.48)));
    const arcLen = 420;
    const dotT = arcProg;
    // Quadratic bezier point from Mumbai (560, 108) -> control (380, 6) -> UK (190, 92)
    const p0x = 560, p0y = 104, p1x = 375, p1y = -8, p2x = 190, p2y = 88;
    const dx = (1 - dotT) * (1 - dotT) * p0x + 2 * (1 - dotT) * dotT * p1x + dotT * dotT * p2x;
    const dy = (1 - dotT) * (1 - dotT) * p0y + 2 * (1 - dotT) * dotT * p1y + dotT * dotT * p2y;

    return (
      <div style={{ width: "100%", fontFamily, opacity: enter }}>
        {visual.show_map_route && (
          <div style={{ marginBottom: 18, position: "relative", height: 132 }}>
            <svg viewBox="0 0 760 132" style={{ width: "100%", height: "100%", overflow: "visible" }}>
              {/* Subtle latitude grid lines */}
              <line x1="60" y1="96" x2="700" y2="96" stroke="rgba(255,255,255,0.08)" strokeDasharray="6 8" />
              <line x1="120" y1="48" x2="640" y2="48" stroke="rgba(255,255,255,0.05)" strokeDasharray="6 8" />
              {/* Dim background arc */}
              <path
                d="M 560 104 Q 375 -8 190 88"
                fill="none"
                stroke="rgba(255,255,255,0.16)"
                strokeWidth="3"
                strokeDasharray="8 8"
              />
              {/* Animated glowing deal route */}
              <path
                d="M 560 104 Q 375 -8 190 88"
                fill="none"
                stroke={moodColor}
                strokeWidth="4.5"
                strokeLinecap="round"
                strokeDasharray={arcLen}
                strokeDashoffset={arcLen * (1 - arcProg)}
                style={{ filter: `drop-shadow(0 0 12px ${moodColor})` }}
              />
              {/* Traveling pulse node */}
              <circle cx={dx} cy={dy} r="7" fill="#FFFFFF" style={{ filter: `drop-shadow(0 0 10px ${moodColor})` }} />
              {/* Origin: India */}
              <circle cx="560" cy="104" r="14" fill={`${theme.accent_primary}33`} />
              <circle cx="560" cy="104" r="7" fill={theme.accent_primary} />
              <text x="560" y="128" fill="#F8FAFC" fontSize="18" fontWeight="800" textAnchor="middle" letterSpacing="2">
                {visual.route_from || "INDIA"}
              </text>
              {/* Destination: UK */}
              <circle cx="190" cy="88" r="14" fill={`${moodColor}33`} />
              <circle cx="190" cy="88" r="7" fill={moodColor} />
              <text x="190" y="114" fill="#F8FAFC" fontSize="18" fontWeight="800" textAnchor="middle" letterSpacing="2">
                {visual.route_to || "UK"}
              </text>
              {/* Deal badge on arc apex */}
              <rect x="315" y="16" width="122" height="32" rx="16" fill="rgba(6,14,20,0.85)" stroke={moodColor} strokeWidth="1.5" />
              <text x="376" y="38" fill={moodColor} fontSize="16" fontWeight="800" textAnchor="middle" letterSpacing="1">
                $2.3B DEAL
              </text>
            </svg>
          </div>
        )}

        <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
          {visual.items.map((item, idx) => {
            const revealAt = Math.floor((idx / n) * sceneDurationFrames * 0.58);
            const s = spring({
              frame: Math.max(0, localFrame - revealAt),
              fps,
              config: { damping: 15, stiffness: 140 },
            });
            const isHighlighted = idx === Math.min(n - 1, Math.floor(progress * n * 1.15));
            return (
              <div
                key={idx}
                style={{
                  ...glassStripStyle,
                  display: "flex",
                  alignItems: "center",
                  gap: 20,
                  padding: "18px 22px",
                  borderRadius: 20,
                  borderLeft: `5px solid ${isHighlighted ? moodColor : "rgba(255,255,255,0.2)"}`,
                  opacity: Math.max(0.18, s),
                  transform: `translateY(${interpolate(s, [0, 1], [28, 0])}px) scale(${
                    isHighlighted ? 1.02 : 0.99
                  })`,
                }}
              >
                <div
                  style={{
                    fontSize: 32,
                    fontWeight: 800,
                    color: isHighlighted ? moodColor : "rgba(255,255,255,0.5)",
                    minWidth: 52,
                    fontVariantNumeric: "tabular-nums",
                  }}
                >
                  {item.num}
                </div>
                <div style={{ flex: 1 }}>
                  <div style={{ fontSize: 28, fontWeight: 800, color: "#FFFFFF", lineHeight: 1.18 }}>
                    {item.title}
                  </div>
                  <div
                    style={{
                      fontSize: 21,
                      fontWeight: 600,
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

  // 4. BARS — Dramatic glowing growth curve SVG + slamming 15x hero badge + unit-consistent scale bars
  if (visual.type === "bars") {
    const maxVal = Math.max(...visual.items.map((i) => i.value), 1);
    const curveProg = Math.min(1, Math.max(0, localFrame / Math.max(24, sceneDurationFrames * 0.48)));
    const stampSpring = spring({
      frame: Math.max(0, localFrame - 16),
      fps,
      config: { damping: 12, stiffness: 180 },
    });

    const curvePath = "M 32 162 C 165 156, 260 112, 370 78 C 460 50, 565 28, 692 18";
    const areaPath = `${curvePath} L 692 178 L 32 178 Z`;
    const curveLen = 780;

    return (
      <div style={{ width: "100%", fontFamily, opacity: enter, position: "relative" }}>
        {/* Glowing ascending trajectory SVG */}
        <div
          style={{
            ...glassStripStyle,
            borderRadius: 24,
            padding: "18px 24px 12px",
            marginBottom: 18,
            position: "relative",
            overflow: "hidden",
          }}
        >
          {visual.hero_ratio && (
            <div
              style={{
                position: "absolute",
                top: 18,
                left: 24,
                padding: "8px 20px",
                borderRadius: 14,
                background: moodColor,
                color: "#071014",
                fontSize: 40,
                fontWeight: 800,
                letterSpacing: -1,
                transform: `scale(${interpolate(stampSpring, [0, 1], [1.6, 1])}) rotate(-3deg)`,
                opacity: stampSpring,
                boxShadow: `0 12px 34px ${moodColor}66`,
              }}
            >
              {visual.hero_ratio}
            </div>
          )}
          <svg viewBox="0 0 724 188" style={{ width: "100%", height: 170 }}>
            <defs>
              <linearGradient id="kvArea" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor={moodColor} stopOpacity="0.40" />
                <stop offset="100%" stopColor={moodColor} stopOpacity="0.02" />
              </linearGradient>
            </defs>
            {/* Subtle chart grid */}
            {[46, 94, 142].map((y) => (
              <line key={y} x1="20" y1={y} x2="704" y2={y} stroke="rgba(255,255,255,0.08)" strokeWidth="1" />
            ))}
            <path d={areaPath} fill="url(#kvArea)" opacity={curveProg} />
            <path
              d={curvePath}
              fill="none"
              stroke={moodColor}
              strokeWidth="5"
              strokeLinecap="round"
              strokeDasharray={curveLen}
              strokeDashoffset={curveLen * (1 - curveProg)}
              style={{ filter: `drop-shadow(0 0 12px ${moodColor})` }}
            />
            <circle cx="32" cy="162" r="8" fill={theme.accent_secondary} />
            <circle cx="692" cy="18" r="10" fill="#FFFFFF" opacity={curveProg > 0.9 ? 1 : 0} style={{ filter: `drop-shadow(0 0 14px ${moodColor})` }} />
            <text x="32" y="185" fill="#94A3B8" fontSize="16" fontWeight="700">
              2008
            </text>
            <text x="692" y="185" fill={moodColor} fontSize="16" fontWeight="800" textAnchor="end">
              FY24
            </text>
          </svg>
        </div>

        {/* Unit-consistent glowing comparison bars */}
        <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
          {visual.items.map((item, idx) => {
            const prog = spring({
              frame: Math.max(0, localFrame - idx * 12),
              fps,
              config: { damping: 16, stiffness: 105 },
            });
            const pct = Math.max(7, (item.value / maxVal) * 100) * prog;
            const isPrimary = item.color === "primary";
            return (
              <div
                key={idx}
                style={{
                  ...glassStripStyle,
                  padding: "16px 22px",
                  borderRadius: 18,
                  borderColor: isPrimary ? `${moodColor}88` : "rgba(255,255,255,0.12)",
                }}
              >
                <div
                  style={{
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "baseline",
                    marginBottom: 10,
                    gap: 12,
                  }}
                >
                  <span style={{ fontSize: 24, fontWeight: 700, color: "#E2E8F0" }}>{item.label}</span>
                  <span
                    style={{
                      fontSize: isPrimary ? 34 : 28,
                      fontWeight: 800,
                      color: isPrimary ? moodColor : "#FFFFFF",
                      whiteSpace: "nowrap",
                    }}
                  >
                    {item.display}
                  </span>
                </div>
                <div
                  style={{
                    width: "100%",
                    height: 20,
                    borderRadius: 999,
                    background: "rgba(255,255,255,0.09)",
                    overflow: "hidden",
                  }}
                >
                  <div
                    style={{
                      width: `${pct}%`,
                      height: "100%",
                      borderRadius: 999,
                      background: isPrimary
                        ? `linear-gradient(90deg, ${theme.accent_primary}, #FEF08A)`
                        : `linear-gradient(90deg, ${theme.accent_secondary}, #6EE7B7)`,
                      boxShadow: isPrimary ? `0 0 22px ${theme.accent_primary}88` : "none",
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
              textShadow: "0 2px 10px rgba(0,0,0,0.85)",
            }}
          >
            {visual.note}
          </div>
        )}
      </div>
    );
  }

  // 5. COMPARISON — Dramatic split VS clash with slamming center VS diamond
  if (visual.type === "comparison") {
    const leftSpring = spring({
      frame: localFrame,
      fps,
      config: { damping: 16, stiffness: 130 },
    });
    const rightSpring = spring({
      frame: Math.max(0, localFrame - 18),
      fps,
      config: { damping: 16, stiffness: 130 },
    });
    const vsSpring = spring({
      frame: Math.max(0, localFrame - 10),
      fps,
      config: { damping: 12, stiffness: 190 },
    });

    return (
      <div style={{ display: "flex", gap: 18, width: "100%", position: "relative", fontFamily }}>
        <div
          style={{
            flex: 1,
            background: "linear-gradient(160deg, rgba(64, 16, 22, 0.80), rgba(20, 8, 12, 0.72))",
            border: "1.5px solid rgba(248, 113, 113, 0.50)",
            borderRadius: 24,
            padding: "28px 22px",
            boxShadow: "0 20px 44px rgba(0,0,0,0.5)",
            backdropFilter: "blur(12px)",
            opacity: leftSpring,
            transform: `translateX(${interpolate(leftSpring, [0, 1], [-45, 0])}px)`,
          }}
        >
          <div
            style={{
              fontSize: 22,
              fontWeight: 800,
              color: "#FCA5A5",
              letterSpacing: 1.0,
              marginBottom: 20,
              paddingBottom: 12,
              borderBottom: "1px solid rgba(248,113,113,0.28)",
            }}
          >
            ✕ {visual.left_title}
          </div>
          <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
            {visual.left_points.map((pt, i) => (
              <div key={i} style={{ fontSize: 24, fontWeight: 700, color: "#FEE2E2", lineHeight: 1.28 }}>
                • {pt}
              </div>
            ))}
          </div>
        </div>

        {/* Center VS emblem */}
        <div
          style={{
            position: "absolute",
            left: "50%",
            top: "50%",
            width: 58,
            height: 58,
            marginLeft: -29,
            marginTop: -29,
            borderRadius: 14,
            background: "#0B151A",
            border: `2px solid ${moodColor}`,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            color: moodColor,
            fontSize: 22,
            fontWeight: 800,
            transform: `rotate(45deg) scale(${interpolate(vsSpring, [0, 1], [0.2, 1])})`,
            boxShadow: `0 0 28px ${moodColor}77`,
            zIndex: 5,
          }}
        >
          <span style={{ transform: "rotate(-45deg)" }}>VS</span>
        </div>

        <div
          style={{
            flex: 1,
            background: "linear-gradient(160deg, rgba(10, 56, 44, 0.86), rgba(6, 20, 18, 0.78))",
            border: `1.5px solid ${theme.accent_secondary}99`,
            borderRadius: 24,
            padding: "28px 22px",
            boxShadow: `0 20px 44px rgba(0,0,0,0.5), 0 0 36px ${theme.accent_secondary}28`,
            backdropFilter: "blur(12px)",
            opacity: rightSpring,
            transform: `translateX(${interpolate(rightSpring, [0, 1], [45, 0])}px)`,
          }}
        >
          <div
            style={{
              fontSize: 22,
              fontWeight: 800,
              color: theme.accent_secondary,
              letterSpacing: 1.0,
              marginBottom: 20,
              paddingBottom: 12,
              borderBottom: `1px solid ${theme.accent_secondary}40`,
            }}
          >
            ✓ {visual.right_title}
          </div>
          <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
            {visual.right_points.map((pt, i) => (
              <div key={i} style={{ fontSize: 24, fontWeight: 700, color: "#ECFDF5", lineHeight: 1.28 }}>
                • {pt}
              </div>
            ))}
          </div>
        </div>
      </div>
    );
  }

  // 6. CTA — Luxury keynote close (edge-less floating title + glowing golden CTA pill)
  return (
    <div
      style={{
        width: "100%",
        textAlign: "center",
        fontFamily,
        transform: `translateY(${interpolate(enter, [0, 1], [28, 0])}px) scale(${interpolate(
          enter,
          [0, 1],
          [0.94, 1]
        )})`,
        opacity: enter,
      }}
    >
      <div
        style={{
          fontSize: 48,
          fontWeight: 800,
          color: "#FFFFFF",
          lineHeight: 1.18,
          marginBottom: 14,
          textShadow: "0 6px 28px rgba(0,0,0,0.85)",
        }}
      >
        {visual.title}
      </div>
      <div
        style={{
          fontSize: 26,
          color: "#E2E8F0",
          fontWeight: 600,
          marginBottom: 34,
          textShadow: "0 4px 16px rgba(0,0,0,0.85)",
        }}
      >
        {visual.subtitle}
      </div>
      <div
        style={{
          display: "inline-block",
          padding: "20px 44px",
          borderRadius: 999,
          background: `linear-gradient(90deg, ${theme.accent_primary}, #FDE68A, ${theme.accent_primary})`,
          color: "#071316",
          fontSize: 30,
          fontWeight: 800,
          letterSpacing: 1.0,
          boxShadow: `0 16px 44px ${theme.accent_primary}66, 0 0 0 ${
            6 + Math.sin(localFrame / 8) * 4
          }px ${theme.accent_primary}28`,
          transform: `scale(${1 + Math.sin(localFrame / 8) * 0.04})`,
        }}
      >
        {theme.cta_badge}
      </div>
    </div>
  );
};
