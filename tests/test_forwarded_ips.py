"""프록시 뒤 per-IP 요청 제한과 uvicorn FORWARDED_ALLOW_IPS 의 관계를 고정한다.

`main._rate_limited` 는 `request.client.host` 를 기준으로 센다. 프록시(Render 등) 뒤에서는 이 값이
프록시 주소가 되므로, uvicorn 의 ProxyHeadersMiddleware 가 X-Forwarded-For 를 믿어 실제 클라이언트
주소로 바꿔 줄 때만 사용자별 제한이 된다. uvicorn 은 `--forwarded-allow-ips` 또는 환경변수
`FORWARDED_ALLOW_IPS`(기본 127.0.0.1)에 든 주소에서 온 요청의 헤더만 믿는다.

TestClient 의 접속 주소는 "testclient" 이므로, 여기서는 그 값을 "프록시 주소"로 본다.
외부 네트워크 호출은 없다(PUBLIC_DATA_MODE=mock).
"""

import pytest
from fastapi.testclient import TestClient
from uvicorn.middleware.proxy_headers import ProxyHeadersMiddleware

import main
from services.adapters import ksure_adapter as ka

SAMPLE = {
    "region": "Jeonbuk", "industry": "food", "product": "kimchi",
    "company_size": "small", "export_experience": "none",
    "target_country": "United States",
}
USERS = ["203.0.113.1", "203.0.113.2", "203.0.113.3", "203.0.113.4"]


@pytest.fixture(autouse=True)
def _env(monkeypatch):
    monkeypatch.setenv("PUBLIC_DATA_MODE", "mock")
    monkeypatch.setenv("AI_MODE", "mock")
    monkeypatch.setenv("ENABLE_STARTUP_WARMUP", "false")
    monkeypatch.setenv("RATE_LIMIT_PER_MINUTE", "3")
    ka.reset_caches()
    main._rate_state.clear()
    yield
    ka.reset_caches()
    main._rate_state.clear()


def _statuses(trusted_hosts, forwarded_values):
    client = TestClient(ProxyHeadersMiddleware(main.app, trusted_hosts=trusted_hosts))
    return [
        client.post("/api/analyze-export", json=SAMPLE,
                    headers={"X-Forwarded-For": value}).status_code
        for value in forwarded_values
    ]


def test_untrusted_proxy_makes_all_users_share_one_bucket():
    # 프록시 주소가 신뢰 목록에 없으면 헤더를 무시 → 네 사용자가 프록시 주소 하나로 묶인다.
    assert _statuses("10.255.255.1", USERS) == [200, 200, 200, 429]
    assert set(main._rate_state) == {"testclient"}


def test_trusted_proxy_limits_per_real_client():
    assert _statuses("testclient", USERS) == [200, 200, 200, 200]
    assert set(main._rate_state) == set(USERS)


def test_trusting_only_the_proxy_ignores_spoofed_left_values():
    # 클라이언트가 왼쪽에 임의 값을 넣어도, 프록시가 붙인 오른쪽(실제 주소) 기준으로 센다.
    spoofed = ["198.51.100.%d, 203.0.113.9" % i for i in range(1, 6)]
    assert _statuses("testclient", spoofed) == [200, 200, 200, 429, 429]
    assert set(main._rate_state) == {"203.0.113.9"}


def test_trust_all_lets_a_client_evade_the_limit():
    # '*' 는 맨 왼쪽 값을 쓰므로 위조로 제한을 피할 수 있다 → 배포 설정에 '*' 를 쓰지 않는 근거.
    spoofed = ["198.51.100.%d, 203.0.113.9" % i for i in range(1, 6)]
    assert _statuses("*", spoofed) == [200] * 5
