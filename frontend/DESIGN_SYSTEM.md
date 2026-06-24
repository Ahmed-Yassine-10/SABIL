# SABIL Design System

Premium, institutional-modern UI for the SABIL platform — built on MUI v5 with a token-driven
theme, applying the `ui-ux-pro-max` skill rules (semantic tokens, paired light/dark, 8pt
spacing, accessible contrast, SVG icons, tasteful motion). Fully bilingual FR/AR with RTL.

## Foundations

- **Tokens** — [`src/theme/tokens.ts`](src/theme/tokens.ts): paired light/dark palettes, the
  5-composite chart colors, radius scale, and a soft layered shadow scale.
- **Theme factory** — [`src/theme/createAppTheme.ts`](src/theme/createAppTheme.ts):
  `createAppTheme(mode, direction)` builds the MUI theme with component style overrides
  (Paper/Card border+radius, soft buttons, rounded inputs, pill progress, glass tooltip).
- **Color mode** — [`src/theme/ColorModeContext.tsx`](src/theme/ColorModeContext.tsx): light/dark
  with system-preference default + `localStorage` persistence; no-flash bootstrap in `index.html`.
- **RTL** — emotion cache (`src/theme/rtl.ts`) swapped on language; `dir` set on `<html>`.

## Palette (semantic)

| Role | Light | Dark |
|---|---|---|
| Primary (indigo) | `#4F46E5` | `#818CF8` |
| Secondary (emerald) | `#059669` | `#34D399` |
| Background / Paper | `#F4F6FB` / `#FFFFFF` | `#0A0F1E` / `#131A2C` |
| Text primary / secondary | `#1A2335` / `#5A6781` | `#E9EDF7` / `#9DABC7` |

Composite score colors: market `#6366F1`, commercial `#06B6D4`, innovation `#A855F7`,
scalability `#F59E0B`, green `#10B981`.

## Typography

- **Latin:** Inter (400–800). **Arabic:** IBM Plex Sans Arabic (humanist pairing). Loaded via
  `@fontsource` with `font-display: swap`. One `fontFamily` serves both (Arabic glyphs fall back).
- Tight letter-spacing on headings; **tabular numerals** on all scores/percentages.

## Motion (framer-motion)

- Page transitions (fade + rise, 320 ms) — respects `prefers-reduced-motion`.
- Intake question slide between steps; project-card stagger; score gauge sweep; mode-toggle
  icon rotate. All 150–320 ms, transform/opacity only.

## Components & primitives

- `Brand` (SVG compass mark), `ModeToggle`, `LanguageSwitcher`, `ScoreGauge` (animated radial),
  `EmptyState`, `PageTransition`.
- Icons: **lucide-react** only (no emoji-as-icons), consistent stroke.
- Screens: glass sticky app bar; Projects hero + card grid + empty state; focused animated
  intake card with progress + auto-advancing option cards; Report with stage hero, scores
  dashboard (gauge + gradient radar + decomposition), and the live replay lab.

## Accessibility

Semantic tokens (no raw hex in components), ≥4.5:1 text contrast in both modes, visible focus,
aria-labels on icon buttons, color never the sole signal (icons + text), reduced-motion honored.
