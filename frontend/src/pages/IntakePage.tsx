import { Box, Button, Card, Chip, LinearProgress, Stack, Typography } from "@mui/material";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AnimatePresence, motion } from "framer-motion";
import { ArrowRight, CheckCircle2, SkipForward, Sparkles } from "lucide-react";
import { useTranslation } from "react-i18next";
import { useNavigate, useParams } from "react-router-dom";
import { diagnose, nextQuestion, submitAnswer } from "../api/client";
import PageTransition from "../components/PageTransition";
import QuestionRenderer from "../components/QuestionRenderer";

export default function IntakePage() {
  const { sessionId = "" } = useParams();
  const { t } = useTranslation();
  const navigate = useNavigate();
  const qc = useQueryClient();

  const { data: question, isLoading } = useQuery({
    queryKey: ["next-question", sessionId],
    queryFn: () => nextQuestion(sessionId),
  });

  const answer = useMutation({
    mutationFn: (value: unknown) => submitAnswer(sessionId, question!.id, value),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["next-question", sessionId] }),
  });

  const finish = useMutation({
    mutationFn: () => diagnose(sessionId),
    onSuccess: () => navigate(`/report/${sessionId}`),
  });

  const Wrap = ({ children }: { children: React.ReactNode }) => (
    <PageTransition>
      <Box sx={{ maxWidth: 680, mx: "auto" }}>{children}</Box>
    </PageTransition>
  );

  if (isLoading) {
    return (
      <Wrap>
        <Card sx={{ p: 4 }}>
          <LinearProgress />
        </Card>
      </Wrap>
    );
  }

  if (!question) {
    return (
      <Wrap>
        <Card sx={{ p: 5, textAlign: "center" }}>
          <Stack spacing={2} alignItems="center">
            <CheckCircle2 size={48} color="var(--mui-palette-success-main, #059669)" />
            <Typography variant="h6">{t("finish")}</Typography>
            <Button
              variant="contained"
              size="large"
              endIcon={<ArrowRight size={18} />}
              onClick={() => finish.mutate()}
              disabled={finish.isPending}
            >
              {t("finish")}
            </Button>
          </Stack>
        </Card>
      </Wrap>
    );
  }

  const current = question.answered_count + 1;
  const pct = Math.min(100, (question.answered_count / Math.max(1, question.total_estimate)) * 100);
  const isGenerated = question.id.startsWith("gen_");

  return (
    <Wrap>
      <Card sx={{ p: { xs: 2.5, md: 4 } }}>
        <Stack direction="row" justifyContent="space-between" alignItems="center" sx={{ mb: 1 }}>
          <Typography variant="caption" color="text.secondary" sx={{ fontVariantNumeric: "tabular-nums" }}>
            {t("question_of", { current, total: question.total_estimate })}
          </Typography>
          {isGenerated && (
            <Chip
              size="small"
              color="secondary"
              variant="outlined"
              icon={<Sparkles size={13} />}
              label={t("dynamic_insights")}
            />
          )}
        </Stack>
        <LinearProgress variant="determinate" value={pct} sx={{ mb: 3 }} />

        <AnimatePresence mode="wait">
          <motion.div
            key={question.id}
            initial={{ opacity: 0, x: 24 }}
            animate={{ opacity: 1, x: 0 }}
            exit={{ opacity: 0, x: -24 }}
            transition={{ duration: 0.25, ease: [0.22, 1, 0.36, 1] }}
          >
            <QuestionRenderer
              question={question}
              submitting={answer.isPending}
              onSubmit={(v) => answer.mutate(v)}
            />
          </motion.div>
        </AnimatePresence>

        <Box sx={{ mt: 3, pt: 2, borderTop: (th) => `1px solid ${th.palette.divider}` }}>
          <Button
            size="small"
            color="inherit"
            startIcon={<SkipForward size={15} />}
            onClick={() => finish.mutate()}
            disabled={finish.isPending}
            sx={{ color: "text.secondary" }}
          >
            {t("finish_early")}
          </Button>
        </Box>
      </Card>
    </Wrap>
  );
}
