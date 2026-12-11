"""
Enrutador Principal de la API v1
Agrupa todos los sub-routers conforme a los submódulos del documento de arquitectura.
"""
from fastapi import APIRouter
from app.api.v1.endpoints import auth, kardex, consultas, productos, clientes, pedidos, produccion, comprobantes, dashboard

api_router = APIRouter()

# Autenticación y Perfil
api_router.include_router(auth.router, prefix="/auth", tags=["Autenticación"])

# Módulo de Kardex e Inventario (CU06, CU07)
api_router.include_router(kardex.router, prefix="/kardex", tags=["Kardex e Inventario"])

# Módulo de Consultas Multicanal (CU01)
api_router.include_router(consultas.router, prefix="/consultas", tags=["Consultas Multicanal (CU01)"])

# Catálogo de Productos y Recetas (Fase 2)
api_router.include_router(productos.router, prefix="/productos", tags=["Catálogo de Productos y Recetas"])

# Directorio de Clientes (Fase 2)
api_router.include_router(clientes.router, prefix="/clientes", tags=["Directorio de Clientes"])

# Pedidos y Producción (Fase 3: CU02, CU03, CU04, CU05)
api_router.include_router(pedidos.router, prefix="/pedidos", tags=["Pedidos (CU02-CU04)"])
api_router.include_router(produccion.router, prefix="/produccion", tags=["Producción y Control de Calidad (CU05)"])

# Facturación Electrónica y Dashboard (Fase 4: CU08, CU09)
api_router.include_router(comprobantes.router, prefix="/comprobantes", tags=["Facturación Electrónica SUNAT (CU08-CU09)"])
api_router.include_router(dashboard.router, prefix="/dashboard", tags=["Dashboard y KPIs"])
