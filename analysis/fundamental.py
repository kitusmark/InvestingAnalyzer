"""
Módulo de análisis fundamental.
Calcula los ratios financieros clave a partir de los datos de yfinance.
"""

from config import TEXTOS
import pandas as pd


def _val(d: dict, *claves, default=None):
    """Obtiene el primer valor encontrado de un dict, o un default."""
    for k in claves:
        v = d.get(k)
        if v is not None and v != 0:
            return v
    return default


def analizar_fundamentales(datos: dict) -> dict:
    """
    Procesa los datos de yfinance y devuelve un dict con todos los
    indicadores fundamentales calculados para el informe.
    """
    info = datos.get("info", {})
    precios: pd.DataFrame = datos.get("precios", pd.DataFrame())

    # ── Precio actual ──────────────────────────────────────────────
    precio_actual = _val(info, "currentPrice", "regularMarketPrice",
                         "previousClose")
    if precio_actual is None and not precios.empty:
        precio_actual = float(precios["Close"].iloc[-1])

    # ── Precio 52 semanas ──────────────────────────────────────────
    precio_52max = _val(info, "fiftyTwoWeekHigh")
    precio_52min = _val(info, "fiftyTwoWeekLow")
    media_50d = _val(info, "fiftyDayAverage")
    media_200d = _val(info, "twoHundredDayAverage")

    # ── Valoración ─────────────────────────────────────────────────
    pe_ratio = _val(info, "trailingPE", "forwardPE")
    pe_forward = _val(info, "forwardPE")
    pb_ratio = _val(info, "priceToBook")
    peg_ratio = _val(info, "pegRatio")
    ev_ebitda = _val(info, "enterpriseToEbitda")
    precio_ventas = _val(info, "priceToSalesTrailing12Months")

    # ── Rentabilidad ───────────────────────────────────────────────
    margen_bruto = _val(info, "grossMargins")
    margen_operativo = _val(info, "operatingMargins")
    margen_neto = _val(info, "profitMargins")
    roe = _val(info, "returnOnEquity")
    roa = _val(info, "returnOnAssets")

    # ── Crecimiento ────────────────────────────────────────────────
    crecimiento_ingresos = _val(info, "revenueGrowth")
    crecimiento_beneficios = _val(info, "earningsGrowth")
    crecimiento_ingresos_trimestral = _val(info, "revenueQuarterlyGrowth")

    # ── Balance / Deuda ────────────────────────────────────────────
    deuda_capital = _val(info, "debtToEquity")
    ratio_corriente = _val(info, "currentRatio")
    ratio_rapido = _val(info, "quickRatio")
    cobertura_intereses = _val(info, "interestCoverage")

    # ── Flujo de caja libre ────────────────────────────────────────
    fcf = _val(info, "freeCashflow")
    cap_bursatil = _val(info, "marketCap")
    rendimiento_fcf = (fcf / cap_bursatil) if fcf and cap_bursatil else None

    # ── Dividendo ──────────────────────────────────────────────────
    rentabilidad_dividendo = _val(info, "dividendYield")
    pago_dividendo = _val(info, "dividendRate")
    ratio_payout = _val(info, "payoutRatio")

    # ── EPS ────────────────────────────────────────────────────────
    eps_ttm = _val(info, "trailingEps")
    eps_forward = _val(info, "forwardEps")

    # ── Datos empresa ──────────────────────────────────────────────
    nombre = info.get("longName") or info.get("shortName", "N/D")
    sector = info.get("sector", "N/D")
    industria = info.get("industry", "N/D")
    pais = info.get("country", "N/D")
    moneda = info.get("currency", "USD")
    descripcion = info.get("longBusinessSummary", "")
    empleados = info.get("fullTimeEmployees")
    website = info.get("website", "")
    bolsa = info.get("exchange", "N/D")

    # ── Señal de valoración simple ─────────────────────────────────
    potencial = None
    analistas = datos.get("analistas", {})
    precio_obj = analistas.get("precio_objetivo_medio")
    if precio_actual and precio_obj:
        potencial = ((precio_obj - precio_actual) / precio_actual) * 100

    return {
        # Empresa
        "nombre": nombre,
        "sector": sector,
        "industria": industria,
        "pais": pais,
        "moneda": moneda,
        "descripcion": descripcion,
        "empleados": empleados,
        "website": website,
        "bolsa": bolsa,
        # Precio
        "precio_actual": precio_actual,
        "precio_52max": precio_52max,
        "precio_52min": precio_52min,
        "media_50d": media_50d,
        "media_200d": media_200d,
        "cap_bursatil": cap_bursatil,
        # Valoración
        "pe_ratio": pe_ratio,
        "pe_forward": pe_forward,
        "pb_ratio": pb_ratio,
        "peg_ratio": peg_ratio,
        "ev_ebitda": ev_ebitda,
        "precio_ventas": precio_ventas,
        "eps_ttm": eps_ttm,
        "eps_forward": eps_forward,
        # Rentabilidad
        "margen_bruto": margen_bruto,
        "margen_operativo": margen_operativo,
        "margen_neto": margen_neto,
        "roe": roe,
        "roa": roa,
        # Crecimiento
        "crecimiento_ingresos": crecimiento_ingresos,
        "crecimiento_beneficios": crecimiento_beneficios,
        "crecimiento_ingresos_trimestral": crecimiento_ingresos_trimestral,
        # Deuda / Liquidez
        "deuda_capital": deuda_capital,
        "ratio_corriente": ratio_corriente,
        "ratio_rapido": ratio_rapido,
        "cobertura_intereses": cobertura_intereses,
        # Flujo de caja
        "fcf": fcf,
        "rendimiento_fcf": rendimiento_fcf,
        # Dividendo
        "rentabilidad_dividendo": rentabilidad_dividendo,
        "pago_dividendo": pago_dividendo,
        "ratio_payout": ratio_payout,
        # Analistas
        "potencial_precio": potencial,
    }
