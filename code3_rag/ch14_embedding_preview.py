import sys, pathlib
sys.path.append(str(pathlib.Path(__file__).resolve().parent))
from common import get_embeddings

emb = get_embeddings(provider='openai')   # GoogleGenerativeAIEmbeddings (gemini-embedding-001, 768차원)
v = emb.embed_query("환불은 며칠 걸려요?")   # 문장 한 개 → 벡터

# print("벡터 차원:", len(v))     # 768
# print("앞 5개 값:", v[:5])     # 768 중에 5개만 확인

#-------------------------------------------------
import pandas as pd
from common import DATA

df = pd.read_csv(DATA / "faq.csv")
questions = df["question"].tolist()   # FAQ 질문 10개

# 여러 문장을 '한 번에' 변환 → 요청 수·비용 절감 (백엔드 기본기)
doc_vectors = emb.embed_documents(questions)
# print("임베딩한 FAQ 수:", len(doc_vectors))      # 10
# print("벡터 차원:", len(doc_vectors[0]))          # 768


'''
# 벡터를 직접 들여다보기
v1 = emb.embed_query("환불")
v2 = emb.embed_query("돈 돌려받기")
v3 = emb.embed_query("로봇청소기")

# (다음 절에서 코사인 유사도로 비교하지만, 미리 감만)
# v1, v2는 비슷한 숫자 패턴, v3는 다른 패턴일 것
print("환불 앞 3개:", v1[:3])
print("돈돌려받기 앞 3개:", v2[:3])   # v1과 비슷
print("로봇청소기 앞 3개:", v3[:3])   # v1과 다름
'''