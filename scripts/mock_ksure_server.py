#!/usr/bin/env python3
"""K-SURE 위험지수 OpenAPI를 흉내 내는 로컬 모의 서버 (검증·측정 전용).

실제 K-SURE API 키 없이 타임아웃·호출 제한·장애·복구를 재현하기 위한 도구다.
여기서 나오는 데이터는 전부 **합성 데이터**이며 실제 위험지수와 무관하다.
표준 라이브러리만 사용한다.

단독 실행:
    python scripts/mock_ksure_server.py --port 8151 --mode ok --latency-ms 200

동작 모드(mode):
    ok          정상 JSON 응답 (resultCode "00")
    hang        응답을 보내지 않고 hang_seconds 동안 붙잡는다 (read timeout 유발)
    http500     HTTP 500
    http429     HTTP 429 + Retry-After 헤더
    http401     HTTP 401 + data.go.kr 형식의 키 오류 본문
    quota       HTTP 200 이지만 resultCode "22"(요청 한도 초과)
    malformed   HTTP 200 이지만 JSON 이 아닌 XML 오류 본문
    partial     정상 형식이지만 분석에 필요한 국가가 하나도 없는 데이터
    empty       정상 형식이지만 항목 0건

데이터·서버 동작 조정(MockKsureServer.set / 생성자 인자, 모드와 함께 쓴다):
    total_rows        데이터 총건수 (기본 1000, 1994 처럼 25의 배수가 아니어도 됨)
    required_positions  필수 4개국을 둘 국가 순번 (기본 9,17,21,29 / 뒤쪽 행에 두면 전체 조회 확인용)
    row_cap           한 요청에 돌려주는 최대 행 수 (서버의 numOfRows 제한 흉내)
    truncate_at       totalCount 는 그대로 두고 이 행까지만 내준다 (부분 응답)
    change_total_after  (n, rows): n 번째 호출 뒤 총건수를 rows 로 바꾼다 (조회 중 데이터 변경)
    hang_after        n 번 호출 뒤부터 응답을 붙잡는다 (중간 페이지 타임아웃)
    country_names     {"아랍에미리트 연합": "합성-다른표기"} 처럼 국가 표기를 바꾼다 (이름 불일치)
    drop_industries   {"미국": ["10"]} 처럼 국가별 업종 행을 뺀다 (업종 누락)
    result_code       정상 응답의 resultCode (기본 "00", 실제 K-SURE 는 "0" 을 돌려줬다)

실행 중 전환/조회(같은 포트):
    GET /__control?mode=http500&latency_ms=0   모드 변경
    GET /__stats                                누적 호출 수 조회
    GET /__reset                                호출 수 초기화
"""

import argparse
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, List
from urllib.parse import parse_qs, urlparse

API_PATH = "/B552696/ksight/riskindex"

# 분석에 쓰이는 4개국(ksure_adapter.COUNTRY_NAME_MAP 의 값)과 그 밖의 합성 국가.
REQUIRED_COUNTRIES = ["미국", "베트남", "아랍에미리트 연합", "일본"]  # 실제 응답의 표기
FILLER_COUNTRIES = ["합성국가%02d" % i for i in range(1, 37)]
INDUSTRIES = [
    ("10", "식료품 제조업"),
    ("13", "섬유제품 제조업"),
    ("20", "화학물질 및 화학제품 제조업"),
    ("26", "전자부품·컴퓨터·영상·음향 및 통신장비 제조업"),
    ("29", "기타 기계 및 장비 제조업"),
] + [("%02d" % code, "합성업종%02d" % code) for code in range(40, 60)]


