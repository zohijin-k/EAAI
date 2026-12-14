// 화면에서 '실제 데이터'와 '예시·템플릿'을 섞어 보이지 않게 하는 표시 문구.
// 예전에는 AI_MODE=mock(결정적 템플릿)이어도 "AI Generated" 로 적혀 LLM 이 쓴 문장처럼 읽혔다.
import type { Provenance } from "../types/export";

export function aiTextLabel(prov?: Pick<Provenance, "ai_mode" | "ai_generated_fields"> | null): string {
  if (prov?.ai_generated_fields && prov.ai_generated_fields.length > 0) {
    return "AI 문장: LLM 생성(근거 검사 후)";
  }
  if (prov?.ai_mode === "real") {
    return "AI 문장: 결정적 템플릿(LLM 응답 미사용)";
  }
  return "AI 문장: 결정적 템플릿(AI_MODE=mock, LLM 미호출)";
}

export function ksureDataLabel(status?: string | null): string {
  if (status === "live") return "K-SURE 실데이터";
  if (status === "cached") return "K-SURE 실데이터(최근 캐시)";
  if (status === "warming") return "K-SURE 준비 중";
  return "K-SURE 예시 데이터";
}
