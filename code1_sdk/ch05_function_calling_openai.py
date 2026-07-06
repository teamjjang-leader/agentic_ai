# 실행: python code/ch05_function_calling_openai.py
import sys, pathlib, json
sys.path.append(str(pathlib.Path(__file__).resolve().parent))
sys.stdout.reconfigure(encoding="utf-8")  # Windows 콘솔에서 한글 깨짐 방지

from common import get_openai_client, OPENAI_MODEL, DATA
client = get_openai_client()

# 데이터 로드
import pandas as pd
import requests

inv = pd.read_csv(DATA / "inventory.csv")          # 재고 (product_name, stock, warehouse)

# --------------------------------------------------
# 실제 함수
# --------------------------------------------------
def get_exchange_rate(currency: str) -> str:
    """통화 코드(USD, EUR, JPY 등)를 받아 1단위당 원화(KRW) 실시간 환율을 반환한다."""
    try:
        resp = requests.get(
            "https://api.frankfurter.dev/v1/latest",
            params={"base": currency.upper(), "symbols": "KRW"},
            timeout=5,
        )
        resp.raise_for_status()
        krw = resp.json()["rates"]["KRW"]
    except (requests.RequestException, KeyError):
        return f"{currency} 환율 정보를 가져오지 못했습니다."
    return f"1 {currency.upper()} = {krw:,.2f} KRW"


def get_stock(product_name: str) -> str:
    """상품명(일부만 입력해도 됨)을 받아 현재 재고 수량을 반환한다."""
    row = inv[inv["product_name"].str.contains(product_name, na=False)]
    if row.empty:
        return f"'{product_name}' 재고 정보를 찾지 못했습니다."
    r = row.iloc[0]
    return f"{r['product_name']} 재고 {int(r['stock'])}개 ({r['warehouse']})"


# 4. 함수가 잘 도는지 먼저 확인 (모델 없이)
# 도구를 LLM에 붙이기 전에, 함수 자체가 제대로 도는지 직접 호출해 봅니다. (이건 디버깅의 기본입니다.)
# print(get_stock("이어버드"))          # 승승 무선 블루투스 이어버드 SE 재고 225개 (...)
# print(get_exchange_rate("USD"))      # 1 USD = 1,548.85 KRW (실시간)


# ----------------------------------------------------------
# OpenAI는 함수 이름/설명/파라미터를 JSON 스키마로 직접 정의해줘야 한다.
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_exchange_rate",
            "description": "통화 코드(USD, EUR, JPY 등)를 받아 1단위당 원화(KRW) 실시간 환율을 반환한다.",
            "parameters": {
                "type": "object",
                "properties": {
                    "currency": {"type": "string", "description": "통화 코드 (예: USD, EUR, JPY)"}
                },
                "required": ["currency"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_stock",
            "description": "상품명(일부만 입력해도 됨)을 받아 현재 재고 수량을 반환한다.",
            "parameters": {
                "type": "object",
                "properties": {
                    "product_name": {"type": "string", "description": "조회할 상품명(일부만 입력 가능)"}
                },
                "required": ["product_name"],
            },
        },
    },
]


# --------------------------------------------------
# 질문 함수 (tool_calls → 함수 실행 → 최종 답변)
# --------------------------------------------------
def ask(question: str) -> str:
    messages = [{"role": "user", "content": question}]

    resp = client.chat.completions.create(
        model=OPENAI_MODEL,
        messages=messages,
        tools=TOOLS,
        temperature=0,
    )

    msg = resp.choices[0].message

    if not msg.tool_calls:
        return msg.content

    messages.append(msg)

    
    FUNCTIONS = {
        "get_exchange_rate": get_exchange_rate,
        "get_stock": get_stock,
    }
    for tc in msg.tool_calls:
        result = FUNCTIONS[tc.function.name](**json.loads(tc.function.arguments))
        messages.append({
            "role": "tool",
            "tool_call_id": tc.id,
            "content": result,
        })

    final = client.chat.completions.create(
        model=OPENAI_MODEL,
        messages=messages,
    )
    return final.choices[0].message.content


question = "이어버드 재고 있어? 그리고 가격을 달러로 환산하려면 환율이 얼마야?"
print(ask(question))
