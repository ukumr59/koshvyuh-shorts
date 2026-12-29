import { loadFont as loadJakarta } from "@remotion/google-fonts/PlusJakartaSans";
import { loadFont as loadDevanagari } from "@remotion/google-fonts/NotoSansDevanagari";
import { loadFont as loadTamil } from "@remotion/google-fonts/NotoSansTamil";

const jakarta = loadJakarta("normal", {
  weights: ["500", "600", "700", "800"],
  subsets: ["latin"],
});

const devanagari = loadDevanagari("normal", {
  weights: ["500", "600", "700", "800"],
  subsets: ["devanagari", "latin"],
});

const tamil = loadTamil("normal", {
  weights: ["500", "600", "700", "800"],
  subsets: ["tamil", "latin"],
});

export const getFontStack = (lang: "en" | "hi" | "ta"): string => {
  if (lang === "hi") {
    return `${devanagari.fontFamily}, ${jakarta.fontFamily}, sans-serif`;
  }
  if (lang === "ta") {
    return `${tamil.fontFamily}, ${jakarta.fontFamily}, sans-serif`;
  }
  return `${jakarta.fontFamily}, sans-serif`;
};
