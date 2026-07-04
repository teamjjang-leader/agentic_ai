# 실행: python code/ch10_code_exec.py
import sys, pathlib
sys.path.append(str(pathlib.Path(__file__).resolve().parent))
import pandas as pd
from langchain_core.tools import tool          # @tool: 함수를 도구로 등록
from langchain.agents import create_agent       # create_agent: ReAct 에이전트 생성
from common import get_chat, DATA

#llm = get_chat(provider="gemini")
llm = get_chat(provider="openai")
# 일자별 매출 데이터 로드 (컬럼: date, sales)
df = pd.read_csv(DATA / "sales_daily.csv")

@tool
def run_pandas(expr: str) -> str:
    """미리 로드된 일별 매출 DataFrame(df)에 대한 pandas 식을 실행해 결과를 문자열로 반환한다.
    df 컬럼: date(날짜 문자열 'YYYY-MM-DD'), sales(정수 매출).
    예: "df['sales'].sum()", "df['sales'].mean()",
        "df.loc[df['sales'].idxmax(), 'date']".
    식 안에서는 df, pd 만 사용할 수 있다."""
    # 빌트인 차단 + df/pd 화이트리스트 (03번)
    try:
        result = eval(expr, {"__builtins__": {}}, {"df": df, "pd": pd})
    except Exception as e:
        return f"실행 오류: {e}"     # 잘못된 식이어도 에이전트가 죽지 않게
    return str(result)

# @tool로 감싼 함수는 .invoke()로 직접 호출 가능
# print(run_pandas.invoke({"expr": "df['sales'].sum()"}))    # → 324286050
# #print(run_pandas.invoke({"expr": "len(df)"}))              # → 실행 오류 (len은 빌트인이라 차단!)
# print(run_pandas.invoke({"expr": "df.shape[0]"}))          # → 600 (행 개수, 정상)


agent = create_agent(
    llm,
    tools=[run_pandas],
    system_prompt="너는 승승장구몰의 데이터 분석가다. 계산은 반드시 run_pandas 도구로 하고, "
                  "결과 숫자는 천단위 콤마를 붙여 한국어로 설명하라.",
)

questions = [
    "전체 기간 총 매출은 얼마야?",
    "일평균 매출은?",
    "매출이 가장 높았던 날짜와 그날의 매출을 알려줘.",
]

for q in questions:
    print("Q:", q)
    result = agent.invoke({"messages": [{"role": "user", "content": q}]})
    print("A:", result["messages"][-1].content)
    print()


