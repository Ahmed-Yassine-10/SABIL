import {
  Box,
  Button,
  Checkbox,
  FormControlLabel,
  Stack,
  TextField,
  ToggleButton,
  ToggleButtonGroup,
  Typography,
} from "@mui/material";
import { alpha } from "@mui/material/styles";
import { Check, ChevronRight, X } from "lucide-react";
import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import type { NextQuestion } from "../types/models";

interface Props {
  question: NextQuestion;
  onSubmit: (value: unknown) => void;
  submitting?: boolean;
}

export default function QuestionRenderer({ question, onSubmit, submitting }: Props) {
  const { t } = useTranslation();
  const [value, setValue] = useState<unknown>("");
  const [picked, setPicked] = useState<string | null>(null);

  useEffect(() => {
    setValue(question.type === "multi_choice" ? [] : "");
    setPicked(null);
  }, [question.id, question.type]);

  // auto-advance for single-tap question types
  const pick = (v: unknown, key: string) => {
    setPicked(key);
    setTimeout(() => onSubmit(v), 160);
  };

  const manualCanSubmit =
    question.type === "multi_choice"
      ? Array.isArray(value) && value.length > 0
      : value !== "" && value !== null && value !== undefined;

  return (
    <Box>
      <Typography variant="h6" sx={{ fontWeight: 700, mb: question.help ? 0.5 : 2 }}>
        {question.text}
      </Typography>
      {question.help && (
        <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
          {question.help}
        </Typography>
      )}

      {/* bool */}
      {question.type === "bool" && (
        <Stack direction="row" spacing={1.5}>
          {[
            { v: true, label: t("yes"), icon: <Check size={18} /> },
            { v: false, label: t("no"), icon: <X size={18} /> },
          ].map((o) => (
            <Button
              key={String(o.v)}
              fullWidth
              size="large"
              variant={picked === String(o.v) ? "contained" : "outlined"}
              startIcon={o.icon}
              disabled={submitting}
              onClick={() => pick(o.v, String(o.v))}
              sx={{ py: 1.5 }}
            >
              {o.label}
            </Button>
          ))}
        </Stack>
      )}

      {/* single choice — selectable cards, auto-advance */}
      {question.type === "single_choice" && (
        <Stack spacing={1}>
          {question.options.map((o) => {
            const sel = picked === o.value;
            return (
              <Box
                key={o.value}
                role="button"
                tabIndex={0}
                onClick={() => !submitting && pick(o.value, o.value)}
                onKeyDown={(e) => e.key === "Enter" && !submitting && pick(o.value, o.value)}
                sx={{
                  cursor: "pointer",
                  px: 2,
                  py: 1.5,
                  borderRadius: 2,
                  border: (th) => `1.5px solid ${sel ? th.palette.primary.main : th.palette.divider}`,
                  bgcolor: (th) => (sel ? alpha(th.palette.primary.main, 0.08) : "transparent"),
                  transition: "all .15s ease",
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "space-between",
                  "&:hover": { borderColor: "primary.main", bgcolor: (th) => alpha(th.palette.primary.main, 0.05) },
                }}
              >
                <Typography variant="body1" sx={{ fontWeight: 500 }}>
                  {o.label}
                </Typography>
                {sel && <Check size={18} />}
              </Box>
            );
          })}
        </Stack>
      )}

      {/* multi choice */}
      {question.type === "multi_choice" && (
        <Stack spacing={0.5}>
          {question.options.map((o) => {
            const arr = (value as string[]) || [];
            const checked = arr.includes(o.value);
            return (
              <FormControlLabel
                key={o.value}
                control={
                  <Checkbox
                    checked={checked}
                    onChange={() =>
                      setValue(checked ? arr.filter((x) => x !== o.value) : [...arr, o.value])
                    }
                  />
                }
                label={o.label}
              />
            );
          })}
        </Stack>
      )}

      {/* number */}
      {question.type === "number" && (
        <TextField
          type="number"
          value={value}
          onChange={(e) => setValue(e.target.value === "" ? "" : Number(e.target.value))}
          inputProps={{ min: 0, inputMode: "numeric" }}
          sx={{ width: 220 }}
          autoFocus
        />
      )}

      {/* text */}
      {question.type === "text" && (
        <TextField
          multiline
          minRows={3}
          fullWidth
          value={value}
          onChange={(e) => setValue(e.target.value)}
          autoFocus
        />
      )}

      {/* Next button only for types without auto-advance */}
      {(question.type === "multi_choice" || question.type === "number" || question.type === "text") && (
        <Button
          variant="contained"
          endIcon={<ChevronRight size={18} />}
          disabled={!manualCanSubmit || submitting}
          onClick={() => onSubmit(value)}
          sx={{ mt: 3 }}
        >
          {t("next")}
        </Button>
      )}
    </Box>
  );
}
