import {
  Alert,
  Box,
  Chip,
  Divider,
  LinearProgress,
  Paper,
  Stack,
  Typography,
} from "@mui/material";
import { alpha } from "@mui/material/styles";
import {
  AlertTriangle,
  ArrowDownRight,
  ArrowUpRight,
  BarChart3,
  Brain,
  CheckCircle2,
  Compass,
  FileText,
  ShieldAlert,
  TrendingUp,
} from "lucide-react";
import type { LucideIcon } from "lucide-react";
import type { ReactNode } from "react";
import { useTranslation } from "react-i18next";
import type { DiagnosticResult } from "../types/models";

const DIM_LABELS: Record<string, { fr: string; ar: string }> = {
  market: { fr: "Marché", ar: "السوق" },
  product: { fr: "Produit", ar: "المنتج" },
  business_model: { fr: "Modèle éco.", ar: "نموذج العمل" },
  team_org: { fr: "Équipe", ar: "الفريق" },
  finance_legal: { fr: "Finance / Juridique", ar: "المالية / القانونية" },
};

function Section({
  icon: Icon,
  title,
  children,
  highlight,
}: {
  icon: LucideIcon;
  title: string;
  children: ReactNode;
  highlight?: boolean;
}) {
  return (
    <Paper sx={{ p: 2.5, ...(highlight ? { bgcolor: (t) => alpha(t.palette.warning.main, 0.08) } : {}) }}>
      <Stack direction="row" spacing={1} alignItems="center" sx={{ mb: 1.5, color: "text.secondary" }}>
        <Icon size={17} />
        <Typography variant="overline" sx={{ color: "inherit" }}>
          {title}
        </Typography>
      </Stack>
      {children}
    </Paper>
  );
}

