import {
  Accordion,
  AccordionDetails,
  AccordionSummary,
  Alert,
  Box,
  Button,
  Chip,
  CircularProgress,
  Divider,
  LinearProgress,
  Link,
  Paper,
  Stack,
  Tooltip,
  Typography,
} from "@mui/material";
import { alpha } from "@mui/material/styles";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Building2,
  ChevronDown,
  ExternalLink,
  FileUp,
  Info,
  Map as MapIcon,
  Rocket,
  Sparkles,
  Target,
  Zap,
} from "lucide-react";
import { useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { getRoadmap, listDocuments, uploadDocument } from "../api/client";
import type { ResourceRef, RoadmapStep } from "../types/models";

const PHASE_META: Record<
  string,
  { color: "error" | "warning" | "info" | "success"; icon: typeof Zap }
> = {
  immediate: { color: "error", icon: Zap },
  short_term: { color: "warning", icon: Target },
  growth: { color: "success", icon: Rocket },
};

const ORIGIN_COLOR: Record<string, "error" | "info" | "secondary"> = {
  blocker: "error",
  stage_floor: "info",
  score_improvement: "secondary",
};

function ConfidenceBar({ value }: { value: number }) {
  const { t } = useTranslation();
  const pct = Math.round(value * 100);
  const color = pct >= 66 ? "success" : pct >= 40 ? "warning" : "error";
  return (
    <Box sx={{ minWidth: 110 }}>
      <Stack direction="row" justifyContent="space-between">
        <Typography variant="caption" color="text.secondary">
          {t("confidence")}
        </Typography>
        <Typography variant="caption" sx={{ fontWeight: 700, fontVariantNumeric: "tabular-nums" }}>
          {pct}%
        </Typography>
      </Stack>
      <LinearProgress variant="determinate" value={pct} color={color} sx={{ mt: 0.25 }} />
    </Box>
  );
}

function ResourceItem({ r }: { r: ResourceRef }) {
  const { t } = useTranslation();
  return (
    <Paper
      variant="outlined"
      sx={{ p: 1.5, bgcolor: (th) => alpha(th.palette.primary.main, 0.03) }}
    >
      <Stack direction="row" spacing={1} alignItems="flex-start" justifyContent="space-between">
        <Stack direction="row" spacing={1} alignItems="flex-start">
          <Box sx={{ color: "primary.main", mt: 0.25 }}>
            <Building2 size={16} />
          </Box>
          <Box>
            <Typography variant="subtitle2" sx={{ lineHeight: 1.2 }}>
              {r.url ? (
                <Link href={r.url} target="_blank" rel="noopener" underline="hover" color="inherit">
                  {r.name}{" "}
                  <ExternalLink size={11} style={{ verticalAlign: "middle", opacity: 0.7 }} />
                </Link>
              ) : (
                r.name
              )}
            </Typography>
            <Typography variant="caption" color="text.secondary">
              {r.provider}
            </Typography>
          </Box>
        </Stack>
        <Tooltip title={t("relevance_explain")}>
          <Chip
            size="small"
            color="primary"
            variant="outlined"
            label={`${Math.round(r.relevance * 100)}%`}
            sx={{ height: 20, fontVariantNumeric: "tabular-nums" }}
          />
        </Tooltip>
      </Stack>
      <Typography variant="body2" color="text.secondary" sx={{ mt: 0.75 }}>
        {r.description}
      </Typography>
      {r.reasons.length > 0 && (
        <Stack direction="row" spacing={0.5} flexWrap="wrap" useFlexGap sx={{ mt: 1 }}>
          {r.reasons.map((reason, i) => (
            <Chip key={i} size="small" label={reason} sx={{ height: 22 }} />
          ))}
        </Stack>
      )}
    </Paper>
  );
}

function StepCard({ step }: { step: RoadmapStep }) {
  const { t } = useTranslation();
  const meta = PHASE_META[step.phase] ?? PHASE_META.short_term;
  const PhaseIcon = meta.icon;
  return (
    <Accordion
      disableGutters
      elevation={0}
      defaultExpanded={step.priority <= 2}
      sx={{ bgcolor: "transparent", "&:before": { display: "none" } }}
    >
      <AccordionSummary expandIcon={<ChevronDown size={18} />}>
        <Stack direction="row" spacing={1.5} alignItems="center" sx={{ width: "100%", pr: 1 }}>
          <Box
            sx={{
              width: 30,
              height: 30,
              borderRadius: 2,
              display: "grid",
              placeItems: "center",
              color: `${meta.color}.contrastText`,
              bgcolor: `${meta.color}.main`,
              flexShrink: 0,
              fontWeight: 700,
              fontVariantNumeric: "tabular-nums",
            }}
          >
            {step.priority}
          </Box>
          <Box sx={{ flexGrow: 1, minWidth: 0 }}>
            <Typography variant="subtitle1" sx={{ fontWeight: 700, lineHeight: 1.2 }}>
              {step.title}
            </Typography>
            <Stack direction="row" spacing={0.5} sx={{ mt: 0.5 }} flexWrap="wrap" useFlexGap>
              <Chip
                size="small"
                color={meta.color}
                icon={<PhaseIcon size={12} />}
                label={t(`phase_${step.phase}`)}
                sx={{ height: 20 }}
              />
              <Chip
                size="small"
                variant="outlined"
                color={ORIGIN_COLOR[step.origin]}
                label={t(`origin_${step.origin}`)}
                sx={{ height: 20 }}
              />
            </Stack>
          </Box>
        </Stack>
      </AccordionSummary>
      <AccordionDetails>
        <Typography variant="body2" color="text.secondary" sx={{ mb: 1.5 }}>
          {step.why}
        </Typography>
        <ConfidenceBar value={step.confidence} />
        <Typography
          variant="overline"
          color="text.secondary"
          sx={{ display: "block", mt: 2, mb: 1 }}
        >
          {t("grounded_resources")} ({step.resources.length})
        </Typography>
        {step.resources.length === 0 ? (
          <Alert severity="info" icon={<Info size={16} />}>
            {t("no_resource_found")}
          </Alert>
        ) : (
          <Stack spacing={1}>
            {step.resources.map((r) => (
              <ResourceItem key={r.id} r={r} />
            ))}
          </Stack>
        )}
      </AccordionDetails>
    </Accordion>
  );
}

function DocumentUpload({ projectId, onUploaded }: { projectId: string; onUploaded: () => void }) {
  const { t } = useTranslation();
  const inputRef = useRef<HTMLInputElement>(null);
  const qc = useQueryClient();
  const { data: docs } = useQuery({
    queryKey: ["documents", projectId],
    queryFn: () => listDocuments(projectId),
  });
  const upload = useMutation({
    mutationFn: (file: File) => uploadDocument(projectId, file),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["documents", projectId] });
      onUploaded();
    },
  });

  return (
    <Paper sx={{ p: { xs: 2, md: 2.5 } }}>
      <Stack direction="row" spacing={1} alignItems="center" sx={{ mb: 0.5, color: "secondary.main" }}>
        <FileUp size={18} />
        <Typography variant="overline" sx={{ color: "inherit" }}>
          {t("documents_title")}
        </Typography>
      </Stack>
      <Typography variant="body2" color="text.secondary" gutterBottom>
        {t("documents_desc")}
      </Typography>
      <input
        ref={inputRef}
        type="file"
        hidden
        accept=".pdf,.txt,.md,.csv,.json"
        onChange={(e) => {
          const f = e.target.files?.[0];
          if (f) upload.mutate(f);
          e.target.value = "";
        }}
      />
      <Button
        variant="outlined"
        color="secondary"
        startIcon={upload.isPending ? <CircularProgress size={16} color="inherit" /> : <FileUp size={16} />}
        onClick={() => inputRef.current?.click()}
        disabled={upload.isPending}
        sx={{ mt: 1 }}
      >
        {t("upload_document")}
      </Button>

      {docs && docs.length > 0 && (
        <Stack spacing={1} sx={{ mt: 2 }}>
          {docs.map((d) => (
            <Box key={d.id}>
              <Stack direction="row" spacing={1} alignItems="center" flexWrap="wrap" useFlexGap>
                <Typography variant="body2" sx={{ fontWeight: 600 }}>
                  {d.filename}
                </Typography>
                {d.extracted_with_llm && (
                  <Chip size="small" color="secondary" icon={<Sparkles size={11} />} label="IA" sx={{ height: 18 }} />
                )}
                {d.signals.length === 0 && (
                  <Typography variant="caption" color="text.secondary">
                    {t("no_signal_detected")}
                  </Typography>
                )}
                {d.signals.map((s) => (
                  <Chip key={s} size="small" variant="outlined" label={s} sx={{ height: 20 }} />
                ))}
              </Stack>
            </Box>
          ))}
        </Stack>
      )}
    </Paper>
  );
}

