from fastapi import APIRouter, Depends
from app.daos.dao_pedido import DAOPedido
from app.daos.dao_inventario import DAOInventario
from app.daos.dao_consulta import DAOConsulta
from app.daos.dao_comprobante import DAOComprobante
from app.schemas.comprobante_schema import DashboardMetricasResponse
from app.api.v1.endpoints.auth import get_current_user

router = APIRouter()

@router.get("/metricas", response_model=DashboardMetricasResponse, summary="Métricas consolidadas del Dashboard")
def obtener_metricas_dashboard(_user = Depends(get_current_user)):
    pedidos = DAOPedido().findAll(limite=200)
    alertas = DAOInventario().findAlertas()
    consultas = DAOConsulta().findAll(estado="PENDIENTE")
    comprobantes = DAOComprobante().findAll(limite=200)

    pendientes = sum(1 for p in pedidos if p.estado in ("RECIBIDO", "EN_DISENO"))
    en_produccion = sum(1 for p in pedidos if p.estado == "EN_PRODUCCION")
    listos = sum(1 for p in pedidos if p.estado == "PRODUCIDO")
    ventas_mes = round(sum(p.monto_total for p in pedidos if p.estado != "CANCELADO"), 2)
    emitidos = sum(1 for c in comprobantes if c.estado_sunat == "ACEPTADO")

    return DashboardMetricasResponse(
        pedidos_pendientes=pendientes,
        pedidos_en_produccion=en_produccion,
        pedidos_listos_entrega=listos,
        total_alertas_stock=len(alertas),
        consultas_pendientes=len(consultas),
        total_ventas_mes=ventas_mes,
        comprobantes_emitidos=emitidos
    )
