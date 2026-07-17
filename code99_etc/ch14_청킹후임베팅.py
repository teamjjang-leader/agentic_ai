from common import get_embeddings, DOCS
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
import numpy as np

# ① 긴 문서 로드
docs = PyPDFLoader(str(DOCS / "직원핸드북.pdf")).load()
full_text = "\n".join(d.page_content for d in docs)
print(f"전체 길이: {len(full_text):,}자")   # 매우 김!

# ② 청킹 (13강)
splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)
chunks = splitter.split_documents(docs)
chunk_texts = [c.page_content for c in chunks]

# ③ 청크별 임베딩 (배치)
emb = get_embeddings()
chunk_vectors = emb.embed_documents(chunk_texts)   # 청크들을 한 번에 벡터화
store = list(zip(chunk_texts, chunk_vectors))      # (텍스트, 벡터) 쌍 보관
print(f"청크 {len(store)}개 벡터 보관")

#==============================
def cosine(a, b) -> float:
  a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
  denom = np.linalg.norm(a) * np.linalg.norm(b)
  return float(a @ b / denom) if denom else 0.0

user_q = "연차 휴가는 며칠까지 쓸 수 있나요?"
q_vec = emb.embed_query(user_q)

# 질문 벡터와 모든 청크 벡터의 유사도 → 가장 높은 청크가 답의 근거
scores = [cosine(q_vec, v) for _, v in store]
order = np.argsort(scores)[::-1][:3]   # 상위 3개

print(f"질문: {user_q}")
for rank, idx in enumerate(order, 1):
	text = chunk_texts[idx].replace("\n", " ")
	print(f"  {rank}. (유사도 {scores[idx]:.3f}) {text[:90]} ...")