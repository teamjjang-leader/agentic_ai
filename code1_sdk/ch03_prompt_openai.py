import sys, pathlib, json
sys.path.append(str(pathlib.Path(__file__).resolve().parent))
sys.stdout.reconfigure(encoding="utf-8")  # Windows 콘솔에서 한글 깨짐 방지

import pandas as pd

df = pd.read_csv(DATA / "cs_inquiries.csv")
# ----------------------------------------
# [0] 데이타 확인
# print("문의 건수:", len(df))
# print(df[["content", "category_hint"]].head(3).to_string(index=False))
# print('='*50)


from common import get_openai_client, OPENAI_MODEL, DATA

client = get_openai_client()

#=====================================
# [ 역할지정 ]
ROLE = (
    "너는 우리쇼핑몰의 친절한 CS 상담원이다. "
    "고객 문의에 존댓말로 공감하며 간결하게 답하라. "
    "확실하지 않은 정보는 '확인 후 안내드리겠습니다'라고 답하라."
)

def reply(content: str) -> str:
    resp = client.chat.completions.create(
        model=OPENAI_MODEL,                          # ① 모델
        messages=[
            {"role": "system", "content": ROLE},              # 역할/지시/맥락 설정
            {"role": "user", "content": f"고객 문의: {content}"},  # 실제 데이터
        ],
        temperature=0.3,
    )
    return resp.choices[0].message.content

sample = df.iloc[0]["content"]
print("문의:", sample)
print("답변:", reply(sample))
print('='*50)

#=====================================
# [ A FEW SHOT ]

CATEGORIES = ["배송", "환불", "교환", "결제", "상품문의", "칭찬", "불만"]

FEWSHOT = """다음 고객 문의를 아래 7개 중 정확히 하나로 분류하라.
카테고리: 배송 / 환불 / 교환 / 결제 / 상품문의 / 칭찬 / 불만

카테고리 이름 한 단어만 출력하라.

[예시]
문의: 반품하면 배송비는 누가 부담하나요? → 환불
문의: 색상이 사진과 달라요. 다른 색으로 바꿔주세요. → 교환
문의: 상담원분이 정말 친절하셨어요. 감사합니다. → 칭찬
문의: 카드가 두 번 청구됐어요. → 결제
"""

def classify(content: str) -> str:
    prompt = f"""
        {FEWSHOT}

        [분류할 문의]
        문의: {content}
        """

    resp = client.chat.completions.create(
        model=OPENAI_MODEL,
        messages=[ {
                    "role": "user",
                    "content": prompt  # 기존의 input 대신 messages 내부의 content로 전달합니다.
                }],
        temperature=0
    )       
    out = resp.choices[0].message.content

    for c in CATEGORIES:
        if c in out:
            return c
    return "기타"

# 60건 전부 분류 → 정답 라벨(category_hint)과 비교
# df["pred"] = df["content"].apply(classify)
# 확인용으로 5개만 실행해본다.
df["pred"] = df["content"].head().apply(classify)
print(df[["content", "pred"]].head().to_string(index=False))
print('='*50)

# 정확도 확인 (head 5건 기준, category_hint 컬럼이 있는 경우)
if "category_hint" in df.columns:
    head_df = df.head()
    correct = (head_df["pred"] == head_df["category_hint"]).sum()
    print(f"분류 정확도(5건): {correct/len(head_df):.1%}  ({correct}/{len(head_df)})")
    print('='*50)


# ======================================
# [ JSON  구조 출력]
def triage(content: str) -> dict:
    # prompt 문자열 정의
    prompt = (
        "다음 고객 문의를 분석하라.\n"
        "JSON으로만 응답하라.\n"
        "필드:\n"
        "- category : 배송/환불/교환/결제/상품문의/칭찬/불만 중 하나\n"
        "- urgent : true 또는 false\n"
        "- summary : 20자 이내 한국어\n\n"
        f"문의: {content}"
    )

    # OpenAI SDK 형식으로 호출
    resp = client.chat.completions.create(
        model=OPENAI_MODEL,
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ],
        # JSON Schema를 지정하는 OpenAI 규격입니다.
        response_format={
            "type": "json_schema",
            "json_schema": {
                "name": "triage",
                "strict": True,  # OpenAI에서 스키마를 엄격히 준수하도록 설정
                "schema": {
                    "type": "object",
                    "properties": {
                        "category": {"type": "string"},
                        "urgent": {"type": "boolean"},
                        "summary": {"type": "string"}
                    },
                    "required": ["category", "urgent", "summary"],
                    "additionalProperties": False
                }
            }
        }
    )

    return json.loads(resp.choices[0].message.content)

r = triage("어제 받은 제품이 박살나서 왔어요. 당장 환불해주세요!")

print(r)
print("긴급?", r["urgent"])
print("분류:", r["category"])