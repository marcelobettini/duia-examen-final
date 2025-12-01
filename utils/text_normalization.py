import re
from unidecode import unidecode

# ---------------------------------------------------------
# 1) Normalización básica
# ---------------------------------------------------------

def basic_normalize(text: str) -> str:
    """
    Normaliza texto:
    - pasa a minúsculas
    - elimina tildes
    - trim de espacios
    """
    if not text:
        return ""
    return unidecode(text.lower().strip())


def normalize_token(token: str) -> str:
    """
    Versión segura de normalización de token.
    YA NO elimina plurales de forma agresiva.
    Solo aplica basic_normalize.
    """
    return basic_normalize(token)


# ---------------------------------------------------------
# 2) Equivalencias / forma canónica (simplificada)
# ---------------------------------------------------------

def canonical_form(text: str) -> str:
    """
    Devuelve una forma canónica muy simple:
    solo normaliza (minúsculas + sin tildes).
    Deja abierta la puerta a añadir sinónimos más adelante.
    """
    return basic_normalize(text)


# ---------------------------------------------------------
# 3) Normalización de nombres de pieza del catálogo
# ---------------------------------------------------------

def normalize_part_name(part_name: str) -> str:
    """
    Normaliza un part_name del catálogo para comparaciones:
    - minúsculas
    - sin tildes
    - colapsa espacios
    """
    if not part_name:
        return ""

    tokens = re.split(r"\s+", part_name)
    tokens = [basic_normalize(t) for t in tokens if t.strip()]
    joined = " ".join(tokens).strip()
    return joined


# ---------------------------------------------------------
# 4) Matching robusto keyword <-> part_name
# ---------------------------------------------------------

def keyword_match(keyword: str, candidate_part_name: str) -> bool:
    """
    Compara la keyword del usuario contra el part_name del catálogo.

    Soporta:
        - tildes
        - mayúsculas/minúsculas
        - plural/singular simple (bujias ~ bujia, pastillas ~ pastilla)
        - matching por token, no por substring global ruidoso
    """
    if not keyword or not candidate_part_name:
        return False

    kw_norm = basic_normalize(keyword)
    cand_norm = normalize_part_name(candidate_part_name)

    # tokens normalizados del candidato
    cand_tokens = set(cand_norm.split())
    if not cand_tokens:
        return False

    # Generamos formas posibles de la keyword (plural/singular)
    forms = {kw_norm}
    # caso muy simple de plural/singular: termina en 's' y tiene longitud razonable
    if len(kw_norm) > 3 and kw_norm.endswith("s"):
        forms.add(kw_norm[:-1])

    # Coincidencia directa por igualdad de token
    if any(f in cand_tokens for f in forms):
        return True

    # Matching por prefijo razonable:
    # correa ~ correas, bujia ~ bujias, etc.
    for f in forms:
        for token in cand_tokens:
            if token.startswith(f) or f.startswith(token):
                return True

    return False
