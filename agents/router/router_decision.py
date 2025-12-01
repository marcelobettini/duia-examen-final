from typing import Dict, Any

def flow_router_node(state: Dict[str, Any]) -> Dict[str, Any]:
    allocations = state.get("allocations", []) or []

    needs_supplier = any(
        alloc.get("decision") in ("NONE", "PARTIAL")
        for alloc in allocations
    )

    if needs_supplier:
        decision = "SUPPLIERS"
    else:
        decision = "END"

    # Guardamos en el estado para debugging y para el router condicional
    state["router_decisions"] = [decision]
    state["router_result"] = decision

    return state