export default function DiagnosticReport({
  data,
  highlight = [],
}: {
  data: DiagnosticResult;
  highlight?: string[];
}) {
  const { t, i18n } = useTranslation();
  const lang = i18n.language === "ar" ? "ar" : "fr";
  const c = data.classification;
  const hl = (k: string) => highlight.includes(k);

  return (
    <Stack spacing={2}>
      {/* Stage hero */}
      <Paper
        sx={{
          p: { xs: 2.5, md: 3 },
          overflow: "hidden",
          position: "relative",
          background: (th) =>
            `linear-gradient(135deg, ${alpha(th.palette.primary.main, 0.1)}, ${alpha(
              th.palette.secondary.main,
              0.06
            )})`,
          ...(hl("stage") ? { outline: (th) => `2px solid ${th.palette.warning.main}` } : {}),
        }}
      >
        <Stack direction={{ xs: "column", sm: "row" }} spacing={3} alignItems={{ sm: "center" }}>
          <Stack direction="row" spacing={2} alignItems="center" sx={{ flexGrow: 1 }}>
            <Box
              sx={{
                width: 64,
                height: 64,
                borderRadius: 3,
                display: "grid",
                placeItems: "center",
                color: "primary.contrastText",
                bgcolor: "primary.main",
                flexShrink: 0,
              }}
            >
              <Compass size={30} />
            </Box>
            <Box>
              <Typography variant="overline" color="text.secondary">
                {t("stage")}
              </Typography>
              <Typography variant="h4" sx={{ lineHeight: 1.1 }}>
                <Box component="span" sx={{ fontVariantNumeric: "tabular-nums" }}>
                  {c.stage}
                </Box>{" "}
                · {c.name}
              </Typography>
              <Stack direction="row" spacing={1} sx={{ mt: 0.75 }} flexWrap="wrap" useFlexGap>
                {data.self_declared_stage != null && (
                  <Chip size="small" variant="outlined" label={`${t("self_declared")}: ${data.self_declared_stage}`} />
                )}
                {data.previous_stage != null && data.previous_stage !== c.stage && (
                  <Chip
                    size="small"
                    color="info"
                    variant="outlined"
                    icon={<TrendingUp size={13} />}
                    label={`${data.previous_stage} → ${c.stage}`}
                  />
                )}
              </Stack>
            </Box>
          </Stack>

          <Box sx={{ minWidth: 200, ...(hl("confidence") ? { p: 1, borderRadius: 2, outline: (th) => `2px solid ${th.palette.warning.main}` } : {}) }}>
            <Stack direction="row" justifyContent="space-between" sx={{ mb: 0.5 }}>
              <Typography variant="caption" color="text.secondary">
                {t("confidence")}
              </Typography>
              <Typography variant="caption" sx={{ fontVariantNumeric: "tabular-nums", fontWeight: 700 }}>
                {(c.confidence * 100).toFixed(0)}%
              </Typography>
            </Stack>
            <LinearProgress
              variant="determinate"
              value={c.confidence * 100}
              color={c.uncertain ? "warning" : "success"}
            />
            <Chip
              size="small"
              sx={{ mt: 1 }}
              label={t(`provenance_${c.provenance}`)}
              color={c.provenance === "llm_assisted" ? "secondary" : "default"}
              variant="outlined"
            />
          </Box>
        </Stack>

        {c.uncertain && (
          <Alert severity="warning" icon={<AlertTriangle size={18} />} sx={{ mt: 2 }}>
            {t("uncertain_banner")}
          </Alert>
        )}
      </Paper>

      {/* Synthesis */}
      {data.synthesis && (
        <Section icon={FileText} title={t("synthesis")}>
          <Typography variant="body1">{data.synthesis}</Typography>
        </Section>
      )}

      {/* Dynamic AI insights */}
      {data.dynamic_insights?.length > 0 && (
        <Section icon={Brain} title={t("dynamic_insights")}>
          <Stack spacing={1.5}>
            {data.dynamic_insights.map((ins, i) => (
              <Box key={i}>
                {i > 0 && <Divider sx={{ mb: 1.5 }} />}
                <Typography variant="subtitle2">{ins.question}</Typography>
                <Stack direction="row" spacing={1} alignItems="center" sx={{ mt: 0.5 }} flexWrap="wrap" useFlexGap>
                  <Chip size="small" color="secondary" variant="outlined" label={ins.answer} />
                  {ins.rationale && (
                    <Typography variant="caption" color="text.secondary">
                      {ins.rationale}
                    </Typography>
                  )}
                </Stack>
              </Box>
            ))}
          </Stack>
        </Section>
      )}

      {/* Dimensions */}
      <Section icon={BarChart3} title={t("dimensions")}>
        <Stack spacing={1.75}>
          {Object.entries(data.profile.dimensions).map(([dim, st]) => (
            <Box key={dim} sx={{ ...(hl(`dimension:${dim}`) ? { p: 0.75, borderRadius: 1.5, bgcolor: (th) => alpha(th.palette.warning.main, 0.1) } : {}) }}>
              <Stack direction="row" justifyContent="space-between" sx={{ mb: 0.5 }}>
                <Typography variant="body2" sx={{ fontWeight: 600 }}>
                  {DIM_LABELS[dim]?.[lang] ?? dim}
                </Typography>
                <Typography variant="body2" sx={{ fontWeight: 700, fontVariantNumeric: "tabular-nums" }}>
                  {st.score}/4
                </Typography>
              </Stack>
              <LinearProgress variant="determinate" value={(st.score / 4) * 100} />
              {st.rationale?.[lang] && (
                <Typography variant="caption" color="text.secondary" sx={{ display: "block", mt: 0.5 }}>
                  {st.rationale[lang]} · {t("evidence")}: {st.evidence.length}
                </Typography>
              )}
            </Box>
          ))}
        </Stack>
      </Section>

      {/* Gaps */}
      <Section icon={AlertTriangle} title={t("gaps")} highlight={hl("gaps")}>
        {data.gaps.length === 0 ? (
          <Alert severity="success" icon={<CheckCircle2 size={18} />}>
            {t("no_gaps")}
          </Alert>
        ) : (
          <Stack spacing={1.25}>
            {data.gaps.map((g, i) => {
              const over = g.direction === "overestimation";
              return (
                <Stack key={i} direction="row" spacing={1} alignItems="flex-start">
                  <Box sx={{ color: over ? "error.main" : "info.main", mt: 0.25 }}>
                    {over ? <ArrowUpRight size={18} /> : <ArrowDownRight size={18} />}
                  </Box>
                  <Box>
                    <Chip size="small" color={over ? "error" : "info"} label={t(g.direction)} sx={{ mr: 1, mb: 0.5 }} />
                    <Typography variant="body2" component="span">
                      {g.explanation}
                    </Typography>
                  </Box>
                </Stack>
              );
            })}
          </Stack>
        )}
      </Section>

      {/* Blockers */}
      {data.blockers.length > 0 && (
        <Section icon={ShieldAlert} title={t("blockers")} highlight={hl("blockers")}>
          <Stack spacing={1.5}>
            {data.blockers.map((b, i) => (
              <Box key={b.id}>
                {i > 0 && <Divider sx={{ mb: 1.5 }} />}
                <Stack direction="row" spacing={1} alignItems="center" flexWrap="wrap" useFlexGap sx={{ mb: 0.5 }}>
                  <Chip size="small" variant="outlined" label={b.domain} />
                  <Chip
                    size="small"
                    color={b.kind === "structural_gap" ? "error" : "default"}
                    label={t(b.kind)}
                  />
                  <Typography variant="subtitle2">{b.title}</Typography>
                </Stack>
                <Typography variant="body2" color="text.secondary">
                  {b.explanation}
                </Typography>
              </Box>
            ))}
          </Stack>
        </Section>
      )}
    </Stack>
  );
}
