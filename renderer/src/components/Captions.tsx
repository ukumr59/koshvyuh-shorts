import React from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import type { ChannelTheme, WordTiming } from "../types";

interface Props {
  words: WordTiming[];
  theme: ChannelTheme;
  fontFamily: string;
  chunkSize?: number;
}

/** Break captions on punctuation & phrase boundaries so chunks read naturally like broadcast subtitles. */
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

export const Captions: React.FC<Props> = ({ words, theme, fontFamily, chunkSize = 5 }) => {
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

  const fontSizeBase = theme.code === "ta" ? 34 : theme.code === "hi" ? 40 : 42;

  return (
    <div
      style={{
        display: "inline-flex",
        justifyContent: "center",
        alignItems: "center",
        flexWrap: "wrap",
        gap: "4px 10px",
        padding: "10px 22px",
        borderRadius: 6,
        background: "rgba(9, 13, 18, 0.84)",
        borderBottom: `3px solid ${theme.accent_primary}`,
        boxShadow: "0 8px 24px rgba(0, 0, 0, 0.55)",
        maxWidth: "96%",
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
              fontSize: fontSizeBase,
              fontWeight: isActive ? 800 : 700,
              lineHeight: 1.24,
              color: isActive ? theme.accent_primary : isPast ? "#FFFFFF" : "rgba(241, 245, 249, 0.78)",
              borderBottom: isActive ? `3px solid ${theme.accent_primary}` : "3px solid transparent",
              paddingBottom: 1,
            }}
          >
            {w.word}
          </span>
        );
      })}
    </div>
  );
};
