# 실행: python code/ch05_function_calling.py
import sys, pathlib
sys.path.append(str(pathlib.Path(__file__).resolve().parent))
from common import get_genai_client, GEMINI_MODEL, DATA
from google.genai import types
import pandas as pd
import requests

client = get_genai_client()
inv = pd.read_csv(DATA / "inventory.csv")          # 재고 (product_name, stock, warehouse)

# [중요] 함수의 독스트링과 타입힌트가 모델에게 주는 '사용 설명서'다(모델은 본문을 못 본다).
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

#4. 함수가 잘 도는지 먼저 확인 (모델 없이)
#도구를 LLM에 붙이기 전에, 함수 자체가 제대로 도는지 직접 호출해 봅니다. (이건 디버깅의 기본입니다.)

print(get_stock("이어버드"))          # 승승 무선 블루투스 이어버드 SE 재고 225개 (...)
print(get_exchange_rate("USD"))      # 1 USD = 1,385.50 KRW
#----------------------------------------------------------

from common import get_genai_client, GEMINI_MODEL
from google.genai import types

client = get_genai_client()

question = "이어버드 재고 있어? 그리고 가격을 달러로 환산하려면 환율이 얼마야?"

resp = client.models.generate_content(
    model=GEMINI_MODEL,
    contents=question,
    config=types.GenerateContentConfig(
        tools=[get_stock, get_exchange_rate],   # ← 파이썬 함수를 그대로 도구로!
        temperature=0,
    ),
    # 위에 config 부분을 주석하면 할루시네이션으로 답을 준다
)
print(resp.text)