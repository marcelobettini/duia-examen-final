# DUIA 2025
## Trabajo Final
### Integrantes

1. Bettini Marcelo
2. Passamonte Matías
3. Rosbaco Nicolás




Instalación y Ejecución
=======================
   ```
   source .venv/bin/activate
   ```

   
   ```
   pip install -r requirements.txt
   git switch dev2-order-draft
   uvicorn main:app --reload


   ```


# SpareParts Agent — MVP Backend  
**Sistema inteligente para generación de órdenes internas y a proveedores con embeddings, LangGraph y MongoDB.**

## Resumen del proyecto

SparePartsAgent es un sistema inteligente para procesar pedidos de repuestos de vehículos, combinar inventario interno con proveedores externos y generar borradores de órdenes (“order drafts”) que luego pueden aprobarse manualmente.
El sistema utiliza embeddings, búsqueda semántica, normalización de texto y un grafo de agentes (LangGraph) que automatiza todo el flujo de toma de decisiones.

Este MVP implementa:

+ Un parser inteligente para interpretar pedidos en lenguaje natural
+ Normalización semántica de piezas automotor
+ Búsqueda interna en el catálogo del negocio
+ Búsqueda externa en catálogos de proveedores
+ Routing inteligente (INTERNAL / SUPPLIER)
+ Creación automática de order_drafts
+ Endpoints REST para crear, consultar y aprobar borradores
+ Generación de internal_orders y supplier_orders al aprobar

El objetivo del MVP es establecer una plataforma base robusta, sobre la que luego se podrán agregar funcionalidades como: confirmación por el cliente, multi-opciones, stock en tiempo real, pricing dinámico, dashboards o integración con ERP.

## Este proyecto implementa un flujo automatizado capaz de:  

1. **Interpretar texto libre** enviado por un usuario (por ejemplo: “3 bobinas de encendido para Toyota Etios”).  
2. **Normalizar** y convertir esa entrada en una estructura clara.  
3. **Buscar automáticamente** repuestos en inventario interno usando similitud semántica (embeddings).  
4. **Buscar repuestos faltantes** en proveedores externos mediante embeddings y reglas heurísticas.  
5. **Generar un *order draft*** persistido en MongoDB, listo para revisión humana.  
6. **Aprobar un borrador**, creando órdenes internas y/o órdenes a proveedores.

Todo el flujo está orquestado mediante **LangGraph**, lo que permite tener pasos deterministas, extensibles y observables.

---

