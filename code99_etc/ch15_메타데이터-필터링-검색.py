


import shutil

from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter

from common import DOCS, get_chat, get_embeddings, CHROMA_DIR

# 1. metadata에 출처 보존
def load_and_chunk(filenames):
    """각 청크 metadata에 source(파일명)를 보존한다."""
    chunks = []
    splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)
    for name in filenames:
        docs = PyPDFLoader(str(DOCS / name)).load()
        parts = splitter.split_documents(docs)
        # PyPDFLoader의 source는 전체 경로 → 필터 키로 쓰기 좋게 '파일명'으로 정규화
        for d in parts:
            d.metadata["source"] = name   # 예: "멤버십정책.pdf"
        chunks.extend(parts)
    return chunks


# 2. Chroma로 인덱싱
from langchain_community.vectorstores import Chroma

# 재실행 시 같은 청크가 중복 저장되어 검색 결과가 반복되므로, 기존 인덱스를 지우고 새로 만든다.
if CHROMA_DIR.exists():
    shutil.rmtree(CHROMA_DIR)

chunks = load_and_chunk(["환불교환정책.pdf", "멤버십정책.pdf", "직원핸드북.pdf"])
vs = Chroma.from_documents(chunks, get_embeddings(), persist_directory=str(CHROMA_DIR))


# 3. 필터로 범위 좁히기
def search_in_doc(vs, query, source=None, k=3):
    """source 지정 시 해당 문서 안에서만, 미지정 시 전체에서 검색한다."""
    flt = {"source": source} if source else None
    return vs.similarity_search(query, k=k, filter=flt)


# ---------------------------------------------------
# [1] 출력 확인
# def print_results(results):
#     """검색 결과를 [번호] (출처: 파일명) 본문 형식으로 출력한다."""
#     for i, doc in enumerate(results, start=1):
#         text = doc.page_content[:60].replace("\n", " ").strip()
#         print(f"[{i}] (출처: {doc.metadata['source']}) {text} ...")

# # ① 필터 없이 전체 검색 — 엉뚱한 문서가 섞일 수 있음
# result1 = search_in_doc(vs, "VIP 등급 혜택은?")
# print('[필터 없음 — 전체 검색]')
# print_results(result1)

# print()

# # ② 멤버십정책.pdf 안에서만 — 정확히 그 문서 청크만 후보
# result2 = search_in_doc(vs, "VIP 등급 혜택은?", source="멤버십정책.pdf")
# print('[필터: 멤버십정책.pdf 안에서만]')
# print_results(result2)


# ---------------------------------------------------
# [2] 필터 + LLM 답변 출력 확인
docs = search_in_doc(vs, "VIP 등급 혜택은?", source="멤버십정책.pdf", k=3)
context = "\n\n".join(d.page_content for d in docs)
llm = get_chat(temperature=0.0)
answer = llm.invoke(f"아래 [문서]만 근거로 한국어로 답하라.\n\n[문서]\n{context}\n\n[질문] VIP 등급 혜택은?").content
print(answer)

