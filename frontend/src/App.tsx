import { CacheProvider } from "@emotion/react";
import {
  AppBar,
  Box,
  Container,
  CssBaseline,
  ThemeProvider,
  Toolbar,
} from "@mui/material";
import { alpha } from "@mui/material/styles";
import { useEffect, useMemo } from "react";
import { useTranslation } from "react-i18next";
import { Route, Routes, useLocation } from "react-router-dom";
import Brand from "./components/Brand";
import LanguageSwitcher from "./components/LanguageSwitcher";
import ModeToggle from "./components/ModeToggle";
import IntakePage from "./pages/IntakePage";
import ProjectsPage from "./pages/ProjectsPage";
import ReportPage from "./pages/ReportPage";
import { useColorMode } from "./theme/ColorModeContext";
import { createAppTheme } from "./theme/createAppTheme";
import { ltrCache, rtlCache } from "./theme/rtl";

export default function App() {
  const { i18n } = useTranslation();
  const { mode } = useColorMode();
  const location = useLocation();
  const dir = i18n.language === "ar" ? "rtl" : "ltr";

  useEffect(() => {
    document.documentElement.dir = dir;
    document.documentElement.lang = i18n.language;
  }, [dir, i18n.language]);

  const theme = useMemo(() => createAppTheme(mode, dir), [mode, dir]);

  return (
    <CacheProvider value={dir === "rtl" ? rtlCache : ltrCache}>
      <ThemeProvider theme={theme}>
        <CssBaseline />
        <AppBar
          position="sticky"
          elevation={0}
          color="transparent"
          sx={{
            backdropFilter: "saturate(180%) blur(12px)",
            backgroundColor: mode === "dark" ? alpha("#0D1221", 0.72) : alpha("#FFFFFF", 0.72),
            borderBottom: (t) => `1px solid ${t.palette.divider}`,
          }}
        >
          <Container maxWidth="lg" disableGutters>
            <Toolbar sx={{ gap: 1.5, px: { xs: 2, sm: 1 } }}>
              <Brand />
              <Box sx={{ flexGrow: 1 }} />
              <ModeToggle />
              <LanguageSwitcher />
            </Toolbar>
          </Container>
        </AppBar>

        <Box component="main" sx={{ minHeight: "calc(100dvh - 65px)" }}>
          <Container maxWidth="lg" sx={{ py: { xs: 3, md: 5 } }}>
            <Routes location={location} key={location.pathname}>
              <Route path="/" element={<ProjectsPage />} />
              <Route path="/intake/:sessionId" element={<IntakePage />} />
              <Route path="/report/:sessionId" element={<ReportPage />} />
            </Routes>
          </Container>
        </Box>
      </ThemeProvider>
    </CacheProvider>
  );
}