# Tabla de Contenidos
- [Instalación y Ejecución](#instalación-y-ejecución)
- [SpareParts Agent — MVP Backend](#spareparts-agent--mvp-backend)
  - [Resumen del proyecto](#resumen-del-proyecto)
  - [Este proyecto implementa un flujo automatizado capaz de:](#este-proyecto-implementa-un-flujo-automatizado-capaz-de)
- [Tabla de Contenidos](#tabla-de-contenidos)
- [Arquitectura General](#arquitectura-general)
    - [1. **Módulo de Parsing (LLM)**](#1-módulo-de-parsing-llm)
- [Colecciones MongoDB](#colecciones-mongodb)
- [Endpoints REST](#endpoints-rest)
    - [POST /orders/draft](#post-ordersdraft)
    - [GET /orders/{draft\_id}](#get-ordersdraft_id)
    - [POST /orders/draft/{draft\_id}/approve](#post-ordersdraftdraft_idapprove)
- [Ejemplos de request y response](#ejemplos-de-request-y-response)
    - [Ejemplo 1: Repuesto totalmente interno](#ejemplo-1-repuesto-totalmente-interno)
    - [Ejemplo 2: Repuesto sin stock interno](#ejemplo-2-repuesto-sin-stock-interno)
---

# Arquitectura General

El sistema está dividido en los siguientes componentes principales:

### 1. **Módulo de Parsing (LLM)**
- Extrae del texto libre los repuestos, cantidades y datos del vehículo.
- Devuelve un JSON estandarizado:
  ```json
  {
    "items_validos": [...],
    "items_incompletos": [...]
  }


### 2. **Normalización**

- Convierte nombres libres a nombres normalizados (ej. “bobina etios” → “bobina de encendido”).


### 3. **Búsqueda en Inventario Interno**

- Genera embeddings de la descripción del usuario.
- Busca coincidencias en la colección parts.
- Aplica hard rules + heurísticas.
- Produce candidatos ordenados por relevancia.


### 4. **Decisión Interna**

- Clasifica cada item como:
  - FULL → cubierto 100% con inventario
  - PARTIAL → stock insuficiente
  - NONE → sin coincidencias internas


### 5. **Router de Flujo**

- Determina si:
  - El proceso termina con inventario interno (END), o
  - Debe ir al módulo de supplier_allocation (SUPPLIERS)
  

### 6. **Supplier Allocation**

- Busca piezas faltantes en suppliers
- Selecciona el mejor proveedor.
- Registra precios y cantidades.
- Registra precios y cantidades.


### 7. **Generación del Borrador (order_draft)**

Se persiste en order_drafts con estado: PENDING_REVIEW


### 8. **Aprobación**

- Una orden aprobada crea posteriormente:

   - Órdenes internas → internal_orders
   - Órdenes a proveedores → supplier_orders
  
---

# Flujo de Procesamiento (LangGraph)


```sql
raw_text
   ↓
parse_order
   ↓
normalize
   ↓
search_catalog
   ↓
internal_decision
   ↓
flow_router ───────────┐
   │                   │
   ├── END             └── SUPPLIERS → supplier_allocation
                            ↓
                           END
```

---

# Colecciones MongoDB

```parts```
Inventario interno.

```suppliers```
Catálogo de proveedores con embeddings precalculados.

```order_drafts```
Contiene estados intermedios antes de aprobación.

```internal_orders``` Órdenes internas generadas tras aprobación. TODO

```supplier_orders``` Órdenes a proveedores generadas tras aprobación. TODO

---

# Endpoints REST

### POST /orders/draft
Genera un order draft desde texto libre.

Request:

```json
{
  "text": "3 bobinas de encendido Toyota Etios"
}
```

Response (resumen):

```json
{
  "draft_id": "6931af...",
  "status": "PENDING_REVIEW",
  "internal_plan": [...],
  "supplier_plan": [...],
  "customer_summary": { "items": [...] },
  "created_at": "...",
  "updated_at": "..."
}
```

### GET /orders/{draft_id}
Recupera un draft consolidado y listo para cliente frontend.

Response:
```json
{
  "draft_id": "6931af...",
  "status": "PENDING_REVIEW",
  "internal_plan": [
    {
      "item": "bobina de encendido",
      "part_id": "692dee0319c...",
      "qty": 1,
      "price": 115078
    }
  ],
  "supplier_plan": [],
  "customer_summary": {
    "items": [
      {
        "requested_item": "bobina de encendido",
        "vehicle": "toyota etios",
        "requested_qty": 1,
        "internal_qty": 1,
        "supplier_qty": 0
      }
    ]
  },
  "created_at": "...",
  "updated_at": "..."
}
```

### POST /orders/draft/{draft_id}/approve
Aprueba un borrador.

Request:
```json
{
  "approved_by": "marcelo"
}
```

Response:
```json
{
  "draft_id": "6931af...",
  "status": "APPROVED",
  "approved_by": "marcelo",
  "approved_at": "2025-12-04T...",
  "order_summary": {
    "total_items": 1,
    "internal_items_count": 1,
    "supplier_items_count": 0
  }
}
```
---

# Ejemplos de request y response

### Ejemplo 1: Repuesto totalmente interno

Input:

```json
{ "text": "bobina de encendido Toyota Etios" }
```

Output:

```json
{
  "internal_plan": [
    { "item": "bobina de encendido", "qty": 1, "price": 115078 }
  ],
  "supplier_plan": []
}
```

### Ejemplo 2: Repuesto sin stock interno

Input:
```json
{ "text": "inyector diesel Chevrolet S10" }
```

Output:
```json
{
  "supplier_plan": [
    {
      "item": "inyector diesel",
      "supplier_name": "Todo Motores La Plata",
      "price": 287500,
      "qty": 1
    }
  ]
}
```
