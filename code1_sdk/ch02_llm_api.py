# 실행: python code/ch02_llm_api.py
import os, sys, pathlib
sys.path.append(str(pathlib.Path(__file__).resolve().parent))

from common import get_genai_client, GEMINI_MODEL
from google.genai import types

client = get_genai_client()

# 시스템 지시 없이 가장 단순하게 호출. temperature=0.7 로 다양한 홍보 문구를 유도.
resp = client.models.generate_content(
    model=GEMINI_MODEL,
    contents="우리쇼핑몰을 한 문장으로 홍보해줘.",
    config=types.GenerateContentConfig(temperature=0.0),
)
# print("답변:", resp.text)
# usage_metadata = 이번 호출에 쓴 토큰 수(prompt/응답/합계). 토큰이 곧 과금 기준이다.
# print("토큰:", resp.usage_metadata) 
#print(resp.usage_metadata)
# print(resp.candidates[0].content.parts[0].text)

#---------------------------
# OPENAI 연동 확인
# from openai import OpenAI
# oai = OpenAI()

# r = oai.chat.completions.create(
#     model="gpt-4o-mini",
#     messages=[
#         {"role": "system", "content": "너는 우리쇼핑몰 상담원이다."},
#         {"role": "user",   "content": "환불 얼마나 걸려요?"},
#     ],
# )
# print("[OpenAI]", r.choices[0].message.content)
# print("토큰:", r.usage)


#==========================================

def chat(system: str, user: str, temperature: float = 0.3) -> str:
    """시스템 지시(system)와 사용자 입력(user)을 받아 답변 텍스트를 돌려준다.

    핵심은 config 안의 두 가지다.
      - system_instruction: 모델의 '역할·말투'를 지정.
      - temperature: 생성의 무작위성(0=일관, 높을수록 다양).
    """
    resp = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=user,
        config=types.GenerateContentConfig(
            system_instruction=system, temperature=temperature),
    )
    return resp.text

q = "환불 얼마나 걸려요?"

# print("[친절한 상담원]")
# print(chat("너는 우리쇼핑몰의 친절한 CS 상담원이다. 존댓말로 간결히 답하라.", q))

# print("[무뚝뚝한 엔지니어]")
# print(chat("너는 무뚝뚝한 엔지니어다. 핵심만 한 줄로 답하라.", q))