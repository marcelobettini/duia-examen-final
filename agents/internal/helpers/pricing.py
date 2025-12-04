from bson import ObjectId
from config.mongodb import client
from config.settings import DB_NAME, PARTS_COLLECTION_NAME

db = client[DB_NAME]
col_parts = db[PARTS_COLLECTION_NAME]

def get_price(part_id: str) -> float:
    """
    Dado un internal_part_id, devuelve el precio actual del repuesto.
    Si no se encuentra devuelve 0 o None según prefieras.
    """

    try:
        doc = col_parts.find_one({"_id": ObjectId(part_id)})
        if not doc:
            return 0.0
        
        # El campo precio en la colección de partes se llama "price"
        return float(doc.get("price", 0.0))

    except Exception as e:
        # Si hay un error, podemos devolver 0 para no romper el sistema
        print(f"[get_price] Error buscando precio de {part_id}: {e}")
        return 0.0
