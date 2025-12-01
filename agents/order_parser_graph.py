from dotenv import load_dotenv

import os
load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), '../','.env'))
from typing import Optional, TypedDict
from langgraph.graph import StateGraph, END
from langchain_openai import ChatOpenAI

# System prompt (resumen de lo que ya definimos)
SYSTEM_PROMPT = """
Eres un experto de la industria automotriz con conocimiento profundo sobre marcas y modelos de vehículos del mercado internacional.
Tu tarea es interpretar pedidos de repuestos escritos en lenguaje natural y transformarlos en una estructura JSON precisa.

A partir de un texto de pedido, debes identificar y extraer, para cada ítem solicitado:
1. cantidad solicitada (obligatorio)
2. nombre del repuesto (obligatorio)
3. marca del repuesto (opcional)
4. marca del vehículo (obligatorio, puede ser inferida a partir del modelo si no hay ambigüedad)
5. modelo del vehículo (obligatorio)
6. año del vehículo (opcional, puede ser valor único o rango)

Reglas:
- Si el modelo identifica inequívocamente una marca, infiere la marca.
- Si el modelo puede corresponder a más de una marca real, no infieras; marca la situación como ambigua.
- Considera un ítem válido solo si tiene: cantidad, nombre de repuesto, marca de vehículo (o inferida sin ambigüedad) y modelo de vehículo.
- Los ítems no procesables completamente deben registrarse como incompletos con:
  - texto_original
  - errores (lista de strings, por ejemplo: "cantidad faltante", "marca ambigua", "modelo faltante")
  - opciones_posibles (lista de marcas posibles o null)
- NO debe generar items_incompletos para frases ya detectadas en items_validos.
- Cada ítem debe separarse por comas o por ' y ' si es un separador válido.
- Si una frase contiene dos ítems (como traseros y delanteros), el parser debe generar dos válidos, no uno válido + uno incompleto.

Formato de salida:
Devuelve SIEMPRE y SOLO un objeto JSON con esta estructura:

{
  "items_validos": [
    {
      "cantidad": number,
      "repuesto": string,
      "marca_repuesto": string | null,
      "vehiculo_marca": string,
      "vehiculo_modelo": string,
      "vehiculo_anio": number | {"desde": number, "hasta": number} | null
    }
  ],
  "items_incompletos": [
    {
      "texto_original": string,
      "errores": [string],
      "opciones_posibles": [string] | null
    }
  ]
}

No escribas nada fuera del JSON. No agregues explicaciones.
"""

# 1) Definimos el "estado" mínimo del grafo
#    Para empezar, el estado será solo el texto de entrada y el resultado JSON.
class OrderParserState(TypedDict, total=False):
    raw_text: str
    parsed_json: Optional[str]  # JSON como string


# 2) Nodo: agente que interpreta el pedido
def parse_order_node(state: OrderParserState) -> OrderParserState:
    user_text = state.get("raw_text")
    if not user_text:
        raise ValueError("Estado inválido: falta 'raw_text'")

    llm = ChatOpenAI(
        model="gpt-4o-mini",
        temperature=0,
    )

    messages = [
        ("system", SYSTEM_PROMPT),
        ("user", user_text),
    ]

    response = llm.invoke(messages)

    return {
        **state,
        "parsed_json": response.content, # type: ignore
    }



# 3) Construimos el grafo de LangGraph
def build_order_parser_graph():
    graph = StateGraph(OrderParserState)

    # Registramos el nodo
    graph.add_node("parse_order", parse_order_node)

    # Definimos el flujo: inicio -> parse_order -> END
    graph.set_entry_point("parse_order")
    graph.add_edge("parse_order", END)

    # Compilamos el grafo
    app = graph.compile()
    return app


# 4) Función de conveniencia para usar desde main.py
order_parser_graph = build_order_parser_graph()


def run_order_parser(raw_text: str) -> str:
    """
    Ejecuta el primer agente de LangGraph recibiendo texto crudo
    y devuelve el JSON (string) con items_validos e items_incompletos.
    """
    initial_state: OrderParserState = {"raw_text": raw_text}
    final_state = order_parser_graph.invoke(initial_state)
    return final_state["parsed_json"]
