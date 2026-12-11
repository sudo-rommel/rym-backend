from typing import List, Optional
from fastapi import APIRouter, Depends, Query, status
from app.controllers.ctrl_comprobante import CtrlComprobante
from app.schemas.comprobante_schema import ComprobanteCreateRequest, ComprobanteResponse
from app.api.v1.endpoints.auth import get_current_user

router = APIRouter()

def get_ctrl_comprobante() -> CtrlComprobante:
    return CtrlComprobante()

@router.get("/", response_model=List[ComprobanteResponse], summary="Listar comprobantes emitidos (CU08)")
def listar_comprobantes(
    tipo: Optional[str] = Query(None, description="BOLETA o FACTURA"),
    ctrl: CtrlComprobante = Depends(get_ctrl_comprobante),
    _user = Depends(get_current_user)
):
    return ctrl.listar_comprobantes(tipo=tipo)

@router.post("/", response_model=ComprobanteResponse, status_code=status.HTTP_201_CREATED, summary="Emitir Boleta o Factura electrónica SUNAT (CU08/CU09)")
def emitir_comprobante(
    request: ComprobanteCreateRequest,
    ctrl: CtrlComprobante = Depends(get_ctrl_comprobante),
    user = Depends(get_current_user)
):
    uid = user.id if hasattr(user, "id") else None
    return ctrl.emitir_comprobante(request, usuario_id=uid)

@router.post("/{comprobante_id}/anular", response_model=ComprobanteResponse, summary="Anular comprobante electrónico")
def anular_comprobante(
    comprobante_id: str,
    ctrl: CtrlComprobante = Depends(get_ctrl_comprobante),
    _user = Depends(get_current_user)
):
    return ctrl.anular_comprobante(comprobante_id)
