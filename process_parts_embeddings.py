import json
from pathlib import Path
from config.settings import EMBEDDING_MODEL, DB_NAME, PARTS_COLLECTION_NAME
from config.mongodb import client
from langchain_huggingface.embeddings import HuggingFaceEmbeddings

# --- Configuración del modelo ---
model = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)

# --- Normalización consistente ---
def normalize_text(value: str) -> str:
    """Convierte texto a minúsculas y elimina espacios innecesarios."""
    if isinstance(value, str):
        return value.lower().strip()
    return value

# --- Función para leer JSON ---
def load_json(file_path):
    file_path = Path(file_path)
    if not file_path.exists():
        raise FileNotFoundError(f"Archivo no encontrado: {file_path}")

    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    # 🔥 Normalizamos todos los campos relevantes del JSON
    for record in data:
        for key in ["part_name", "brand", "vehicle_make", "vehicle_model", "category", "year_range"]:
            if key in record:
                record[key] = normalize_text(record[key])

    return data

# --- Construcción del texto a embedir ---
def build_text_for_embedding(record):
    part_name = record.get("part_name", "")
    vehicle_make = record.get("vehicle_make", "")
    vehicle_model = record.get("vehicle_model", "")

    text = f"{part_name} compatible con {vehicle_make} {vehicle_model}"
    return text

# --- Generar embeddings ---
def generate_embeddings(data):
    processed = []
    for record in data:
        text = build_text_for_embedding(record)
        embedding = model.embed_query(text)
        new_record = record.copy()
        new_record["embedding"] = embedding
        processed.append(new_record)
    return processed

# --- Guardar en MongoDB ---
def save_to_mongo(processed_data, db_name=DB_NAME, collection_name=PARTS_COLLECTION_NAME):
    db = client[db_name]
    collection = db[collection_name]
    collection.drop()  # limpiar colección
    result = collection.insert_many(processed_data)
    print(f"{len(result.inserted_ids)} registros insertados en '{collection_name}'.")

# --- Main ---
def main():
    json_path = "mock_data/spare_parts.json"
    print("Cargando JSON...")
    data = load_json(json_path)

    print(f"{len(data)} registros cargados. Generando embeddings...")
    processed_data = generate_embeddings(data)

    print("Guardando datos procesados en MongoDB...")
    save_to_mongo(processed_data)

    print("Proceso finalizado correctamente.")

if __name__ == "__main__":
    main()
