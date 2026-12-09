from pathlib import Path

from dotenv import load_dotenv
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import Chroma

from geom_challenges.services.embedding_service import get_embeddings

load_dotenv()

BASE_DIR = Path(__file__).resolve().parents[2]
PDF_DIR = BASE_DIR / "pdf_files"
PERSIST_DIR = Path(__file__).resolve().parents[1] / "vector_store"


def load_pdf_documents(pdf_dir: Path):
    documents = []
    if not pdf_dir.exists():
        raise FileNotFoundError(f"No se encuentra el directorio de PDFs: {pdf_dir}")

    for pdf_path in sorted(pdf_dir.glob("*.pdf")):
        loader = PyPDFLoader(str(pdf_path))
        documents.extend(loader.load())

    return documents


def create_vector_store():
    documents = load_pdf_documents(PDF_DIR)
    splitter = RecursiveCharacterTextSplitter(chunk_size=800, chunk_overlap=120)
    docs = splitter.split_documents(documents)
    vectordb = Chroma.from_documents(
        docs,
        embedding=get_embeddings(),
        persist_directory=str(PERSIST_DIR),
        collection_name="magic_eye_support",
    )
    vectordb.persist()
    return vectordb


if __name__ == "__main__":
    store = create_vector_store()
    print(f"Vector store persistido en: {PERSIST_DIR}")
