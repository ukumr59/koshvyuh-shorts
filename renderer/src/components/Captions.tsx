import React from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import type { ChannelTheme, WordTiming } from "../types";

interface Props {
  words: WordTiming[];
  theme: ChannelTheme;
  fontFamily: string;
  chunkSize?: number;
}

export const Captions: React.FC<Props> = ({ words, theme, fontFamily, chunkSize = 4 }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;

  if (!words.length) return null;

  let activeIndex = words.findIndex((w) => t >= w.startSec - 0.05 && t <= w.endSec + 0.12);
  if (activeIndex === -1) {
    // Keep last spoken word highlighted briefly inside a pause
    for (let i = words.length - 1; i >= 0; i--) {
      if (t >= words[i].startSec) {
        activeIndex = i;
        break;
      }
    }
  }
  if (activeIndex === -1) activeIndex = 0;

  const chunkStart = Math.floor(activeIndex / chunkSize) * chunkSize;
  const chunk = words.slice(chunkStart, chunkStart + chunkSize);

  return (
    <div
      style={{
        display: "flex",
        justifyContent: "center",
        alignItems: "center",
        flexWrap: "wrap",
        gap: "10px 12px",
        padding: "16px 26px",
        borderRadius: 24,
        background: "rgba(5, 12, 16, 0.80)",
        border: "1px solid rgba(255, 255, 255, 0.12)",
        boxShadow: "0 14px 34px rgba(0, 0, 0, 0.48)",
        maxWidth: "100%",
      }}
    >
      {chunk.map((w, idx) => {
        const globalIdx = chunkStart + idx;
        const isActive = globalIdx === activeIndex;
        const isPast = globalIdx < activeIndex;
        return (
          <span
            key={globalIdx}
            style={{
              fontFamily,
              fontSize: isActive ? 40 : 35,
              fontWeight: 800,
              lineHeight: 1.25,
              padding: isActive ? "3px 14px" : "3px 4px",
              borderRadius: 12,
              background: isActive ? theme.accent_primary : "transparent",
              color: isActive ? "#071316" : isPast ? "#FFFFFF" : "rgba(255, 255, 255, 0.65)",
              transition: "none",
              textShadow: isActive ? "none" : "0 2px 10px rgba(0,0,0,0.6)",
            }}
          >
            {w.word}
          </span>
        );
      })}
    </div>
  );
};
