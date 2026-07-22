import os
import sys

# 프로젝트 루트를 import 경로에 추가해 어떤 pytest import 모드에서도
# main / services / agents 모듈을 불러올 수 있게 한다.
sys.path.insert(0, os.path.dirname(__file__))
