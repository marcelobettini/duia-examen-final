#embedding search:
from langchain_huggingface.embeddings import HuggingFaceEmbeddings
from config.settings import EMBEDDING_MODEL
from config.mongodb import client
import numpy as np
# Instanciamos el modelo
embed_model = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)

# Generamos embedding

def get_parts(user_input: str, top_k: int = 3):
    query_embedding = embed_model.embed_query(user_input)
    query_embedding = np.array(query_embedding, dtype=np.float32)
    
    db = client["spare_parts_db"]
    collection = db["parts"]

    docs = list(collection.find({}))

    def cosine_similarity(vec1, vec2):
        return np.dot(vec1, vec2) / (np.linalg.norm(vec1) * np.linalg.norm(vec2))

    # Lista con (documento, score)
    similarities = []
    for doc in docs:
        embedding = np.array(doc["embedding"], dtype=np.float32)
        score = cosine_similarity(query_embedding, embedding)
        similarities.append((doc, score))

    # Ordenamos y top_k
    similarities.sort(key=lambda x: x[1], reverse=True)
    top_k_docs = similarities[:top_k]
    top_k_ids = [doc["_id"] for doc, score in top_k_docs]

    # Recuperamos documentos completos
    results = list(collection.find({"_id": {"$in": top_k_ids}}))
    results_sorted = sorted(results, key=lambda d: top_k_ids.index(d["_id"]))

    # --- Imprimir en consola ---
    print("\nTop-3 repuestos encontrados:")
    for i, (doc, (_, score)) in enumerate(zip(results_sorted, top_k_docs), 1):
        print(f"{i}. {doc['part_name']} {doc['brand']} ({doc['vehicle_make']} {doc['vehicle_model']} {doc['year_range']})  "
              f"Stock: {doc['stock']}, Price: {doc['price']} - Score: {score:.4f}")

    # --- Preparar respuesta JSON ---
    # --- Preparar respuesta JSON ---
    response = []
    for doc, (_, score) in zip(results_sorted, top_k_docs):
        response.append({
            "id": str(doc["_id"]),
            "part_name": doc["part_name"],
            "brand": doc["brand"],
            "vehicle_make": doc["vehicle_make"],
            "vehicle_model": doc["vehicle_model"],
            "year_range": doc["year_range"],
            "stock": doc["stock"],
            "price": doc["price"],
            "score": float(score)  # <-- convertimos numpy.float32 a float nativo
        })
    return response
