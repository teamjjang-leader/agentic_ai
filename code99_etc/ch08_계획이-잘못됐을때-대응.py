from pydantic import BaseModel, Field

class Plan(BaseModel):
    """목표를 실행 가능한 하위 작업으로 분해한 결과."""
    goal: str = Field(description="원래 목표")
    steps: list[str] = Field(description="순서대로 실행할 하위 작업 목록(4~7개)")

from common import get_chat

#llm = get_chat(provider="gemini")
llm = get_chat(provider="openai")


#----------------------------------------
MIN_STEPS, MAX_STEPS = 2, 8

def validate_plan(plan: Plan):
    """계획의 적합성을 판정한다. (적합여부: bool, 사유: str)를 돌려준다."""
    n = len(plan.steps)
    if n < MIN_STEPS:
        return False, f"단계가 {n}개로 너무 적습니다 — 목표 분해가 부족합니다(최소 {MIN_STEPS}개)."
    if n > MAX_STEPS:
        return False, f"단계가 {n}개로 너무 많습니다 — 과분해입니다(최대 {MAX_STEPS}개)."
    if any(not s.strip() for s in plan.steps):
        return False, "빈 단계가 포함되어 있습니다 — 실행 불가능한 단계입니다."
    return True, "적합한 계획입니다."

def replan(goal: str, reason: str) -> Plan:
    """검증 실패 이유(reason)를 피드백으로 붙여 계획을 다시 세운다."""
    planner = llm.with_structured_output(Plan)
    prompt = (
        "너는 우리쇼핑몰의 프로젝트 매니저다. 이전 계획이 다음 이유로 부적합 판정을 받았다.\n"
        f"부적합 사유: {reason}\n"
        f"이 점을 반드시 고쳐, 목표를 실행 순서대로 {MIN_STEPS}~{MAX_STEPS}개의 "
        f"구체적 하위 작업으로 다시 분해하라.\n목표: {goal}"
    )
    return planner.invoke(prompt)



goal = "우리쇼핑몰 신상품 '가을 패딩' 출시"

# 일부러 단계가 1개뿐인 나쁜 계획을 만들어 검증기가 잡는지 확인
bad_plan = Plan(goal=goal, steps=["그냥 출시한다"])
ok, reason = validate_plan(bad_plan)
print(f"검증: {'적합' if ok else '부적합'} — {reason}")
# → 부적합 — 단계가 1개뿐입니다...

if not ok:
    fixed = replan(goal, reason)   # 피드백 주고 재계획
    for i, s in enumerate(fixed.steps, 1):
        print(f"  {i}. {s}")
