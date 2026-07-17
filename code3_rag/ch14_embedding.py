import pandas as pd
import numpy as np
from common import get_embeddings, DATA

df = pd.read_csv(DATA / "faq.csv")
questions = df["question"].tolist()
#print("FAQ 질문 수:", len(questions))

emb = get_embeddings('openai')
#emb = get_embeddings('gemini')
doc_vectors = emb.embed_documents(questions)   # FAQ 질문들 → 벡터 (배치)
#print("첫번째 질문 벡터:", doc_vectors[0][:5])   # 첫번째 질문 벡터값 중 5개 요소만 출력

user_q = "돈 언제 돌려받아요?"   # '환불'이라는 단어가 전혀 없다!
q_vec = emb.embed_query(user_q)   # 질문 한 개는 embed_query로
#print("질문 벡터:", q_vec[:5])   # 질문 벡터값 중 5개 요소만 출력

def cosine(a, b) -> float:
  a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
  denom = np.linalg.norm(a) * np.linalg.norm(b)
  return float(a @ b / denom) if denom else 0.0

# 질문 벡터 vs 각 FAQ 벡터의 코사인 유사도를 모두 계산
scores = [cosine(q_vec, dv) for dv in doc_vectors]
best = int(np.argmax(scores))   # 유사도가 가장 높은 FAQ의 인덱스

print(f"질문: {user_q}")
print(f"가장 비슷한 FAQ(유사도 {scores[best]:.3f}):")
print("  Q:", df.iloc[best]["question"])
print("  A:", df.iloc[best]["answer"])

"""
[openai - OPENAI_EMBED_MODEL=text-embedding-3-small]
질문: 돈 언제 돌려받아요?
가장 비슷한 FAQ(유사도 0.385):
  Q: 재고가 없는 상품은 언제 들어오나요?
  A: 재입고 알림 신청 시 입고되는 즉시 알림을 보내드립니다.

[openai - OPENAI_EMBED_MODEL=text-embedding-3-large]  
질문: 돈 언제 돌려받아요?
가장 비슷한 FAQ(유사도 0.541):
  Q: 환불은 언제 처리되나요?
  A: 반품 상품 회수 확인 후 3영업일 이내 결제수단으로 환불됩니다.
  
[gemini]  
질문: 돈 언제 돌려받아요?
가장 비슷한 FAQ(유사도 0.754):
  Q: 환불은 언제 처리되나요?
  A: 반품 상품 회수 확인 후 3영업일 이내 결제수단으로 환불됩니다.

(2026.06)
임배딩은 openai에서는 small -> large 로 변경
또는 gemini 유사도가 좋은듯
"""


#-------------------------------------------------
# 상위 k개 + sklearn으로

from sklearn.metrics.pairwise import cosine_similarity

# 질문 1개 vs 전체 → 유사도 배열 (행렬 연산, 빠름)
sims = cosine_similarity([q_vec], doc_vectors)[0]

# 유사도 내림차순 정렬 후 상위 3개 인덱스
top_k = sims.argsort()[::-1][:3]

print("Top-3 유사 FAQ:")
for rank, idx in enumerate(top_k, 1):
    print(f"  {rank}. ({sims[idx]:.3f}) {df.iloc[idx]['question']}")