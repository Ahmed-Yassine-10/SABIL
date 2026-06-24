import axios from "axios";
import i18n from "../i18n";
import type {
  AnswerAck,
  AssistantHistoryMessage,
  AssistantResponse,
  DiagnosticResult,
  NextQuestion,
  ProjectDocument,
  ProjectOut,
  ReplayResponse,
  Roadmap,
} from "../types/models";

const api = axios.create({ baseURL: "/api" });

// attach the active locale to every request
api.interceptors.request.use((config) => {
  config.params = { ...(config.params || {}), locale: i18n.language === "ar" ? "ar" : "fr" };
  return config;
});

export async function listProjects(): Promise<ProjectOut[]> {
  return (await api.get("/projects")).data;
}

export async function createProject(name: string, locale: string): Promise<ProjectOut> {
  return (await api.post("/projects", { name, locale })).data;
}

export async function startSession(projectId: string): Promise<{ id: string; resumed_answers: number }> {
  return (await api.post(`/projects/${projectId}/sessions`)).data;
}

export async function nextQuestion(sessionId: string): Promise<NextQuestion | null> {
  return (await api.get(`/sessions/${sessionId}/next-question`)).data;
}

export async function submitAnswer(
  sessionId: string,
  questionId: string,
  value: unknown
): Promise<AnswerAck> {
  return (await api.post(`/sessions/${sessionId}/answers`, { question_id: questionId, value })).data;
}

export async function diagnose(sessionId: string): Promise<DiagnosticResult> {
  return (await api.post(`/sessions/${sessionId}/diagnose`)).data;
}

export async function getDiagnostic(sessionId: string): Promise<DiagnosticResult> {
  return (await api.get(`/sessions/${sessionId}/diagnostic`)).data;
}

export async function replayChange(
  sessionId: string,
  questionId: string,
  newValue: unknown
): Promise<ReplayResponse> {
  return (
    await api.post(`/demo/replay_change`, {
      session_id: sessionId,
      question_id: questionId,
      new_value: newValue,
    })
  ).data;
}

// --- Feature 3 ---

export async function getRoadmap(sessionId: string, withLlm = true): Promise<Roadmap> {
  return (await api.get(`/sessions/${sessionId}/roadmap`, { params: { with_llm: withLlm } })).data;
}

export async function uploadDocument(
  projectId: string,
  file: File
): Promise<ProjectDocument> {
  const form = new FormData();
  form.append("file", file);
  return (
    await api.post(`/projects/${projectId}/documents`, form, {
      headers: { "Content-Type": "multipart/form-data" },
    })
  ).data;
}

export async function listDocuments(projectId: string): Promise<ProjectDocument[]> {
  return (await api.get(`/projects/${projectId}/documents`)).data;
}

// --- Feature 4: assistant ---

export async function sendAssistantMessage(
  projectId: string,
  message: string
): Promise<AssistantResponse> {
  return (await api.post(`/projects/${projectId}/assistant/message`, { message })).data;
}

export async function sendAssistantDocument(
  projectId: string,
  file: File
): Promise<AssistantResponse> {
  const form = new FormData();
  form.append("file", file);
  return (
    await api.post(`/projects/${projectId}/assistant/document`, form, {
      headers: { "Content-Type": "multipart/form-data" },
    })
  ).data;
}

export async function getAssistantHistory(
  projectId: string
): Promise<AssistantHistoryMessage[]> {
  return (await api.get(`/projects/${projectId}/assistant/history`)).data;
}
