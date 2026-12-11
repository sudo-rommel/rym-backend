"""
DAO de Pedidos (DAOPedido)
Capa de Acceso a Datos estricta para 'pedidos' y 'detalle_pedidos'.
Soporta PostgreSQL en Supabase con fallback transparente a memoria.
"""
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone, timedelta
import uuid
import json
import logging
from app.daos.base_dao import BaseDAO
from app.daos.dao_cliente import MOCK_CLIENTES
from app.daos.dao_producto import MOCK_PRODUCTOS
from app.models.pedido import Pedido, DetallePedido
from app.schemas.pedido_schema import PedidoCreateRequest

logger = logging.getLogger(__name__)

# Mock Store en memoria para desarrollo local / pruebas
MOCK_PEDIDOS: Dict[str, Pedido] = {
    "55555555-5555-5555-5555-555555555501": Pedido(
        id="55555555-5555-5555-5555-555555555501",
        codigo_pedido="PED-2026-0001",
        cliente_id="11111111-1111-1111-1111-111111111101",
        cliente_nombre="Rommel Eduardo Navarro Domínguez",
        cliente_documento="72849102",
        cliente_telefono="987654321",
        canal_origen="WHATSAPP",
        estado="EN_DISENO",
        estado_arte="APROBADO",
        arte_final_url="https://placehold.co/600x400/0A0A0C/D4AF37?text=Arte+Taza+Aniversario",
        pago_confirmado=True,
        metodo_pago="YAPE",
        monto_adelanto=25.00,
        monto_total=50.00,
        fecha_limite_entrega=datetime.now(timezone.utc) + timedelta(days=2),
        modalidad_entrega="RECOJO_TIENDA",
        notas="2 tazas blancas personalizadas con foto familiar y texto dorado.",
        created_at=datetime.now(timezone.utc) - timedelta(hours=5),
        detalles=[
            DetallePedido(
                id="dp-001",
                pedido_id="55555555-5555-5555-5555-555555555501",
                producto_id="33333333-3333-3333-3333-333333333301",
                producto_codigo="PROD-TAZ-01",
                producto_nombre="Taza Personalizada Clásica 11oz",
                cantidad=2,
                precio_unitario=25.00,
                subtotal=50.00,
                especificaciones_personalizacion={"color": "Blanco", "texto": "Feliz Aniversario"}
            )
        ]
    ),
    "55555555-5555-5555-5555-555555555502": Pedido(
        id="55555555-5555-5555-5555-555555555502",
        codigo_pedido="PED-2026-0002",
        cliente_id="11111111-1111-1111-1111-111111111102",
        cliente_nombre="María Elena Vásquez Cornejo",
        cliente_documento="45678912",
        cliente_telefono="912345678",
        canal_origen="FACEBOOK",
        estado="RECIBIDO",
        estado_arte="EN_REVISION",
        pago_confirmado=True,
        metodo_pago="PLIN",
        monto_adelanto=20.00,
        monto_total=35.00,
        fecha_limite_entrega=datetime.now(timezone.utc) + timedelta(days=3),
        modalidad_entrega="DELIVERY",
        direccion_entrega="Jr. Las Gardenias 123, Los Olivos",
        notas="Polo talla M con diseño de mascota.",
        created_at=datetime.now(timezone.utc) - timedelta(hours=2),
        detalles=[
            DetallePedido(
                id="dp-002",
                pedido_id="55555555-5555-5555-5555-555555555502",
                producto_id="33333333-3333-3333-3333-333333333302",
                producto_codigo="PROD-POL-01",
                producto_nombre="Polo Estampado Algodón 20/1",
                cantidad=1,
                precio_unitario=35.00,
                subtotal=35.00,
                especificaciones_personalizacion={"talla": "M", "color": "Blanco"}
            )
        ]
    ),
    "55555555-5555-5555-5555-555555555503": Pedido(
        id="55555555-5555-5555-5555-555555555503",
        codigo_pedido="PED-2026-0003",
        cliente_id="11111111-1111-1111-1111-111111111103",
        cliente_nombre="Inversiones & Eventos Perú S.A.C.",
        cliente_documento="20601234567",
        cliente_telefono="998877665",
        canal_origen="WHATSAPP",
        estado="ENTREGADO",
        estado_arte="APROBADO",
        pago_confirmado=True,
        metodo_pago="TRANSFERENCIA",
        monto_adelanto=250.00,
        monto_total=250.00,
        fecha_limite_entrega=datetime.now(timezone.utc) - timedelta(days=1),
        fecha_produccion=datetime.now(timezone.utc) - timedelta(days=2),
        fecha_entrega=datetime.now(timezone.utc) - timedelta(days=1),
        modalidad_entrega="RECOJO_TIENDA",
        notas="10 tazas corporativas con logo de empresa.",
        created_at=datetime.now(timezone.utc) - timedelta(days=3),
        detalles=[
            DetallePedido(
                id="dp-003",
                pedido_id="55555555-5555-5555-5555-555555555503",
                producto_id="33333333-3333-3333-3333-333333333301",
                producto_codigo="PROD-TAZ-01",
                producto_nombre="Taza Personalizada Clásica 11oz",
                cantidad=10,
                precio_unitario=25.00,
                subtotal=250.00,
                especificaciones_personalizacion={"logo": "Corporativo"}
            )
        ]
    )
}

