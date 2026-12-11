import pytest
from datetime import datetime, timezone, timedelta
from fastapi import HTTPException
from app.controllers.ctrl_pedido import CtrlPedido
from app.controllers.ctrl_produccion import CtrlProduccion
from app.daos.dao_pedido import DAOPedido, MOCK_PEDIDOS
from app.daos.dao_cliente import DAOCliente, MOCK_CLIENTES
from app.daos.dao_producto import DAOProducto, MOCK_PRODUCTOS
from app.daos.dao_inventario import DAOInventario, MOCK_INSUMOS
from app.schemas.pedido_schema import (
    PedidoCreateRequest,
    DetallePedidoCreateRequest,
    PedidoArteUpdateRequest
)

def test_crear_pedido_y_aprobar_arte():
    """Valida creación de pedido con cálculo de total y transición de arte a APROBADO."""
    ctrl_ped = CtrlPedido()
    cliente_id = next(iter(MOCK_CLIENTES.keys()))
    producto_id = next(iter(MOCK_PRODUCTOS.keys()))

    req = PedidoCreateRequest(
        cliente_id=cliente_id,
        canal_origen="WHATSAPP",
        metodo_pago="YAPE",
        monto_adelanto=20.0,
        pago_confirmado=True,
        fecha_limite_entrega=datetime.now(timezone.utc) + timedelta(days=2),
        modalidad_entrega="RECOJO_TIENDA",
        estado_arte="EN_REVISION",
        detalles=[
            DetallePedidoCreateRequest(
                producto_id=producto_id,
                cantidad=2,
                especificaciones_personalizacion={"color": "Blanco"}
            )
        ]
    )

    creado = ctrl_ped.registrar_pedido(req)
    assert creado.estado == "RECIBIDO"
    assert creado.monto_total > 0
    assert creado.saldo_pendiente == round(creado.monto_total - 20.0, 2)

    actualizado = ctrl_ped.actualizar_arte(
        creado.id,
        PedidoArteUpdateRequest(estado_arte="APROBADO", arte_final_url="https://example.com/arte.png")
    )
    assert actualizado.estado_arte == "APROBADO"
    assert actualizado.estado == "EN_DISENO"

def test_iniciar_produccion_rechaza_sin_arte_aprobado():
    """No debe permitir iniciar producción si el arte no está APROBADO."""
    ctrl_ped = CtrlPedido()
    ctrl_prod = CtrlProduccion()
    cliente_id = next(iter(MOCK_CLIENTES.keys()))
    producto_id = next(iter(MOCK_PRODUCTOS.keys()))

    req = PedidoCreateRequest(
        cliente_id=cliente_id,
        fecha_limite_entrega=datetime.now(timezone.utc) + timedelta(days=2),
        estado_arte="SIN_ARTE",
        detalles=[DetallePedidoCreateRequest(producto_id=producto_id, cantidad=1)]
    )
    creado = ctrl_ped.registrar_pedido(req)

    with pytest.raises(HTTPException) as exc:
        ctrl_prod.iniciar_produccion(creado.id)
    assert exc.value.status_code == 400
    assert "APROBADO" in exc.value.detail

def test_iniciar_produccion_descuenta_kardex_pu01_y_valida_stock_pu02():
    """
    Valida PU-01 (descuento automático al pasar a EN_PRODUCCION)
    y PU-02 (error si el stock del insumo es insuficiente).
    """
    dao_inv = DAOInventario()
    dao_prod = DAOProducto()
    ctrl_ped = CtrlPedido(dao_producto=dao_prod)
    ctrl_prod = CtrlProduccion(dao_producto=dao_prod, dao_inventario=dao_inv)

    cliente_id = next(iter(MOCK_CLIENTES.keys()))
    # Usar taza blanca (PROD-TAZ-01) que consume INS-TAZ-01 (stock 25)
    prod_taza = MOCK_PRODUCTOS["33333333-3333-3333-3333-333333333301"]
    insumo_taza_id = prod_taza.receta[0].insumo_id
    stock_antes = dao_inv.getSaldo(insumo_taza_id)

    req_ok = PedidoCreateRequest(
        cliente_id=cliente_id,
        fecha_limite_entrega=datetime.now(timezone.utc) + timedelta(days=2),
        estado_arte="APROBADO",
        detalles=[DetallePedidoCreateRequest(producto_id=prod_taza.id, cantidad=2)]
    )
    pedido_ok = ctrl_ped.registrar_pedido(req_ok)

    res = ctrl_prod.iniciar_produccion(pedido_ok.id)
    assert res["pedido"].estado == "EN_PRODUCCION"
    assert res["insumos_descontados"] >= 1
    stock_despues = dao_inv.getSaldo(insumo_taza_id)
    assert stock_despues < stock_antes

    # PU-02: Pedido con cantidad excesiva debe fallar sin descontar
    req_exceso = PedidoCreateRequest(
        cliente_id=cliente_id,
        fecha_limite_entrega=datetime.now(timezone.utc) + timedelta(days=2),
        estado_arte="APROBADO",
        detalles=[DetallePedidoCreateRequest(producto_id=prod_taza.id, cantidad=9999)]
    )
    pedido_exceso = ctrl_ped.registrar_pedido(req_exceso)

    with pytest.raises(HTTPException) as exc:
        ctrl_prod.iniciar_produccion(pedido_exceso.id)
    assert exc.value.status_code == 400
    assert "Stock insuficiente" in exc.value.detail
    assert dao_inv.getSaldo(insumo_taza_id) == stock_despues

    # Finalizar producción -> PRODUCIDO -> ENTREGADO
    prod_fin = ctrl_prod.finalizar_produccion(pedido_ok.id)
    assert prod_fin.estado == "PRODUCIDO"
    entregado = ctrl_prod.entregar_pedido(pedido_ok.id)
    assert entregado.estado == "ENTREGADO"
