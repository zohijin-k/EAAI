import type {
  AnalyzeExportRequest,
  AnalyzeExportResponse,
  BackendHealthResponse,
  ReadinessResponse
} from "../types/export";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8001";
const ANALYZE_URL = `${API_BASE_URL}/api/analyze-export`;
const HEALTH_URL = `${API_BASE_URL}/api/health`;
const READY_URL = `${API_BASE_URL}/api/ready`;

const REQUEST_TIMEOUT_MS = Number(import.meta.env.VITE_REQUEST_TIMEOUT_MS) || 60000;

const GENERIC_ERROR =
  "분석 중 오류가 발생했습니다. 잠시 후 다시 시도해 주세요.";
const WAKING_MESSAGE =
  "서버를 준비하고 있습니다. 잠시 후 다시 시도해 주세요.";

async function fetchWithTimeout(url: string, init: RequestInit, timeoutMs: number): Promise<Response> {
  const controller = new AbortController();
  const abort = () => controller.abort();
  if (init.signal?.aborted) abort();
  init.signal?.addEventListener("abort", abort);
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    return await fetch(url, { ...init, signal: controller.signal });
  } finally {
    init.signal?.removeEventListener("abort", abort);
    clearTimeout(timer);
  }
}

export async function analyzeExport(
  payload: AnalyzeExportRequest, signal?: AbortSignal
): Promise<AnalyzeExportResponse> {
  let response: Response;
  try {
    response = await fetchWithTimeout(
      ANALYZE_URL,
      {
        method: "POST", signal,
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          ...payload,
          target_country: payload.target_country.trim() || null
        })
      },
      REQUEST_TIMEOUT_MS
    );
  } catch (networkError) {
    // 타임아웃(Abort) 또는 네트워크 오류 = 서버 준비 중/연결 불가 (원문 노출 안 함)
    if (networkError instanceof DOMException && networkError.name === "AbortError") {
      throw new Error(WAKING_MESSAGE);
    }
    throw new Error(WAKING_MESSAGE);
  }

  if (!response.ok) {
    throw new Error(await friendlyError(response));
  }

  return response.json();
}

export async function checkBackendHealth(): Promise<BackendHealthResponse> {
  const response = await fetchWithTimeout(HEALTH_URL, { method: "GET" }, 5000);
  if (!response.ok) {
    throw new Error("백엔드 상태를 확인할 수 없습니다.");
  }
  return response.json();
}

export async function checkReadiness(): Promise<ReadinessResponse> {
  const response = await fetchWithTimeout(READY_URL, { method: "GET" }, 5000);
  if (!response.ok) {
    throw new Error("서비스 준비 상태를 확인할 수 없습니다.");
  }
  return response.json();
}

async function friendlyError(response: Response): Promise<string> {
  // 상태코드별 사용자 친화 메시지 (원문 예외/스택/경로 노출 금지)
  if (response.status === 429) {
    return "요청이 많습니다. 잠시 후 다시 시도해 주세요.";
  }
  if (response.status === 503) {
    return WAKING_MESSAGE;
  }
  // 백엔드가 내려주는 안전한 message 만 사용 (없으면 일반 메시지)
  try {
    const body = await response.json();
    if (typeof body?.message === "string" && body.message) {
      return body.message;
    }
    if (typeof body?.detail === "string" && body.detail) {
      return body.detail;
    }
    if (typeof body?.detail?.message === "string") {
      return body.detail.message;
    }
  } catch {
    return GENERIC_ERROR;
  }
  return GENERIC_ERROR;
}
