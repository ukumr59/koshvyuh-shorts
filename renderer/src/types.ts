export interface WordTiming {
  word: string;
  startSec: number;
  endSec: number;
}

export interface TimelineItem {
  year: string;
  label: string;
}

export interface StepItem {
  num: string;
  title: string;
  detail: string;
}

export interface BarItem {
  label: string;
  value: number;
  display: string;
  color?: "primary" | "secondary" | "accent" | "muted";
}

export type SceneVisual =
  | {
      type: "big_stat";
      badge: string;
      value: string;
      label: string;
      sub?: string;
    }
  | {
      type: "timeline";
      items: TimelineItem[];
    }
  | {
      type: "steps";
      items: StepItem[];
    }
  | {
      type: "bars";
      unit?: string;
      items: BarItem[];
      note?: string;
    }
  | {
      type: "comparison";
      left_title: string;
      left_points: string[];
      right_title: string;
      right_points: string[];
    }
  | {
      type: "cta_card";
      title: string;
      subtitle: string;
    };

export interface RenderedScene {
  id: string;
  pose: "explain" | "hook_point" | "think" | "shocked" | "win";
  kicker: string;
  headline: string;
  narration: string;
  visual: SceneVisual;
  startSec: number;
  endSec: number;
  words: WordTiming[];
}

export interface ChannelTheme {
  code: "en" | "hi" | "ta";
  label: string;
  handle: string;
  language_name: string;
  font_family: string;
  accent_primary: string;
  accent_secondary: string;
  bg_glow: string;
  disclaimer: string;
  cta_badge: string;
}

export interface EpisodeManifest {
  episodeId: string;
  category: string;
  language: "en" | "hi" | "ta";
  title: string;
  durationSec: number;
  fps: number;
  audioFile: string;
  voiceUsed?: string;
  voicesUsed?: string[];
  mouthOpen?: number[];
  channel: ChannelTheme;
  scenes: RenderedScene[];
  sources: string[];
  requiresDisclaimer: boolean;
}
