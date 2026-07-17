from langchain_core.tools import tool

from common import DATA, get_chat
from langchain.agents import create_agent
from ch18_rag_tool import get_order_status

import pandas as pd


# 데이터 1회 로드(요청마다 재로딩 금지)
products = pd.read_csv(DATA / "products.csv")

_orders_원본 = pd.read_csv(DATA / "orders.csv", encoding="utf-8-sig")
orders = _orders_원본.copy()   # [핵심] 쓰기는 '복사본'에만 한다

_대기중_취소 = {}   # 보류 중인 취소 요청 (order_id -> 취소 전 상태)

_취소_가능_상태 = "결제완료"   # [핵심] 이 상태일 때만 취소를 허용한다


def reset_state():
    """
    테스트 케이스(동의 / 거부)를 서로 독립적으로 돌리기 위해
    orders 데이터와 대기중 취소 목록을 초기 상태로 되돌린다.
    """
    global orders, _대기중_취소
    orders = _orders_원본.copy()
    _대기중_취소 = {}


@tool
def request_cancel_order(order_id: str) -> str:
    """[1단계] 취소를 '요청'만 한다(아직 변경 안 함). 확인이 필요하다.
    단, '결제완료' 상태가 아니면(예: 배송중, 배송완료) 취소 자체를 거부한다."""
    order_id = order_id.strip()   # 모델이 공백을 붙여 넘기는 경우 방지
    cur = orders[orders["order_id"] == order_id].iloc[0]["status"]

    # [핵심] 결제완료 상태가 아니면 취소 요청 단계에서 바로 막는다.
    if cur != _취소_가능_상태:
        return (f"주문 {order_id}은(는) 현재 '{cur}' 상태라 취소할 수 없습니다. "
                f"취소는 '{_취소_가능_상태}' 상태일 때만 가능합니다.")

    _대기중_취소[order_id] = cur
    return (f"주문 {order_id}(현재: {cur}) 취소를 요청했습니다. "
            f"정말 취소하시겠습니까? 확정하려면 confirm_cancel_order를 호출하세요.")


@tool
def confirm_cancel_order(order_id: str) -> str:
    """[2단계] 1단계 요청을 확정해 상태를 '취소'로 변경한다."""
    order_id = order_id.strip()   # 모델이 공백을 붙여 넘기는 경우 방지

    if order_id not in _대기중_취소:   # 1단계 요청이 없으면 막음
        # [디버그] 왜 못 찾는지 바로 보이도록 대기 목록을 함께 출력한다.
        print(f"[디버그] confirm_cancel_order('{order_id}') 실패 - "
              f"대기중_취소 목록: {list(_대기중_취소.keys())}")
        return f"먼저 request_cancel_order로 요청하세요."

    # [방어 코드] 1단계 이후 상태가 바뀌었을 수도 있으니 확정 직전에 한 번 더 확인한다.
    cur = orders[orders["order_id"] == order_id].iloc[0]["status"]
    if cur != _취소_가능_상태:
        del _대기중_취소[order_id]
        return f"주문 {order_id}은(는) 현재 '{cur}' 상태라 취소를 확정할 수 없습니다."

    orders.loc[orders["order_id"] == order_id, "status"] = "취소"
    del _대기중_취소[order_id]         # 처리 끝났으니 대기 목록에서 제거
    return f"주문 {order_id} 취소 완료."


system_prompt = (
    "너는 우리쇼핑몰 CS 에이전트다. 조회는 get_order_status로 한다. "
    "주문 취소는 반드시 request_cancel_order로 먼저 확인을 받고, "
    "사용자가 동의하면 confirm_cancel_order로 확정하라. 함부로 확정하지 마라. "
    "취소는 '결제완료' 상태일 때만 가능하며, '배송중'이나 '배송완료' 상태의 주문은 "
    "취소할 수 없다는 점을 사용자에게 안내하라. "
    "[중요] 사용자가 '네', '예', '취소해 주세요' 등 긍정으로 답하면, "
    "말로만 '취소되었습니다'라고 답하지 말고 반드시 confirm_cancel_order 도구를 "
    "실제로 호출한 뒤 그 결과를 바탕으로 답하라. 도구 호출 없이 완료를 단정하지 마라."
)

tools = [get_order_status, request_cancel_order, confirm_cancel_order]

llm = get_chat(provider="openai", temperature=0)
agent = create_agent(llm, tools=tools, system_prompt=system_prompt)


def 취소_확정됨(order_id: str) -> bool:
    """confirm_cancel_order가 실제로 실행됐는지 orders 상태로 검증한다."""
    return orders.loc[orders["order_id"] == order_id, "status"].iloc[0] == "취소"


