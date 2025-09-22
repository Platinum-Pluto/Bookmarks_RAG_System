from langchain_huggingface import HuggingFaceEmbeddings
from langchain_qdrant import QdrantVectorStore, FastEmbedSparse, RetrievalMode
from qdrant_client import QdrantClient, models
from qdrant_client.http.models import Distance, VectorParams, SparseVectorParams


class PlatinumPipeline:
    def __init__(self):
        print("Initializing PlatinumPipeline")
        self.embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
        print("HuggingFaceEmbeddings initialized")
        self.sparse_embeddings = FastEmbedSparse(model_name="Qdrant/bm25")
        print("FastEmbedSparse initialized")
        self.client = QdrantClient(":memory:")
        print("QdrantClient initialized")
        self.client.create_collection(
            collection_name="bookmarker_rag",
            vectors_config={"dense": VectorParams(size=384, distance=Distance.COSINE)},
            sparse_vectors_config={"sparse": SparseVectorParams(index=models.SparseIndexParams(on_disk=False))},
        )
        print("Collection 'bookmarker_rag' created")
        self.vector_store = QdrantVectorStore(
                client = self.client,
                collection_name = "bookmarker_rag",
                embedding=self.embeddings,
                sparse_embedding = self.sparse_embeddings,
                retrieval_mode = RetrievalMode.HYBRID,
                vector_name = "dense",
                sparse_vector_name = "sparse",
        )
        print("QdrantVectorStore initialized")
        self.load_and_process_documents()
        print("PlatinumPipeline initialization complete")

    def load_and_process_documents(self, file = "bookmarkers.json"):
        print(f"Starting load_and_process_documents with file: {file}")
        if file is None:
            print("No file uploaded.")
            return "No file uploaded."
        try:
            documents, ids = load_json(file)
            print(f"load_json returned {len(documents)} documents and {len(ids)} ids")
            if not documents:
                print("No documents to add to vector store.")
                return "No documents processed."
            self.vector_store.add_documents(documents=documents, ids = ids)
            print("Successfully processed documents and added to vector store.")
            return "Successfully processed"
        except Exception as e:
            print(f"An error occurred during document loading and processing: {e}")
            return f"An error occurred: {e}"


    def launch_query(self, query, top_k = 10):
        print(f"Launching query: {query}")
        results = self.vector_store.similarity_search(query, k=top_k)
        print(f"Search results: {results}")
        formatted_lines = []
        formatted_lines.append(f"| Title | → | Url |")
        for doc in results:
            print(f"Processing document: {doc}")
            name = doc.metadata.get("name")
            url = doc.metadata.get("url")
            formatted_lines.append(f"| {name} | → | {url} |")

        formatted_str = "\n".join(formatted_lines)
        print(f"Formatted results: {formatted_str}")

        return formatted_str