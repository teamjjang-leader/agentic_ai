# 실행: python code/ch04_cot.py
import sys, pathlib, re
sys.path.append(str(pathlib.Path(__file__).resolve().parent))
from common import get_openai_client, OPENAI_MODEL, DATA
import pandas as pd

#=========================
# [ 데이타 확인 ]
# math_word_problems.csv = 쇼핑 계산 문제 8개. answer 컬럼이 정수 정답.
df = pd.read_csv(DATA / "math_word_problems.csv")
# print("문제 수:", len(df))
# print(df.iloc[0]["question"], "→ 정답:", df.iloc[0]["answer"])



from google.genai import types
client = get_openai_client()

# ==========================
# [ 직접 답변 함수 ]
def ask_direct(question: str) -> str:
    """직접 답변: 중간 과정 없이 최종 숫자만 시킨다 → 다단계 계산에서 자주 틀림."""
    resp = client.chat.completions.create(
        model=OPENAI_MODEL,
        messages=[
            {
                "role": "user",
                "content": f"{question}\n설명 없이 최종 숫자(원)만 답하라."
            }
        ],
        temperature=0,  # config 대신 직접 인자로 전달
    )
    # 답변 텍스트는 choices[0].message.content로 추출합니다.
    return resp.choices[0].message.content

# [ 직접 답변 함수 - 확인코드 ]
# sample = df.iloc[1]["question"]
# print("문제:", sample)
# print("직접 답변:", ask_direct(sample))
# print(df.iloc[1]["question"], "→ 정답:", df.iloc[1]["answer"])


# ==========================
# [ CoT 함수 ]
def ask_cot(question: str) -> str:
    resp = client.chat.completions.create(
        model=OPENAI_MODEL,
        messages=[
            {
                "role": "user",
                "content": (f"{question}\n단계적으로 풀어라. 각 계산을 한 줄씩 쓰고, "
                            "맨 마지막 줄에 '정답: <숫자>' 형식으로 답하라.")
            }
        ],
        temperature=0,
    )
    return resp.choices[0].message.content

# [ CoT 함수 - 확인코드 ]
# sample = df.iloc[1]["question"]
# print("문제:", sample)
# print("CoT 함수 답변:", ask_cot(sample))
# print(df.iloc[1]["question"], "→ 정답:", df.iloc[1]["answer"])


#=================================
# [ 전체 CoT 정답률 비교 ]
def extract_number(text: str):
    """답변에서 마지막 숫자를 정수로 반환(콤마 제거)."""
    nums = re.findall(r"-?\d[\d,]*", text.replace(" ", ""))
    return int(nums[-1].replace(",", "")) if nums else None

# direct_ok = cot_ok = 0
# for _, row in df.iterrows():
#     ans = int(row["answer"])
#     d = extract_number(ask_direct(row["question"]))   # 직접 답변의 숫자
#     c = extract_number(ask_cot(row["question"]))      # CoT 답변의 숫자
#     direct_ok += (d == ans)     # bool(True/False)은 1/0으로 더해진다
#     cot_ok += (c == ans)
#     print(f"{row['problem_id']} 정답={ans:>7} | 직접={d} {'O' if d==ans else 'X'}"
#           f" | CoT={c} {'O' if c==ans else 'X'}")

# n = len(df)
# print(f"\n직접 답변 정답률 : {direct_ok}/{n} = {direct_ok/n:.0%}")
# print(f"CoT  정답률      : {cot_ok}/{n} = {cot_ok/n:.0%}")


#=================================
#  자기검증(검산) 
def verify(question: str, cot_answer: str) -> str:
    """제출한 풀이를 모델에게 다시 검산시켜 신뢰도를 높인다."""
    resp = client.chat.completions.create(
        model=OPENAI_MODEL,
        messages=[
            {
                "role": "user",
                "content": (
                    f"[문제] {question}\n[제출한 풀이]\n{cot_answer}\n\n"
                    "위 풀이가 맞는지 다시 계산해 검산하라. "
                    "틀렸다면 올바른 값을, 맞다면 그대로 '정답: <숫자>'로 확정하라."
                )
            }
        ],
        temperature=0,
    )
    return resp.choices[0].message.content

q = df.iloc[1]["question"]

# 1단계: CoT로 푼다
first = ask_cot(q)
print("[1차 풀이]\n", first)

# 2단계: 그 풀이를 검산한다
print("\n[검산 결과]\n", verify(q, first))

# def ask(question: str) -> str:
#     """질문 문자열을 받아 LLM의 답변 텍스트를 돌려준다."""
#     resp = client.responses.create(
#         model=OPENAI_MODEL,
#         instructions="너는 한 문장으로만 답하는 무뚝뚝한 엔지니어다.",
#         input=question,
#     )

#     return resp.output_text






