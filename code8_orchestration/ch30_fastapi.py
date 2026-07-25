# -*- coding: utf-8 -*-
# 실행: python code8_orchestration/ch30_fastapi.py
# 접속: http://127.0.0.1:5000
#
# 앱 구동 전용 파일. Flask 앱 정의/라우트는 webapp.py 에 있고,
# 그 안에서 ch30_final.py 의 answer() 를 호출해 CS 에이전트를 재사용한다.

import sys, pathlib
sys.path.append(str(pathlib.Path(__file__).resolve().parent))  # code8_orchestration/ 을 import 경로에

from webapp import create_app

app = create_app()

if __name__ == "__main__":
    # 첫 요청 시 에이전트(PDF 인덱싱 포함)가 빌드되므로 초기 응답은 다소 느릴 수 있음
    print("웹 서버 시작 → http://127.0.0.1:5000")
    app.run(host="0.0.0.0", port=5000, debug=False)
