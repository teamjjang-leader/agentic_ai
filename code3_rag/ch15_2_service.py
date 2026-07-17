
from langchain_community.vectorstores import FAISS
import sys, pathlib
sys.path.append(str(pathlib.Path(__file__).resolve().parent))
from common import get_embeddings, DOCS, DATA


emb = get_embeddings("openai")

vs = FAISS.load_local(DATA/"faiss_index", emb, allow_dangerous_deserialization=True)  # 1회
def search(question):
    return vs.similarity_search(question, k=3)   # 요청마다 (빠름, 공짜)


query = "로봇청소기 물걸레 되나요?"
results = search(query)

print(f"[검색] {query}")
for i, d in enumerate(results, 1):
    src = d.metadata.get("source", "?").split("/")[-1]
    print(f"\n[{i}] (출처: {src} p.{d.metadata.get('page')})")
    print(d.page_content[:150], "...")

print("=" * 50)
scored = vs.similarity_search_with_score(query, k=3)
print("[점수와 함께] (FAISS 점수는 작을수록 가까움)")
print(len(scored))

for d, score in scored:
    print(f"  거리 {score:.3f} | {d.page_content[:50]} ...")