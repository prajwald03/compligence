# pyrefly: ignore [missing-import]
import chromadb
# pyrefly: ignore [missing-import]
from chromadb.utils import embedding_functions

CHROMA_DATA_PATH = "./data/chroma_db"

client = chromadb.PersistentClient(path=CHROMA_DATA_PATH)

# Using sentence-transformers for fast local embeddings
sentence_transformer_ef = embedding_functions.SentenceTransformerEmbeddingFunction(model_name="all-MiniLM-L6-v2")

collection = client.get_or_create_collection(
    name="company_policies",
    embedding_function=sentence_transformer_ef
)

def add_policy_chunks(chunks):
    """
    chunks: list of dicts with text and metadata
    """
    if not chunks:
        return
    ids = [chunk['id'] for chunk in chunks]
    documents = [chunk['text'] for chunk in chunks]
    metadatas = [chunk['metadata'] for chunk in chunks]
    collection.add(
        ids=ids,
        documents=documents,
        metadatas=metadatas
    )

def query_policies(query_text, n_results=5):
    results = collection.query(
        query_texts=[query_text],
        n_results=n_results
    )
    return results

def get_total_chunks():
    return collection.count()

def delete_policy_document(filename: str):
    collection.delete(where={"filename": filename})
