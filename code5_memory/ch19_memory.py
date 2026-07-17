import sys, pathlib
sys.path.append(str(pathlib.Path(__file__).resolve().parent))
from common import get_chat
from langchain.agents import create_agent
from langgraph.checkpoint.memory import InMemorySaver   # 인메모리 체크포인터

def build_agent():
    """단기기억(InMemorySaver)을 붙인 상담 에이전트를 생성한다."""
    llm = get_chat(provider='openai', temperature=0.3)
    agent = create_agent(
        llm,
        tools=[],  # 이번 강은 '기억'에 집중 — 도구 없음
        system_prompt="너는 우리쇼핑몰의 친절한 CS 상담원이다. 한국어 존댓말로 답하라.",
        checkpointer=InMemorySaver(),   # ← 이 한 줄로 기억 활성화!
        # checkpointer 부분을 주석달아서 확인하면 저장여부를 확인 할 수 있다.
    )
    return agent

def chat(agent, text: str, config: dict):
    """한 번의 대화 턴. config의 thread_id로 같은 세션을 식별한다."""
    # config의 thread_id가 같으면 이전 대화가 자동으로 이어진다(직접 append 불필요)
    result = agent.invoke({"messages": [{"role": "user", "content": text}]}, config)
    return result, result["messages"]

agent = build_agent()
cfg_홍길동 = {"configurable": {"thread_id": "user-A"}}

# 1턴: 이름 알려주기
result1 = chat(agent, "내 이름은 홍길동이야.", cfg_홍길동)

# 2턴: 같은 thread_id로 물어보기 → 기억함!
result2, _ = chat(agent, "내 이름 뭐랬지?", cfg_홍길동)
print(result2["messages"][-1].text)
# print('-'*50)
# print(result2["messages"][-1].content)

# print(result1)
# print('-'*50)
# print(result2)

#-----------------------------------------
# 다른 세션이 있다면
cfg_세종 = {"configurable": {"thread_id": "user-B"}}
# 1턴: 이름 알려주기
resultb_1 = chat(agent, "내 이름은 세종이야.", cfg_세종)

resultb_2, _ = chat(agent, "내 이름 뭐랬지?", cfg_세종)
print(resultb_2["messages"][-1].text)


result3, _ = chat(agent, "내 이름 기억해?", cfg_홍길동)
print(result3["messages"][-1].text)