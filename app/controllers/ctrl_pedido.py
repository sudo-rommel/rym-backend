"""
Controlador de Pedidos (CtrlPedido)
Orquesta los casos de uso CU02, CU03 y CU04 (Registro, Detalle y Aprobación de Arte).
"""
import uuid
from typing import List, Optional
from fastapi import HTTPException, status
from app.daos.dao_pedido import DAOPedido
from app.daos.dao_cliente import DAOCliente
from app.daos.dao_producto import DAOProducto
from app.models.pedido import Pedido, DetallePedido
from app.schemas.pedido_schema import (
    PedidoCreateRequest,
    PedidoArteUpdateRequest,
    PedidoEstadoUpdateRequest,
    PedidoResponse,
    DetallePedidoResponse
)

class CtrlPedido:
    def __init__(
        self,
        dao_pedido: Optional[DAOPedido] = None,
        dao_cliente: Optional[DAOCliente] = None,
        dao_producto: Optional[DAOProducto] = None
    ):
        self.dao_pedido = dao_pedido or DAOPedido()
        self.dao_cliente = dao_cliente or DAOCliente()
        self.dao_producto = dao_producto or DAOProducto()

    def _mapear_a_response(self, p: Pedido) -> PedidoResponse:
        return PedidoResponse(
            id=p.id,
            codigo_pedido=p.codigo_pedido,
            cliente_id=p.cliente_id,
            cliente_nombre=p.cliente_nombre,
            cliente_documento=p.cliente_documento,
            cliente_telefono=p.cliente_telefono,
            canal_origen=p.canal_origen,
            estado=p.estado,
            estado_arte=p.estado_arte,
            arte_final_url=p.arte_final_url,
            pago_confirmado=p.pago_confirmado,
            metodo_pago=p.metodo_pago,
            monto_adelanto=p.monto_adelanto,
            monto_total=p.monto_total,
            saldo_pendiente=p.saldo_pendiente,
            fecha_limite_entrega=p.fecha_limite_entrega,
            modalidad_entrega=p.modalidad_entrega,
            direccion_entrega=p.direccion_entrega,
            notas=p.notas,
            fecha_produccion=p.fecha_produccion,
            fecha_entrega=p.fecha_entrega,
            created_at=p.created_at,
            detalles=[
                DetallePedidoResponse(
                    id=d.id,
                    producto_id=d.producto_id,
                    producto_codigo=d.producto_codigo,
                    producto_nombre=d.producto_nombre,
                    cantidad=d.cantidad,
                    precio_unitario=d.precio_unitario,
                    subtotal=d.subtotal,
                    especificaciones_personalizacion=d.especificaciones_personalizacion,
                    arte_referencia_url=d.arte_referencia_url
                )
                for d in p.detalles
            ]
        )

    def listar_pedidos(self, estado: Optional[str] = None) -> List[PedidoResponse]:
        pedidos = self.dao_pedido.findAll(estado=estado)
        return [self._mapear_a_response(p) for p in pedidos]

    def obtener_pedido(self, pedido_id: str) -> PedidoResponse:
        p = self.dao_pedido.findById(pedido_id)
        if not p:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Pedido '{pedido_id}' no encontrado."
            )
        return self._mapear_a_response(p)

    def registrar_pedido(self, data: PedidoCreateRequest, usuario_id: Optional[str] = None) -> PedidoResponse:
        """Crea un pedido validando cliente, productos y calculando el monto total."""
        cliente = self.dao_cliente.findById(data.cliente_id)
        if not cliente:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Cliente '{data.cliente_id}' no encontrado."
            )

        detalles_resueltos: List[DetallePedido] = []
        monto_total = 0.0

        for item in data.detalles:
            producto = self.dao_producto.findById(item.producto_id)
            if not producto:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Producto '{item.producto_id}' no encontrado."
                )

            precio = item.precio_unitario if item.precio_unitario is not None else producto.precio_base
            subtotal = round(precio * item.cantidad, 2)
            monto_total += subtotal

            detalles_resueltos.append(
                DetallePedido(
                    id=str(uuid.uuid4()),
                    pedido_id=None,
                    producto_id=producto.id,
                    producto_codigo=producto.codigo,
                    producto_nombre=producto.nombre,
                    cantidad=item.cantidad,
                    precio_unitario=precio,
                    subtotal=subtotal,
                    especificaciones_personalizacion=item.especificaciones_personalizacion,
                    arte_referencia_url=item.arte_referencia_url
                )
            )

        monto_total = round(monto_total, 2)
        if data.monto_adelanto > monto_total:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"El adelanto (S/ {data.monto_adelanto:.2f}) no puede superar el total del pedido (S/ {monto_total:.2f})."
            )

        cliente_info = {
            "nombre": cliente.nombre_completo,
            "documento": cliente.numero_documento,
            "telefono": cliente.telefono
        }

        nuevo = self.dao_pedido.crear(
            data=data,
            detalles_resueltos=detalles_resueltos,
            monto_total=monto_total,
            cliente_info=cliente_info,
            usuario_id=usuario_id
        )
        return self._mapear_a_response(nuevo)

    def actualizar_arte(self, pedido_id: str, data: PedidoArteUpdateRequest) -> PedidoResponse:
        """Actualiza el estado del arte (SIN_ARTE, EN_REVISION, APROBADO) y pasa a EN_DISENO si estaba RECIBIDO."""
        pedido = self.dao_pedido.findById(pedido_id)
        if not pedido:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Pedido '{pedido_id}' no encontrado."
            )

        est_arte = data.estado_arte.upper()
        if est_arte not in ("SIN_ARTE", "EN_REVISION", "APROBADO"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Estado de arte inválido. Use: SIN_ARTE, EN_REVISION o APROBADO."
            )

        actualizado = self.dao_pedido.updateEstadoArte(pedido_id, est_arte, data.arte_final_url)
        if actualizado and actualizado.estado == "RECIBIDO" and est_arte in ("EN_REVISION", "APROBADO"):
            actualizado = self.dao_pedido.updateEstado(pedido_id, "EN_DISENO")

        return self._mapear_a_response(actualizado)

    def cambiar_estado(self, pedido_id: str, data: PedidoEstadoUpdateRequest) -> PedidoResponse:
        """Actualiza manualmente el estado del pedido (excepto EN_PRODUCCION que requiere CtrlProduccion)."""
        est = data.estado.upper()
        permitidos = ("RECIBIDO", "EN_DISENO", "PRODUCIDO", "ENTREGADO", "CANCELADO")
        if est not in permitidos:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Para pasar a EN_PRODUCCION use el módulo de Producción (descuento automático de kardex)."
            )

        actualizado = self.dao_pedido.updateEstado(pedido_id, est)
        if not actualizado:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Pedido '{pedido_id}' no encontrado."
            )
        return self._mapear_a_response(actualizado)
