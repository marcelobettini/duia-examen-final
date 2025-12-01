# agents/suppliers/supplier_embedding_utils.py
from sentence_transformers import SentenceTransformer
from config.settings import EMBEDDING_MODEL, EMBEDDING_FIELDS

model = SentenceTransformer(EMBEDDING_MODEL)

def create_query_embedding(normalized_item: dict):
    """
    Construye un embedding para la búsqueda de proveedores usando el mismo modelo y campos
    del pipeline de embeddings.
    """
    parts = []
    for field in EMBEDDING_FIELDS:
        val = normalized_item.get(field)
        if val:
            parts.append(str(val))

    text = " ".join(parts)
    return model.encode(text)
