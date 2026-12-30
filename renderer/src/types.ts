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
      count_from?: number;
      count_to?: number;
      count_prefix?: string;
      count_suffix?: string;
    }
  | {
      type: "timeline";
      items: TimelineItem[];
    }
  | {
      type: "steps";
      items: StepItem[];
      show_map_route?: boolean;
      route_from?: string;
      route_to?: string;
    }
  | {
      type: "bars";
      unit?: string;
      items: BarItem[];
      note?: string;
      hero_ratio?: string;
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
  backdrop?: string;
  backdropVideo?: string;
  logos?: string[];
  logoJoiner?: string;
  sourceNote?: string;
  mood?: "amber" | "emerald" | "crimson" | "cyan" | "gold";
  layout?: "hero" | "split_left" | "split_right" | "focus_data";
  startSec: number;
  endSec: number;
  words: WordTiming[];
}

export interface ChannelTheme {
  code: "en" | "hi" | "ta";
  label: string;
  brand_display?: string;
  category_label?: string;
  logoFile?: string;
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
