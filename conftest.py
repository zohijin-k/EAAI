import os
import sys
import pytest


@pytest.fixture(autouse=True)
def disable_private_trade_keys(monkeypatch):
    # 로컬 .env 파일이 있는 경우에도 테스트는 외부 무역 API를 요청하지 않는다.
    for name in ("KCS_API_KEY", "COMTRADE_API_KEY", "KOTRA_API_KEY", "KOTRA_PRODUCT_DB_API_KEY"):
        monkeypatch.setenv(name, "")


# 프로젝트 루트를 import 경로에 추가해 어떤 pytest import 모드에서도
# main / services / agents 모듈을 불러올 수 있게 한다.
sys.path.insert(0, os.path.dirname(__file__))
