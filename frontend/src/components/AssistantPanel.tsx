import {
  Alert,
  Avatar,
  Box,
  Chip,
  CircularProgress,
  Divider,
  IconButton,
  Paper,
  Stack,
  TextField,
  Tooltip,
  Typography,
} from "@mui/material";
import { alpha } from "@mui/material/styles";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AnimatePresence, motion } from "framer-motion";
import {
  Bot,
  CheckCircle2,
  FileUp,
  Send,
  Sparkles,
  TrendingDown,
  TrendingUp,
  User,
} from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import {
  getAssistantHistory,
  sendAssistantDocument,
  sendAssistantMessage,
} from "../api/client";
import type { AssistantHistoryMessage, AssistantResponse } from "../types/models";

interface ChatMessage {
  role: "user" | "assistant";
  content: string;
  meta?: Record<string, unknown>;
  pending?: boolean;
}

function MetaBadges({ meta }: { meta: Record<string, unknown> }) {
  const { t } = useTranslation();
  const applied = (meta.applied_updates as { fact: string; value: unknown }[]) || [];
  const logged = (meta.logged_actions as string[]) || [];
  const provider = meta.provider as string | undefined;
  const summaryAfter = meta.summary_after as { overall?: number } | undefined;
  const summaryBefore = meta.summary_before as { overall?: number } | undefined;
  const delta =
    summaryAfter?.overall != null && summaryBefore?.overall != null
      ? Math.round(summaryAfter.overall - summaryBefore.overall)
      : null;

  if (!applied.length && !logged.length && !provider) return null;
  return (
    <Stack spacing={0.75} sx={{ mt: 1 }}>
      {applied.length > 0 && (
        <Stack direction="row" spacing={0.5} flexWrap="wrap" useFlexGap alignItems="center">
          <CheckCircle2 size={13} style={{ color: "var(--mui-palette-success-main)" }} />
          <Typography variant="caption" sx={{ fontWeight: 600 }}>
            {t("assistant_saved")}:
          </Typography>
          {applied.map((u, i) => (
            <Chip
              key={i}
              size="small"
              color="success"
              variant="outlined"
              label={`${u.fact} = ${String(u.value)}`}
              sx={{ height: 20 }}
            />
          ))}
        </Stack>
      )}
      {logged.map((a, i) => (
        <Typography key={i} variant="caption" color="text.secondary">
          • {a}
        </Typography>
      ))}
      <Stack direction="row" spacing={0.5} alignItems="center" flexWrap="wrap" useFlexGap>
        {delta != null && delta !== 0 && (
          <Chip
            size="small"
            color={delta > 0 ? "success" : "error"}
            icon={delta > 0 ? <TrendingUp size={12} /> : <TrendingDown size={12} />}
            label={`${t("score")} ${delta > 0 ? "+" : ""}${delta}`}
            sx={{ height: 20 }}
          />
        )}
        {provider && (
          <Tooltip title={t("assistant_provider_hint")}>
            <Chip
              size="small"
              variant="outlined"
              icon={<Sparkles size={11} />}
              label={provider}
              sx={{ height: 20, textTransform: "capitalize" }}
            />
          </Tooltip>
        )}
      </Stack>
    </Stack>
  );
}

function Bubble({ msg }: { msg: ChatMessage }) {
  const isUser = msg.role === "user";
  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.22 }}
      style={{ display: "flex", justifyContent: isUser ? "flex-end" : "flex-start" }}
    >
      <Stack
        direction={isUser ? "row-reverse" : "row"}
        spacing={1}
        alignItems="flex-start"
        sx={{ maxWidth: "88%" }}
      >
        <Avatar
          sx={{
            width: 30,
            height: 30,
            bgcolor: isUser ? "primary.main" : "secondary.main",
          }}
        >
          {isUser ? <User size={16} /> : <Bot size={16} />}
        </Avatar>
        <Paper
          elevation={0}
          sx={{
            p: 1.5,
            borderRadius: 2.5,
            border: "1px solid",
            borderColor: "divider",
            bgcolor: (th) =>
              isUser ? alpha(th.palette.primary.main, 0.08) : th.palette.background.paper,
          }}
        >
          <Typography variant="body2" sx={{ whiteSpace: "pre-wrap" }}>
            {msg.pending ? <CircularProgress size={14} /> : msg.content}
          </Typography>
          {!isUser && msg.meta && <MetaBadges meta={msg.meta} />}
        </Paper>
      </Stack>
    </motion.div>
  );
}