class DAOPedido(BaseDAO):

    def _generar_codigo_mock(self) -> str:
        year = datetime.now(timezone.utc).year
        num = len(MOCK_PEDIDOS) + 1
        return f"PED-{year}-{num:04d}"

    def _cargar_detalles(self, pedido_id: str) -> List[DetallePedido]:
        sql = """
            SELECT dp.id, dp.pedido_id, dp.producto_id, dp.cantidad, dp.precio_unitario, dp.subtotal,
                   dp.especificaciones_personalizacion, dp.arte_referencia_url, dp.created_at,
                   p.codigo AS producto_codigo, p.nombre AS producto_nombre
            FROM detalle_pedidos dp
            JOIN productos p ON dp.producto_id = p.id
            WHERE dp.pedido_id = %s;
        """
        rows = self.execute_query(sql, (pedido_id,))
        return [
            DetallePedido(
                id=str(r["id"]),
                pedido_id=str(r["pedido_id"]),
                producto_id=str(r["producto_id"]),
                producto_codigo=r.get("producto_codigo"),
                producto_nombre=r.get("producto_nombre"),
                cantidad=int(r["cantidad"]),
                precio_unitario=float(r["precio_unitario"]),
                subtotal=float(r["subtotal"]),
                especificaciones_personalizacion=r.get("especificaciones_personalizacion") or {},
                arte_referencia_url=r.get("arte_referencia_url"),
                created_at=r.get("created_at")
            )
            for r in rows
        ]

    def findAll(self, estado: Optional[str] = None, limite: int = 100) -> List[Pedido]:
        """Obtiene la lista de pedidos con sus detalles e información del cliente."""
        sql = """
            SELECT pe.id, pe.codigo_pedido, pe.cliente_id, pe.canal_origen, pe.estado, pe.estado_arte,
                   pe.arte_final_url, pe.pago_confirmado, pe.metodo_pago, pe.monto_adelanto, pe.monto_total,
                   pe.fecha_limite_entrega, pe.modalidad_entrega, pe.direccion_entrega, pe.notas,
                   pe.usuario_registro_id, pe.usuario_produccion_id, pe.fecha_produccion, pe.fecha_entrega,
                   pe.created_at, pe.updated_at,
                   c.nombres AS cli_nombres, c.apellidos AS cli_apellidos,
                   c.numero_documento AS cli_doc, c.telefono AS cli_tel
            FROM pedidos pe
            JOIN clientes c ON pe.cliente_id = c.id
        """
        params: List[Any] = []
        if estado and estado.upper() != "TODOS":
            sql += " WHERE pe.estado = %s"
            params.append(estado.upper())

        sql += " ORDER BY pe.created_at DESC LIMIT %s;"
        params.append(limite)

        try:
            rows = self.execute_query(sql, tuple(params))
            pedidos = []
            for r in rows:
                pid = str(r["id"])
                nombre_cli = f"{r['cli_nombres']} {r['cli_apellidos'] or ''}".strip()
                pedidos.append(
                    Pedido(
                        id=pid,
                        codigo_pedido=r["codigo_pedido"],
                        cliente_id=str(r["cliente_id"]),
                        cliente_nombre=nombre_cli,
                        cliente_documento=r.get("cli_doc"),
                        cliente_telefono=r.get("cli_tel"),
                        canal_origen=r["canal_origen"],
                        estado=r["estado"],
                        estado_arte=r["estado_arte"],
                        arte_final_url=r.get("arte_final_url"),
                        pago_confirmado=bool(r["pago_confirmado"]),
                        metodo_pago=r.get("metodo_pago") or "YAPE",
                        monto_adelanto=float(r["monto_adelanto"]),
                        monto_total=float(r["monto_total"]),
                        fecha_limite_entrega=r.get("fecha_limite_entrega"),
                        modalidad_entrega=r["modalidad_entrega"],
                        direccion_entrega=r.get("direccion_entrega"),
                        notas=r.get("notas"),
                        usuario_registro_id=str(r["usuario_registro_id"]) if r.get("usuario_registro_id") else None,
                        usuario_produccion_id=str(r["usuario_produccion_id"]) if r.get("usuario_produccion_id") else None,
                        fecha_produccion=r.get("fecha_produccion"),
                        fecha_entrega=r.get("fecha_entrega"),
                        created_at=r.get("created_at"),
                        updated_at=r.get("updated_at"),
                        detalles=self._cargar_detalles(pid)
                    )
                )
            return pedidos
        except Exception as e:
            logger.info(f"Fallback a MOCK_PEDIDOS en findAll: {e}")

        res = list(MOCK_PEDIDOS.values())
        if estado and estado.upper() != "TODOS":
            res = [p for p in res if p.estado == estado.upper()]
        return sorted(res, key=lambda x: x.created_at or datetime.min.replace(tzinfo=timezone.utc), reverse=True)[:limite]

    def findById(self, pedido_id: str) -> Optional[Pedido]:
        """Busca un pedido por su UUID."""
        sql = """
            SELECT pe.id, pe.codigo_pedido, pe.cliente_id, pe.canal_origen, pe.estado, pe.estado_arte,
                   pe.arte_final_url, pe.pago_confirmado, pe.metodo_pago, pe.monto_adelanto, pe.monto_total,
                   pe.fecha_limite_entrega, pe.modalidad_entrega, pe.direccion_entrega, pe.notas,
                   pe.usuario_registro_id, pe.usuario_produccion_id, pe.fecha_produccion, pe.fecha_entrega,
                   pe.created_at, pe.updated_at,
                   c.nombres AS cli_nombres, c.apellidos AS cli_apellidos,
                   c.numero_documento AS cli_doc, c.telefono AS cli_tel
            FROM pedidos pe
            JOIN clientes c ON pe.cliente_id = c.id
            WHERE pe.id = %s;
        """
        try:
            r = self.execute_query_one(sql, (pedido_id,))
            if r:
                pid = str(r["id"])
                nombre_cli = f"{r['cli_nombres']} {r['cli_apellidos'] or ''}".strip()
                return Pedido(
                    id=pid,
                    codigo_pedido=r["codigo_pedido"],
                    cliente_id=str(r["cliente_id"]),
                    cliente_nombre=nombre_cli,
                    cliente_documento=r.get("cli_doc"),
                    cliente_telefono=r.get("cli_tel"),
                    canal_origen=r["canal_origen"],
                    estado=r["estado"],
                    estado_arte=r["estado_arte"],
                    arte_final_url=r.get("arte_final_url"),
                    pago_confirmado=bool(r["pago_confirmado"]),
                    metodo_pago=r.get("metodo_pago") or "YAPE",
                    monto_adelanto=float(r["monto_adelanto"]),
                    monto_total=float(r["monto_total"]),
                    fecha_limite_entrega=r.get("fecha_limite_entrega"),
                    modalidad_entrega=r["modalidad_entrega"],
                    direccion_entrega=r.get("direccion_entrega"),
                    notas=r.get("notas"),
                    usuario_registro_id=str(r["usuario_registro_id"]) if r.get("usuario_registro_id") else None,
                    usuario_produccion_id=str(r["usuario_produccion_id"]) if r.get("usuario_produccion_id") else None,
                    fecha_produccion=r.get("fecha_produccion"),
                    fecha_entrega=r.get("fecha_entrega"),
                    created_at=r.get("created_at"),
                    updated_at=r.get("updated_at"),
                    detalles=self._cargar_detalles(pid)
                )
        except Exception as e:
            logger.info(f"Fallback a MOCK_PEDIDOS en findById: {e}")

        return MOCK_PEDIDOS.get(pedido_id)

    def crear(
        self,
        data: PedidoCreateRequest,
        detalles_resueltos: List[DetallePedido],
        monto_total: float,
        cliente_info: Optional[Dict[str, str]] = None,
        usuario_id: Optional[str] = None
    ) -> Pedido:
        """Crea un nuevo pedido con sus líneas de detalle."""
        pedido_id = str(uuid.uuid4())
        ahora = datetime.now(timezone.utc)
        codigo_generado = self._generar_codigo_mock()

        sql_ped = """
            INSERT INTO pedidos (
                id, cliente_id, canal_origen, estado, estado_arte, arte_final_url,
                pago_confirmado, metodo_pago, monto_adelanto, monto_total,
                fecha_limite_entrega, modalidad_entrega, direccion_entrega, notas,
                usuario_registro_id, created_at, updated_at
            ) VALUES (%s, %s, %s, 'RECIBIDO', %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING id, codigo_pedido, created_at;
        """
        try:
            res = self.execute_commit(sql_ped, (
                pedido_id, data.cliente_id, data.canal_origen.upper(),
                data.estado_arte.upper(), data.arte_final_url,
                data.pago_confirmado, data.metodo_pago.upper(),
                data.monto_adelanto, monto_total,
                data.fecha_limite_entrega, data.modalidad_entrega.upper(),
                data.direccion_entrega, data.notas, usuario_id, ahora, ahora
            ))
            if res and res.get("codigo_pedido"):
                codigo_generado = res["codigo_pedido"]

            sql_det = """
                INSERT INTO detalle_pedidos (
                    id, pedido_id, producto_id, cantidad, precio_unitario, subtotal,
                    especificaciones_personalizacion, arte_referencia_url, created_at
                ) VALUES (%s, %s, %s, %s, %s, %s, %s::jsonb, %s, %s);
            """
            for d in detalles_resueltos:
                det_id = d.id or str(uuid.uuid4())
                self.execute_commit(sql_det, (
                    det_id, pedido_id, d.producto_id, d.cantidad, d.precio_unitario, d.subtotal,
                    json.dumps(d.especificaciones_personalizacion or {}), d.arte_referencia_url, ahora
                ))
        except Exception as e:
            logger.info(f"Fallback a MOCK_PEDIDOS en crear: {e}")

        cli_nombre = cliente_info.get("nombre") if cliente_info else None
        cli_doc = cliente_info.get("documento") if cliente_info else None
        cli_tel = cliente_info.get("telefono") if cliente_info else None

        if not cli_nombre and data.cliente_id in MOCK_CLIENTES:
            c = MOCK_CLIENTES[data.cliente_id]
            cli_nombre = c.nombre_completo
            cli_doc = c.numero_documento
            cli_tel = c.telefono

        for d in detalles_resueltos:
            d.pedido_id = pedido_id
            if not d.producto_nombre and d.producto_id in MOCK_PRODUCTOS:
                prod = MOCK_PRODUCTOS[d.producto_id]
                d.producto_nombre = prod.nombre
                d.producto_codigo = prod.codigo

        nuevo = Pedido(
            id=pedido_id,
            codigo_pedido=codigo_generado,
            cliente_id=data.cliente_id,
            cliente_nombre=cli_nombre or "Cliente Registrado",
            cliente_documento=cli_doc,
            cliente_telefono=cli_tel,
            canal_origen=data.canal_origen.upper(),
            estado="RECIBIDO",
            estado_arte=data.estado_arte.upper(),
            arte_final_url=data.arte_final_url,
            pago_confirmado=data.pago_confirmado,
            metodo_pago=data.metodo_pago.upper(),
            monto_adelanto=float(data.monto_adelanto),
            monto_total=float(monto_total),
            fecha_limite_entrega=data.fecha_limite_entrega,
            modalidad_entrega=data.modalidad_entrega.upper(),
            direccion_entrega=data.direccion_entrega,
            notas=data.notas,
            usuario_registro_id=usuario_id,
            created_at=ahora,
            updated_at=ahora,
            detalles=detalles_resueltos
        )
        MOCK_PEDIDOS[pedido_id] = nuevo
        return nuevo

    def updateEstadoArte(self, pedido_id: str, estado_arte: str, arte_final_url: Optional[str] = None) -> Optional[Pedido]:
        """Actualiza el estado de aprobación del arte del pedido."""
        ahora = datetime.now(timezone.utc)
        sql = """
            UPDATE pedidos
            SET estado_arte = %s,
                arte_final_url = COALESCE(%s, arte_final_url),
                updated_at = %s
            WHERE id = %s;
        """
        try:
            self.execute_commit(sql, (estado_arte.upper(), arte_final_url, ahora, pedido_id))
        except Exception as e:
            logger.info(f"Fallback a MOCK_PEDIDOS en updateEstadoArte: {e}")

        if pedido_id in MOCK_PEDIDOS:
            p = MOCK_PEDIDOS[pedido_id]
            p.estado_arte = estado_arte.upper()
            if arte_final_url:
                p.arte_final_url = arte_final_url
            p.updated_at = ahora
            return p

        return self.findById(pedido_id)

    def updateEstado(
        self,
        pedido_id: str,
        nuevo_estado: str,
        usuario_produccion_id: Optional[str] = None
    ) -> Optional[Pedido]:
        """Actualiza el estado operativo del pedido y marcas temporales."""
        ahora = datetime.now(timezone.utc)
        est = nuevo_estado.upper()

        sql = """
            UPDATE pedidos
            SET estado = %s,
                usuario_produccion_id = COALESCE(%s, usuario_produccion_id),
                fecha_produccion = CASE WHEN %s = 'EN_PRODUCCION' THEN COALESCE(fecha_produccion, %s) ELSE fecha_produccion END,
                fecha_entrega = CASE WHEN %s = 'ENTREGADO' THEN COALESCE(fecha_entrega, %s) ELSE fecha_entrega END,
                updated_at = %s
            WHERE id = %s;
        """
        try:
            self.execute_commit(sql, (est, usuario_produccion_id, est, ahora, est, ahora, ahora, pedido_id))
        except Exception as e:
            logger.info(f"Fallback a MOCK_PEDIDOS en updateEstado: {e}")

        if pedido_id in MOCK_PEDIDOS:
            p = MOCK_PEDIDOS[pedido_id]
            p.estado = est
            if usuario_produccion_id:
                p.usuario_produccion_id = usuario_produccion_id
            if est == "EN_PRODUCCION" and not p.fecha_produccion:
                p.fecha_produccion = ahora
            if est == "ENTREGADO" and not p.fecha_entrega:
                p.fecha_entrega = ahora
            p.updated_at = ahora
            return p

        return self.findById(pedido_id)
