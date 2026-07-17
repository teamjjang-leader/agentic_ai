# -*- coding: utf-8 -*-
"""
장기기억(LTM)을 SQLite DB에 저장/검색하는 예제.
(JSON 파일은 사용하지 않고, DB 생성 시 고객 2명을 코드로 직접 시딩한다)

- 저장소: SQLite (user_profiles.db)
- '검색' 기능(search_profiles)을 추가해 키워드로 여러 고객을 한 번에 찾을 수 있게 함
"""

import json
import sqlite3
from common import DATA

DB_PATH = DATA / "ltm_json/user_profiles.db"        # 실제 저장소(SQLite, 영속)

# DB가 처음 생성될 때 미리 넣어둘 샘플 고객 2명
# (customer_id, name, category, membership, interest, note)
INITIAL_PROFILES = [
    ("C0001", "이순신", "전자기기,스포츠레저", "VIP", "러닝, 캠핑", "주말 배송 선호"),
    ("C0002", "유관순", "뷰티,패션의류",       "일반", "스킨케어",   "민감성 피부, 무향 선호"),
]

# 도구에서 쓰는 한글 필드명 <-> 실제 테이블 컬럼명 매핑
FIELD_MAP = {
    "이름": "name", "name": "name",
    "선호카테고리": "category", "category": "category",
    "membership": "membership", "멤버십": "membership",
    "관심사": "interest", "interest": "interest",
    "비고": "note", "note": "note",
}


# ---------------------------------------------------------------------------
# SQLite 저장소 레이어
# ---------------------------------------------------------------------------
def _init_schema(conn: sqlite3.Connection) -> None:
    """user_profiles 테이블이 없으면 생성한다."""
    conn.execute("""
        CREATE TABLE IF NOT EXISTS user_profiles (
            customer_id TEXT PRIMARY KEY,
            name        TEXT,
            category    TEXT,   -- 선호카테고리, 콤마(,)로 구분해 저장
            membership  TEXT,
            interest    TEXT,   -- 관심사
            note        TEXT    -- 비고
        )
    """)
    conn.commit()


def _seed_initial_data(conn: sqlite3.Connection) -> None:
    """DB가 처음 생성될 때, 샘플 고객 2명을 코드에서 직접 넣어준다(JSON 미사용)."""
    conn.executemany(
        "INSERT OR REPLACE INTO user_profiles VALUES (?, ?, ?, ?, ?, ?)",
        INITIAL_PROFILES,
    )
    conn.commit()


def _get_conn() -> sqlite3.Connection:
    """DB 연결을 반환. 파일이 없으면 스키마 생성 + 샘플 데이터 시딩까지 수행."""
    is_new = not DB_PATH.exists()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row      # 컬럼명으로 접근 가능(dict처럼)
    if is_new:
        _init_schema(conn)
        _seed_initial_data(conn)
    return conn


def _row_to_profile(row: sqlite3.Row) -> dict:
    """DB row -> 기존 JSON 스키마와 동일한 모양의 dict로 변환."""
    return {
        "name": row["name"],
        "선호카테고리": row["category"].split(",") if row["category"] else [],
        "membership": row["membership"],
        "관심사": row["interest"],
        "비고": row["note"],
    }


# ---------------------------------------------------------------------------
# LangChain 도구 (장기 기억: 조회 / 갱신 / 검색)
# ---------------------------------------------------------------------------
from langchain_core.tools import tool


@tool
def get_profile(customer_id: str) -> str:
    """고객ID(예: C0001)로 저장된 프로필(이름/선호카테고리/멤버십/관심사/비고)을 조회한다."""
    conn = _get_conn()
    row = conn.execute(
        "SELECT * FROM user_profiles WHERE customer_id=?", (customer_id,)
    ).fetchone()
    conn.close()
    if not row:
        return f"{customer_id} 프로필이 없습니다."   # 없어도 안전한 메시지
    return json.dumps(_row_to_profile(row), ensure_ascii=False)


