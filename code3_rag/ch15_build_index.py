
import sys, pathlib
sys.path.append(str(pathlib.Path(__file__).resolve().parent))
from common import get_embeddings, DOCS, DATA
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter

def load_and_chunk(filenames):
    """여러 PDF를 로드·청킹해 청크 리스트 반환."""
    docs = []
    for name in filenames:
        path = DOCS / name
        if not path.exists():
            raise SystemExit(f"[파일 없음] {path}")
        docs.extend(PyPDFLoader(str(path)).load())   # 여러 PDF를 한 리스트로 합침
    splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)
    chunks = splitter.split_documents(docs)          # 13강과 동일한 청킹
    print(f"문서 페이지: {len(docs)} / 청크: {len(chunks)}")
    return chunks

from langchain_community.vectorstores import FAISS

#emb = get_embeddings("gemini")
emb = get_embeddings("openai")
chunks = load_and_chunk(["제품매뉴얼_로봇청소기.pdf", "제품매뉴얼_스마트워치.pdf"])

# 청크 임베딩 + FAISS 인덱스 적재 (여기서 임베딩 API 비용 발생!)
vs = FAISS.from_documents(chunks, emb)



