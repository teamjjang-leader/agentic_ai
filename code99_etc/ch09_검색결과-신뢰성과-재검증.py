import sys, pathlib
sys.path.append(str(pathlib.Path(__file__).resolve().parent))
from langchain.agents import create_agent
# DuckDuckGoSearchResults = 무료·키 불필요 웹 검색 도구(내부적으로 ddgs 패키지 사용)
from langchain_community.tools import DuckDuckGoSearchResults
from common import get_chat

llm = get_chat(provider="gemini")
#llm = get_chat(provider="openai")

# DuckDuckGoSearchResults 는 그 자체로 LangChain 도구라 @tool 작성 없이 바로 쓴다
search = DuckDuckGoSearchResults()

search_agent = create_agent(
    llm,
    tools=[search],   # 검색 도구 하나
    system_prompt="너는 우리쇼핑몰의 시장조사 담당자다. 필요하면 검색 도구로 최신 정보를 찾아 한국어로 요약하라.",
)

def summarize_with_caution(question: str, evidence: str) -> str:
    """검색 근거를 받아, 출처가 불충분하면 '확인 필요'라고 답하도록 신중히 요약한다."""
    answer_llm = get_chat(provider="gemini", temperature=0.3)
    prompt = (
    "너는 승승장구몰의 시장조사 담당자다. 아래 검색 결과만 근거로 질문에 답하라.\n"
    "[규칙] 검색 결과에서 근거를 찾을 수 없거나 출처가 불충분하면, 지어내지 말고 "
    "반드시 '확인 필요'라고 답하라. 확실한 부분만 한국어로 간결히 요약하라.\n\n"
    f"질문: {question}\n\n검색 결과:\n{evidence}"
    )
    return answer_llm.invoke(prompt).content

def cross_check(claim: str) -> str:
    """핵심 주장 1개를 다른 검색어로 재검색해 교차확인 결과를 돌려준다."""
    requery = f"{claim} 사실 확인 후기 비교"      # 다른 각도의 검색어
    result2 = search_agent.invoke({"messages": [("user", requery)]})
    evidence2 = result2["messages"][-1].content
    verify_llm = get_chat(provider="gemini", temperature=0.3)
    prompt = (
    "아래 두 번째 검색 결과가 다음 주장을 뒷받침하는지 판단하라.\n"
    "뒷받침되면 '교차확인됨', 근거가 약하거나 상반되면 '확인 필요'로 시작해 "
    "한 문장으로 한국어로 답하라.\n\n"
    f"주장: {claim}\n\n두 번째 검색 결과:\n{evidence2}"
    )
    return verify_llm.invoke(prompt).content

question = "요즘 인기 있는 무선 이어버드 트렌드를 핵심만 알려줘."

# STEP 1: 1차 검색
result = search_agent.invoke({"messages": [("user", "무선 이어버드 최신 트렌드 2026")]})
evidence = result["messages"][-1].content

# STEP 2: 신뢰성 강조 요약(불충분하면 '확인 필요')
summary = summarize_with_caution(question, evidence)
print(summary)

# STEP 3~4: 핵심 주장 1개를 골라 교차확인
claim = "노이즈 캔슬링(ANC) 탑재가 무선 이어버드의 핵심 트렌드다."
verdict = cross_check(claim)
print("교차확인 결과:", verdict)