@tool
def update_profile(customer_id: str, field: str, value: str) -> str:
    """고객 프로필의 한 필드를 갱신해 SQLite DB에 영속 저장한다.
    field 예: '비고', '관심사', 'membership', '선호카테고리'."""
    col = FIELD_MAP.get(field)
    if col is None:
        return f"알 수 없는 필드입니다: {field}"

    # [장기기억의 핵심] 이 도구가 DB에 '쓰기' 때문에 세션·재시작을 넘어 정보가 남는다
    conn = _get_conn()
    exists = conn.execute(
        "SELECT 1 FROM user_profiles WHERE customer_id=?", (customer_id,)
    ).fetchone()
    if not exists:
        conn.execute("INSERT INTO user_profiles (customer_id) VALUES (?)", (customer_id,))
    conn.execute(f"UPDATE user_profiles SET {col}=? WHERE customer_id=?", (value, customer_id))
    conn.commit()                        # ← 여기서 DB에 영속 저장!
    conn.close()
    return f"{customer_id}의 '{field}'을(를) '{value}'(으)로 저장했습니다."


@tool
def search_profiles(keyword: str) -> str:
    """이름/선호카테고리/멤버십/관심사/비고 전체에서 키워드를 포함하는 고객들을 검색한다.
    예: '알레르기', '화장품', 'GOLD' 등으로 검색 가능."""
    conn = _get_conn()
    like = f"%{keyword}%"
    rows = conn.execute(
        """SELECT * FROM user_profiles
           WHERE name LIKE ? OR category LIKE ? OR membership LIKE ?
              OR interest LIKE ? OR note LIKE ?""",
        (like, like, like, like, like),
    ).fetchall()
    conn.close()
    if not rows:
        return f"'{keyword}'로 검색된 고객이 없습니다."
    results = [{"customer_id": r["customer_id"], **_row_to_profile(r)} for r in rows]
    return json.dumps(results, ensure_ascii=False)


# 단독 실행 테스트
print(get_profile.invoke({"customer_id": "C0001"}))    # 이순신 프로필 조회
print(update_profile.invoke({"customer_id": "C0001", "field": "관심사", "value": "등산"}))
print(search_profiles.invoke({"keyword": "VIP"}))      # 이순신이 검색 +  관심사에 "등산" 추가

#print(get_profile.invoke({"customer_id": "C0002"}))    # 유관순 프로필 조회
#print(search_profiles.invoke({"keyword": "무향"}))      # 유관순이 검색되어야 함



# ---------------------------------------------------------------------------
# 에이전트 구성 (장기 기억: SQLite / 단기 기억: InMemorySaver)
# ---------------------------------------------------------------------------
from langchain.agents import create_agent
from langgraph.checkpoint.memory import InMemorySaver
from common import get_chat


def build_agent():
    llm = get_chat(provider='openai', temperature=0)
    agent = create_agent(
        llm,
        tools=[get_profile, update_profile, search_profiles],   # 장기 기억 (SQLite)
        system_prompt=(
            "너는 우리쇼핑몰 상담원이다. 한국어 존댓말로 답하라. "
            "고객이 자신의 선호/특이사항(알레르기 등)을 말하면 update_profile로 저장하라. "
            "추천이나 응대 전에는 get_profile로 고객 정보를 먼저 확인하라. "
            "특정 조건(알레르기, 관심사, 멤버십 등급 등)에 맞는 고객을 찾아야 할 때는 "
            "search_profiles로 검색하라."
        ),
        checkpointer=InMemorySaver(),   # 단기 기억 (세션 맥락)
    )
    return agent


def say(agent, text, thread_id):
    config = {"configurable": {"thread_id": thread_id}}
    out = agent.invoke({"messages": [{"role": "user", "content": text}]}, config)
    return out["messages"][-1].content


# agent = build_agent()
# print(say(agent, "저 C0002 유관순인데요, 선크림 알레르기가 있어요.", "sess-1"))

# # 새 에이전트 = 단기 기억 완전히 비워짐 (재시작 시뮬레이션)
# agent2 = build_agent()
# print(say(agent2, "C0002 고객에게 화장품 추천할 때 주의할 점 있어?", "sess-2"))

# # 검색 시나리오: 여러 고객 중 특정 조건에 맞는 고객 찾기
# agent3 = build_agent()
# print(say(agent3, "무향 제품을 선호하는 고객이 있는지 검색해줘.", "sess-3"))


# -------------------------------------
# 저장소 검증 (SQLite 직접 조회)
# import sqlite3
# conn = sqlite3.connect(DB_PATH); conn.row_factory = sqlite3.Row
# row = conn.execute("SELECT * FROM user_profiles WHERE customer_id=?", ("C0002",)).fetchone()
# print('-'*50)
# print(dict(row))