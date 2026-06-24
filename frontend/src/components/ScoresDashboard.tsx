import {
  Accordion,
  AccordionDetails,
  AccordionSummary,
  Alert,
  Box,
  Chip,
  Divider,
  LinearProgress,
  Paper,
  Stack,
  Tooltip,
  Typography,
  useTheme,
} from "@mui/material";
import { alpha } from "@mui/material/styles";
import {
  ChevronDown,
  Gauge,
  Lightbulb,
  Star,
  TrendingDown,
  TrendingUp,
  TriangleAlert,
} from "lucide-react";
import {
  PolarAngleAxis,
  PolarGrid,
  PolarRadiusAxis,
  Radar,
  RadarChart,
  ResponsiveContainer,
} from "recharts";
import { useTranslation } from "react-i18next";
import { compositeColors } from "../theme/tokens";
import type { CompositeScore, ScoreBoard } from "../types/models";
import ScoreGauge from "./ScoreGauge";

const LEVEL_COLOR: Record<string, "error" | "warning" | "success"> = {
  weak: "error",
  moderate: "warning",
  strong: "success",
};

function Delta({ value }: { value: number | null }) {
  if (value === null || Math.round(value) === 0) return null;
  const up = value > 0;
  return (
    <Chip
      size="small"
      color={up ? "success" : "error"}
      icon={up ? <TrendingUp size={13} /> : <TrendingDown size={13} />}
      label={Math.abs(value).toFixed(0)}
      sx={{ height: 20, "& .MuiChip-icon": { ml: "6px" } }}
    />
  );
}

function CompositeCard({ c }: { c: CompositeScore }) {
  const { t } = useTranslation();
  const accent = compositeColors[c.key] ?? "#6366F1";
  return (
    <Accordion disableGutters elevation={0} sx={{ bgcolor: "transparent", border: "none !important" }}>
      <AccordionSummary expandIcon={<ChevronDown size={18} />}>
        <Box sx={{ width: "100%" }}>
          <Stack direction="row" justifyContent="space-between" alignItems="center">
            <Stack direction="row" spacing={1} alignItems="center">
              <Box sx={{ width: 10, height: 10, borderRadius: "50%", bgcolor: accent }} />
              <Typography variant="subtitle1" sx={{ fontWeight: 700 }}>
                {c.label}
              </Typography>
              {c.fundamental && <Star size={13} fill={accent} color={accent} />}
              <Delta value={c.delta} />
            </Stack>
            <Chip
              size="small"
              color={LEVEL_COLOR[c.level]}
              label={`${c.value.toFixed(0)}/100`}
              sx={{ fontVariantNumeric: "tabular-nums" }}
            />
          </Stack>
          <LinearProgress
            variant="determinate"
            value={c.value}
            color={LEVEL_COLOR[c.level]}
            sx={{ mt: 1 }}
          />
        </Box>
      </AccordionSummary>
      <AccordionDetails>
        <Typography variant="body2" sx={{ mb: 0.5 }}>
          {c.justification}
        </Typography>
        <Typography variant="caption" color="text.secondary">
          {t("confidence")}: {(c.confidence * 100).toFixed(0)}%
        </Typography>

        <Stack spacing={1.5} sx={{ mt: 1.5 }}>
          {c.subscores.map((s) => (
            <Box key={s.key}>
              <Stack direction="row" justifyContent="space-between">
                <Typography variant="body2">
                  {s.label} {s.fundamental ? "★" : ""}{" "}
                  <Typography variant="caption" color="text.secondary" component="span">
                    (×{s.weight})
                  </Typography>
                </Typography>
                <Typography variant="body2" sx={{ fontWeight: 700, fontVariantNumeric: "tabular-nums" }}>
                  {s.value.toFixed(0)}
                </Typography>
              </Stack>
              <LinearProgress
                variant="determinate"
                value={s.value}
                sx={{ "& .MuiLinearProgress-bar": { backgroundColor: accent } }}
              />
              <Stack direction="row" spacing={0.5} flexWrap="wrap" useFlexGap sx={{ mt: 0.75 }}>
                {s.criteria.map((cr) => (
                  <Tooltip
                    key={cr.key}
                    title={`${cr.value.toFixed(0)}/100 · ${t("weight")} ${cr.weight} · ${
                      cr.present ? cr.evidence_facts.join(", ") || "—" : t("no_data")
                    }`}
                  >
                    <Chip
                      size="small"
                      variant={cr.present ? "filled" : "outlined"}
                      label={`${cr.label}: ${cr.present ? cr.value.toFixed(0) : "?"}`}
                      sx={{ height: 22, opacity: cr.present ? 1 : 0.55 }}
                    />
                  </Tooltip>
                ))}
              </Stack>
            </Box>
          ))}
        </Stack>

        {c.improvement && (
          <Alert severity="info" icon={<Lightbulb size={18} />} sx={{ mt: 2 }}>
            <strong>{t("improvement")}:</strong> {c.improvement.action}
          </Alert>
        )}
      </AccordionDetails>
    </Accordion>
  );
}

