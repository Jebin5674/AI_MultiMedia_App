import chromadb
from chromadb.utils import embedding_functions
from langchain_text_splitters import RecursiveCharacterTextSplitter
import uuid

# Use a free, local embedding model (runs on your CPU)
default_ef = embedding_functions.SentenceTransformerEmbeddingFunction(model_name="all-MiniLM-L6-v2")

# Initialize ChromaDB (it will create a folder 'chroma_db' in your project)
chroma_client = chromadb.PersistentClient(path="./chroma_db")
collection = chroma_client.get_or_create_collection(name="multimedia_contents", embedding_function=default_ef)

def save_to_vector_db(text: str, metadata: dict):
    if not text.strip(): # Skip if text is empty
        return
    
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=100)
    chunks = text_splitter.split_text(text)
    
    if not chunks: # Skip if no chunks created
        return

    ids = [str(uuid.uuid4()) for _ in chunks]
    metadatas = [metadata for _ in chunks]
    
    collection.add(
        documents=chunks,
        ids=ids,
        metadatas=metadatas
    )

def save_segments_to_db(segments: list, file_name: str):
    if not segments: # Skip if no segments found
        return
        
    for seg in segments:
        # Only add if segment has text
        if seg.get('text', '').strip():
            collection.add(
                documents=[seg['text']],
                ids=[str(uuid.uuid4())],
                metadatas=[{
                    "file_name": file_name,
                    "start": seg['start'],
                    "end": seg['end'],
                    "type": "multimedia"
                }]
            )

def get_all_text_for_file(file_name: str):
    """Fetches all documents belonging to a specific file from ChromaDB."""
    try:
        # We search by the metadata 'file_name' we saved earlier
        results = collection.get(
            where={"file_name": file_name},
            include=["documents", "metadatas"]
        )
        return results
    except Exception as e:
        print(f"Database Fetch Error: {e}")
        return None

def search_vectors(query: str, n_results: int = 5):
    """Finds the most relevant chunks for a question."""
    return collection.query(query_texts=[query], n_results=n_results)