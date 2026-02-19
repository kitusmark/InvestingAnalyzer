"""
Constructor del informe ejecutivo en formato Markdown.
Orquesta todos los módulos y genera el fichero final.
"""

from datetime import datetime
from pathlib import Path

from config import REPORTS_DIR, TEXTOS, UMBRAL_COMPRA, UMBRAL_VENTA


def _fmt(valor, decimales: int = 2, sufijo: str = "", prefijo: str = "",
         es_porcentaje: bool = False) -> str:
    """Formatea un número para mostrar en el informe."""
    if valor is None:
        return TEXTOS["sin_datos"]
    if es_porcentaje:
        return f"{valor:+.{decimales}f}%"
    return f"{prefijo}{valor:,.{decimales}f}{sufijo}"


def _millones(valor) -> str:
    if valor is None:
        return TEXTOS["sin_datos"]
    if abs(valor) >= 1e12:
        return f"{valor/1e12:.2f}B"
    if abs(valor) >= 1e9:
        return f"{valor/1e9:.2f}MM"
    if abs(valor) >= 1e6:
        return f"{valor/1e6:.2f}M"
    return str(valor)


def _senal_inversion(fundamental: dict, historico: dict, prevision: dict,
                      consenso: dict) -> tuple[str, str]:
    """Calcula la señal de inversión basada en múltiples factores."""
    puntos = 0

    # Factor 1: Potencial precio objetivo analistas
    upside = consenso.get("upside_analistas")
    if upside is not None:
        if upside >= UMBRAL_COMPRA:
            puntos += 2
        elif upside <= UMBRAL_VENTA:
            puntos -= 2
        else:
            puntos += 0

    # Factor 2: RSI (evitar sobrecompra extrema)
    rsi = historico.get("rsi")
    if rsi:
        if rsi < 40:
            puntos += 1
        elif rsi > 75:
            puntos -= 1

    # Factor 3: Tendencia técnica
    tendencia = historico.get("tendencia_tecnica", "")
    if "Alcista" in tendencia:
        puntos += 1
    elif "Bajista" in tendencia:
        puntos -= 1

    # Factor 4: Previsión Prophet
    potencial_prophet = prevision.get("potencial_previsto")
    if potencial_prophet:
        if potencial_prophet >= UMBRAL_COMPRA:
            puntos += 1
        elif potencial_prophet <= UMBRAL_VENTA:
            puntos -= 1

    # Factor 5: Valoración P/E
    pe = fundamental.get("pe_ratio")
    pe_forward = fundamental.get("pe_forward")
    if pe and pe_forward and pe_forward < pe:
        puntos += 1  # Beneficios crecientes

    # Decisión final
    if puntos >= 3:
        return TEXTOS["compra"], "verde"
    elif puntos <= -2:
        return TEXTOS["venta"], "rojo"
    else:
        return TEXTOS["mantener"], "amarillo"


