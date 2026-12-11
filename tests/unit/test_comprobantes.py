import pytest
from pydantic import ValidationError
from app.schemas.comprobante_schema import ComprobanteCreateRequest
from app.controllers.ctrl_comprobante import CtrlComprobante
from app.daos.dao_pedido import MOCK_PEDIDOS
from app.services.facturacion_service import FacturacionService

def test_pu05_validacion_dni_boleta():
    """PU-05: DNI en Boleta debe tener exactamente 8 dígitos numéricos."""
    req = ComprobanteCreateRequest(
        pedido_id="55555555-5555-5555-5555-555555555501",
        tipo_comprobante="BOLETA",
        cliente_tipo_documento="DNI",
        cliente_numero_documento="72849102",
        cliente_razon_social="Rommel Navarro"
    )
    assert req.cliente_numero_documento == "72849102"

    with pytest.raises(ValidationError):
        ComprobanteCreateRequest(
            pedido_id="55555555-5555-5555-5555-555555555501",
            tipo_comprobante="BOLETA",
            cliente_tipo_documento="DNI",
            cliente_numero_documento="12345",
            cliente_razon_social="Rommel Navarro"
        )

def test_pu06_validacion_ruc_factura():
    """PU-06: Factura requiere RUC de 11 dígitos iniciando con 10, 20, 15 o 17."""
    req = ComprobanteCreateRequest(
        pedido_id="55555555-5555-5555-5555-555555555503",
        tipo_comprobante="FACTURA",
        cliente_tipo_documento="RUC",
        cliente_numero_documento="20601234567",
        cliente_razon_social="Inversiones & Eventos Perú S.A.C."
    )
    assert req.tipo_comprobante == "FACTURA"

    # RUC inválido que empieza con 30
    with pytest.raises(ValidationError):
        ComprobanteCreateRequest(
            pedido_id="55555555-5555-5555-5555-555555555503",
            tipo_comprobante="FACTURA",
            cliente_tipo_documento="RUC",
            cliente_numero_documento="30601234567",
            cliente_razon_social="Empresa Inválida"
        )

    # Factura con DNI debe fallar
    with pytest.raises(ValidationError):
        ComprobanteCreateRequest(
            pedido_id="55555555-5555-5555-5555-555555555501",
            tipo_comprobante="FACTURA",
            cliente_tipo_documento="DNI",
            cliente_numero_documento="72849102",
            cliente_razon_social="Rommel Navarro"
        )

def test_calculo_igv_y_emision_comprobante():
    """Valida cálculo exacto de IGV 18% y emisión simulada OSE/SUNAT."""
    subtotal, igv = FacturacionService.desglosar_igv(118.00)
    assert subtotal == 100.00
    assert igv == 18.00

    ctrl = CtrlComprobante()
    pedido_id = next(iter(MOCK_PEDIDOS.keys()))
    req = ComprobanteCreateRequest(
        pedido_id=pedido_id,
        tipo_comprobante="BOLETA",
        cliente_tipo_documento="DNI",
        cliente_numero_documento="72849102",
        cliente_razon_social="Rommel Eduardo Navarro"
    )
    emitido = ctrl.emitir_comprobante(req)
    assert emitido.serie == "B001"
    assert emitido.estado_sunat == "ACEPTADO"
    assert round(emitido.subtotal + emitido.igv, 2) == emitido.total
    assert emitido.hash_cpe is not None
