"""
Configuración central del proyecto de análisis de inversiones.
"""

from pathlib import Path

# Directorios
ROOT_DIR = Path(__file__).parent
REPORTS_DIR = ROOT_DIR / "reports"
CACHE_DIR = ROOT_DIR / "data" / "cache"
TEMPLATES_DIR = ROOT_DIR / "report" / "templates"

# Crear directorios si no existen
REPORTS_DIR.mkdir(parents=True, exist_ok=True)
CACHE_DIR.mkdir(parents=True, exist_ok=True)

# Ajustes generales
IDIOMA = "es"  # Idioma de los informes: 'es' o 'en'
AÑOS_HISTORICO = 5  # Años de historial a analizar
MESES_PREVISION = 12  # Meses a proyectar en el futuro

# Mercados españoles: sufijos de tickers en Yahoo Finance que activan el scraper CNMV
SUFIJOS_MERCADO_ESPANOL = [".MC", ".MA", ".BC", ".BI", ".VA"]

# Señal de inversión (umbrales para BUY/HOLD/SELL)
UMBRAL_COMPRA = 10   # % de potencial alcista mínimo para recomendar COMPRA
UMBRAL_VENTA = -5    # % de potencial bajista para recomendar VENTA

# Textos en español para el informe
TEXTOS = {
    "titulo_informe": "Informe de Análisis de Inversión",
    "resumen_ejecutivo": "Resumen Ejecutivo",
    "descripcion_empresa": "Descripción de la Empresa",
    "situacion_actual": "Situación Actual",
    "analisis_historico": "Análisis Histórico",
    "analisis_tecnico": "Análisis Técnico",
    "valoracion": "Valoración",
    "consenso_analistas": "Consenso de Analistas",
    "previsiones": "Previsiones Futuras",
    "evaluacion_riesgos": "Evaluación de Riesgos",
    "recomendacion": "Recomendación de Inversión",
    "compra": "✅ COMPRA",
    "mantener": "⚠️ MANTENER",
    "venta": "🔴 VENTA",
    "sin_datos": "Datos no disponibles",
    "disclaimer": (
        "⚠️ **Aviso Legal**: Este informe es generado automáticamente con fines "
        "informativos y NO constituye asesoramiento financiero. Las previsiones "
        "son estimaciones estadísticas y no garantizan resultados futuros. "
        "Consulte a un asesor financiero antes de tomar decisiones de inversión."
    ),
}
