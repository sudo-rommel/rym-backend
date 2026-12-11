from typing import List
from fastapi import APIRouter, Depends
from app.controllers.ctrl_produccion import CtrlProduccion
from app.schemas.pedido_schema import PedidoResponse
from app.api.v1.endpoints.auth import get_current_user

router = APIRouter()

def get_ctrl_produccion() -> CtrlProduccion:
    return CtrlProduccion()

@router.get("/cola", response_model=List[PedidoResponse], summary="Listar cola de diseño y producción (CU05)")
def listar_cola_produccion(
    ctrl: CtrlProduccion = Depends(get_ctrl_produccion),
    _user = Depends(get_current_user)
):
    return ctrl.listar_cola_produccion()

@router.post("/{pedido_id}/iniciar", summary="Iniciar producción y descontar kardex automáticamente (t2 -> EN_PRODUCCION)")
def iniciar_produccion(
    pedido_id: str,
    ctrl: CtrlProduccion = Depends(get_ctrl_produccion),
    user = Depends(get_current_user)
):
    uid = user.id if hasattr(user, "id") else None
    return ctrl.iniciar_produccion(pedido_id, usuario_id=uid)

@router.post("/{pedido_id}/finalizar", response_model=PedidoResponse, summary="Finalizar producción tras control de calidad (t3 -> PRODUCIDO)")
def finalizar_produccion(
    pedido_id: str,
    ctrl: CtrlProduccion = Depends(get_ctrl_produccion),
    _user = Depends(get_current_user)
):
    return ctrl.finalizar_produccion(pedido_id)

@router.post("/{pedido_id}/entregar", response_model=PedidoResponse, summary="Registrar entrega al cliente (t4 -> ENTREGADO)")
def entregar_pedido(
    pedido_id: str,
    ctrl: CtrlProduccion = Depends(get_ctrl_produccion),
    _user = Depends(get_current_user)
):
    return ctrl.entregar_pedido(pedido_id)
