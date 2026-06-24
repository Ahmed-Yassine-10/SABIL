import { Box, Button, Card, CircularProgress, Stack } from "@mui/material";
import { useQuery } from "@tanstack/react-query";
import { ArrowLeft } from "lucide-react";
import { useTranslation } from "react-i18next";
import { useNavigate, useParams } from "react-router-dom";
import { getDiagnostic } from "../api/client";
import AssistantPanel from "../components/AssistantPanel";
import DiagnosticReport from "../components/DiagnosticReport";
import PageTransition from "../components/PageTransition";
import ReplayDemo from "../components/ReplayDemo";
import RoadmapView from "../components/RoadmapView";
import ScoresDashboard from "../components/ScoresDashboard";

export default function ReportPage() {
  const { sessionId = "" } = useParams();
  const { t, i18n } = useTranslation();
  const navigate = useNavigate();
  const rtl = i18n.language === "ar";

  const { data, isLoading } = useQuery({
    queryKey: ["diagnostic", sessionId],
    queryFn: () => getDiagnostic(sessionId),
  });

  if (isLoading || !data) {
    return (
      <Card sx={{ p: 6 }}>
        <Stack alignItems="center">
          <CircularProgress />
        </Stack>
      </Card>
    );
  }

  return (
    <PageTransition>
      <Stack spacing={3}>
        <Button
          variant="text"
          color="inherit"
          onClick={() => navigate("/")}
          startIcon={<ArrowLeft size={18} style={{ transform: rtl ? "scaleX(-1)" : "none" }} />}
          sx={{ alignSelf: "flex-start", color: "text.secondary" }}
        >
          {t("back_to_projects")}
        </Button>
        <DiagnosticReport data={data} />
        {data.scores && (
          <Box>
            <ScoresDashboard scores={data.scores} />
          </Box>
        )}
        <AssistantPanel projectId={data.project_id} />
        <RoadmapView sessionId={sessionId} projectId={data.project_id} />
        <ReplayDemo sessionId={sessionId} />
      </Stack>
    </PageTransition>
  );
}