export default function AssistantPanel({ projectId }: { projectId: string }) {
  const { t } = useTranslation();
  const qc = useQueryClient();
  const [input, setInput] = useState("");
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const fileRef = useRef<HTMLInputElement>(null);
  const endRef = useRef<HTMLDivElement>(null);

  const { data: history } = useQuery({
    queryKey: ["assistant-history", projectId],
    queryFn: () => getAssistantHistory(projectId),
  });

  useEffect(() => {
    if (history) {
      setMessages(
        history.map((m: AssistantHistoryMessage) => ({
          role: m.role,
          content: m.content,
          meta: m.meta,
        }))
      );
    }
  }, [history]);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const onResponse = (res: AssistantResponse) => {
    setMessages((prev) => {
      const next = [...prev];
      // replace trailing pending bubble
      const pendingIdx = next.findIndex((m) => m.pending);
      const assistantMsg: ChatMessage = {
        role: "assistant",
        content: res.reply,
        meta: {
          applied_updates: res.applied_updates,
          logged_actions: res.logged_actions,
          provider: res.provider,
          summary_after: { overall: res.summary.overall },
          summary_before: {
            overall: res.summary.overall - (res.summary.overall_delta ?? 0),
          },
        },
      };
      if (pendingIdx >= 0) next[pendingIdx] = assistantMsg;
      else next.push(assistantMsg);
      return next;
    });
    if (res.updated) {
      qc.invalidateQueries({ queryKey: ["diagnostic"] });
      qc.invalidateQueries({ queryKey: ["roadmap"] });
      qc.invalidateQueries({ queryKey: ["documents", projectId] });
    }
    qc.invalidateQueries({ queryKey: ["assistant-history", projectId] });
  };

  const msgMut = useMutation({
    mutationFn: (m: string) => sendAssistantMessage(projectId, m),
    onSuccess: onResponse,
  });
  const docMut = useMutation({
    mutationFn: (f: File) => sendAssistantDocument(projectId, f),
    onSuccess: onResponse,
  });

  const busy = msgMut.isPending || docMut.isPending;

  const submit = () => {
    const text = input.trim();
    if (!text || busy) return;
    setMessages((prev) => [
      ...prev,
      { role: "user", content: text },
      { role: "assistant", content: "", pending: true },
    ]);
    setInput("");
    msgMut.mutate(text);
  };

  return (
    <Paper sx={{ p: { xs: 2, md: 2.5 } }}>
      <Stack direction="row" spacing={1} alignItems="center" sx={{ mb: 0.5, color: "secondary.main" }}>
        <Bot size={19} />
        <Typography variant="overline" sx={{ color: "inherit" }}>
          {t("assistant_title")}
        </Typography>
      </Stack>
      <Typography variant="body2" color="text.secondary" gutterBottom>
        {t("assistant_desc")}
      </Typography>

      <Box
        sx={{
          mt: 1.5,
          maxHeight: 420,
          overflowY: "auto",
          px: 0.5,
          py: 1,
        }}
      >
        {messages.length === 0 ? (
          <Alert severity="info" icon={<Sparkles size={18} />}>
            {t("assistant_empty")}
          </Alert>
        ) : (
          <Stack spacing={1.5}>
            <AnimatePresence initial={false}>
              {messages.map((m, i) => (
                <Bubble key={i} msg={m} />
              ))}
            </AnimatePresence>
            <div ref={endRef} />
          </Stack>
        )}
      </Box>

      <Divider sx={{ my: 1.5 }} />

      <Stack direction="row" spacing={1} alignItems="flex-end">
        <input
          ref={fileRef}
          type="file"
          hidden
          accept=".pdf,.txt,.md,.csv,.json"
          onChange={(e) => {
            const f = e.target.files?.[0];
            if (f) {
              setMessages((prev) => [
                ...prev,
                { role: "user", content: `📎 ${f.name}` },
                { role: "assistant", content: "", pending: true },
              ]);
              docMut.mutate(f);
            }
            e.target.value = "";
          }}
        />
        <Tooltip title={t("assistant_attach")}>
          <span>
            <IconButton color="secondary" onClick={() => fileRef.current?.click()} disabled={busy}>
              <FileUp size={18} />
            </IconButton>
          </span>
        </Tooltip>
        <TextField
          fullWidth
          size="small"
          multiline
          maxRows={4}
          placeholder={t("assistant_placeholder")}
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey) {
              e.preventDefault();
              submit();
            }
          }}
          disabled={busy}
        />
        <Tooltip title={t("assistant_send")}>
          <span>
            <IconButton color="primary" onClick={submit} disabled={busy || !input.trim()}>
              {busy ? <CircularProgress size={18} /> : <Send size={18} />}
            </IconButton>
          </span>
        </Tooltip>
      </Stack>
    </Paper>
  );
}
