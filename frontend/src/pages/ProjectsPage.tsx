import {
  Box,
  Button,
  Card,
  CardActionArea,
  Chip,
  CircularProgress,
  Grid,
  Stack,
  TextField,
  Typography,
} from "@mui/material";
import { alpha } from "@mui/material/styles";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { motion } from "framer-motion";
import { ArrowRight, FolderPlus, Plus, Sparkles, Target } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { useNavigate } from "react-router-dom";
import { createProject, listProjects, startSession } from "../api/client";
import EmptyState from "../components/EmptyState";
import PageTransition from "../components/PageTransition";

const STAGE_LABEL: Record<number, { fr: string; ar: string }> = {
  1: { fr: "Idéation", ar: "الفكرة" },
  2: { fr: "Validation", ar: "تأكيد السوق" },
  3: { fr: "Structuration", ar: "الهيكلة" },
  4: { fr: "Levée de fonds", ar: "جمع التمويل" },
  5: { fr: "Lancement", ar: "الإطلاق" },
  6: { fr: "Croissance", ar: "النمو" },
};

export default function ProjectsPage() {
  const { t, i18n } = useTranslation();
  const lang = i18n.language === "ar" ? "ar" : "fr";
  const navigate = useNavigate();
  const qc = useQueryClient();
  const [name, setName] = useState("");

  const { data: projects = [], isLoading } = useQuery({ queryKey: ["projects"], queryFn: listProjects });

  const create = useMutation({
    mutationFn: () => createProject(name, lang),
    onSuccess: () => {
      setName("");
      qc.invalidateQueries({ queryKey: ["projects"] });
    },
  });

  const begin = useMutation({
    mutationFn: (projectId: string) => startSession(projectId),
    onSuccess: (s) => navigate(`/intake/${s.id}`),
  });

  return (
    <PageTransition>
      <Stack spacing={4}>
        {/* Hero */}
        <Box
          sx={{
            position: "relative",
            overflow: "hidden",
            borderRadius: 4,
            p: { xs: 3, md: 5 },
            border: (th) => `1px solid ${th.palette.divider}`,
            background: (th) =>
              `linear-gradient(135deg, ${alpha(th.palette.primary.main, 0.12)}, ${alpha(
                th.palette.secondary.main,
                0.08
              )})`,
          }}
        >
          <Chip
            icon={<Sparkles size={15} />}
            label={t("hero_eyebrow")}
            sx={{ mb: 2, bgcolor: "background.paper", fontWeight: 600 }}
          />
          <Typography variant="h3" sx={{ maxWidth: 720, mb: 1.5 }}>
            {t("hero_title")}
          </Typography>
          <Typography variant="body1" color="text.secondary" sx={{ maxWidth: 620 }}>
            {t("hero_subtitle")}
          </Typography>

          {/* Inline create */}
          <Stack
            direction={{ xs: "column", sm: "row" }}
            spacing={1.5}
            sx={{ mt: 3, maxWidth: 560 }}
          >
            <TextField
              label={t("project_name")}
              value={name}
              onChange={(e) => setName(e.target.value)}
              fullWidth
              size="medium"
              onKeyDown={(e) => e.key === "Enter" && name && create.mutate()}
              sx={{ bgcolor: "background.paper", borderRadius: 2 }}
            />
            <Button
              variant="contained"
              size="large"
              startIcon={create.isPending ? <CircularProgress size={16} color="inherit" /> : <Plus size={18} />}
              disabled={!name || create.isPending}
              onClick={() => create.mutate()}
              sx={{ whiteSpace: "nowrap" }}
            >
              {t("create")}
            </Button>
          </Stack>
        </Box>

        {/* Projects */}
        <Box>
          <Stack direction="row" alignItems="center" spacing={1} sx={{ mb: 2 }}>
            <Typography variant="h6">{t("projects")}</Typography>
            {projects.length > 0 && <Chip size="small" label={projects.length} />}
          </Stack>

          {isLoading ? (
            <Stack alignItems="center" py={6}>
              <CircularProgress />
            </Stack>
          ) : projects.length === 0 ? (
            <Card>
              <EmptyState
                icon={FolderPlus}
                title={t("empty_projects_title")}
                description={t("empty_projects_desc")}
              />
            </Card>
          ) : (
            <Grid container spacing={2}>
              {projects.map((p, i) => (
                <Grid item xs={12} sm={6} md={4} key={p.id}>
                  <motion.div
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: Math.min(i * 0.04, 0.3), duration: 0.3 }}
                  >
                    <Card
                      sx={{
                        height: "100%",
                        "&:hover": { transform: "translateY(-3px)", boxShadow: 5, borderColor: "primary.main" },
                      }}
                    >
                      <CardActionArea
                        onClick={() => begin.mutate(p.id)}
                        disabled={begin.isPending}
                        sx={{ p: 2.5, height: "100%", alignItems: "flex-start" }}
                      >
                        <Stack spacing={1.5} sx={{ width: "100%" }}>
                          <Box
                            sx={{
                              width: 40,
                              height: 40,
                              borderRadius: 2,
                              display: "grid",
                              placeItems: "center",
                              color: "primary.main",
                              bgcolor: (th) => alpha(th.palette.primary.main, 0.1),
                            }}
                          >
                            <Target size={20} />
                          </Box>
                          <Typography variant="subtitle1" sx={{ fontWeight: 700 }}>
                            {p.name}
                          </Typography>
                          <Box sx={{ flexGrow: 1 }} />
                          <Stack direction="row" alignItems="center" justifyContent="space-between">
                            {p.latest_stage != null ? (
                              <Chip
                                size="small"
                                color="primary"
                                variant="outlined"
                                label={`${p.latest_stage} · ${STAGE_LABEL[p.latest_stage]?.[lang] ?? ""}`}
                              />
                            ) : (
                              <Chip size="small" label={t("start_diagnostic")} />
                            )}
                            <ArrowRight
                              size={18}
                              style={{ opacity: 0.6, transform: lang === "ar" ? "scaleX(-1)" : "none" }}
                            />
                          </Stack>
                        </Stack>
                      </CardActionArea>
                    </Card>
                  </motion.div>
                </Grid>
              ))}
            </Grid>
          )}
        </Box>
      </Stack>
    </PageTransition>
  );
}