def build_dataset(include_required: bool = True, total_rows: int = 1000,
                  required_positions=(9, 17, 21, 29), country_names: Dict[str, str] = None,
                  drop_industries: Dict[str, List[str]] = None) -> List[Dict[str, str]]:
    """결정적인(매번 같은) 합성 데이터셋. 기본 40개국 x 25업종 = 1000행.

    필수 4개국은 기본으로 10·18·22·30번째 국가(3·5·6·8번째 100행 페이지)에 흩어 놓는다.
    total_rows 를 늘리면 합성 국가를 더 붙이고, 마지막 국가는 잘라서 정확히 total_rows 행을 만든다.
    """
    needed = -(-total_rows // len(INDUSTRIES)) + 4
    fillers = ["합성국가%02d" % i for i in range(1, needed + 1)]
    countries = list(fillers)
    if include_required:
        for position, name in zip(required_positions, REQUIRED_COUNTRIES):
            countries.insert(position, (country_names or {}).get(name, name))
    drops = {(country_names or {}).get(k, k): set(v) for k, v in (drop_industries or {}).items()}
    rows = []
    for c_index, country in enumerate(countries):
        for i_index, (code, name) in enumerate(INDUSTRIES):
            if code in drops.get(country, ()):
                continue
            grade = (c_index * 7 + i_index * 3) % 5 + 1  # 1~5, 의미 없는 합성 값
            rows.append({
                "ctryCd": "S%03d" % c_index,
                "ctryNm": country,
                "biztypCd": code,
                "biztypNm": name,
                "riskIdx": "RI%d" % grade,
            })
    return rows[:total_rows]


class MockState:
    """모드·지연·호출 수를 담는 스레드 안전 상태."""

    def __init__(self, mode: str = "ok", latency_ms: int = 0, hang_seconds: float = 30.0,
                 retry_after: int = 7, **data: Any) -> None:
        self.lock = threading.Lock()
        self.mode = mode
        self.latency_ms = latency_ms
        self.hang_seconds = hang_seconds
        self.retry_after = retry_after
        self.api_calls = 0
        self.calls_by_mode: Dict[str, int] = {}
        self.requested_rows: List[int] = []
        self.configure(**data)

    DATA_KEYS = ("total_rows", "required_positions", "country_names", "drop_industries")

    def configure(self, total_rows: int = 1000, required_positions=(9, 17, 21, 29),
                  country_names: Dict[str, str] = None, drop_industries: Dict[str, List[str]] = None,
                  row_cap: int = None, truncate_at: int = None, change_total_after=None,
                  hang_after: int = None, result_code: str = "00") -> None:
        self.data = {"total_rows": total_rows, "required_positions": tuple(required_positions),
                     "country_names": country_names, "drop_industries": drop_industries}
        self.dataset = build_dataset(True, **self.data)
        self.partial_dataset = build_dataset(False, total_rows=total_rows)
        self.row_cap = row_cap
        self.truncate_at = truncate_at
        self.change_total_after = change_total_after
        self.hang_after = hang_after
        self.result_code = result_code

    def record(self, num_rows: int = 0) -> str:
        with self.lock:
            self.api_calls += 1
            self.requested_rows.append(num_rows)
            self.calls_by_mode[self.mode] = self.calls_by_mode.get(self.mode, 0) + 1
            if self.hang_after is not None and self.api_calls > self.hang_after:
                return "hang"
            return self.mode

    def after_call(self) -> None:
        with self.lock:
            change = self.change_total_after
            if change and self.api_calls == change[0]:
                self.data["total_rows"] = change[1]
                self.dataset = build_dataset(True, **self.data)
                self.change_total_after = None

    def stats(self) -> Dict[str, Any]:
        with self.lock:
            return {"mode": self.mode, "latency_ms": self.latency_ms,
                    "api_calls": self.api_calls, "calls_by_mode": dict(self.calls_by_mode)}

    def reset_counts(self) -> None:
        with self.lock:
            self.api_calls = 0
            self.calls_by_mode = {}
            self.requested_rows = []


def _ok_body(rows: List[Dict[str, str]], page: int, size: int, row_cap: int = None,
             truncate_at: int = None, result_code: str = "00") -> Dict[str, Any]:
    start = (page - 1) * size
    served = rows[:truncate_at] if truncate_at is not None else rows
    count = min(size, row_cap) if row_cap else size
    return {"response": {
        "header": {"resultCode": result_code, "resultMsg": "NORMAL SERVICE."},
        "body": {"items": {"item": served[start:start + count]},
                 "numOfRows": size, "pageNo": page, "totalCount": len(rows)},
    }}


def make_handler(state: MockState):
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *_args: Any) -> None:  # 조용히 (serviceKey 를 찍지 않는다)
            return

        def _send(self, status: int, body: bytes, content_type: str = "application/json",
                  extra: Dict[str, str] = None) -> None:
            try:
                self.send_response(status)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(body)))
                for key, value in (extra or {}).items():
                    self.send_header(key, value)
                self.end_headers()
                self.wfile.write(body)
            except (BrokenPipeError, ConnectionResetError):
                pass  # 클라이언트가 타임아웃으로 먼저 끊은 경우

        def _json(self, status: int, payload: Any, extra: Dict[str, str] = None) -> None:
            self._send(status, json.dumps(payload, ensure_ascii=False).encode("utf-8"), extra=extra)

        def do_GET(self) -> None:  # noqa: N802 - http.server 규약
            parsed = urlparse(self.path)
            query = parse_qs(parsed.query)
            if parsed.path == "/__stats":
                return self._json(200, state.stats())
            if parsed.path == "/__reset":
                state.reset_counts()
                return self._json(200, state.stats())
            if parsed.path == "/__control":
                with state.lock:
                    if "mode" in query:
                        state.mode = query["mode"][0]
                    if "latency_ms" in query:
                        state.latency_ms = int(query["latency_ms"][0])
                    if "hang_seconds" in query:
                        state.hang_seconds = float(query["hang_seconds"][0])
                return self._json(200, state.stats())
            if parsed.path != API_PATH:
                return self._json(404, {"error": "not_found"})

            page = int(query.get("pageNo", ["1"])[0])
            size = int(query.get("numOfRows", ["100"])[0])
            mode = state.record(size)
            if state.latency_ms:
                time.sleep(state.latency_ms / 1000.0)
            try:
                return self._answer(mode, page, size)
            finally:
                state.after_call()

        def _answer(self, mode: str, page: int, size: int) -> None:

            if mode == "hang":
                time.sleep(state.hang_seconds)
                return self._json(200, _ok_body(state.dataset, page, size))
            if mode == "http500":
                return self._json(500, {"error": "synthetic upstream failure"})
            if mode == "http429":
                return self._json(429, {"error": "synthetic rate limit"},
                                  extra={"Retry-After": str(state.retry_after)})
            if mode == "http401":
                return self._json(401, {"OpenAPI_ServiceResponse": {"cmmMsgHeader": {
                    "errMsg": "SERVICE_KEY_IS_NOT_REGISTERED_ERROR",
                    "returnAuthMsg": "서비스 접근거부", "returnReasonCode": "30"}}})
            if mode == "quota":
                return self._json(200, {"response": {"header": {
                    "resultCode": "22",
                    "resultMsg": "LIMITED_NUMBER_OF_SERVICE_REQUESTS_EXCEEDS_ERROR"}}})
            if mode == "malformed":
                xml = ("<OpenAPI_ServiceResponse><cmmMsgHeader><errMsg>SERVICE ERROR</errMsg>"
                       "</cmmMsgHeader></OpenAPI_ServiceResponse>").encode("utf-8")
                return self._send(200, xml, content_type="text/xml")
            if mode == "partial":
                return self._json(200, _ok_body(state.partial_dataset, page, size))
            if mode == "empty":
                return self._json(200, _ok_body([], page, size))
            return self._json(200, _ok_body(state.dataset, page, size, state.row_cap, state.truncate_at,
                                             state.result_code))

    return Handler