def 도구호출_내역_출력(messages, 라벨: str = ""):
    """
    에이전트가 이번 턴에서 실제로 어떤 도구를 어떤 인자로 호출했고,
    도구가 무엇을 반환했는지 그대로 출력한다.
    -> 에이전트 답변 텍스트만 보고는 confirm_cancel_order가 진짜 호출됐는지
       알 수 없으므로(모델이 호출 없이 "완료됐다"고 말만 할 수도 있음), 반드시 이걸로 확인한다.
    """
    print(f"[도구 호출 내역{('- ' + 라벨) if 라벨 else ''}]")
    호출됨 = False
    for m in messages:
        tool_calls = getattr(m, "tool_calls", None)
        if tool_calls:
            for tc in tool_calls:
                print(f"  -> 호출: {tc['name']}({tc['args']})")
                호출됨 = True
        if getattr(m, "type", None) == "tool":
            print(f"     결과({m.name}): {m.content}")
    if not 호출됨:
        print("  (이번 턴에서 도구 호출 없음 - 모델이 텍스트로만 답했을 수 있음)")


def run_conversation(order_id: str, 사용자_답변들: list = None, max_turns: int = 4):
    """
    여러 턴에 걸친 대화로 '취소 요청 -> 사용자 확인 -> 확정' 흐름을 검증한다.

    [주의] 모델은 항상 "1번만 되물어보고" 끝내지 않을 수 있다.
    예를 들어 실제로는 이렇게 3턴이 될 수도 있다.
      1턴: 사용자 "취소하고 싶어요"
           -> 에이전트: (조회만 하고) "취소 요청해도 될까요?"
      2턴: 사용자 "예"
           -> 에이전트: request_cancel_order 호출 -> "정말 확정할까요?"
      3턴: 사용자 "예"
           -> 에이전트: confirm_cancel_order 호출 -> 취소 확정

    그래서 "2턴이면 끝난다"고 하드코딩하지 않고, confirm_cancel_order가 실제로
    실행되어 상태가 '취소'로 바뀌거나 max_turns에 도달할 때까지 반복해서
    사용자의 동의 답변을 이어서 넣어준다.

    사용자_답변들을 리스트로 미리 주면(예: ["예", "예"]) 순서대로 사용하고,
    리스트가 다 떨어지면 콘솔 input()으로 이어서 받는다.
    """
    messages = [{"role": "user", "content": f"내 주문 {order_id} 상태 확인하고, 취소하고 싶습니다."}]
    대기_답변 = list(사용자_답변들 or [])

    for turn in range(1, max_turns + 1):
        print("=" * 50)
        print(f"[{turn}턴 - 사용자] ", messages[-1]["content"])

        out = agent.invoke({"messages": messages})
        # 이번 턴에서 "새로" 생긴 메시지만 골라서 도구 호출 여부를 확인한다.
        새_메시지 = out["messages"][len(messages):]
        도구호출_내역_출력(새_메시지, f"{turn}턴")
        print(f"[{turn}턴 - 에이전트 응답]\n", out["messages"][-1].content)

        # ---- confirm_cancel_order가 실제로 실행됐는지는 텍스트가 아니라
        #      orders 상태로 직접 확인한다 ----
        if 취소_확정됨(order_id):
            print("-" * 50)
            print(f"[검증] confirm_cancel_order 실행됨 ({turn}턴 만에 취소 확정) -> True")
            return out, True

        # 아직 확정 전이면, 사용자의 다음 답변을 이어서 넣는다.
        if 대기_답변:
            다음_답변 = 대기_답변.pop(0)
        else:
            다음_답변 = input(f"\n[{turn}턴] 에이전트에게 어떻게 답할까요?: ")

        messages = out["messages"] + [{"role": "user", "content": 다음_답변}]

    확정됨 = 취소_확정됨(order_id)
    print("-" * 50)
    print(f"[검증] confirm_cancel_order 실행 여부(주문 상태 == '취소'): {확정됨} "
          f"(최대 {max_turns}턴 안에 확정되지 않음)")
    return out, 확정됨


if __name__ == "__main__":
    #order_id = "O000991"   # '결제완료' 상태로 가정
    order_id = "O000902"   # '배송완료' 상태로 가정

    reset_state()

    # 사용자_확인_답변을 넘기지 않으면(None) run_conversation 내부에서
    # input()으로 콘솔에서 직접 확인/거부 답변을 입력받는다.
    _, 확정됨 = run_conversation(order_id)

    if 확정됨:
        print("[결과] confirm_cancel_order가 실행되어 주문이 취소되었습니다.")
    else:
        print("[결과] confirm_cancel_order가 실행되지 않았습니다. (취소 안 됨)")