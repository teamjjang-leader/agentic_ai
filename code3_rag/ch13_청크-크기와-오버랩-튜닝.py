from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from common import DOCS

docs = PyPDFLoader(str(DOCS / "환불교환정책.pdf")).load()
keyword = "환불"   # 같은 키워드가 포함된 청크 수로 '검색 명중률'을 가늠

# 비교할 (chunk_size, overlap) 조합들
configs = [(300, 0), (500, 50), (1000, 100)]

print(f"{'설정(size,overlap)':<22}{'청크수':>8}{'평균길이':>10}{'키워드포함':>12}")
for size, overlap in configs:
    splitter = RecursiveCharacterTextSplitter(chunk_size=size, chunk_overlap=overlap)
    chunks = splitter.split_documents(docs)
    n = len(chunks)
    avg_len = sum(len(c.page_content) for c in chunks) / n if n else 0
    hits = sum(1 for c in chunks if keyword in c.page_content)
    print(f"({size}, {overlap}){'':<10}{n:>8}{avg_len:>10.0f}{hits:>12}")