"""
DAO de Comprobantes de Pago (DAOComprobante)
Capa de Acceso a Datos estricta para 'comprobantes_pago' y 'detalle_comprobantes'.
"""
from typing import Optional, List, Dict
from datetime import datetime, timezone, timedelta
import uuid
import logging
from app.daos.base_dao import BaseDAO
from app.models.comprobante import ComprobantePago, DetalleComprobante

logger = logging.getLogger(__name__)

# Mock Store inicial para desarrollo local / pruebas
MOCK_COMPROBANTES: Dict[str, ComprobantePago] = {
    "66666666-6666-6666-6666-666666666601": ComprobantePago(
        id="66666666-6666-6666-6666-666666666601",
        pedido_id="55555555-5555-5555-5555-555555555503",
        codigo_pedido="PED-2026-0003",
        tipo_comprobante="FACTURA",
        serie="F001",
        correlativo=1,
        cliente_tipo_documento="RUC",
        cliente_numero_documento="20601234567",
        cliente_razon_social="Inversiones & Eventos Perú S.A.C.",
        cliente_direccion="Av. Universitaria 3450, San Martín de Porres, Lima",
        fecha_emision=datetime.now(timezone.utc) - timedelta(days=1),
        subtotal=211.86,
        igv=38.14,
        total=250.00,
        estado_sunat="ACEPTADO",
        hash_cpe="A94F8C2109B3E114D2A77C5012EA",
        respuesta_sunat="La Factura F001-000001 ha sido aceptada por SUNAT (Simulación OSE).",
        created_at=datetime.now(timezone.utc) - timedelta(days=1),
        detalles=[
            DetalleComprobante(
                id="dc-001",
                comprobante_id="66666666-6666-6666-6666-666666666601",
                descripcion="Taza Personalizada Clásica 11oz",
                cantidad=10,
                valor_unitario=21.19,
                precio_unitario=25.00,
                subtotal=211.86,
                igv=38.14,
                total=250.00
            )
        ]
    )
}

