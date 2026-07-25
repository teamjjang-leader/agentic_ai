# -*- coding: utf-8 -*-
# ch30_final.py 의 통합 CS 에이전트(answer 함수)를 Flask 웹 API로 감싼 앱 정의.
# 실행은 ch30_fastapi.py 에서 담당한다. (ch30_final.py 는 수정하지 않고 import 로 재사용)

import sys, pathlib
sys.path.append(str(pathlib.Path(__file__).resolve().parent))  # code8_orchestration/ 을 import 경로에

from flask import Flask, request, jsonify, Response

# ch30_final.py 의 자산 재사용 (에이전트 진입점 answer, 로거)
from ch30_final import answer, logger

# ---------------------------------------------------------------
# 간단한 채팅 UI (브라우저에서 바로 사용)
# ---------------------------------------------------------------
INDEX_HTML = """<!doctype html>
<html lang="ko">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>통합 CS 상담원 (ch30)</title>
  <style>
    body { font-family: -apple-system, "Segoe UI", sans-serif; max-width: 720px;
           margin: 0 auto; padding: 24px; background: #f6f7f9; }
    h1 { font-size: 20px; }
    #chat { background: #fff; border: 1px solid #e2e5ea; border-radius: 12px;
            padding: 16px; height: 480px; overflow-y: auto; }
    .msg { margin: 10px 0; display: flex; }
    .msg.user { justify-content: flex-end; }
    .bubble { padding: 10px 14px; border-radius: 14px; max-width: 78%;
              white-space: pre-wrap; line-height: 1.5; }
    .user .bubble { background: #2f6feb; color: #fff; }
    .bot .bubble { background: #eef1f5; color: #1a1a1a; }
    form { display: flex; gap: 8px; margin-top: 12px; }
    input { flex: 1; padding: 12px; border: 1px solid #cfd4dc;
            border-radius: 10px; font-size: 15px; }
    button { padding: 12px 18px; border: 0; border-radius: 10px;
             background: #2f6feb; color: #fff; font-size: 15px; cursor: pointer; }
    button:disabled { opacity: .5; cursor: default; }
  </style>
</head>
<body>
  <h1>🛒 우리쇼핑몰 통합 CS 상담원</h1>
  <div id="chat"></div>
  <form id="f">
    <input id="q" autocomplete="off" placeholder="예) 환불 절차 알려줘 / 내 주문 O000050은?" autofocus>
    <button id="send" type="submit">전송</button>
    <button id="demo" type="button">데모 실행 (3턴)</button>
  </form>

  <script>
    // thread_id: 브라우저 세션 동안 같은 대화로 묶어 맥락(메모리)을 유지
    const threadId = "web-" + Math.random().toString(36).slice(2, 10);
    const chat = document.getElementById("chat");
    const form = document.getElementById("f");
    const input = document.getElementById("q");
    const sendBtn = document.getElementById("send");
    const demoBtn = document.getElementById("demo");

    function addMsg(text, who) {
      const row = document.createElement("div");
      row.className = "msg " + who;
      const b = document.createElement("div");
      b.className = "bubble";
      b.textContent = text;
      row.appendChild(b);
      chat.appendChild(row);
      chat.scrollTop = chat.scrollHeight;
      return b;
    }

    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      const q = input.value.trim();
      if (!q) return;
      addMsg(q, "user");
      input.value = "";
      sendBtn.disabled = true;
      const botBubble = addMsg("답변 생성 중…", "bot");
      try {
        const res = await fetch("/api/chat", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ message: q, thread_id: threadId }),
        });
        const data = await res.json();
        botBubble.textContent = data.reply || ("[오류] " + (data.error || "알 수 없는 오류"));
      } catch (err) {
        botBubble.textContent = "[네트워크 오류] " + err;
      } finally {
        sendBtn.disabled = false;
        input.focus();
      }
    });

    // ch30_final.py main()의 3턴 데모 시나리오를 그대로 재현한다.
    demoBtn.addEventListener("click", async () => {
      demoBtn.disabled = true;
      sendBtn.disabled = true;
      const demoThreadId = "demo-" + Math.random().toString(36).slice(2, 10);
      addMsg("[데모 시작] user-1001 시나리오(환불 절차 → 주문 조회 → 정책 재질문)", "bot");
      try {
        const res = await fetch("/api/demo", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ thread_id: demoThreadId }),
        });
        const data = await res.json();
        if (data.error) {
          addMsg("[오류] " + data.error, "bot");
        } else {
          for (const turn of data.turns) {
            addMsg(`[턴 ${turn.index}] 고객: ${turn.question}`, "user");
            addMsg(turn.answer, "bot");
          }
        }
      } catch (err) {
        addMsg("[네트워크 오류] " + err, "bot");
      } finally {
        demoBtn.disabled = false;
        sendBtn.disabled = false;
      }
    });
  </script>
</body>
</html>
"""


def create_app() -> Flask:
    """Flask 앱을 생성하고 라우트를 등록해 반환한다."""
    app = Flask(__name__)

    @app.get("/")
    def index():
        """채팅 화면을 반환한다."""
        return Response(INDEX_HTML, mimetype="text/html")

    @app.post("/api/chat")
    def chat():
        """웹에서 온 질문을 에이전트에 전달하고 답변을 JSON으로 돌려준다."""
        data = request.get_json(silent=True) or {}
        message = (data.get("message") or "").strip()
        thread_id = (data.get("thread_id") or "web-demo").strip()

        if not message:
            return jsonify({"error": "message 가 비어 있습니다."}), 400

        try:
            logger.info(f"[web] thread={thread_id} q={message}")
            reply = answer(message, thread_id=thread_id)  # ch30_final.py 의 진입점 재사용
            return jsonify({"reply": reply, "thread_id": thread_id})
        except Exception as e:
            logger.exception("에이전트 처리 중 오류")
            return jsonify({"error": str(e)}), 500

    @app.post("/api/demo")
    def demo():
        """ch30_final.py main()의 3턴 시나리오를 answer()로 그대로 재현해 결과를 돌려준다."""
        data = request.get_json(silent=True) or {}
        thread_id = (data.get("thread_id") or "demo").strip()

        # ch30_final.py main()과 동일한 데모 질문 (RAG → 도구 → 메모리 확인)
        turns = [
            "환불 절차 알려줘",
            "내 주문 O000050은?",
            "아까 그 정책 다시 알려줘",
        ]
        try:
            results = []
            for i, q in enumerate(turns, 1):
                logger.info(f"[demo] thread={thread_id} 턴{i} q={q}")
                results.append({"index": i, "question": q, "answer": answer(q, thread_id=thread_id)})
            return jsonify({"thread_id": thread_id, "turns": results})
        except Exception as e:
            logger.exception("데모 실행 중 오류")
            return jsonify({"error": str(e)}), 500

    return app