export default function RoadmapView({
  sessionId,
  projectId,
}: {
  sessionId: string;
  projectId: string;
}) {
  const { t } = useTranslation();
  const qc = useQueryClient();
  const [withLlm, setWithLlm] = useState(false);

  const { data, isLoading, isFetching } = useQuery({
    queryKey: ["roadmap", sessionId, withLlm],
    queryFn: () => getRoadmap(sessionId, withLlm),
  });

  const refetchRoadmap = () => qc.invalidateQueries({ queryKey: ["roadmap", sessionId] });

  if (isLoading || !data) {
    return (
      <Paper sx={{ p: 6 }}>
        <Stack alignItems="center">
          <CircularProgress />
        </Stack>
      </Paper>
    );
  }

  return (
    <Stack spacing={2}>
      <Paper sx={{ p: { xs: 2.5, md: 3 } }}>
        <Stack
          direction={{ xs: "column", sm: "row" }}
          spacing={1}
          alignItems={{ sm: "center" }}
          justifyContent="space-between"
        >
          <Stack direction="row" spacing={1} alignItems="center" sx={{ color: "primary.main" }}>
            <MapIcon size={19} />
            <Typography variant="overline" sx={{ color: "inherit" }}>
              {t("roadmap_title")}
            </Typography>
          </Stack>
          <Stack direction="row" spacing={1} alignItems="center">
            <Chip
              size="small"
              variant="outlined"
              label={t("kb_count", { count: data.kb_size })}
            />
            <Button
              size="small"
              variant={data.generated_with_llm ? "contained" : "outlined"}
              color="secondary"
              startIcon={isFetching && withLlm ? <CircularProgress size={14} color="inherit" /> : <Sparkles size={14} />}
              onClick={() => setWithLlm(true)}
              disabled={isFetching}
            >
              {t("ai_narrative")}
            </Button>
          </Stack>
        </Stack>

        <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>
          {t("roadmap_subtitle", { stage: data.stage, next: data.next_stage ?? data.stage })}
        </Typography>

        <Box sx={{ mt: 2, maxWidth: 220 }}>
          <ConfidenceBar value={data.confidence} />
        </Box>

        {data.narrative && (
          <Alert severity="info" icon={<Sparkles size={18} />} sx={{ mt: 2 }}>
            {data.narrative}
          </Alert>
        )}

        {data.uncertainty_note && (
          <Alert severity="warning" sx={{ mt: 2 }}>
            {data.uncertainty_note}
          </Alert>
        )}
      </Paper>

      <DocumentUpload projectId={projectId} onUploaded={refetchRoadmap} />

      <Paper sx={{ px: { xs: 1.5, md: 2.5 }, py: 1 }}>
        {data.steps.length === 0 ? (
          <Box sx={{ p: 3 }}>
            <Alert severity="success">{t("roadmap_empty")}</Alert>
          </Box>
        ) : (
          data.steps.map((s, i) => (
            <Box key={s.id}>
              {i > 0 && <Divider />}
              <StepCard step={s} />
            </Box>
          ))
        )}
      </Paper>
    </Stack>
  );
}
