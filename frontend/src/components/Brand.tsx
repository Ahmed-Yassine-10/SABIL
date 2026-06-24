import { Box, Stack, Typography } from "@mui/material";
import { useTranslation } from "react-i18next";

/** SABIL brand lockup — the official wordmark (Startup Acceleration & Business
 *  Intelligence for Launch). The mark is pure-black, so it is inverted to white in
 *  dark mode to keep contrast on both themes. */
export default function Brand({ compact = false }: { compact?: boolean }) {
  const { t } = useTranslation();
  return (
    <Stack direction="row" spacing={1.25} alignItems="center">
      <Box
        component="img"
        src="/logo.png"
        alt="SABIL"
        sx={{
          height: 30,
          width: "auto",
          display: "block",
          flexShrink: 0,
          filter: (th) => (th.palette.mode === "dark" ? "invert(1) brightness(1.6)" : "none"),
        }}
      />
      {!compact && (
        <Typography
          variant="caption"
          sx={{
            color: "text.secondary",
            fontWeight: 600,
            fontSize: 10.5,
            display: { xs: "none", sm: "block" },
            borderInlineStart: "1px solid",
            borderColor: "divider",
            pl: 1.25,
            ml: 0.25,
            maxWidth: 150,
            lineHeight: 1.25,
          }}
        >
          {t("app_subtitle_short")}
        </Typography>
      )}
    </Stack>
  );
}