def construir_informe(datos: dict, fundamental: dict, historico: dict,
                       prevision: dict, consenso: dict, graficos: dict) -> str:
    """Genera el informe ejecutivo completo en Markdown."""

    ticker = datos["ticker"]
    nombre = fundamental.get("nombre", ticker)
    fecha_hoy = datetime.now().strftime("%d de %B de %Y")
    moneda = fundamental.get("moneda", "USD")

    señal, _ = _senal_inversion(fundamental, historico, prevision, consenso)

    lineas = []

    # ── PORTADA ────────────────────────────────────────────────────
    lineas += [
        f"# 📊 {TEXTOS['titulo_informe']}: {nombre} ({ticker})",
        f"",
        f"**Fecha:** {fecha_hoy}  ",
        f"**Bolsa:** {fundamental.get('bolsa', 'N/D')}  ",
        f"**Sector:** {fundamental.get('sector', 'N/D')} — {fundamental.get('industria', 'N/D')}  ",
        f"**País:** {fundamental.get('pais', 'N/D')}  ",
        f"**Moneda:** {moneda}  ",
        f"",
        f"---",
        f"",
    ]

    # ── 1. RESUMEN EJECUTIVO ───────────────────────────────────────
    precio = fundamental.get('precio_actual')
    upside_anl = consenso.get('upside_analistas')
    pot_prophet = prevision.get('potencial_previsto')

    lineas += [
        f"## 1. {TEXTOS['resumen_ejecutivo']}",
        f"",
        f"| Indicador | Valor |",
        f"|---|---|",
        f"| 💰 Precio Actual | {_fmt(precio, prefijo=f'{moneda} ')} |",
        f"| 📊 Capitalización Bursátil | {_millones(fundamental.get('cap_bursatil'))} {moneda} |",
        f"| 📈 Tendencia Técnica | {historico.get('tendencia_tecnica', TEXTOS['sin_datos'])} |",
        f"| 🎯 Precio Objetivo Analistas | {_fmt(consenso.get('precio_objetivo_medio'), prefijo=f'{moneda} ')} |",
        f"| 📡 Potencial según Analistas | {_fmt(upside_anl, es_porcentaje=True)} |",
        f"| 🔮 Previsión Prophet 12m | {_fmt(pot_prophet, es_porcentaje=True)} |",
        f"| 🏷️ Señal de Inversión | **{señal}** |",
        f"",
        f"---",
        f"",
    ]

    # ── 2. DESCRIPCIÓN DE LA EMPRESA ──────────────────────────────
    lineas += [
        f"## 2. {TEXTOS['descripcion_empresa']}",
        f"",
    ]
    desc = fundamental.get("descripcion", "")
    if desc:
        # Truncar a 600 caracteres para el informe
        if len(desc) > 600:
            desc = desc[:600] + "..."
        lineas.append(desc)
    else:
        lineas.append(TEXTOS["sin_datos"])

    empleados = fundamental.get("empleados")
    if empleados:
        lineas.append(f"")
        lineas.append(f"**Empleados:** {empleados:,}  ")
    if fundamental.get("website"):
        lineas.append(f"**Web:** {fundamental['website']}")
    lineas += ["", "---", ""]

    # ── 3. SITUACIÓN ACTUAL ───────────────────────────────────────
    lineas += [
        f"## 3. {TEXTOS['situacion_actual']}",
        f"",
        f"| Métrica | Valor |",
        f"|---|---|",
        f"| Precio Actual | {_fmt(fundamental.get('precio_actual'), prefijo=f'{moneda} ')} |",
        f"| Máximo 52 semanas | {_fmt(fundamental.get('precio_52max'), prefijo=f'{moneda} ')} |",
        f"| Mínimo 52 semanas | {_fmt(fundamental.get('precio_52min'), prefijo=f'{moneda} ')} |",
        f"| Media Móvil 50 días | {_fmt(historico.get('sma_50'), prefijo=f'{moneda} ')} |",
        f"| Media Móvil 200 días | {_fmt(historico.get('sma_200'), prefijo=f'{moneda} ')} |",
        f"| EPS (TTM) | {_fmt(fundamental.get('eps_ttm'), prefijo=f'{moneda} ')} |",
        f"| EPS (Forward) | {_fmt(fundamental.get('eps_forward'), prefijo=f'{moneda} ')} |",
        f"| Dividendo/Acción | {_fmt(fundamental.get('pago_dividendo'), prefijo=f'{moneda} ')} |",
        f"| Rentabilidad Dividendo | {_fmt((fundamental.get('rentabilidad_dividendo') or 0) * 100, sufijo='%')} |",
        f"",
    ]
    ruta_precio = graficos.get("precio_historico", "")
    if ruta_precio:
        lineas.append(f"![Evolución del Precio]({ruta_precio})")
    lineas += ["", "---", ""]

    # ── 4. ANÁLISIS HISTÓRICO ─────────────────────────────────────
    lineas += [
        f"## 4. {TEXTOS['analisis_historico']}",
        f"",
        f"### Rendimiento del precio",
        f"",
        f"| Período | Rendimiento |",
        f"|---|---|",
        f"| 1 mes | {_fmt(historico.get('ret_1m'), es_porcentaje=True)} |",
        f"| 3 meses | {_fmt(historico.get('ret_3m'), es_porcentaje=True)} |",
        f"| 6 meses | {_fmt(historico.get('ret_6m'), es_porcentaje=True)} |",
        f"| 1 año | {_fmt(historico.get('ret_1y'), es_porcentaje=True)} |",
        f"| YTD (año en curso) | {_fmt(historico.get('ret_ytd'), es_porcentaje=True)} |",
        f"| CAGR 5 años | {_fmt(historico.get('cagr_5y'), es_porcentaje=True)} |",
        f"",
        f"### Métricas de riesgo",
        f"",
        f"| Métrica | Valor |",
        f"|---|---|",
        f"| Volatilidad Anual | {_fmt(historico.get('volatilidad_anual'), sufijo='%')} |",
        f"| Drawdown Máximo | {_fmt(historico.get('max_drawdown'), sufijo='%')} |",
        f"| Sharpe Ratio | {_fmt(historico.get('sharpe'))} |",
        f"",
        "---",
        "",
    ]

    # ── 5. ANÁLISIS TÉCNICO ───────────────────────────────────────
    lineas += [
        f"## 5. {TEXTOS['analisis_tecnico']}",
        f"",
        f"| Indicador | Valor | Interpretación |",
        f"|---|---|---|",
        f"| RSI (14) | {_fmt(historico.get('rsi'), decimales=1)} | {'Sobrecomprado' if (historico.get('rsi') or 0) > 70 else 'Sobrevendido' if (historico.get('rsi') or 100) < 30 else 'Neutral'} |",
        f"| MACD | {_fmt(historico.get('macd'))} vs {_fmt(historico.get('macd_señal'))} | {'Alcista' if (historico.get('macd') or 0) > (historico.get('macd_señal') or 0) else 'Bajista'} |",
        f"| SMA 50 | {_fmt(historico.get('sma_50'), prefijo=f'{moneda} ')} | {'Por encima' if precio and historico.get('sma_50') and precio > historico.get('sma_50') else 'Por debajo'} |",
        f"| SMA 200 | {_fmt(historico.get('sma_200'), prefijo=f'{moneda} ')} | {'Por encima' if precio and historico.get('sma_200') and precio > historico.get('sma_200') else 'Por debajo'} |",
        f"| Tendencia Global | {historico.get('tendencia_tecnica', TEXTOS['sin_datos'])} | — |",
        f"",
    ]
    ruta_rsi = graficos.get("rsi", "")
    if ruta_rsi:
        lineas.append(f"![RSI]({ruta_rsi})")
    lineas += ["", "---", ""]

    # ── 6. VALORACIÓN ────────────────────────────────────────────
    lineas += [
        f"## 6. {TEXTOS['valoracion']}",
        f"",
        f"| Ratio | Valor |",
        f"|---|---|",
        f"| P/E (TTM) | {_fmt(fundamental.get('pe_ratio'))} |",
        f"| P/E (Forward) | {_fmt(fundamental.get('pe_forward'))} |",
        f"| P/B (Precio/Valor Libro) | {_fmt(fundamental.get('pb_ratio'))} |",
        f"| PEG | {_fmt(fundamental.get('peg_ratio'))} |",
        f"| EV/EBITDA | {_fmt(fundamental.get('ev_ebitda'))} |",
        f"| Precio/Ventas | {_fmt(fundamental.get('precio_ventas'))} |",
        f"| ROE | {_fmt((fundamental.get('roe') or 0) * 100, sufijo='%')} |",
        f"| ROA | {_fmt((fundamental.get('roa') or 0) * 100, sufijo='%')} |",
        f"| Margen Bruto | {_fmt((fundamental.get('margen_bruto') or 0) * 100, sufijo='%')} |",
        f"| Margen Operativo | {_fmt((fundamental.get('margen_operativo') or 0) * 100, sufijo='%')} |",
        f"| Margen Neto | {_fmt((fundamental.get('margen_neto') or 0) * 100, sufijo='%')} |",
        f"| Deuda/Capital | {_fmt(fundamental.get('deuda_capital'))} |",
        f"| Ratio Corriente | {_fmt(fundamental.get('ratio_corriente'))} |",
        f"| FCF Yield | {_fmt((fundamental.get('rendimiento_fcf') or 0) * 100, sufijo='%')} |",
        f"",
    ]

    # Datos auditados de la CNMV (solo empresas españolas)
    datos_es = datos.get("datos_espanoles") or {}
    cifras_cnmv = datos_es.get("cifras_mas_recientes") or {}
    if cifras_cnmv:
        fuente_cnmv = datos_es.get("fuente", "CNMV")
        nif_cnmv = datos_es.get("nif", "")
        lineas += [
            f"",
            f"### Datos auditados — {fuente_cnmv}",
            f"",
            f"> Cifras en la unidad del informe original (habitualmente miles de €). "
            f"Fuente: CNMV{f' · NIF: {nif_cnmv}' if nif_cnmv else ''}.",
            f"",
            f"| Concepto contable | Valor |",
            f"|---|---|",
        ]
        _etiquetas = {
            "ingresos_miles": "Cifra de Negocio",
            "resultado_neto_miles": "Resultado Neto del Ejercicio",
            "ebitda_miles": "EBITDA",
            "deuda_neta_miles": "Deuda Financiera Neta",
            "total_activo_miles": "Total Activo",
            "patrimonio_neto_miles": "Patrimonio Neto",
        }
        for clave, etiqueta in _etiquetas.items():
            valor = cifras_cnmv.get(clave)
            if valor is not None:
                lineas.append(f"| {etiqueta} | {_fmt(valor, decimales=0)} |")
        lineas.append(f"")

    lineas += ["---", ""]

    # ── 7. CONSENSO DE ANALISTAS ──────────────────────────────────
    lineas += [
        f"## 7. {TEXTOS['consenso_analistas']}",
        f"",
        f"| Métrica | Valor |",
        f"|---|---|",
        f"| Recomendación Media | **{consenso.get('recomendacion', TEXTOS['sin_datos'])}** |",
        f"| N.º de Analistas | {consenso.get('num_analistas', TEXTOS['sin_datos'])} |",
        f"| Precio Objetivo Bajo | {_fmt(consenso.get('precio_objetivo_bajo'), prefijo=f'{moneda} ')} |",
        f"| Precio Objetivo Medio | {_fmt(consenso.get('precio_objetivo_medio'), prefijo=f'{moneda} ')} |",
        f"| Precio Objetivo Alto | {_fmt(consenso.get('precio_objetivo_alto'), prefijo=f'{moneda} ')} |",
        f"| Potencial desde precio actual | **{_fmt(consenso.get('upside_analistas'), es_porcentaje=True)}** |",
        f"",
    ]
    historial = consenso.get("historial", {})
    if historial:
        lineas.append("**Distribución de recomendaciones recientes:**")
        lineas.append("")
        for rec, n in sorted(historial.items(), key=lambda x: -x[1]):
            barra = "█" * min(int(n * 2), 30)
            lineas.append(f"- `{rec}`: {barra} ({n})")
        lineas.append("")
    lineas += ["---", ""]

    # ── 8. PREVISIONES FUTURAS ────────────────────────────────────
    lineas += [
        f"## 8. {TEXTOS['previsiones']}",
        f"",
        f"> ⚠️ Las previsiones son estimaciones estadísticas basadas en datos históricos, **no garantizan rendimientos futuros**.",
        f"",
    ]
    if prevision.get("error"):
        lineas.append(f"*{prevision['error']}*")
    else:
        precio_prev = prevision.get("precio_previsto_12m")
        banda_alta = prevision.get("banda_alta_12m")
        banda_baja = prevision.get("banda_baja_12m")
        pot = prevision.get("potencial_previsto")

        lineas += [
            f"| Métrica | Valor |",
            f"|---|---|",
            f"| Precio Actual | {_fmt(prevision.get('precio_actual'), prefijo=f'{moneda} ')} |",
            f"| Precio Previsto (12 meses) | **{_fmt(precio_prev, prefijo=f'{moneda} ')}** |",
            f"| Banda Baja (80% confianza) | {_fmt(banda_baja, prefijo=f'{moneda} ')} |",
            f"| Banda Alta (80% confianza) | {_fmt(banda_alta, prefijo=f'{moneda} ')} |",
            f"| Potencial Previsto | **{_fmt(pot, es_porcentaje=True)}** |",
            f"",
        ]
        ruta_prev = graficos.get("prevision", "")
        if ruta_prev:
            lineas.append(f"![Previsión Prophet]({ruta_prev})")
    lineas += ["", "---", ""]

    # ── 9. EVALUACIÓN DE RIESGOS ──────────────────────────────────
    riesgos = _evaluar_riesgos(fundamental, historico)
    lineas += [
        f"## 9. {TEXTOS['evaluacion_riesgos']}",
        f"",
    ]
    for riesgo in riesgos:
        lineas.append(f"- {riesgo}")
    lineas += ["", "---", ""]

    # ── 10. RECOMENDACIÓN ─────────────────────────────────────────
    lineas += [
        f"## 10. {TEXTOS['recomendacion']}",
        f"",
        f"### {señal}",
        f"",
        f"**Resumen de factores:**",
        f"- Potencial analistas: {_fmt(consenso.get('upside_analistas'), es_porcentaje=True)}",
        f"- Previsión Prophet 12m: {_fmt(prevision.get('potencial_previsto'), es_porcentaje=True)}",
        f"- Tendencia técnica: {historico.get('tendencia_tecnica', TEXTOS['sin_datos'])}",
        f"- RSI actual: {_fmt(historico.get('rsi'), decimales=1)}",
        f"- Consenso analistas: {consenso.get('recomendacion', TEXTOS['sin_datos'])}",
        f"",
        f"---",
        f"",
        TEXTOS["disclaimer"],
        f"",
        f"---",
        f"*Informe generado automáticamente el {datetime.now().strftime('%d/%m/%Y a las %H:%M')}*",
    ]

    return "\n".join(lineas)


