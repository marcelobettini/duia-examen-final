from dotenv import load_dotenv

load_dotenv()

# Configuración de la base de datos
DB_NAME = "spare_parts_db"
PARTS_COLLECTION_NAME = "parts"
SUPPLIERS_COLLECTION_NAME = "suppliers"
VECTOR_SEARCH_INDEX_NAME = "vector_index"
ORDER_DRAFTS_COLLECTION_NAME = "order_drafts"
INTERNAL_ORDERS_COLLECTION_NAME = "internal_orders"
SUPPLIER_ORDERS_COLLECTION_NAME = "supplier_orders"


# Configuración de embeddings
EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
EMBEDDING_DIMENSION = 384  # Dimensión del modelo all-MiniLM-L6-v2

# Campos para generar embeddings
EMBEDDING_FIELDS = [
    "part_name",
    "category", 
    "vehicle_make",
    "vehicle_model"
]