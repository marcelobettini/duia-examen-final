
from fastapi import FastAPI
from pydantic import BaseModel
from config.mongodb import client
from fastapi import HTTPException
from fastapi.middleware.cors import CORSMiddleware
from routers.order_drafts_router import router as order_drafts_router

from config.mongodb import test_connection
# from parts.query_parts import get_parts
from agents.order_graph import run_order_flow

app = FastAPI()
app.include_router(order_drafts_router)

origins = [
"http://localhost:5174",    
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)



@app.get("/health")
def health_check():
    if test_connection():
        return {"status": "healthy", "database": "connected"}
    else:
        raise HTTPException(status_code=503, detail="Database connection failed")
   
class PartsRequest(BaseModel):
    text: str


@app.post("/parts")
def parts_endpoint(request: PartsRequest):
    result = run_order_flow(request.text)
    return result


# def parts_endpoint(request: PartsRequest):
#     # 1) Tomamos el texto
#     raw_text = request.text

#     # 2) Llamamos al primer agente (LangGraph)
#     parsed_json_str = run_order_parser(raw_text)

#     # 3) Convertimos a dict para devolverlo como JSON
#     try:
#         parsed_dict = json.loads(parsed_json_str)
#     except json.JSONDecodeError:
#         # Manejo básico de error en caso de que el modelo no devuelva JSON válido
#         return {
#             "error": "El modelo no devolvió un JSON válido.",
#             "raw_response": parsed_json_str,
#         }

#     return parsed_dict

