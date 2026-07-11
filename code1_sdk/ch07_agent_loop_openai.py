import sys, pathlib
sys.path.append(str(pathlib.Path(__file__).resolve().parent))

import json
import pandas as pd

from common import get_openai_client, OPENAI_MODEL, DATA

client = get_openai_client()

inv = pd.read_csv(DATA / "inventory.csv")


# --------------------------------------------------
# Tool 함수
# --------------------------------------------------
def get_stock(product_name: str):
    """상품명(일부만 입력해도 됨)을 받아 현재 재고 수량을 반환한다."""

    row = inv[inv["product_name"].str.contains(product_name, na=False)]

    if row.empty:
        return {"found": False}

    r = row.iloc[0]

    return {
        "found": True,
        "product_name": r["product_name"],
        "stock": int(r["stock"]),
    }


def get_reorder_level(product_name: str):
    """상품명을 받아 재주문 기준 수량(reorder_level)을 반환한다. 재고가 이 값 이하이면 재주문이 필요하다."""
    row = inv[inv["product_name"].str.contains(product_name, na=False)]

    if row.empty:
        return {"found": False}

    r = row.iloc[0]

    return {
        "found": True,
        "product_name": r["product_name"],
        "reorder_level": int(r["reorder_level"]),
    }


TOOLS = {
    "get_stock": get_stock,
    "get_reorder_level": get_reorder_level,
}


# --------------------------------------------------
# OpenAI Tool Schema
# --------------------------------------------------
OPENAI_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_stock",
            "description": "상품 재고 조회",
            "parameters": {
                "type": "object",
                "properties": {
                    "product_name": {"type": "string"}
                },
                "required": ["product_name"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_reorder_level",
            "description": "재주문 기준 수량 조회",
            "parameters": {
                "type": "object",
                "properties": {
                    "product_name": {"type": "string"}
                },
                "required": ["product_name"]
            }
        }
    }
]


# --------------------------------------------------
# Agent Loop
# --------------------------------------------------
def run_agent(question: str, max_steps=6):
    """질문을 받아 도구를 반복 호출하며 목표를 끝낼 때까지 도는 ReAct 루프."""
    messages = [
        {
            "role": "system",
            "content":
                "너는 우리쇼핑몰 재고 관리 에이전트다. "
                "도구로 재고와 재주문 기준을 확인하고 "
                "재고가 재주문 기준 이하이면 재주문을 권유하라. "
                "한국어로 답하라."
        },
        {
            "role": "user",
            "content": question
        }
    ]

    for step in range(max_steps):

        response = client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=messages,
            tools=OPENAI_TOOLS,
            tool_choice="auto",
            temperature=0,
        )

        msg = response.choices[0].message

        # 종료 조건
        if not msg.tool_calls:
            print(f"[STEP {step+1}] 최종 답변")
            return msg.content

        messages.append(msg)

        # Tool 실행
        for tc in msg.tool_calls:

            func_name = tc.function.name
            args = json.loads(tc.function.arguments)

            print(
                f"[STEP {step+1}] 호출:",
                func_name,
                args
            )

            result = TOOLS[func_name](**args)

            print("           관찰:", result)

            messages.append({
                "role": "tool",
                "tool_call_id": tc.id,
                "content": json.dumps(
                    result,
                    ensure_ascii=False
                )
            })

    return "최대 스텝 초과"


# --------------------------------------------------
# 실행
# --------------------------------------------------
print(
    run_agent(
        "스마트워치 재고를 확인하고, 재주문이 필요하면 알려줘."
    )
)