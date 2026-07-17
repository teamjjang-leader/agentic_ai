import sys, pathlib
sys.path.append(str(pathlib.Path(__file__).resolve().parent))
from common import DOCS,DATA            # DOCS = data/docs 폴더 경로

# 1. CSVLoader — 한 행 = 한 Document
from langchain_community.document_loaders import CSVLoader

loader = CSVLoader(file_path=str(DATA / "faq.csv"), encoding="utf-8-sig")
csv_docs = loader.load()

# 2. TextLoader — 일반 텍스트
from langchain_community.document_loaders import TextLoader

text_docs = TextLoader(str(DATA /"notice.txt"), encoding="utf-8").load()


# 3. MarkdownHeaderTextSplitter — 마크다운
from langchain_text_splitters import MarkdownHeaderTextSplitter

# 1) .md 파일 읽기
file_path = str(DATA / "refund_policy.md") 
with open(file_path, "r", encoding="utf-8") as f:
    markdown = f.read()

# 2) 헤더 기준 스플리터 정의
headers_to_split_on = [
    ("#", "섹션"),
    # ("##", "소제목"),  # 더 세분화하고 싶다면 주석 해제
]

splitter = MarkdownHeaderTextSplitter(headers_to_split_on=headers_to_split_on)

# 3) 청킹 실행
md_docs = splitter.split_text(markdown)

#-------------------------
def show_docs(title, docs):
	for d in docs[:2]:
		print("page_content:", d.page_content[:80])
		print("metadata    :", d.metadata)

# PDF, CSV, 텍스트, 마크다운 — 모두 page_content + metadata!
show_docs("CSV", csv_docs)
show_docs("텍스트", text_docs)
show_docs("마크다운", md_docs)