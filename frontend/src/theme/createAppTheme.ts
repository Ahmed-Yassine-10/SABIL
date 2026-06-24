import { alpha, createTheme, type Theme } from "@mui/material/styles";
import { fontStack, palettes, radius, softShadows, type Mode } from "./tokens";

export function createAppTheme(mode: Mode, direction: "ltr" | "rtl"): Theme {
  const p = palettes[mode];
  const isDark = mode === "dark";

  return createTheme({
    direction,
    palette: {
      mode,
      primary: p.primary,
      secondary: p.secondary,
      success: p.success,
      warning: p.warning,
      error: p.error,
      info: p.info,
      background: p.background,
      divider: p.divider,
      text: p.text,
    },
    shape: { borderRadius: radius.md },
    shadows: softShadows(mode) as Theme["shadows"],
    typography: {
      fontFamily: fontStack,
      h1: { fontWeight: 800, letterSpacing: "-0.02em" },
      h2: { fontWeight: 800, letterSpacing: "-0.02em" },
      h3: { fontWeight: 700, letterSpacing: "-0.015em" },
      h4: { fontWeight: 700, letterSpacing: "-0.01em" },
      h5: { fontWeight: 700 },
      h6: { fontWeight: 700 },
      subtitle1: { fontWeight: 600 },
      subtitle2: { fontWeight: 600 },
      button: { fontWeight: 600, textTransform: "none", letterSpacing: 0 },
      overline: { fontWeight: 700, letterSpacing: "0.08em", color: p.text.secondary },
      body1: { lineHeight: 1.6 },
      body2: { lineHeight: 1.6 },
    },
    components: {
      MuiCssBaseline: {
        styleOverrides: {
          ":root": { colorScheme: mode },
          body: {
            backgroundColor: p.background.default,
            backgroundImage:
              `radial-gradient(60rem 40rem at 100% -10%, ${p.heroGlow}, transparent 60%),` +
              `radial-gradient(50rem 40rem at -10% 0%, ${alpha(p.secondary.main, isDark ? 0.1 : 0.06)}, transparent 55%)`,
            backgroundAttachment: "fixed",
          },
          "*::-webkit-scrollbar": { width: 10, height: 10 },
          "*::-webkit-scrollbar-thumb": {
            backgroundColor: alpha(p.text.secondary, 0.35),
            borderRadius: 8,
            border: `2px solid transparent`,
            backgroundClip: "content-box",
          },
          "*::-webkit-scrollbar-thumb:hover": { backgroundColor: alpha(p.text.secondary, 0.55) },
        },
      },
      MuiPaper: {
        defaultProps: { elevation: 0 },
        styleOverrides: {
          root: {
            backgroundImage: "none",
            border: `1px solid ${p.divider}`,
            borderRadius: radius.lg,
          },
        },
      },
      MuiCard: {
        defaultProps: { elevation: 0 },
        styleOverrides: {
          root: {
            border: `1px solid ${p.divider}`,
            borderRadius: radius.lg,
            transition: "transform .2s ease, box-shadow .2s ease, border-color .2s ease",
          },
        },
      },
      MuiButton: {
        defaultProps: { disableElevation: true },
        styleOverrides: {
          root: {
            borderRadius: radius.sm + 2,
            paddingInline: 18,
            minHeight: 42,
            transition: "transform .15s ease, box-shadow .2s ease, background-color .2s ease",
          },
          containedPrimary: {
            boxShadow: `0 6px 16px -6px ${alpha(p.primary.main, 0.6)}`,
            "&:hover": { boxShadow: `0 10px 22px -6px ${alpha(p.primary.main, 0.7)}`, transform: "translateY(-1px)" },
            "&:active": { transform: "translateY(0)" },
          },
          outlined: { borderColor: p.divider },
        },
      },
      MuiToggleButton: {
        styleOverrides: {
          root: {
            borderRadius: radius.sm,
            textTransform: "none",
            fontWeight: 600,
            borderColor: p.divider,
          },
        },
      },
      MuiChip: {
        styleOverrides: {
          root: { borderRadius: radius.sm, fontWeight: 600 },
          outlined: { borderColor: p.divider },
        },
      },
      MuiLinearProgress: {
        styleOverrides: {
          root: { height: 8, borderRadius: 999, backgroundColor: alpha(p.text.secondary, 0.16) },
          bar: { borderRadius: 999 },
        },
      },
      MuiOutlinedInput: {
        styleOverrides: {
          root: {
            borderRadius: radius.sm + 2,
            backgroundColor: isDark ? alpha("#fff", 0.02) : p.surfaceAlt,
            "& .MuiOutlinedInput-notchedOutline": { borderColor: p.divider },
            "&:hover .MuiOutlinedInput-notchedOutline": { borderColor: alpha(p.primary.main, 0.5) },
          },
        },
      },
      MuiAccordion: {
        styleOverrides: {
          root: {
            border: `1px solid ${p.divider}`,
            borderRadius: `${radius.md}px !important`,
            "&:before": { display: "none" },
            overflow: "hidden",
          },
        },
      },
      MuiTooltip: {
        styleOverrides: {
          tooltip: {
            backgroundColor: isDark ? "#0F1626" : "#1A2335",
            borderRadius: radius.sm,
            fontSize: 12,
            padding: "8px 10px",
            border: `1px solid ${alpha("#fff", isDark ? 0.08 : 0)}`,
          },
        },
      },
      MuiAlert: {
        styleOverrides: { root: { borderRadius: radius.md, border: `1px solid ${p.divider}` } },
      },
      MuiAppBar: { styleOverrides: { root: { backgroundImage: "none" } } },
    },
  });
}
