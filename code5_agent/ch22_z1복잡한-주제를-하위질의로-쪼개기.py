# 실행: python "sections/22_research_agent/06_복잡한-주제를-하위질의로-쪼개기.py"
import sys, pathlib
sys.path.append(str(pathlib.Path(__file__).resolve().parents[2] / "code"))
from common import get_chat

from pydantic import BaseModel, Field
from langchain_community.tools import DuckDuckGoSearchResults
from ch22_research import save_report   # 리포트 저장은 기존 함수 재사용


class SubQueries(BaseModel):
    """[왜 구조화] LLM이 자유 텍스트로 질의를 내면 파싱이 흔들린다.
    Pydantic으로 '리스트'를 강제해 안정적으로 하위 질의를 받는다."""
    queries: list[str] = Field(description="원주제를 조사하기 위한 3~4개의 구체적 하위 검색 질의")


def split_topic(topic: str) -> list[str]:
    """큰 주제를 3~4개의 하위 질의로 분해한다(구조화 출력)."""
    llm = get_chat(temperature=0.2)
    structured = llm.with_structured_output(SubQueries)
    prompt = (
        f"너는 승승장구몰의 시장 조사 애널리스트다. 주제 '{topic}'를 깊이 조사하기 위해 "
        "서로 겹치지 않는 구체적 하위 검색 질의 3~4개로 쪼개라. "
        "각 질의는 한국어 검색어 형태로 작성하라."
    )
    try:
        return structured.invoke(prompt).queries[:4]   # 최대 4개로 제한
    except Exception as e:
        # 구조화 실패 시 최소한의 폴백 질의
        print(f"[경고] 질의 분해 실패 → 기본 질의 사용: {e}")
        return [f"{topic} 시장 규모", f"{topic} 최신 동향", f"{topic} 주요 기업"]

def search_one(query: str) -> str:
    """하위 질의 하나를 웹 검색해 결과 텍스트를 반환한다(실패 시 폴백)."""
    try:
        return DuckDuckGoSearchResults().invoke(query)
    except Exception as e:
        # [왜 폴백] 한 질의의 네트워크 실패로 전체 조사가 멈추면 안 된다.
        print(f"[경고] 검색 실패('{query}') → LLM 지식으로 대체: {e}")
        llm = get_chat(temperature=0.3)
        return llm.invoke(f"'{query}'에 대해 아는 범위에서 핵심 사실 3가지를 한국어로 정리하라.").content
    
def synthesize(topic: str, findings: list[tuple]) -> str:
    """하위 질의별 검색 결과들을 하나의 마크다운 리포트로 종합한다."""
    llm = get_chat(temperature=0.3)
    # 각 결과를 1200자로 잘라 붙임(토큰 절약). findings = [(질의, 검색결과), ...]
    blocks = "\n\n".join(f"[하위질의] {q}\n{r[:1200]}" for q, r in findings)
    prompt = (
        f"주제: {topic}\n아래는 하위 질의별 검색 결과다. 이를 종합해 한국어 마크다운 리포트를 작성하라.\n"
        "'## 개요 / ## 핵심 동향 / ## 시사점' 섹션을 정확히 이 머리말로 포함하라.\n\n"
        f"{blocks}"
    )
    return llm.invoke(prompt).content


def deep_research(topic: str) -> str:
    """주제 분해 → 하위 검색 → 종합의 전체 파이프라인."""
    queries = split_topic(topic)                 # 1) 분해
    print(f"[분해] {len(queries)}개 하위 질의:")
    for i, q in enumerate(queries):
        print(f"  [{i}] {q}")
    findings = []
    for i, q in enumerate(queries):              # 2) 질의별 검색
        print(f"[검색 {i}] {q} ...")
        findings.append((q, search_one(q)))
    return synthesize(topic, findings)           # 3) 종합


if __name__ == "__main__":
    topic = "경쟁 무선이어버드 시장 동향"
    print("=" * 60)
    print(f"[조사 시작] {topic}")
    body = deep_research(topic)
    path = save_report(topic, body)              # 저장은 기존 함수 재사용
    print("=" * 60)
    print(body[:600], "...")
    print("=" * 60)
    print("[저장 완료]", path)