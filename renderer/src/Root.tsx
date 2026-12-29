import React from "react";
import { Composition, Still } from "remotion";
import { KoshvyuhShort } from "./KoshvyuhShort";
import { ChannelBanner } from "./ChannelBanner";
import type { EpisodeManifest } from "./types";

const defaultManifest: EpisodeManifest = {
  episodeId: "preview-sample",
  category: "Business Case Study",
  language: "en",
  title: "How Tata Turned Ford's $2.3B Cast-Off Into a Profit Engine",
  durationSec: 12,
  fps: 30,
  audioFile: "",
  channel: {
    code: "en",
    label: "Koshvyuh Global",
    handle: "@KoshvyuhGlobal",
    language_name: "English",
    font_family: "Plus Jakarta Sans",
    accent_primary: "#F59E0B",
    accent_secondary: "#10B981",
    bg_glow: "#0D3B32",
    disclaimer: "Educational breakdown • Not financial advice",
    cta_badge: "FOLLOW @KoshvyuhGlobal",
  },
  scenes: [
    {
      id: "hook",
      pose: "hook_point",
      kicker: "CASE STUDY • 1999 → 2008",
      headline: "A $2.3B Revenge\nTurnaround?",
      narration:
        "In 1999 Tata almost sold its car division to Ford. Nine years later Tata bought JLR.",
      visual: {
        type: "big_stat",
        badge: "ALL-CASH DEAL • 2008",
        value: "$2.3B",
        label: "Tata Motors acquired JLR from Ford",
        sub: "One of the boldest cross-border deals ever",
      },
      startSec: 0,
      endSec: 6,
      words: [
        { word: "In", startSec: 0.1, endSec: 0.3 },
        { word: "1999,", startSec: 0.3, endSec: 0.7 },
        { word: "Tata", startSec: 0.7, endSec: 1.0 },
        { word: "almost", startSec: 1.0, endSec: 1.3 },
        { word: "sold", startSec: 1.3, endSec: 1.6 },
        { word: "its", startSec: 1.6, endSec: 1.8 },
        { word: "car", startSec: 1.8, endSec: 2.1 },
        { word: "unit", startSec: 2.1, endSec: 2.5 },
        { word: "to", startSec: 2.5, endSec: 2.7 },
        { word: "Ford.", startSec: 2.7, endSec: 3.1 },
        { word: "Then", startSec: 3.4, endSec: 3.7 },
        { word: "bought", startSec: 3.7, endSec: 4.1 },
        { word: "JLR", startSec: 4.1, endSec: 4.6 },
        { word: "for", startSec: 4.6, endSec: 4.8 },
        { word: "$2.3B.", startSec: 4.8, endSec: 5.5 },
      ],
    },
    {
      id: "data",
      pose: "shocked",
      kicker: "THE RESULT",
      headline: "The Student Became\nthe Engine",
      narration: "By FY24 JLR hit roughly 29 billion pounds in annual revenue.",
      visual: {
        type: "bars",
        items: [
          { label: "JLR Purchase Price (2008)", value: 2.3, display: "$2.3B", color: "secondary" },
          { label: "JLR FY24 Annual Revenue", value: 36.0, display: "~£29B", color: "primary" },
        ],
        note: "Deal price vs FY24 annual scale",
      },
      startSec: 6,
      endSec: 12,
      words: [
        { word: "By", startSec: 6.2, endSec: 6.4 },
        { word: "FY24,", startSec: 6.4, endSec: 7.0 },
        { word: "JLR", startSec: 7.0, endSec: 7.5 },
        { word: "hit", startSec: 7.5, endSec: 7.8 },
        { word: "£29B", startSec: 7.8, endSec: 8.5 },
        { word: "in", startSec: 8.5, endSec: 8.7 },
        { word: "annual", startSec: 8.7, endSec: 9.2 },
        { word: "revenue.", startSec: 9.2, endSec: 10.0 },
      ],
    },
  ],
  sources: ["Tata Motors FY24"],
  requiresDisclaimer: true,
};

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition
        id="KoshvyuhShort"
        component={KoshvyuhShort}
        width={1080}
        height={1920}
        fps={30}
        durationInFrames={360}
        defaultProps={defaultManifest}
        calculateMetadata={({ props }) => {
          const fps = props.fps || 30;
          const frames = Math.max(90, Math.ceil((props.durationSec || 12) * fps));
          return {
            fps,
            durationInFrames: frames,
          };
        }}
      />
      <Still
        id="BannerEN"
        component={ChannelBanner}
        width={2560}
        height={1440}
        defaultProps={{
          lang: "en",
          title: "Koshvyuh Global",
          tagline: "Business Case Studies • Finance Frameworks • India Market Playbooks",
          schedule: "Hosted by Kuber  •  Daily Insights  •  Educational Content",
          accentPrimary: "#F59E0B",
          accentSecondary: "#10B981",
          pose: "explain",
        }}
      />
      <Still
        id="BannerHI"
        component={ChannelBanner}
        width={2560}
        height={1440}
        defaultProps={{
          lang: "hi",
          title: "कोषव्यूह (Koshvyuh)",
          tagline: "बिज़नेस केस स्टडी • फाइनेंस मॉडल • इंडिया व ग्लोबल रणनीति",
          schedule: "प्रस्तुतकर्ता: कुबेर  •  रोज़ नए वीडियो  •  केवल शिक्षा के लिए",
          accentPrimary: "#FB923C",
          accentSecondary: "#14B8A6",
          pose: "hook_point",
        }}
      />
      <Still
        id="BannerTA"
        component={ChannelBanner}
        width={2560}
        height={1440}
        defaultProps={{
          lang: "ta",
          title: "கோஷ்வியூஹ் (Koshvyuh Tamil)",
          tagline: "வணிக கேஸ் ஸ்டடிகள் • நிதி உத்திகள் • இந்தியா & உலக வணிகம்",
          schedule: "தொகுப்பாளர்: குபேர்  •  தினசரி பதிவுகள்  •  கல்வி நோக்கத்திற்காக",
          accentPrimary: "#FBBF24",
          accentSecondary: "#2DD4BF",
          pose: "win",
        }}
      />
    </>
  );
};
