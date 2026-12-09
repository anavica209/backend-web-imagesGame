import os


def get_embeddings():
    if os.getenv("OPENAI_API_KEY"):
        try:
            from langchain_openai import OpenAIEmbeddings
        except ImportError as exc:
            raise ImportError(
                "Para usar OPENAI_API_KEY con embeddings, instale langchain-openai."
            ) from exc
        return OpenAIEmbeddings()

    try:
        from langchain_huggingface import HuggingFaceEmbeddings
    except ImportError as exc:
        raise ImportError(
            "No se pudo importar HuggingFaceEmbeddings. Instale langchain-huggingface y sentence-transformers."
        ) from exc
    return HuggingFaceEmbeddings(model="sentence-transformers/all-MiniLM-L6-v2")