export default function ScoresDashboard({ scores }: { scores: ScoreBoard }) {
  const { t } = useTranslation();
  const theme = useTheme();
  const radarData = scores.composites.map((c) => ({ axis: c.label, value: c.value }));

  return (
    <Stack spacing={2}>
      <Paper sx={{ p: { xs: 2.5, md: 3 } }}>
        <Stack direction="row" spacing={1} alignItems="center" sx={{ mb: 2, color: "text.secondary" }}>
          <Gauge size={17} />
          <Typography variant="overline" sx={{ color: "inherit" }}>
            {t("scores_title")}
          </Typography>
        </Stack>

        <Stack
          direction={{ xs: "column", md: "row" }}
          spacing={3}
          alignItems="center"
          justifyContent="space-around"
        >
          <Stack alignItems="center" spacing={1}>
            <ScoreGauge value={scores.overall} level={scores.overall_level} caption={t(`level_${scores.overall_level}`)} />
            <Delta value={scores.overall_delta} />
          </Stack>

          <Box sx={{ width: "100%", maxWidth: 360, height: 240 }}>
            <ResponsiveContainer>
              <RadarChart data={radarData} outerRadius="72%">
                <defs>
                  <linearGradient id="radarFill" x1="0" y1="0" x2="1" y2="1">
                    <stop offset="0%" stopColor={theme.palette.primary.main} stopOpacity={0.5} />
                    <stop offset="100%" stopColor={theme.palette.secondary.main} stopOpacity={0.35} />
                  </linearGradient>
                </defs>
                <PolarGrid stroke={theme.palette.divider} />
                <PolarAngleAxis
                  dataKey="axis"
                  tick={{ fontSize: 10.5, fill: theme.palette.text.secondary }}
                />
                <PolarRadiusAxis domain={[0, 100]} tick={false} axisLine={false} />
                <Radar
                  dataKey="value"
                  stroke={theme.palette.primary.main}
                  strokeWidth={2}
                  fill="url(#radarFill)"
                  isAnimationActive
                />
              </RadarChart>
            </ResponsiveContainer>
          </Box>
        </Stack>

        {scores.anomalies.length > 0 && (
          <Stack spacing={1} sx={{ mt: 1 }}>
            {scores.anomalies.map((a) => (
              <Alert
                key={a.id}
                severity={a.severity === "high" ? "error" : "warning"}
                icon={<TriangleAlert size={18} />}
              >
                {a.message}
              </Alert>
            ))}
          </Stack>
        )}
      </Paper>

      <Paper sx={{ px: { xs: 1.5, md: 2.5 }, py: 1 }}>
        {scores.composites.map((c, i) => (
          <Box key={c.key}>
            {i > 0 && <Divider />}
            <CompositeCard c={c} />
          </Box>
        ))}
      </Paper>
    </Stack>
  );
}
