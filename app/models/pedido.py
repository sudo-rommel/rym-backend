from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
from datetime import datetime

@dataclass
class DetallePedido:
    id: Optional[str]
    pedido_id: Optional[str]
    producto_id: str
    cantidad: int
    precio_unitario: float
    subtotal: float
    producto_codigo: Optional[str] = None
    producto_nombre: Optional[str] = None
    especificaciones_personalizacion: Dict[str, Any] = field(default_factory=dict)
    arte_referencia_url: Optional[str] = None
    created_at: Optional[datetime] = None

@dataclass
class Pedido:
    id: Optional[str]
    codigo_pedido: str
    cliente_id: str
    canal_origen: str = "WHATSAPP"
    estado: str = "RECIBIDO"  # RECIBIDO, EN_DISENO, EN_PRODUCCION, PRODUCIDO, ENTREGADO, CANCELADO
    estado_arte: str = "SIN_ARTE"  # SIN_ARTE, EN_REVISION, APROBADO
    arte_final_url: Optional[str] = None
    pago_confirmado: bool = False
    metodo_pago: str = "YAPE"
    monto_adelanto: float = 0.0
    monto_total: float = 0.0
    fecha_limite_entrega: Optional[datetime] = None
    modalidad_entrega: str = "RECOJO_TIENDA"
    direccion_entrega: Optional[str] = None
    notas: Optional[str] = None
    cliente_nombre: Optional[str] = None
    cliente_documento: Optional[str] = None
    cliente_telefono: Optional[str] = None
    usuario_registro_id: Optional[str] = None
    usuario_produccion_id: Optional[str] = None
    fecha_produccion: Optional[datetime] = None
    fecha_entrega: Optional[datetime] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    detalles: List[DetallePedido] = field(default_factory=list)

    @property
    def saldo_pendiente(self) -> float:
        return round(max(0.0, self.monto_total - self.monto_adelanto), 2)
