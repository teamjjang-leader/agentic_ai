import sys, pathlib, json
sys.path.append(str(pathlib.Path(__file__).resolve().parent))

import pandas as pd


from common import get_openai_client, OPENAI_MODEL, DATA

client = get_openai_client()

df = pd.read_csv(DATA / "cs_inquiries.csv")

ROLE = (
    "너는 승승장구몰의 친절한 CS 상담원이다. "
    "고객 문의에 존댓말로 공감하며 간결하게 답하라. "
    "확실하지 않은 정보는 '확인 후 안내드리겠습니다'라고 답하라."
)

# ------------------
# 고객 응대
# ------------------
def reply(content: str) -> str:
    resp = client.chat.completions.create(
        model=OPENAI_MODEL,
        messages=[
            {
                "role": "user",
                "content": f"고객 문의: {content}"
            }
        ],
    )
    return resp.choices[0].message.content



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
        messages=[
        {
            "role": "user",
            "content": prompt  # 기존의 input 대신 messages 내부의 content로 전달합니다.
        }
        ],
        temperature=0
    )

       
    out = resp.choices[0].message.content

    for c in CATEGORIES:
        if c in out:
            return c

    return "기타"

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