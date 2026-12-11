from pydantic import BaseModel, Field, field_validator, model_validator
from typing import Optional, List
from datetime import datetime
import re

class ComprobanteCreateRequest(BaseModel):
    pedido_id: str
    tipo_comprobante: str = Field(..., description="BOLETA o FACTURA")
    cliente_tipo_documento: str = Field(..., description="DNI, RUC, CE, PASAPORTE")
    cliente_numero_documento: str = Field(..., min_length=4, max_length=20)
    cliente_razon_social: str = Field(..., min_length=2, max_length=150)
    cliente_direccion: Optional[str] = Field(None, max_length=300)

    @field_validator("tipo_comprobante")
    @classmethod
    def validar_tipo_comprobante(cls, v: str) -> str:
        val = v.upper().strip()
        if val not in ("BOLETA", "FACTURA"):
            raise ValueError("El tipo de comprobante debe ser BOLETA o FACTURA.")
        return val

    @field_validator("cliente_tipo_documento")
    @classmethod
    def validar_tipo_doc(cls, v: str) -> str:
        val = v.upper().strip()
        if val not in ("DNI", "RUC", "CE", "PASAPORTE"):
            raise ValueError("Tipo de documento inválido.")
        return val

    @model_validator(mode="after")
    def validar_reglas_sunat(self):
        """
        Reglas PU-05 y PU-06:
        - BOLETA con DNI: exactamente 8 dígitos numéricos.
        - FACTURA: requiere RUC de 11 dígitos iniciando en 10, 20, 15 o 17.
        """
        num = self.cliente_numero_documento.strip()
        tipo_doc = self.cliente_tipo_documento.upper()
        tipo_comp = self.tipo_comprobante.upper()

        if tipo_comp == "FACTURA" and tipo_doc != "RUC":
            raise ValueError("Para emitir una FACTURA electrónica se requiere RUC obligatorio.")

        if tipo_doc == "DNI" and not re.match(r"^\d{8}$", num):
            raise ValueError("El DNI debe tener exactamente 8 dígitos numéricos (PU-05).")

        if tipo_doc == "RUC":
            if not re.match(r"^\d{11}$", num):
                raise ValueError("El RUC debe tener exactamente 11 dígitos numéricos (PU-06).")
            if not (num.startswith("10") or num.startswith("20") or num.startswith("15") or num.startswith("17")):
                raise ValueError("El RUC debe iniciar con 10, 20, 15 o 17 (PU-06).")

        self.cliente_numero_documento = num
        return self

class DetalleComprobanteResponse(BaseModel):
    id: str
    descripcion: str
    cantidad: int
    valor_unitario: float
    precio_unitario: float
    subtotal: float
    igv: float
    total: float

class ComprobanteResponse(BaseModel):
    id: str
    pedido_id: str
    codigo_pedido: Optional[str] = None
    tipo_comprobante: str
    serie: str
    correlativo: int
    numero_completo: str
    cliente_tipo_documento: str
    cliente_numero_documento: str
    cliente_razon_social: str
    cliente_direccion: Optional[str] = None
    fecha_emision: Optional[datetime] = None
    subtotal: float
    igv: float
    total: float
    estado_sunat: str
    hash_cpe: Optional[str] = None
    enlace_pdf: Optional[str] = None
    enlace_xml: Optional[str] = None
    enlace_cdr: Optional[str] = None
    respuesta_sunat: Optional[str] = None
    detalles: List[DetalleComprobanteResponse] = []

class DashboardMetricasResponse(BaseModel):
    pedidos_pendientes: int
    pedidos_en_produccion: int
    pedidos_listos_entrega: int
    total_alertas_stock: int
    consultas_pendientes: int
    total_ventas_mes: float
    comprobantes_emitidos: int
