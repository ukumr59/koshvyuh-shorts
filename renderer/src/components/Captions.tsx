import React from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import type { ChannelTheme, WordTiming } from "../types";

interface Props {
  words: WordTiming[];
  theme: ChannelTheme;
  fontFamily: string;
  chunkSize?: number;
}

/** Break captions on punctuation & phrase boundaries so chunks never look sliced awkwardly. */
function buildPhraseChunks(words: WordTiming[], maxWords: number): WordTiming[][] {
  const chunks: WordTiming[][] = [];
  let cur: WordTiming[] = [];
  for (let i = 0; i < words.length; i++) {
    const w = words[i];
    cur.push(w);
    const endsSentence = /[.?!।—,:;]$/.test(w.word);
    if (cur.length >= maxWords || (endsSentence && cur.length >= 2)) {
      chunks.push(cur);
      cur = [];
    }
  }
  if (cur.length) chunks.push(cur);
  return chunks;
}

export const Captions: React.FC<Props> = ({ words, theme, fontFamily, chunkSize = 4 }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;

  if (!words.length) return null;

  let activeIndex = words.findIndex((w) => t >= w.startSec - 0.05 && t <= w.endSec + 0.12);
  if (activeIndex === -1) {
    for (let i = words.length - 1; i >= 0; i--) {
      if (t >= words[i].startSec) {
        activeIndex = i;
        break;
      }
    }
  }
  if (activeIndex === -1) activeIndex = 0;

  const chunks = buildPhraseChunks(words, chunkSize);
  let cursor = 0;
  let chunk = chunks[0];
  let chunkStart = 0;
  for (const c of chunks) {
    if (activeIndex >= cursor && activeIndex < cursor + c.length) {
      chunk = c;
      chunkStart = cursor;
      break;
    }
    cursor += c.length;
  }

  const fontSizeBase = theme.code === "ta" ? 36 : theme.code === "hi" ? 44 : 48;

  return (
    <div
      style={{
        display: "flex",
        justifyContent: "center",
        alignItems: "center",
        flexWrap: "wrap",
        gap: "8px 14px",
        padding: "6px 14px",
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
              fontSize: isActive ? fontSizeBase + 6 : fontSizeBase,
              fontWeight: 800,
              lineHeight: 1.22,
              padding: isActive ? "2px 12px" : "2px 2px",
              borderRadius: 10,
              background: isActive ? theme.accent_primary : "transparent",
              color: isActive ? "#071115" : isPast ? "#FFFFFF" : "rgba(255, 255, 255, 0.72)",
              transform: isActive ? "scale(1.06)" : "scale(1)",
              WebkitTextStroke: isActive ? "0px transparent" : "3px rgba(4, 8, 12, 0.85)",
              paintOrder: "stroke fill",
              textShadow: isActive
                ? `0 6px 24px ${theme.accent_primary}88`
                : "0 4px 16px rgba(0, 0, 0, 0.92), 0 0 8px rgba(0,0,0,0.8)",
            }}
          >
            {w.word}
          </span>
        );
      })}
    </div>
  );
};