def guardar_informe(contenido: str, ticker: str) -> Path:
    """Guarda el informe Markdown en disco."""
    directorio = REPORTS_DIR / ticker
    directorio.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M")
    ruta = directorio / f"{ticker}_informe_{timestamp}.md"
    ruta.write_text(contenido, encoding="utf-8")
    return ruta


def _evaluar_riesgos(fundamental: dict, historico: dict) -> list[str]:
    """Genera lista de riesgos identificados automáticamente."""
    riesgos = []

    deuda = fundamental.get("deuda_capital")
    if deuda and deuda > 150:
        riesgos.append(f"⚠️ **Deuda elevada**: ratio Deuda/Capital de {deuda:.1f}%")

    vol = historico.get("volatilidad_anual")
    if vol and vol > 40:
        riesgos.append(f"⚠️ **Alta volatilidad**: {vol:.1f}% anualizada")

    drawdown = historico.get("max_drawdown")
    if drawdown and drawdown < -40:
        riesgos.append(f"⚠️ **Drawdown histórico severo**: {drawdown:.1f}%")

    rsi = historico.get("rsi")
    if rsi and rsi > 72:
        riesgos.append(f"⚠️ **Posible sobrecompra**: RSI en {rsi:.1f}")
    elif rsi and rsi < 28:
        riesgos.append(f"⚠️ **Posible sobreventa**: RSI en {rsi:.1f}")

    margen = fundamental.get("margen_neto")
    if margen is not None and margen < 0:
        riesgos.append("⚠️ **Margen neto negativo**: la empresa no es rentable actualmente")

    cr = fundamental.get("ratio_corriente")
    if cr is not None and cr < 1:
        riesgos.append(f"⚠️ **Posibles problemas de liquidez**: ratio corriente {cr:.2f}")

    if not riesgos:
        riesgos.append("✅ No se han identificado riesgos estructurales significativos con los datos disponibles.")

    return riesgos
