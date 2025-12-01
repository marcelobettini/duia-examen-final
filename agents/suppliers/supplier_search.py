from typing import List, Dict, Any, Optional
import numpy as np
import re
from config.mongodb import client  
from config.settings import DB_NAME, SUPPLIERS_COLLECTION_NAME

db = client[DB_NAME]
col_suppliers = db[SUPPLIERS_COLLECTION_NAME]


# =========================
# UTILS
# =========================

def cosine_similarity(a: List[float], b: List[float]) -> float:
    a = np.array(a)  # type: ignore
    b = np.array(b)  # type: ignore
    denom = (np.linalg.norm(a) * np.linalg.norm(b))
    if denom == 0:
        return 0.0
    return float(np.dot(a, b) / denom)


def extract_keyword(part_name_norm: str) -> str:
    tokens = re.split(r"\s+", part_name_norm.strip())
    return tokens[0].lower() if tokens else ""


def parse_year_range(r: str) -> Optional[tuple]:
    try:
        a, b = r.split("-")
        return int(a), int(b)
    except:
        return None


def score_year_compat(user_year: Optional[int], cand_range: Optional[str]) -> float:
    if not user_year or not cand_range:
        return 0.5

    yr = parse_year_range(cand_range)
    if not yr:
        return 0.5

    a, b = yr
    if a <= user_year <= b:
        return 1.0
    elif abs(user_year - a) <= 1 or abs(user_year - b) <= 1:
        return 0.6
    return 0.0


def category_match(keyword: str, cand_part: str) -> float:
    keyword = keyword.lower()
    cand_part = cand_part.lower()
    return 1.0 if keyword in cand_part else 0.4

def search_suppliers_for_item(normalized_item: Dict[str, Any], query_embedding: List[float]) -> List[Dict[str, Any]]:
    """
    Devuelve una lista de proveedores con su mejor match.
    Cada proveedor → un solo item (el de mayor final_score).
    """

    make = normalized_item["vehicle_make"]
    model = normalized_item["vehicle_model"]
    year = normalized_item["year"]
    part_name = normalized_item["part_name_normalized"]
    keyword = extract_keyword(part_name)

    suppliers = col_suppliers.find({})

    final_results = []

    for supplier in suppliers:
        supplier_id = supplier.get("supplier_id")
        supplier_name = supplier.get("name")
        supplier_priority = supplier.get("priority", 999)
        contact_email = supplier.get("contact_email")

        catalog = supplier.get("catalog", [])
        supplier_best = None

        #
        # Procesar catálogo del proveedor
        #
        for item in catalog:

            # Hard rules
            if item.get("vehicle_make") != make:
                continue

            if model and item.get("vehicle_model") != model:
                continue

            cand_part = item.get("part_name", "").lower()
            if keyword not in cand_part:
                continue

            emb = item.get("embedding", [])
            if not emb:
                continue

            # --- similarity
            emb_sim = cosine_similarity(query_embedding, emb)

            # --- heuristics
            year_s = score_year_compat(year, item.get("year_range"))
            cat_s = category_match(keyword, cand_part)

            FINAL = (
                0.6 * emb_sim +
                0.4 * year_s +
                0.3 * cat_s
            )

            scored_item = {
                "supplier_part_id": item.get("supplier_part_id"),  # <- FIX ROBUSTO
                "part_name": item.get("part_name"),
                "category": item.get("category"),
                "brand": item.get("brand"),
                "vehicle_make": item.get("vehicle_make"),
                "vehicle_model": item.get("vehicle_model"),
                "year_range": item.get("year_range"),
                "price": item.get("price"),
                "score": emb_sim,
                "final_score": FINAL
            }

            # elegir mejor
            if supplier_best is None or FINAL > supplier_best["final_score"]:
                supplier_best = scored_item

        if not supplier_best:
            continue

        final_results.append({
            "supplier_id": supplier_id,
            "supplier_name": supplier_name,
            "supplier_priority": supplier_priority,
            "contact_email": contact_email,
            "best_catalog_item": supplier_best
        })

    final_results.sort(key=lambda x: x["supplier_priority"])
    return final_results


