import sys, pathlib
sys.path.append(str(pathlib.Path(__file__).resolve().parent))
import pandas as pd
from langchain_core.tools import tool
from langchain.agents import create_agent
from common import get_chat, DATA

#llm = get_chat(provider="openai")
llm = get_chat(provider="gemini")

# 데이터는 모듈 로드 시 1회만 읽는다 (도구 호출마다 read_csv 하면 느려진다)
orders = pd.read_csv(DATA / "orders.csv")
inventory = pd.read_csv(DATA / "inventory.csv")
orders["order_date"] = pd.to_datetime(orders["order_date"])
orders["month"] = orders["order_date"].dt.strftime("%Y-%m")

@tool
def get_order_status(customer_id: str) -> str:
    """고객 ID의 가장 최근 주문 1건의 상태를 조회한다."""
    df = orders[orders["customer_id"] == customer_id]

    if df.empty:
        # 예외를 던지지 않고, 모델이 읽고 폴백할 수 있는 명확한 문자열을 반환
        return f"[조회실패] {customer_id} 고객의 주문 내역이 없습니다. 고객ID를 다시 확인해 주세요."
    # 정상 경로: 가장 최근 주문 1건을 반환한다 (return 누락 시 None이 반환되어 '없음'으로 오인된다)
    latest = df.sort_values("order_date").iloc[-1]
    return (
        f"{customer_id} 고객의 가장 최근 주문: "
        f"주문번호 {latest['order_id']}, {latest['product_name']}, "
        f"주문일 {latest['order_date'].date()}, 상태: {latest['status']}"
    )


@tool
def get_stock(product_id: str) -> str:
    """product_id의 현재 재고 수량을 조회한다."""
    try:
        df = inventory[inventory["product_id"] == product_id]
        if df.empty:
            return f"[조회실패] {product_id} 의 재고 정보가 없습니다."
        
    except Exception as e:
        # 도구 내부 예외도 밖으로 던지지 않고 문자열로 → 루프가 죽지 않는다
        return f"[도구오류] 재고 조회 중 문제가 발생했습니다: {e}"

# 에이전트에게 쥐여 줄 도구 목록. LLM은 각 docstring을 보고 무엇을 쓸지 라우팅한다.
SYSTEM = (
    "너는 우리쇼핑몰의 운영 비서다. 도구를 사용해 답하라.\n"
    "도구 결과가 '[조회실패]' 또는 '[도구오류]'로 시작하면, 그 사실을 사용자에게\n"
    "솔직히 알리고 멈추지 말고 대체 안내를 하라. 예: 올바른 입력 형식 안내,\n"
    "다른 식별 정보 요청, 고객센터(1588-0000) 연결 안내. 답은 한국어로 한다."
)

TOOLS = [get_order_status, get_stock]
agent = create_agent(llm, tools=TOOLS, system_prompt=SYSTEM)


questions = [
    "C0001 고객의 최근 주문 상태를 알려줘.",   # 정상 (존재하는 고객)
    "C9999 고객의 최근 주문 상태를 알려줘.",   # 폴백 (없는 고객)
]

import time
for q in questions:
    print(f"\n👉 질문: {q}")
    
    # 에이전트 실행 및 스트리밍
    for step in agent.stream({"messages": [{"role": "user", "content": q}]}, stream_mode="values"):
        # 가장 마지막(최신) 메시지만 한 줄씩 출력
        step["messages"][-1].pretty_print()
        
    # API 쿼터 제한(429 에러) 예방을 위한 최소한의 대기 시간
    time.sleep(2)