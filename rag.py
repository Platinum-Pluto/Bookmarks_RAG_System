from langchain_huggingface import HuggingFaceEmbeddings
from data_digest import load_file
from langchain_qdrant import QdrantVectorStore, FastEmbedSparse, RetrievalMode
from qdrant_client import QdrantClient, models
from qdrant_client.htto.models import Distance, VectorParams, SparseVectorParams


class PlatinumPipeline:
    def __init__(self):
        self.embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
        self.sparse_embeddings = FastEmbedSparse(model_name="Qdrant/bm25")
        self.client = QdrantClient(":memory:")
        self.client.create_collection(
            collection_name="my_documents",
            vectors_config={"dense": VectorParams(size=3072, distance=Distance.COSINE)},
            sparse_vectors_config={"sparse": SparseVectorParams(index=models.SparseIndexParams(on_disk=False))},
        )
        self.vector_store = QdrantVectorStore(
            client = self.client,
            collection_name = "bookmarker_rag",
            embedding_function=self.embeddings,
            sparse_embedding = self.sparse_embeddings,
            retrieval_mode = RetrievalMode.HYBRID,
            vector_name = "dense",
            sparse_vector_name = "sparse",
        )
        self.load_and_process_documents()

    def load_and_process_documents(self):
        documents, ids = load_file()
        self.vector_store.add_documents(documents=documents, ids = ids)

    
    def launch_query(self, query, top_k = 10):
        results = self.vector_store.similarity_search(query, k=top_k)
        """names = []
        urls = []
        for doc in results:
            names.append(doc.metadata.get("name"))
            urls.append(doc.metadata.get("url"))"""
        return results



