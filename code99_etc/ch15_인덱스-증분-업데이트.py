from langchain_community.document_loaders import PyPDFLoader
from langchain_community.vectorstores import FAISS
from langchain_text_splitters import RecursiveCharacterTextSplitter

from common import DOCS, DATA, get_embeddings

INDEX_DIR = str(DATA / "faiss_index")   # FAISS 인덱스 저장 경로
emb = get_embeddings()                  # 임베딩 모델 (공통 설정 재사용)


def chunk_pdf(filename):
    """PDF를 로드해 청크로 나누고, metadata에 source(파일명)를 보존한다."""
    docs = PyPDFLoader(str(DOCS / filename)).load()
    splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)
    chunks = splitter.split_documents(docs)
    for d in chunks:
        d.metadata["source"] = filename
    return chunks


# 1단계: 환불정책으로 최초 인덱싱 + 저장
base_chunks = chunk_pdf("환불교환정책.pdf")
vs = FAISS.from_documents(base_chunks, emb)   # 환불 청크만 임베딩
vs.save_local(INDEX_DIR)

# 2단계: 나중에 멤버십정책만 증분 추가 (서버 재시작 가정)
vs2 = FAISS.load_local(INDEX_DIR, emb, allow_dangerous_deserialization=True)  # 기존 로드
new_chunks = chunk_pdf("멤버십정책.pdf")
vs2.add_documents(new_chunks)    # 새 청크만 임베딩해 덧붙임 (기존은 재계산 X!)
vs2.save_local(INDEX_DIR)        # 갱신된 인덱스 재저장

q = "VIP 등급 조건은?"

# 증분 전 (환불정책만 있을 때) — 멤버십 지식 없음
before = vs.similarity_search(q, k=2)
# → 환불 관련 청크만 나옴 (멤버십 답을 못 찾음)
print("증분 전 검색 결과:")
for i, doc in enumerate(before, start=1):
    text = doc.page_content[:60].replace("\n", " ").strip()
    print(f"[{i}] (출처: {doc.metadata['source']}) {text} ...")

# 증분 후 (멤버십 추가됨) — 멤버십 지식 검색됨
after = vs2.similarity_search(q, k=2)
# → 멤버십정책 청크가 나옴!
print("\n증분 후 검색 결과:")
for i, doc in enumerate(after, start=1):
    text = doc.page_content[:60].replace("\n", " ").strip()
    print(f"[{i}] (출처: {doc.metadata['source']}) {text} ...")


#-------------------------
#  기존 지식은 유지된다
# 멤버십을 추가한 뒤에도 환불 지식은 그대로
keep = vs2.similarity_search("환불은 며칠 걸리나요?", k=2)
print('='*100)
print("환불 관련 검색:", len(keep), "건")   # 여전히 검색됨!