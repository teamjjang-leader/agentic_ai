import sys, pathlib
sys.path.append(str(pathlib.Path(__file__).resolve().parent))
from common import get_chat, get_embeddings, DOCS
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS

def build_retriever():
    """정책 문서 2개를 통합 인덱싱한 retriever 반환."""
    docs = []
    for f in ["환불교환정책.pdf", "멤버십정책.pdf"]:
        docs.extend(PyPDFLoader(str(DOCS / f)).load())   # 두 문서를 한 인덱스로
    chunks = RecursiveCharacterTextSplitter(
        chunk_size=500, chunk_overlap=50).split_documents(docs)
    vs = FAISS.from_documents(chunks, get_embeddings())
    # as_retriever: 벡터스토어를 'k개를 찾아 주는 검색 객체'로 변환
    return vs.as_retriever(search_kwargs={"k": 4})

retriever = build_retriever()
docs = retriever.invoke("환불 며칠 걸려?")   # 질문 → 관련 청크 4개



from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough

PROMPT = ChatPromptTemplate.from_template(
    "너는 승승장구몰 CS 상담원이다.\n"
    "아래 [문서] 내용만 근거로 한국어로 정확히 답하라.\n"
    "문서에 없는 내용은 추측하지 말고 '제공된 문서에서 찾을 수 없습니다'라고 답하라.\n\n"
    "[문서]\n{context}\n\n[질문] {question}\n\n[답변]"
)

def format_docs(docs):
    """검색된 Document들의 본문을 한 덩어리 문자열(context)로 합친다."""
    return "\n\n".join(d.page_content for d in docs)


llm = get_chat(provider='openai',temperature=0)   # temperature=0: 같은 질문에 일관된 답(재현성)

rag_chain = (
    {"context": retriever | format_docs, "question": RunnablePassthrough()}
    | PROMPT
    | llm
    | StrOutputParser()
)

print(rag_chain.invoke("환불 며칠 걸려?"))

