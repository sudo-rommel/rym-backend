from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime

class DetallePedidoCreateRequest(BaseModel):
    producto_id: str
    cantidad: int = Field(..., gt=0)
    precio_unitario: Optional[float] = Field(None, ge=0)
    especificaciones_personalizacion: Dict[str, Any] = Field(default_factory=dict)
    arte_referencia_url: Optional[str] = None

class PedidoCreateRequest(BaseModel):
    cliente_id: str
    canal_origen: str = Field("WHATSAPP", description="WHATSAPP, FACEBOOK, TIKTOK, TIENDA_FISICA, OTRO")
    metodo_pago: str = Field("YAPE", description="YAPE, PLIN, TRANSFERENCIA, EFECTIVO, TARJETA, OTRO")
    monto_adelanto: float = Field(0.0, ge=0)
    pago_confirmado: bool = False
    fecha_limite_entrega: datetime
    modalidad_entrega: str = Field("RECOJO_TIENDA", description="RECOJO_TIENDA, DELIVERY, ENVIO_AGENCIA")
    direccion_entrega: Optional[str] = None
    notas: Optional[str] = None
    estado_arte: str = Field("SIN_ARTE", description="SIN_ARTE, EN_REVISION, APROBADO")
    arte_final_url: Optional[str] = None
    detalles: List[DetallePedidoCreateRequest] = Field(..., min_length=1)

class PedidoArteUpdateRequest(BaseModel):
    estado_arte: str = Field(..., description="SIN_ARTE, EN_REVISION, APROBADO")
    arte_final_url: Optional[str] = None

class PedidoEstadoUpdateRequest(BaseModel):
    estado: str = Field(..., description="RECIBIDO, EN_DISENO, EN_PRODUCCION, PRODUCIDO, ENTREGADO, CANCELADO")

class DetallePedidoResponse(BaseModel):
    id: str
    producto_id: str
    producto_codigo: Optional[str] = None
    producto_nombre: Optional[str] = None
    cantidad: int
    precio_unitario: float
    subtotal: float
    especificaciones_personalizacion: Dict[str, Any] = {}
    arte_referencia_url: Optional[str] = None

class PedidoResponse(BaseModel):
    id: str
    codigo_pedido: str
    cliente_id: str
    cliente_nombre: Optional[str] = None
    cliente_documento: Optional[str] = None
    cliente_telefono: Optional[str] = None
    canal_origen: str
    estado: str
    estado_arte: str
    arte_final_url: Optional[str] = None
    pago_confirmado: bool
    metodo_pago: str
    monto_adelanto: float
    monto_total: float
    saldo_pendiente: float
    fecha_limite_entrega: Optional[datetime] = None
    modalidad_entrega: str
    direccion_entrega: Optional[str] = None
    notas: Optional[str] = None
    fecha_produccion: Optional[datetime] = None
    fecha_entrega: Optional[datetime] = None
    created_at: Optional[datetime] = None
    detalles: List[DetallePedidoResponse] = []
