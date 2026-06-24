import { Box, Typography, useTheme } from "@mui/material";
import { motion } from "framer-motion";

const LEVEL_KEY: Record<string, "error" | "warning" | "success"> = {
  weak: "error",
  moderate: "warning",
  strong: "success",
};

export default function ScoreGauge({
  value,
  level,
  size = 132,
  caption,
}: {
  value: number;
  level: string;
  size?: number;
  caption?: string;
}) {
  const theme = useTheme();
  const stroke = 11;
  const r = (size - stroke) / 2;
  const c = 2 * Math.PI * r;
  const color = theme.palette[LEVEL_KEY[level] ?? "primary"].main;
  const track = theme.palette.divider;

  return (
    <Box sx={{ position: "relative", width: size, height: size }}>
      <svg width={size} height={size} style={{ transform: "rotate(-90deg)" }} aria-hidden>
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke={track} strokeWidth={stroke} />
        <motion.circle
          cx={size / 2}
          cy={size / 2}
          r={r}
          fill="none"
          stroke={color}
          strokeWidth={stroke}
          strokeLinecap="round"
          strokeDasharray={c}
          initial={{ strokeDashoffset: c }}
          animate={{ strokeDashoffset: c - (Math.max(0, Math.min(100, value)) / 100) * c }}
          transition={{ duration: 0.9, ease: "easeOut" }}
        />
      </svg>
      <Box
        sx={{
          position: "absolute",
          inset: 0,
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          justifyContent: "center",
        }}
      >
        <Typography sx={{ fontWeight: 800, fontSize: size * 0.28, fontVariantNumeric: "tabular-nums", lineHeight: 1 }}>
          {Math.round(value)}
        </Typography>
        {caption && (
          <Typography variant="caption" sx={{ color: "text.secondary", mt: 0.25 }}>
            {caption}
          </Typography>
        )}
      </Box>
    </Box>
  );
}
