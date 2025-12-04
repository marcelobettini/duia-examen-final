from langchain_huggingface.embeddings import HuggingFaceEmbeddings
from config.settings import EMBEDDING_MODEL

# Singleton para el servicio de embeddings o te morfa la memoria como un poseído
class EmbeddingService:
    _instance = None

    @staticmethod
    def get_instance():
        if EmbeddingService._instance is None:
            EmbeddingService._instance = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)
        return EmbeddingService._instance
