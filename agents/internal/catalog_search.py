from typing import TypedDict, List, Dict, Any
import numpy as np

from config.mongodb import client
from config.settings import DB_NAME, PARTS_COLLECTION_NAME, EMBEDDING_MODEL
from langchain_huggingface.embeddings import HuggingFaceEmbeddings
from agents.normalization import NormalizedItem
from agents.rerank import re_rank_candidates

# Modelo de embeddings (mismo que usaste para poblar la DB)
emb_model = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)

db = client[DB_NAME]
collection = db[PARTS_COLLECTION_NAME]


class CatalogCandidate(TypedDict, total=False):
    _id: Any
    part_name: str
    category: str
    brand: str
    vehicle_make: str
    vehicle_model: str
    year_range: str
    price: float
    stock: int
    score: float  # similitud


class SearchResult(TypedDict, total=False):
    item: NormalizedItem
    candidates: List[CatalogCandidate]


def cosine_similarity(a: List[float], b: List[float]) -> float:
    a_vec = np.array(a, dtype=float)
    b_vec = np.array(b, dtype=float)

    denom = (np.linalg.norm(a_vec) * np.linalg.norm(b_vec))
    if denom == 0:
        return 0.0
    return float(np.dot(a_vec, b_vec) / denom)


def search_for_normalized_item(
    item: NormalizedItem,
    top_k: int = 3,
) -> SearchResult:
    """
    Busca candidatos en la colección de MongoDB para un ítem normalizado.
    Hace:
      - Embedding del semantic_query
      - Filtro por vehicle_make + vehicle_model
      - Ranking por similitud coseno
    """

    semantic_query = item.get("semantic_query", "")
    if not semantic_query:
        return {"item": item, "candidates": []}

    # 1) Embedding del query
    query_embedding = emb_model.embed_query(semantic_query)

    # 2) Filtro estructural mínimo por marca y modelo de vehículo
    filters: Dict[str, Any] = {
        "vehicle_make": item.get("vehicle_make"),
        "vehicle_model": item.get("vehicle_model"),
    }

    docs = list(collection.find(filters))

    scored: List[CatalogCandidate] = []
    for doc in docs:
        doc_embedding = doc.get("embedding")
        if not doc_embedding:
            continue

        score = cosine_similarity(query_embedding, doc_embedding)

        scored.append(
            CatalogCandidate(
                _id=str(doc.get("_id")),
                part_name=doc.get("part_name", ""),
                category=doc.get("category", ""),
                brand=doc.get("brand", ""),
                vehicle_make=doc.get("vehicle_make", ""),
                vehicle_model=doc.get("vehicle_model", ""),
                year_range=doc.get("year_range", ""),
                price=doc.get("price", 0),
                stock=doc.get("stock", 0),
                score=score,
            )
        )

    scored.sort(key=lambda c: c["score"], reverse=True) # type: ignore
    candidates = scored[:top_k]

    # Rerank usando reglas adicionales
    reranked = re_rank_candidates(item, scored, strict_category=True) # type: ignore

    # Threshold mínimo de score
    filtered = [c for c in reranked if c["final_score"] >= 0.5] # ajustar según necesidad, más alto minimiza falsos positivos pero podría omitir piezas poco comunes

    return {
        "item": item,
        "candidates": filtered, # type: ignore
    }
