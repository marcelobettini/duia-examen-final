from typing import List, Dict, Any, Optional
import re

from utils.text_normalization import keyword_match   

CATEGORY_MAP = {
    "correa": "motor",
    "correas": "motor",
    "filtro": "filtro",
    "filtros": "filtro",
    "bobina": "encendido",
    "bobinas": "encendido",
    "bujia": "encendido",
    "bujias": "encendido",
    "pastilla": "frenos",
    "pastillas": "frenos",
    "amortiguador": "suspension",
    "amortiguadores": "suspension",
    "radiador": "refrigeracion",
    "radiadores": "refrigeracion",
}

def extract_keyword(part_name_norm: str) -> str:
    tokens = re.split(r"\s+", part_name_norm.strip())
    return tokens[0] if tokens else ""

def expected_category_for(keyword: str) -> Optional[str]:
    keyword = keyword.lower()
    return CATEGORY_MAP.get(keyword)

def parse_year_range(yr: str) -> Optional[tuple]:
    try:
        a, b = yr.split("-")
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
    if keyword in cand_part:
        return 1.0
    return 0.4

def re_rank_candidates(item: Dict[str, Any], candidates: List[Dict[str, Any]], strict_category=False) -> List[Dict[str, Any]]:
    part_name = item["part_name_normalized"].lower()
    keyword = extract_keyword(part_name)

    user_year = item["year"]
    user_make = item["vehicle_make"]
    user_model = item["vehicle_model"]

    expected_cat = expected_category_for(keyword)

    reranked = []

    for cand in candidates:

        if cand["vehicle_make"] != user_make:
            continue

        if user_model and cand["vehicle_model"] != user_model:
            continue

        cand_part = cand["part_name"].lower()

        # <<--- NUEVO: matching robusto
        if keyword and not keyword_match(keyword, cand_part):
            continue

        if strict_category and expected_cat:
            if cand["category"].lower() != expected_cat:
                continue

        emb = cand.get("score", 0.0)
        year_s = score_year_compat(user_year, cand.get("year_range"))
        cat_s = category_match(keyword, cand_part)

        final = (
            0.6 * emb +
            0.5 * 1.0 +
            0.4 * year_s +
            0.4 * cat_s
        )

        reranked.append({
            **cand,
            "final_score": final
        })

    reranked.sort(key=lambda x: x["final_score"], reverse=True)
    return reranked