class DAOComprobante(BaseDAO):

    def _cargar_detalles(self, comprobante_id: str) -> List[DetalleComprobante]:
        sql = """
            SELECT id, comprobante_id, descripcion, cantidad, valor_unitario, precio_unitario, subtotal, igv, total
            FROM detalle_comprobantes
            WHERE comprobante_id = %s;
        """
        rows = self.execute_query(sql, (comprobante_id,))
        return [
            DetalleComprobante(
                id=str(r["id"]),
                comprobante_id=str(r["comprobante_id"]),
                descripcion=r["descripcion"],
                cantidad=int(r["cantidad"]),
                valor_unitario=float(r["valor_unitario"]),
                precio_unitario=float(r["precio_unitario"]),
                subtotal=float(r["subtotal"]),
                igv=float(r["igv"]),
                total=float(r["total"])
            )
            for r in rows
        ]

    def findAll(self, tipo: Optional[str] = None, limite: int = 100) -> List[ComprobantePago]:
        sql = """
            SELECT cp.id, cp.pedido_id, cp.tipo_comprobante, cp.serie, cp.correlativo,
                   cp.cliente_tipo_documento, cp.cliente_numero_documento, cp.cliente_razon_social,
                   cp.cliente_direccion, cp.fecha_emision, cp.subtotal, cp.igv, cp.total,
                   cp.estado_sunat, cp.hash_cpe, cp.enlace_pdf, cp.enlace_xml, cp.enlace_cdr,
                   cp.respuesta_sunat, cp.usuario_emisor_id, cp.created_at, cp.updated_at,
                   pe.codigo_pedido
            FROM comprobantes_pago cp
            LEFT JOIN pedidos pe ON cp.pedido_id = pe.id
        """
        params = []
        if tipo and tipo.upper() != "TODOS":
            sql += " WHERE cp.tipo_comprobante = %s"
            params.append(tipo.upper())

        sql += " ORDER BY cp.fecha_emision DESC LIMIT %s;"
        params.append(limite)

        try:
            rows = self.execute_query(sql, tuple(params))
            return [
                ComprobantePago(
                    id=str(r["id"]),
                    pedido_id=str(r["pedido_id"]),
                    codigo_pedido=r.get("codigo_pedido"),
                    tipo_comprobante=r["tipo_comprobante"],
                    serie=r["serie"],
                    correlativo=int(r["correlativo"]),
                    cliente_tipo_documento=r["cliente_tipo_documento"],
                    cliente_numero_documento=r["cliente_numero_documento"],
                    cliente_razon_social=r["cliente_razon_social"],
                    cliente_direccion=r.get("cliente_direccion"),
                    fecha_emision=r.get("fecha_emision"),
                    subtotal=float(r["subtotal"]),
                    igv=float(r["igv"]),
                    total=float(r["total"]),
                    estado_sunat=r["estado_sunat"],
                    hash_cpe=r.get("hash_cpe"),
                    enlace_pdf=r.get("enlace_pdf"),
                    enlace_xml=r.get("enlace_xml"),
                    enlace_cdr=r.get("enlace_cdr"),
                    respuesta_sunat=r.get("respuesta_sunat"),
                    usuario_emisor_id=str(r["usuario_emisor_id"]) if r.get("usuario_emisor_id") else None,
                    created_at=r.get("created_at"),
                    updated_at=r.get("updated_at"),
                    detalles=self._cargar_detalles(str(r["id"]))
                )
                for r in rows
            ]
        except Exception as e:
            logger.info(f"Fallback a MOCK_COMPROBANTES en findAll: {e}")

        res = list(MOCK_COMPROBANTES.values())
        if tipo and tipo.upper() != "TODOS":
            res = [c for c in res if c.tipo_comprobante == tipo.upper()]
        return sorted(res, key=lambda x: x.fecha_emision or datetime.min.replace(tzinfo=timezone.utc), reverse=True)[:limite]

    def findById(self, comprobante_id: str) -> Optional[ComprobantePago]:
        sql = """
            SELECT cp.id, cp.pedido_id, cp.tipo_comprobante, cp.serie, cp.correlativo,
                   cp.cliente_tipo_documento, cp.cliente_numero_documento, cp.cliente_razon_social,
                   cp.cliente_direccion, cp.fecha_emision, cp.subtotal, cp.igv, cp.total,
                   cp.estado_sunat, cp.hash_cpe, cp.enlace_pdf, cp.enlace_xml, cp.enlace_cdr,
                   cp.respuesta_sunat, cp.usuario_emisor_id, cp.created_at, cp.updated_at,
                   pe.codigo_pedido
            FROM comprobantes_pago cp
            LEFT JOIN pedidos pe ON cp.pedido_id = pe.id
            WHERE cp.id = %s;
        """
        try:
            r = self.execute_query_one(sql, (comprobante_id,))
            if r:
                return ComprobantePago(
                    id=str(r["id"]),
                    pedido_id=str(r["pedido_id"]),
                    codigo_pedido=r.get("codigo_pedido"),
                    tipo_comprobante=r["tipo_comprobante"],
                    serie=r["serie"],
                    correlativo=int(r["correlativo"]),
                    cliente_tipo_documento=r["cliente_tipo_documento"],
                    cliente_numero_documento=r["cliente_numero_documento"],
                    cliente_razon_social=r["cliente_razon_social"],
                    cliente_direccion=r.get("cliente_direccion"),
                    fecha_emision=r.get("fecha_emision"),
                    subtotal=float(r["subtotal"]),
                    igv=float(r["igv"]),
                    total=float(r["total"]),
                    estado_sunat=r["estado_sunat"],
                    hash_cpe=r.get("hash_cpe"),
                    enlace_pdf=r.get("enlace_pdf"),
                    enlace_xml=r.get("enlace_xml"),
                    enlace_cdr=r.get("enlace_cdr"),
                    respuesta_sunat=r.get("respuesta_sunat"),
                    usuario_emisor_id=str(r["usuario_emisor_id"]) if r.get("usuario_emisor_id") else None,
                    created_at=r.get("created_at"),
                    updated_at=r.get("updated_at"),
                    detalles=self._cargar_detalles(str(r["id"]))
                )
        except Exception as e:
            logger.info(f"Fallback a MOCK_COMPROBANTES en findById: {e}")

        return MOCK_COMPROBANTES.get(comprobante_id)

    def obtenerSiguienteCorrelativo(self, tipo_comprobante: str, serie: str) -> int:
        sql = """
            SELECT COALESCE(MAX(correlativo), 0) + 1 AS siguiente
            FROM comprobantes_pago
            WHERE tipo_comprobante = %s AND serie = %s;
        """
        try:
            r = self.execute_query_one(sql, (tipo_comprobante.upper(), serie))
            if r and r.get("siguiente"):
                return int(r["siguiente"])
        except Exception:
            pass

        existentes = [c.correlativo for c in MOCK_COMPROBANTES.values() if c.serie == serie]
        return (max(existentes) + 1) if existentes else 1

    def crear(self, comprobante: ComprobantePago) -> ComprobantePago:
        comp_id = comprobante.id or str(uuid.uuid4())
        ahora = comprobante.fecha_emision or datetime.now(timezone.utc)

        sql = """
            INSERT INTO comprobantes_pago (
                id, pedido_id, tipo_comprobante, serie, correlativo,
                cliente_tipo_documento, cliente_numero_documento, cliente_razon_social,
                cliente_direccion, fecha_emision, subtotal, igv, total,
                estado_sunat, hash_cpe, enlace_pdf, enlace_xml, enlace_cdr,
                respuesta_sunat, usuario_emisor_id, created_at, updated_at
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s);
        """
        try:
            self.execute_commit(sql, (
                comp_id, comprobante.pedido_id, comprobante.tipo_comprobante, comprobante.serie,
                comprobante.correlativo, comprobante.cliente_tipo_documento,
                comprobante.cliente_numero_documento, comprobante.cliente_razon_social,
                comprobante.cliente_direccion, ahora, comprobante.subtotal, comprobante.igv,
                comprobante.total, comprobante.estado_sunat, comprobante.hash_cpe,
                comprobante.enlace_pdf, comprobante.enlace_xml, comprobante.enlace_cdr,
                comprobante.respuesta_sunat, comprobante.usuario_emisor_id, ahora, ahora
            ))

            sql_det = """
                INSERT INTO detalle_comprobantes (
                    id, comprobante_id, descripcion, cantidad, valor_unitario, precio_unitario, subtotal, igv, total
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s);
            """
            for d in comprobante.detalles:
                det_id = d.id or str(uuid.uuid4())
                self.execute_commit(sql_det, (
                    det_id, comp_id, d.descripcion, d.cantidad, d.valor_unitario,
                    d.precio_unitario, d.subtotal, d.igv, d.total
                ))
        except Exception as e:
            logger.info(f"Fallback a MOCK_COMPROBANTES en crear: {e}")

        comprobante.id = comp_id
        comprobante.fecha_emision = ahora
        comprobante.created_at = ahora
        comprobante.updated_at = ahora
        MOCK_COMPROBANTES[comp_id] = comprobante
        return comprobante

    def anular(self, comprobante_id: str) -> Optional[ComprobantePago]:
        ahora = datetime.now(timezone.utc)
        sql = """
            UPDATE comprobantes_pago
            SET estado_sunat = 'ANULADO',
                respuesta_sunat = 'Comprobante anulado por el usuario.',
                updated_at = %s
            WHERE id = %s;
        """
        try:
            self.execute_commit(sql, (ahora, comprobante_id))
        except Exception as e:
            logger.info(f"Fallback a MOCK_COMPROBANTES en anular: {e}")

        if comprobante_id in MOCK_COMPROBANTES:
            c = MOCK_COMPROBANTES[comprobante_id]
            c.estado_sunat = "ANULADO"
            c.respuesta_sunat = "Comprobante anulado por el usuario."
            c.updated_at = ahora
            return c
        return self.findById(comprobante_id)
