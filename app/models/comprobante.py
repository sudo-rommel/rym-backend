from dataclasses import dataclass, field
from typing import Optional, List
from datetime import datetime

@dataclass
class DetalleComprobante:
    id: Optional[str]
    comprobante_id: Optional[str]
    descripcion: str
    cantidad: int
    valor_unitario: float  # Sin IGV
    precio_unitario: float  # Con IGV
    subtotal: float
    igv: float
    total: float

@dataclass
class ComprobantePago:
    id: Optional[str]
    pedido_id: str
    tipo_comprobante: str  # BOLETA, FACTURA
    serie: str             # B001, F001
    correlativo: int
    cliente_tipo_documento: str
    cliente_numero_documento: str
    cliente_razon_social: str
    cliente_direccion: Optional[str] = None
    fecha_emision: Optional[datetime] = None
    subtotal: float = 0.0
    igv: float = 0.0
    total: float = 0.0
    estado_sunat: str = "PENDIENTE"  # PENDIENTE, EMITIDO, ACEPTADO, RECHAZADO, ANULADO
    hash_cpe: Optional[str] = None
    enlace_pdf: Optional[str] = None
    enlace_xml: Optional[str] = None
    enlace_cdr: Optional[str] = None
    respuesta_sunat: Optional[str] = None
    usuario_emisor_id: Optional[str] = None
    codigo_pedido: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    detalles: List[DetalleComprobante] = field(default_factory=list)

    @property
    def numero_completo(self) -> str:
        return f"{self.serie}-{self.correlativo:06d}"
