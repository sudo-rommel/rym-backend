"""
Controlador de Comprobantes de Pago (CtrlComprobante)
Orquesta los casos de uso CU08 y CU09 (Emisión de Boleta/Factura electrónica SUNAT).
"""
import uuid
from typing import List, Optional
from fastapi import HTTPException, status
from app.daos.dao_comprobante import DAOComprobante
from app.daos.dao_pedido import DAOPedido
from app.models.comprobante import ComprobantePago, DetalleComprobante
from app.services.facturacion_service import FacturacionService
from app.schemas.comprobante_schema import (
    ComprobanteCreateRequest,
    ComprobanteResponse,
    DetalleComprobanteResponse
)

class CtrlComprobante:
    def __init__(
        self,
        dao_comprobante: Optional[DAOComprobante] = None,
        dao_pedido: Optional[DAOPedido] = None
    ):
        self.dao_comprobante = dao_comprobante or DAOComprobante()
        self.dao_pedido = dao_pedido or DAOPedido()

    def _mapear_a_response(self, c: ComprobantePago) -> ComprobanteResponse:
        return ComprobanteResponse(
            id=c.id,
            pedido_id=c.pedido_id,
            codigo_pedido=c.codigo_pedido,
            tipo_comprobante=c.tipo_comprobante,
            serie=c.serie,
            correlativo=c.correlativo,
            numero_completo=c.numero_completo,
            cliente_tipo_documento=c.cliente_tipo_documento,
            cliente_numero_documento=c.cliente_numero_documento,
            cliente_razon_social=c.cliente_razon_social,
            cliente_direccion=c.cliente_direccion,
            fecha_emision=c.fecha_emision,
            subtotal=c.subtotal,
            igv=c.igv,
            total=c.total,
            estado_sunat=c.estado_sunat,
            hash_cpe=c.hash_cpe,
            enlace_pdf=c.enlace_pdf,
            enlace_xml=c.enlace_xml,
            enlace_cdr=c.enlace_cdr,
            respuesta_sunat=c.respuesta_sunat,
            detalles=[
                DetalleComprobanteResponse(
                    id=d.id,
                    descripcion=d.descripcion,
                    cantidad=d.cantidad,
                    valor_unitario=d.valor_unitario,
                    precio_unitario=d.precio_unitario,
                    subtotal=d.subtotal,
                    igv=d.igv,
                    total=d.total
                )
                for d in c.detalles
            ]
        )

    def listar_comprobantes(self, tipo: Optional[str] = None) -> List[ComprobanteResponse]:
        lista = self.dao_comprobante.findAll(tipo=tipo)
        return [self._mapear_a_response(c) for c in lista]

    def emitir_comprobante(self, data: ComprobanteCreateRequest, usuario_id: Optional[str] = None) -> ComprobanteResponse:
        """Emite una Boleta o Factura electrónica vinculada a un pedido con cálculo de IGV 18%."""
        pedido = self.dao_pedido.findById(data.pedido_id)
        if not pedido:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Pedido '{data.pedido_id}' no encontrado."
            )

        tipo_comp = data.tipo_comprobante.upper()
        serie = "F001" if tipo_comp == "FACTURA" else "B001"
        correlativo = self.dao_comprobante.obtenerSiguienteCorrelativo(tipo_comp, serie)

        total = round(float(pedido.monto_total), 2)
        subtotal, igv = FacturacionService.desglosar_igv(total)

        detalles: List[DetalleComprobante] = []
        for det in pedido.detalles:
            det_sub, det_igv = FacturacionService.desglosar_igv(det.subtotal)
            val_unit = round(det.precio_unitario / 1.18, 2)
            detalles.append(
                DetalleComprobante(
                    id=str(uuid.uuid4()),
                    comprobante_id=None,
                    descripcion=det.producto_nombre or det.producto_codigo or "Artículo personalizado",
                    cantidad=det.cantidad,
                    valor_unitario=val_unit,
                    precio_unitario=det.precio_unitario,
                    subtotal=det_sub,
                    igv=det_igv,
                    total=det.subtotal
                )
            )

        ose_res = FacturacionService.emitir_comprobante_ose(
            serie=serie,
            correlativo=correlativo,
            ruc_emisor="20609988771",
            numero_doc_cliente=data.cliente_numero_documento,
            total=total
        )

        nuevo = ComprobantePago(
            id=str(uuid.uuid4()),
            pedido_id=pedido.id,
            codigo_pedido=pedido.codigo_pedido,
            tipo_comprobante=tipo_comp,
            serie=serie,
            correlativo=correlativo,
            cliente_tipo_documento=data.cliente_tipo_documento.upper(),
            cliente_numero_documento=data.cliente_numero_documento,
            cliente_razon_social=data.cliente_razon_social.strip(),
            cliente_direccion=data.cliente_direccion.strip() if data.cliente_direccion else None,
            subtotal=subtotal,
            igv=igv,
            total=total,
            estado_sunat=ose_res["estado_sunat"],
            hash_cpe=ose_res["hash_cpe"],
            enlace_pdf=ose_res["enlace_pdf"],
            enlace_xml=ose_res["enlace_xml"],
            enlace_cdr=ose_res["enlace_cdr"],
            respuesta_sunat=ose_res["respuesta_sunat"],
            usuario_emisor_id=usuario_id,
            detalles=detalles
        )

        guardado = self.dao_comprobante.crear(nuevo)
        return self._mapear_a_response(guardado)

    def anular_comprobante(self, comprobante_id: str) -> ComprobanteResponse:
        anulado = self.dao_comprobante.anular(comprobante_id)
        if not anulado:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Comprobante '{comprobante_id}' no encontrado."
            )
        return self._mapear_a_response(anulado)
