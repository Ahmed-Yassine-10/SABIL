import {
  Box,
  Button,
  Chip,
  CircularProgress,
  Grid,
  MenuItem,
  Paper,
  Stack,
  TextField,
  Typography,
} from "@mui/material";
import { useMutation } from "@tanstack/react-query";
import { FlaskConical, RefreshCw } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { replayChange } from "../api/client";
import DiagnosticReport from "./DiagnosticReport";

const REPLAYABLE = [
  { qid: "q_legal_status", label: "Statut juridique", values: ["none", "in_progress", "registered"] },
  { qid: "q_mvp_status", label: "Produit", values: ["none", "prototype", "mvp", "launched_pilot", "scaling"] },
  { qid: "q_business_model", label: "Modèle économique défini", values: ["true", "false"] },
  { qid: "q_customer_interviews", label: "Entretiens clients", values: ["0", "5", "15"] },
  { qid: "q_manual_dependency", label: "Dépendance manuelle", values: ["high", "moderate", "low"] },
];

export default function ReplayDemo({ sessionId }: { sessionId: string }) {
  const { t } = useTranslation();
  const [qid, setQid] = useState(REPLAYABLE[0].qid);
  const [value, setValue] = useState(REPLAYABLE[0].values[0]);

  const run = useMutation({
    mutationFn: () => {
      const parsed = value === "true" ? true : value === "false" ? false : value;
      const finalValue = /^\d+$/.test(value) ? Number(value) : parsed;
      return replayChange(sessionId, qid, finalValue);
    },
  });

  const selected = REPLAYABLE.find((r) => r.qid === qid)!;

  return (
    <Paper sx={{ p: { xs: 2.5, md: 3 } }}>
      <Stack direction="row" spacing={1} alignItems="center" sx={{ mb: 0.5, color: "secondary.main" }}>
        <FlaskConical size={18} />
        <Typography variant="overline" sx={{ color: "inherit" }}>
          {t("replay_title")}
        </Typography>
      </Stack>
      <Typography variant="body2" color="text.secondary" gutterBottom>
        {t("replay_desc")}
      </Typography>

      <Stack direction={{ xs: "column", sm: "row" }} spacing={1.5} sx={{ my: 2 }}>
        <TextField
          select
          size="small"
          label="Question"
          value={qid}
          onChange={(e) => {
            setQid(e.target.value);
            const r = REPLAYABLE.find((x) => x.qid === e.target.value)!;
            setValue(r.values[0]);
          }}
          sx={{ minWidth: 200 }}
        >
          {REPLAYABLE.map((r) => (
            <MenuItem key={r.qid} value={r.qid}>
              {r.label}
            </MenuItem>
          ))}
        </TextField>
        <TextField
          select
          size="small"
          label="Valeur"
          value={value}
          onChange={(e) => setValue(e.target.value)}
          sx={{ minWidth: 150 }}
        >
          {selected.values.map((v) => (
            <MenuItem key={v} value={v}>
              {v}
            </MenuItem>
          ))}
        </TextField>
        <Button
          variant="contained"
          color="secondary"
          startIcon={run.isPending ? <CircularProgress size={16} color="inherit" /> : <RefreshCw size={16} />}
          onClick={() => run.mutate()}
          disabled={run.isPending}
        >
          {t("replay_run")}
        </Button>
      </Stack>

      {run.data && (
        <Box>
          <Stack direction="row" spacing={1} sx={{ mb: 2 }} alignItems="center" flexWrap="wrap" useFlexGap>
            <Typography variant="body2" sx={{ fontWeight: 600 }}>
              {t("replay_changed")}:
            </Typography>
            {run.data.changed_fields.length === 0 ? (
              <Chip size="small" label="—" />
            ) : (
              run.data.changed_fields.map((f) => <Chip key={f} size="small" color="warning" label={f} />)
            )}
          </Stack>
          <Grid container spacing={2}>
            <Grid item xs={12} md={6}>
              <Typography variant="subtitle2" color="text.secondary" gutterBottom>
                {t("before")}
              </Typography>
              <DiagnosticReport data={run.data.before} />
            </Grid>
            <Grid item xs={12} md={6}>
              <Typography variant="subtitle2" color="text.secondary" gutterBottom>
                {t("after")}
              </Typography>
              <DiagnosticReport data={run.data.after} highlight={run.data.changed_fields} />
            </Grid>
          </Grid>
        </Box>
      )}
    </Paper>
  );
}
