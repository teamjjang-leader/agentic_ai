import json
import pandas as pd

from common import get_openai_client, OPENAI_MODEL, DATA

client = get_openai_client()

products = pd.read_csv(DATA / "products.csv")
inventory = pd.read_csv(DATA / "inventory.csv")
orders = pd.read_csv(DATA / "orders.csv")


# --------------------------------------------------
# 실제 함수
# --------------------------------------------------
def get_price(product_name):
    row = products[products["product_name"].str.contains(product_name, na=False)]
    if row.empty:
        return "가격 정보 없음"
    return f"{row.iloc[0]['product_name']} {int(row.iloc[0]['price']):,}원"


def get_stock(product_name):
    row = inventory[inventory["product_name"].str.contains(product_name, na=False)]
    if row.empty:
        return "재고 정보 없음"
    return f"재고 {int(row.iloc[0]['stock'])}개"


def get_order_status(order_id):
    row = orders[orders["order_id"] == order_id]
    if row.empty:
        return "주문 정보 없음"
    return f"상태: {row.iloc[0]['status']}"


def search_product(keyword):
    hit = products[
        products["product_name"].str.contains(keyword, na=False)
        | products["category"].str.contains(keyword, na=False)
    ]
    return ", ".join(hit["product_name"].head(5))


# --------------------------------------------------
# 함수 등록
# --------------------------------------------------
FUNCTIONS = {
    "get_price": get_price,
    "get_stock": get_stock,
    "get_order_status": get_order_status,
    "search_product": search_product,
}


# --------------------------------------------------
# Tool 스키마 자동 생성
# --------------------------------------------------
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": name,
            "description": func.__doc__ or "",
            "parameters": {
                "type": "object",
                "properties": {
                    list(func.__code__.co_varnames[:func.__code__.co_argcount])[0]: {
                        "type": "string"
                    }
                },
                "required": [
                    list(func.__code__.co_varnames[:func.__code__.co_argcount])[0]
                ],
            },
        },
    }
    for name, func in FUNCTIONS.items()
]


# --------------------------------------------------
# 질문 함수
# --------------------------------------------------
def ask(question):
    messages = [{"role": "user", "content": question}]

    response = client.chat.completions.create(
        model=OPENAI_MODEL,
        messages=messages,
        tools=TOOLS,
        temperature=0,
    )

    msg = response.choices[0].message

    if not msg.tool_calls:
        return msg.content

    messages.append(msg)

    for tc in msg.tool_calls:
        result = FUNCTIONS[tc.function.name](
            **json.loads(tc.function.arguments)
        )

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


# --------------------------------------------------
# 테스트
# --------------------------------------------------
for q in [
    "슬림핏 청바지 얼마야?",
    "이어버드 재고 있어?",
    "주문 O000106 배송 어디까지 왔어?",
    "패션의류 상품 보여줘",
]:
    print(f"Q: {q}")
    print(f"A: {ask(q)}")
    print("-" * 40)