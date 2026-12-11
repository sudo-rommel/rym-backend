from typing import List, Optional
from fastapi import APIRouter, Depends, Query, status
from app.controllers.ctrl_pedido import CtrlPedido
from app.schemas.pedido_schema import (
    PedidoCreateRequest,
    PedidoArteUpdateRequest,
    PedidoEstadoUpdateRequest,
    PedidoResponse
)
from app.api.v1.endpoints.auth import get_current_user

router = APIRouter()

def get_ctrl_pedido() -> CtrlPedido:
    return CtrlPedido()

@router.get("/", response_model=List[PedidoResponse], summary="Listar pedidos")
def listar_pedidos(
    estado: Optional[str] = Query(None, description="Filtrar por estado: RECIBIDO, EN_DISENO, EN_PRODUCCION, PRODUCIDO, ENTREGADO"),
    ctrl: CtrlPedido = Depends(get_ctrl_pedido),
    _user = Depends(get_current_user)
):
    return ctrl.listar_pedidos(estado=estado)

@router.get("/{pedido_id}", response_model=PedidoResponse, summary="Obtener detalle de pedido")
def obtener_pedido(
    pedido_id: str,
    ctrl: CtrlPedido = Depends(get_ctrl_pedido),
    _user = Depends(get_current_user)
):
    return ctrl.obtener_pedido(pedido_id)

@router.post("/", response_model=PedidoResponse, status_code=status.HTTP_201_CREATED, summary="Registrar nuevo pedido (CU02)")
def crear_pedido(
    request: PedidoCreateRequest,
    ctrl: CtrlPedido = Depends(get_ctrl_pedido),
    user = Depends(get_current_user)
):
    uid = user.id if hasattr(user, "id") else None
    return ctrl.registrar_pedido(request, usuario_id=uid)

@router.patch("/{pedido_id}/arte", response_model=PedidoResponse, summary="Actualizar o aprobar arte del pedido (CU03/CU04)")
def actualizar_arte_pedido(
    pedido_id: str,
    request: PedidoArteUpdateRequest,
    ctrl: CtrlPedido = Depends(get_ctrl_pedido),
    _user = Depends(get_current_user)
):
    return ctrl.actualizar_arte(pedido_id, request)

@router.patch("/{pedido_id}/estado", response_model=PedidoResponse, summary="Cambiar estado de pedido")
def cambiar_estado_pedido(
    pedido_id: str,
    request: PedidoEstadoUpdateRequest,
    ctrl: CtrlPedido = Depends(get_ctrl_pedido),
    _user = Depends(get_current_user)
):
    return ctrl.cambiar_estado(pedido_id, request)
