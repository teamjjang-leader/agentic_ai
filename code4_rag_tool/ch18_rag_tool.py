import sys, pathlib
sys.path.append(str(pathlib.Path(__file__).resolve().parent))
from common import get_chat, get_embeddings, DOCS, DATA
import pandas as pd


# 데이터 1회 로드(요청마다 재로딩 금지)
orders = pd.read_csv(DATA / "orders.csv")
products = pd.read_csv(DATA / "products.csv")

from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
from langchain_core.tools.retriever import create_retriever_tool


# 이 함수를 실행하면 create_retriever_tool()에 의해 Tool객체를 반환하기에
# @tools 붙이지 않는다.
def build_policy_tool():
    """정책 문서를 인덱싱해 RAG 검색 도구로 변환."""
    docs = []
    for f in ["환불교환정책.pdf", "멤버십정책.pdf"]:
        docs.extend(PyPDFLoader(str(DOCS / f)).load())
    chunks = RecursiveCharacterTextSplitter(
        chunk_size=500, chunk_overlap=50).split_documents(docs)
    retriever = FAISS.from_documents(chunks, get_embeddings()).as_retriever(
        search_kwargs={"k": 4})
    # retriever를 'policy_search' 도구로 변환 (설명이 라우팅 기준)
    return create_retriever_tool(
        retriever,
        "policy_search",
        "우리쇼핑몰 환불/교환/멤버십 정책 문서를 검색한다. 정책·절차·규정 질문에 사용.")

# 도구 단독 테스트
# policy_tool = build_policy_tool()
# answer =policy_tool.invoke("환불 절차")
# print(answer)
# print('-' *50)

import pandas as pd
from langchain_core.tools import tool
from common import DATA

@tool
def get_order_status(order_id: str) -> str:
    """주문번호(order_id)로 주문 상태/상품/날짜를 조회한다. 예: 'O000902'"""
    # 없는 주문번호여도 예외로 죽지 않고 안내 문자열을 돌려준다(결정적·안전)
    row = orders[orders["order_id"] == order_id.strip()]
    if row.empty:
        return f"주문번호 {order_id} 를 찾을 수 없습니다."
    r = row.iloc[0]
    return (f"주문 {order_id}: 상품='{r['product_name']}', 상태='{r['status']}', "
            f"주문일={r['order_date']}, 수량={r['quantity']}")


@tool
def get_stock(product_name: str) -> str:
    """상품명으로 현재 재고 수량을 조회한다. 예: '무선 이어버드'"""
    # str.contains: 정확히 일치가 아니라 '포함'으로 찾는다(고객이 일부만 말해도 매칭)
    row = products[products["product_name"].str.contains(product_name.strip(), na=False)]
    if row.empty:
        return f"'{product_name}' 상품을 찾을 수 없습니다."
    r = row.iloc[0]
    return f"'{r['product_name']}' 재고: {r['stock']}개"


# # 단독 테스트
# print(get_order_status.invoke({"order_id": "O000902"}))
# print(get_stock.invoke({"product_name": "이어버드"}))

# # 없는 경우도 테스트
# print(get_order_status.invoke({"order_id": "X9999"}))   # 안전한 안내

# ----------------------------------------------
from langchain.agents import create_agent
from common import get_chat

# RAG 도구(문서) + DB 도구 2종(주문·재고)을 '같은 목록'에
tools = [build_policy_tool(), get_order_status, get_stock]
#tools = [build_policy_tool, get_order_status, get_stock] 
# -> LangChain 버전에 따라: 동작할 수도 있고, 오류가 날 수도 있고, 의도와 다르게 tool schema가 만들어질 수도 있습니다.
# 여기서는 build_policy_tool()를 호출하고 그 반환값인 Tool 객체를 지정

llm = get_chat(provider='openai',temperature=0)
agent = create_agent(
    llm,
    tools=tools,
    system_prompt=(
        "너는 우리쇼핑몰 CS 에이전트다. 정책은 policy_search로 검색하고, "
        "주문 상태는 get_order_status, 재고는 get_stock으로 조회해 종합해 답하라."
    ),
)


q = "어제 받은 이어버드 환불하고 싶은데 절차랑, 내 주문 O000902 상태 알려줘"
out = agent.invoke({"messages": [{"role": "user", "content": q}]})
# for m in out["messages"]:
#     m.pretty_print()

print('='*50)
print("\n[최종 답변]\n", out["messages"][-1].content)