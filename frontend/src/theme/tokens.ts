// Design tokens for SABIL — institutional-modern system (indigo + emerald),
// applying the ui-ux-pro-max rules: semantic tokens, paired light/dark, 8pt spacing,
// consistent radius/elevation scale, accessible contrast.

export type Mode = "light" | "dark";

export const palettes = {
  light: {
    primary: { main: "#4F46E5", dark: "#4338CA", light: "#6366F1", contrastText: "#FFFFFF" },
    secondary: { main: "#059669", dark: "#047857", light: "#10B981", contrastText: "#FFFFFF" },
    success: { main: "#059669", light: "#D1FAE5", dark: "#047857" },
    warning: { main: "#D97706", light: "#FEF3C7", dark: "#B45309" },
    error: { main: "#DC2626", light: "#FEE2E2", dark: "#B91C1C" },
    info: { main: "#2563EB", light: "#DBEAFE", dark: "#1D4ED8" },
    background: { default: "#F4F6FB", paper: "#FFFFFF" },
    surfaceAlt: "#EDF1F8",
    divider: "#E3E8F0",
    text: { primary: "#1A2335", secondary: "#5A6781" },
    appBar: "rgba(255,255,255,0.72)",
    heroGlow: "rgba(79,70,229,0.10)",
  },
  dark: {
    primary: { main: "#818CF8", dark: "#6366F1", light: "#A5B4FC", contrastText: "#0B1120" },
    secondary: { main: "#34D399", dark: "#10B981", light: "#6EE7B7", contrastText: "#04140D" },
    success: { main: "#34D399", light: "#064E3B", dark: "#6EE7B7" },
    warning: { main: "#FBBF24", light: "#451A03", dark: "#FDE68A" },
    error: { main: "#F87171", light: "#450A0A", dark: "#FCA5A5" },
    info: { main: "#60A5FA", light: "#0C2A4D", dark: "#93C5FD" },
    background: { default: "#0A0F1E", paper: "#131A2C" },
    surfaceAlt: "#1A2236",
    divider: "#293150",
    text: { primary: "#E9EDF7", secondary: "#9DABC7" },
    appBar: "rgba(13,18,33,0.72)",
    heroGlow: "rgba(129,140,248,0.16)",
  },
} as const;

// Distinct, accessible colors for the 5 composite scores (used in the dashboard).
export const compositeColors: Record<string, string> = {
  market: "#6366F1",
  commercial_offer: "#06B6D4",
  innovation: "#A855F7",
  scalability: "#F59E0B",
  green: "#10B981",
};

export const radius = { sm: 8, md: 12, lg: 16, xl: 22, pill: 999 };

export const fontStack =
  "'Inter', 'IBM Plex Sans Arabic', system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif";

// Soft, layered elevation scale (replaces MUI's harsh defaults).
export function softShadows(mode: Mode): string[] {
  const c = mode === "dark" ? "0,0,0" : "16,24,40";
  const a = mode === "dark" ? [0.5, 0.55, 0.6] : [0.06, 0.08, 0.1];
  const base = [
    "none",
    `0 1px 2px rgba(${c},${a[0]})`,
    `0 1px 3px rgba(${c},${a[0]}), 0 1px 2px rgba(${c},${a[1]})`,
    `0 4px 8px -2px rgba(${c},${a[1]}), 0 2px 4px -2px rgba(${c},${a[0]})`,
    `0 8px 16px -4px rgba(${c},${a[1]}), 0 4px 6px -4px rgba(${c},${a[0]})`,
    `0 12px 24px -6px rgba(${c},${a[2]}), 0 6px 10px -6px rgba(${c},${a[1]})`,
    `0 20px 40px -8px rgba(${c},${a[2]}), 0 8px 16px -8px rgba(${c},${a[1]})`,
  ];
  // MUI requires exactly 25 entries
  return Array.from({ length: 25 }, (_, i) => base[Math.min(i, base.length - 1)]);
}
