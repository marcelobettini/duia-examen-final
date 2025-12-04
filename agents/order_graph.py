# agents/order_graph.py

from typing import List, TypedDict, Any, Dict
from langgraph.graph import StateGraph, END

# Importamos nodos
from agents.order_parser_graph import run_order_parser, OrderParserState
from agents.normalization import normalize_items, NormalizationState
from agents.internal.catalog_search import search_for_normalized_item, SearchResult
from agents.internal.internal_decision import internal_decision_node
from agents.supplier_allocation_node import supplier_allocation_node
from agents.router.router_decision import flow_router_node
from agents.order_draft_builder import build_order_draft_node


# =========================================================
# 1) Estado del grafo
# =========================================================

class OrderFlowState(TypedDict, total=False):
    raw_text: str
    items_validos: List[Dict[str, Any]]
    items_incompletos: List[Dict[str, Any]]
    normalized_items: List[Dict[str, Any]]
    search_results: List[SearchResult]
    allocations: List[Dict[str, Any]]
    parsed_json_raw: Dict[str, Any]
    router_decisions: List[str]
    router_result: str
    supplier_allocations: List[Dict[str, Any]]
    order_draft: Dict[str, Any]


# =========================================================
# 2) Nodo: parseo
# =========================================================

def parse_node(state: OrderFlowState) -> OrderFlowState:
    raw_text = state.get("raw_text", "")

    parsed_json_str = run_order_parser(raw_text)
    import json
    parsed_dict = json.loads(parsed_json_str)

    state["parsed_json_raw"] = parsed_dict
    state["items_validos"] = parsed_dict.get("items_validos", [])
    state["items_incompletos"] = parsed_dict.get("items_incompletos", [])

    return state


# =========================================================
# 3) Nodo: normalización
# =========================================================

def normalize_node(state: OrderFlowState) -> OrderFlowState:
    normalization_state: NormalizationState = {
        "items_validos": state.get("items_validos", []), # type: ignore
        "items_incompletos": state.get("items_incompletos", [])
    }

    updated = normalize_items(normalization_state)
    state["normalized_items"] = updated.get("normalized_items", []) #type: ignore

    return state


# =========================================================
# 4) Nodo: búsqueda interna
# =========================================================

def search_node(state: OrderFlowState) -> OrderFlowState:
    normalized_items = state.get("normalized_items", [])
    results: List[SearchResult] = []

    for item in normalized_items:
        res = search_for_normalized_item(item) # type: ignore
        results.append(res)

    state["search_results"] = results
    return state


# =========================================================
# 5) Nodo: decisión interna
# =========================================================

def internal_decision_wrapper(state: OrderFlowState) -> OrderFlowState:
    return internal_decision_node(state) # type: ignore


# =========================================================
# 6) Construcción del grafo
# =========================================================

def build_order_graph():
    graph = StateGraph(OrderFlowState)

    graph.add_node("parse_order", parse_node)
    graph.add_node("normalize", normalize_node)
    graph.add_node("search_catalog", search_node)
    graph.add_node("internal_decision", internal_decision_wrapper)
    graph.add_node("flow_router", flow_router_node)  # type: ignore
    graph.add_node("supplier_allocation", supplier_allocation_node)  # type: ignore
    graph.add_node("build_order_draft", build_order_draft_node)  # type: ignore

    graph.set_entry_point("parse_order")
    graph.add_edge("parse_order", "normalize")
    graph.add_edge("normalize", "search_catalog")
    graph.add_edge("search_catalog", "internal_decision")
    
    # Después de decidir sobre inventario interno, pasamos SIEMPRE por flow_router
    graph.add_edge("internal_decision", "flow_router")

        # Router condicional: usa router_result que escribió flow_router_node en el estado
    graph.add_conditional_edges(
        "flow_router",
        lambda st: st["router_result"],
        {
            "END": END,
            "SUPPLIERS": "supplier_allocation",
        }
    )

    graph.add_edge("supplier_allocation", "build_order_draft")
    graph.add_edge("build_order_draft", END)

    return graph.compile()


order_graph = build_order_graph()


# =========================================================
# 7) Wrapper externo
# =========================================================
from agents.final_response_builder import build_final_response
def run_order_flow(raw_text: str) -> Dict[str, Any]:
    initial_state: OrderFlowState = {"raw_text": raw_text}
    final_state = order_graph.invoke(initial_state)
    final_output = build_final_response(final_state)
    # return final_output
# Esto para debuggear el estado final completo
    return {
        "items_validos": final_state.get("items_validos", []),
        "items_incompletos": final_state.get("items_incompletos", []),
        "parsed_json_raw": final_state.get("parsed_json_raw"),
        "normalized_items": final_state.get("normalized_items", []),
        "search_results": final_state.get("search_results", []),
        "allocations": final_state.get("allocations", []),
        "supplier_allocations": final_state.get("supplier_allocations", []),
        "router_decisions": final_state.get("router_decisions", []),
    }

