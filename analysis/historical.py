"""
Módulo de análisis histórico del precio y del negocio.
Calcula tendencias, CAGR, drawdown máximo y métricas de riesgo.
"""

import numpy as np
import pandas as pd
from typing import Optional

from config import AÑOS_HISTORICO


# ── Indicadores técnicos (calculados manualmente) ─────────────────

def _rsi(serie: pd.Series, periodo: int = 14) -> pd.Series:
    delta = serie.diff()
    ganancia = delta.clip(lower=0)
    perdida = -delta.clip(upper=0)
    avg_g = ganancia.ewm(com=periodo - 1, min_periods=periodo).mean()
    avg_p = perdida.ewm(com=periodo - 1, min_periods=periodo).mean()
    rs = avg_g / avg_p.replace(0, np.nan)
    return 100 - (100 / (1 + rs))


def _macd(serie: pd.Series, rapida=12, lenta=26, señal=9):
    ema_rapida = serie.ewm(span=rapida, adjust=False).mean()
    ema_lenta = serie.ewm(span=lenta, adjust=False).mean()
    macd_line = ema_rapida - ema_lenta
    signal_line = macd_line.ewm(span=señal, adjust=False).mean()
    return macd_line, signal_line


def _sma(serie: pd.Series, periodo: int) -> pd.Series:
    return serie.rolling(window=periodo).mean()


def _bbands(serie: pd.Series, periodo: int = 20, std: float = 2.0):
    media = serie.rolling(periodo).mean()
    desv = serie.rolling(periodo).std()
    return media + std * desv, media - std * desv


def analizar_historico(datos: dict) -> dict:
    """Calcula métricas de rendimiento histórico del precio."""
    precios: pd.DataFrame = datos.get("precios", pd.DataFrame())

    if precios.empty:
        return {}

    # Garantizar DatetimeIndex (necesario para resample, .year, etc.)
    # Puede ser un Index genérico si los datos vienen de la caché CSV.
    if not isinstance(precios.index, pd.DatetimeIndex):
        precios.index = pd.to_datetime(precios.index, utc=True)

    cierre = precios["Close"].dropna()
    volumen = precios["Volume"].dropna()

    # ── Rendimientos ────────────────────────────────────────────────
    ret_1y = _rendimiento(cierre, 252)
    ret_6m = _rendimiento(cierre, 126)
    ret_3m = _rendimiento(cierre, 63)
    ret_1m = _rendimiento(cierre, 21)
    ret_ytd = _rendimiento_ytd(cierre)

    # ── CAGR (5 años o desde inicio) ────────────────────────────────
    cagr_5y = _cagr(cierre, AÑOS_HISTORICO)

    # ── Volatilidad anualizada ───────────────────────────────────────
    ret_diarios = cierre.pct_change().dropna()
    volatilidad_anual = ret_diarios.std() * np.sqrt(252) * 100  # %

    # ── Sharpe ratio (simplificado, tasa libre de riesgo ~4.5%) ─────
    tasa_libre_riesgo = 0.045
    ret_anual_diario = ret_diarios.mean() * 252
    sharpe = ((ret_anual_diario - tasa_libre_riesgo) / (ret_diarios.std() * np.sqrt(252))
              if ret_diarios.std() > 0 else None)

    # ── Drawdown máximo ──────────────────────────────────────────────
    rolling_max = cierre.cummax()
    drawdown = (cierre - rolling_max) / rolling_max
    max_drawdown = float(drawdown.min() * 100)

    # ── Beta (proxy vs SPY) ─────────────────────────────────────────
    # beta se obtiene de yfinance info directamente (lo usamos en fundamental)

    # ── Indicadores técnicos ────────────────────────────────────────
    # RSI
    rsi_series = _rsi(cierre, 14)
    rsi_actual = float(rsi_series.iloc[-1]) if not rsi_series.empty else None

    # MACD
    macd_line, signal_line = _macd(cierre)
    macd_val = float(macd_line.iloc[-1])
    macd_señal = float(signal_line.iloc[-1])

    # Medias móviles
    sma_50 = float(_sma(cierre, 50).iloc[-1]) if len(cierre) >= 50 else None
    sma_200 = float(_sma(cierre, 200).iloc[-1]) if len(cierre) >= 200 else None

    # Bollinger Bands
    bb_upper_s, bb_lower_s = _bbands(cierre, 20)
    bb_upper = float(bb_upper_s.iloc[-1]) if not bb_upper_s.empty else None
    bb_lower = float(bb_lower_s.iloc[-1]) if not bb_lower_s.empty else None

    # Tendencia técnica
    precio_actual = float(cierre.iloc[-1])
    tendencia_tecnica = _determinar_tendencia(precio_actual, sma_50, sma_200, rsi_actual)

    # ── Evolución anual de precios (para gráfico) ────────────────────
    precios_anuales = cierre.resample("YE").last().to_dict()

    return {
        "ret_1m": ret_1m,
        "ret_3m": ret_3m,
        "ret_6m": ret_6m,
        "ret_1y": ret_1y,
        "ret_ytd": ret_ytd,
        "cagr_5y": cagr_5y,
        "volatilidad_anual": volatilidad_anual,
        "sharpe": sharpe,
        "max_drawdown": max_drawdown,
        "rsi": rsi_actual,
        "macd": macd_val,
        "macd_señal": macd_señal,
        "sma_50": sma_50,
        "sma_200": sma_200,
        "bb_upper": bb_upper,
        "bb_lower": bb_lower,
        "tendencia_tecnica": tendencia_tecnica,
        "precios_df": precios,
        "precios_anuales": precios_anuales,
    }


# ── Helpers ──────────────────────────────────────────────────────────

def _rendimiento(serie: pd.Series, dias: int) -> Optional[float]:
    if len(serie) < dias:
        return None
    inicio = float(serie.iloc[-dias])
    fin = float(serie.iloc[-1])
    if inicio == 0:
        return None
    return ((fin - inicio) / inicio) * 100


def _rendimiento_ytd(serie: pd.Series) -> Optional[float]:
    año_actual = serie.index[-1].year
    inicio_año = serie[serie.index.year == año_actual]
    if inicio_año.empty or len(inicio_año) < 2:
        return None
    v_inicio = float(inicio_año.iloc[0])
    v_fin = float(inicio_año.iloc[-1])
    if v_inicio == 0:
        return None
    return ((v_fin - v_inicio) / v_inicio) * 100


def _cagr(serie: pd.Series, años: int) -> Optional[float]:
    dias = años * 252
    if len(serie) < dias:
        inicio = float(serie.iloc[0])
        n_años = len(serie) / 252
    else:
        inicio = float(serie.iloc[-dias])
        n_años = años
    fin = float(serie.iloc[-1])
    if inicio <= 0 or fin <= 0 or n_años <= 0:
        return None
    return ((fin / inicio) ** (1 / n_años) - 1) * 100


def _determinar_tendencia(precio: float, sma50, sma200, rsi) -> str:
    señales = 0
    if sma50 and precio > sma50:
        señales += 1
    if sma200 and precio > sma200:
        señales += 1
    if sma50 and sma200 and sma50 > sma200:
        señales += 1  # Golden cross
    if rsi and 40 < rsi < 70:
        señales += 1

    if señales >= 3:
        return "📈 Alcista"
    elif señales <= 1:
        return "📉 Bajista"
    else:
        return "➡️ Lateral"
