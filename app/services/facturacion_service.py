"""
Servicio de Facturación Electrónica (FacturacionService - Stub OSE / SUNAT)
Encapsula el cálculo de IGV (18% en Perú) y la simulación de envío a OSE/SUNAT
desacoplada de la lógica de controladores conforme a la arquitectura.
"""
import hashlib
from typing import Dict, Tuple

IGV_TASA = 0.18

class FacturacionService:
    """Adaptador OSE / SUNAT con soporte de simulación local para MVP."""

    @staticmethod
    def desglosar_igv(total_con_igv: float) -> Tuple[float, float]:
        """
        Dado un monto total (precio incluido IGV), calcula:
        - subtotal (op. gravada)
        - igv (18%)
        Garantiza subtotal + igv == total_con_igv.
        """
        total = round(float(total_con_igv), 2)
        subtotal = round(total / (1.0 + IGV_TASA), 2)
        igv = round(total - subtotal, 2)
        return subtotal, igv

    @staticmethod
    def emitir_comprobante_ose(
        serie: str,
        correlativo: int,
        ruc_emisor: str,
        numero_doc_cliente: str,
        total: float
    ) -> Dict[str, str]:
        """Simula el envío XML firmado al OSE/SUNAT y retorna respuesta CDR + Hash CPE."""
        numero_completo = f"{serie}-{correlativo:06d}"
        semilla = f"{ruc_emisor}|{numero_completo}|{numero_doc_cliente}|{total:.2f}"
        hash_cpe = hashlib.sha256(semilla.encode("utf-8")).hexdigest()[:28].upper()

        return {
            "estado_sunat": "ACEPTADO",
            "hash_cpe": hash_cpe,
            "respuesta_sunat": f"La { 'Factura' if serie.startswith('F') else 'Boleta' } {numero_completo} ha sido aceptada por SUNAT (Simulación OSE).",
            "enlace_pdf": f"/api/v1/comprobantes/simulado/{numero_completo}.pdf",
            "enlace_xml": f"/api/v1/comprobantes/simulado/{numero_completo}.xml",
            "enlace_cdr": f"/api/v1/comprobantes/simulado/R-{numero_completo}.zip"
        }
