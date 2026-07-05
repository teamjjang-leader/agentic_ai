# 실행: python code/ch09_search.py
import sys, pathlib
sys.path.append(str(pathlib.Path(__file__).resolve().parent))
from langchain.agents import create_agent
# DuckDuckGoSearchResults = 무료·키 불필요 웹 검색 도구(내부적으로 ddgs 패키지 사용)
from langchain_community.tools import DuckDuckGoSearchResults
from common import get_chat

#llm = get_chat(provider="gemini")
llm = get_chat(provider="openai")

# DuckDuckGoSearchResults 는 그 자체로 LangChain 도구라 @tool 작성 없이 바로 쓴다
search = DuckDuckGoSearchResults()

# 단독 테스트
# print(search.invoke("무선 이어버드 트렌드"))

# [참고]
# result = search.invoke(
#     {"query": "무선 이어버드 트렌드"},
#     debug=True
# )
# print(result)


search_agent = create_agent(
    llm,
    tools=[search],   # 검색 도구 하나
    system_prompt="너는 우리쇼핑몰의 시장조사 담당자다. 필요하면 검색 도구로 최신 정보를 찾아 한국어로 요약하라.",
)

# q = "요즘 인기 있는 무선 이어버드 트렌드를 조사해서 핵심만 3가지로 요약해줘."
# result = search_agent.invoke({"messages": [{"role": "user", "content": q}]})
# print(result["messages"][-1].content)

# ------------------------------------------------
# 검색 과정 관찰하기

# q = "요즘 인기 있는 무선 이어버드 트렌드를 조사해서 핵심만 3가지로 요약해줘." # 2026 이후의 제품으로 조사해줘.
# try:
#     for step in search_agent.stream(
#         {"messages": [{"role": "user", "content": q}]}, stream_mode="values"
#     ):
#         step["messages"][-1].pretty_print()
# except Exception as e:
#     # 네트워크/검색 호출 제한 등으로 실패할 수 있어 안내 메시지로 감싼다
#     print("검색 중 오류가 발생했습니다:", e)
#     print("네트워크 상태를 확인하거나 잠시 후 다시 시도하세요. (ddgs 설치 여부도 확인)")

# ------------------------------------------------
# LLM이 만든 검색어 관찰하기
q = "무선 이어버드 시장의 최근 경쟁사 프로모션을 3가지 조사해줘."

try:
    for step in search_agent.stream({"messages": [{"role": "user", "content": q}]}, stream_mode="values"):
        msg = step["messages"][-1]
        # LLM이 만든 검색어(도구 호출)를 출력
        if getattr(msg, "tool_calls", None):
            for tc in msg.tool_calls:
                print("🔎 LLM이 만든 검색어:", tc["args"])
        msg.pretty_print()
except Exception as e:
    print("검색 중 오류:", e)