"""
Controlador de Producción (CtrlProduccion)
Orquesta el caso de uso CU05 y la transición crítica t2 -> EN_PRODUCCION
ejecutando el descuento automático de insumos del Kardex (PU-01 / PU-02).
"""
from typing import Dict, List, Optional
from fastapi import HTTPException, status
from app.daos.dao_pedido import DAOPedido
from app.daos.dao_producto import DAOProducto
from app.daos.dao_inventario import DAOInventario, StockInsuficienteException
from app.services.inventario_service import InventarioService
from app.controllers.ctrl_pedido import CtrlPedido
from app.schemas.pedido_schema import PedidoResponse

class CtrlProduccion:
    def __init__(
        self,
        dao_pedido: Optional[DAOPedido] = None,
        dao_producto: Optional[DAOProducto] = None,
        dao_inventario: Optional[DAOInventario] = None
    ):
        self.dao_pedido = dao_pedido or DAOPedido()
        self.dao_producto = dao_producto or DAOProducto()
        self.dao_inventario = dao_inventario or DAOInventario()
        self.inventario_service = InventarioService(self.dao_inventario)
        self.ctrl_pedido = CtrlPedido(self.dao_pedido, dao_producto=self.dao_producto)

    def listar_cola_produccion(self) -> List[PedidoResponse]:
        """Retorna pedidos relevantes para el panel de diseño y fabricación."""
        todos = self.dao_pedido.findAll(limite=150)
        relevantes = [p for p in todos if p.estado in ("RECIBIDO", "EN_DISENO", "EN_PRODUCCION", "PRODUCIDO")]
        return [self.ctrl_pedido._mapear_a_response(p) for p in relevantes]

    def iniciar_produccion(self, pedido_id: str, usuario_id: Optional[str] = None) -> dict:
        """
        Transición t2 -> EN_PRODUCCION:
        1. Valida que el pedido exista y no esté ya en producción/producido/entregado.
        2. Valida que el arte esté APROBADO.
        3. Calcula los insumos requeridos multiplicando cantidad * receta (producto_insumos).
        4. Ejecuta InventarioService.procesar_descuento_produccion (PU-01 / PU-02).
        5. Actualiza el pedido a EN_PRODUCCION.
        """
        pedido = self.dao_pedido.findById(pedido_id)
        if not pedido:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Pedido '{pedido_id}' no encontrado."
            )

        if pedido.estado in ("EN_PRODUCCION", "PRODUCIDO", "ENTREGADO"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"El pedido {pedido.codigo_pedido} ya se encuentra en estado '{pedido.estado}'."
            )

        if pedido.estado_arte != "APROBADO":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"No se puede iniciar producción de {pedido.codigo_pedido}: el arte debe estar APROBADO (actual: {pedido.estado_arte})."
            )

        # Agrupar insumos requeridos por todas las líneas del pedido
        consumo_por_insumo: Dict[str, float] = {}
        for detalle in pedido.detalles:
            producto = self.dao_producto.findById(detalle.producto_id)
            if producto and producto.receta:
                for item_receta in producto.receta:
                    req_total = float(item_receta.cantidad_requerida) * int(detalle.cantidad)
                    consumo_por_insumo[item_receta.insumo_id] = (
                        consumo_por_insumo.get(item_receta.insumo_id, 0.0) + req_total
                    )

        items_a_descontar = [
            {"insumo_id": ins_id, "cantidad": cant}
            for ins_id, cant in consumo_por_insumo.items()
            if cant > 0
        ]

        movimientos = []
        if items_a_descontar:
            try:
                movimientos = self.inventario_service.procesar_descuento_produccion(
                    pedido_id=pedido.id,
                    items_a_descontar=items_a_descontar,
                    usuario_id=usuario_id
                )
            except StockInsuficienteException as e:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=str(e)
                )

        actualizado = self.dao_pedido.updateEstado(
            pedido_id=pedido.id,
            nuevo_estado="EN_PRODUCCION",
            usuario_produccion_id=usuario_id
        )

        return {
            "mensaje": f"Producción iniciada para {pedido.codigo_pedido}. Kardex actualizado ({len(movimientos)} salidas).",
            "insumos_descontados": len(movimientos),
            "pedido": self.ctrl_pedido._mapear_a_response(actualizado)
        }

    def finalizar_produccion(self, pedido_id: str) -> PedidoResponse:
        """Transición t3 -> PRODUCIDO tras pasar control de calidad."""
        pedido = self.dao_pedido.findById(pedido_id)
        if not pedido:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Pedido '{pedido_id}' no encontrado."
            )

        if pedido.estado != "EN_PRODUCCION":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Solo se puede finalizar producción desde estado EN_PRODUCCION (actual: {pedido.estado})."
            )

        actualizado = self.dao_pedido.updateEstado(pedido_id, "PRODUCIDO")
        return self.ctrl_pedido._mapear_a_response(actualizado)

    def entregar_pedido(self, pedido_id: str) -> PedidoResponse:
        """Transición t4 -> ENTREGADO al entregar al cliente."""
        pedido = self.dao_pedido.findById(pedido_id)
        if not pedido:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Pedido '{pedido_id}' no encontrado."
            )

        if pedido.estado != "PRODUCIDO":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"El pedido debe estar PRODUCIDO antes de entregarse (actual: {pedido.estado})."
            )

        actualizado = self.dao_pedido.updateEstado(pedido_id, "ENTREGADO")
        return self.ctrl_pedido._mapear_a_response(actualizado)