class _QuietServer(ThreadingHTTPServer):
    """클라이언트가 타임아웃으로 먼저 끊을 때 나는 ConnectionReset 트레이스백을 숨긴다."""

    def handle_error(self, request: Any, client_address: Any) -> None:
        import sys
        if isinstance(sys.exc_info()[1], (ConnectionResetError, BrokenPipeError)):
            return
        super().handle_error(request, client_address)


class MockKsureServer:
    """테스트·벤치마크에서 스레드로 띄우는 래퍼."""

    def __init__(self, port: int, **state_kwargs: Any) -> None:
        self.state = MockState(**state_kwargs)
        self.httpd = _QuietServer(("127.0.0.1", port), make_handler(self.state))
        self.httpd.daemon_threads = True
        self.port = self.httpd.server_address[1]
        self.url = "http://127.0.0.1:%d%s" % (self.port, API_PATH)
        self._thread = threading.Thread(target=self.httpd.serve_forever, name="mock-ksure", daemon=True)

    def start(self) -> "MockKsureServer":
        self._thread.start()
        return self

    def stop(self) -> None:
        self.httpd.shutdown()
        self.httpd.server_close()

    def set(self, mode: str = None, latency_ms: int = None, hang_seconds: float = None) -> None:
        with self.state.lock:
            if mode is not None:
                self.state.mode = mode
            if latency_ms is not None:
                self.state.latency_ms = latency_ms
            if hang_seconds is not None:
                self.state.hang_seconds = hang_seconds

    def configure(self, **data: Any) -> None:
        """데이터·서버 동작을 바꾼다. 넘기지 않은 항목은 기본값으로 돌아간다."""
        with self.state.lock:
            self.state.configure(**data)

    @property
    def calls(self) -> int:
        return self.state.stats()["api_calls"]

    @property
    def requested_rows(self) -> List[int]:
        with self.state.lock:
            return list(self.state.requested_rows)

    def reset_counts(self) -> None:
        self.state.reset_counts()


def main() -> int:
    parser = argparse.ArgumentParser(description="합성 K-SURE 모의 서버")
    parser.add_argument("--port", type=int, default=8151)
    parser.add_argument("--mode", default="ok")
    parser.add_argument("--latency-ms", type=int, default=0)
    parser.add_argument("--hang-seconds", type=float, default=30.0)
    args = parser.parse_args()
    server = MockKsureServer(args.port, mode=args.mode, latency_ms=args.latency_ms,
                             hang_seconds=args.hang_seconds)
    print("mock K-SURE (합성 데이터) listening on %s  mode=%s" % (server.url, args.mode), flush=True)
    try:
        server.httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.httpd.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
