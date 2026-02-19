"""
Módulo de generación de gráficos estáticos para el informe.
Genera imágenes PNG embebidas en el Markdown.
"""

import io
import base64
from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # Backend sin pantalla
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import numpy as np
import pandas as pd

from config import REPORTS_DIR


def _guardar_figura(fig, nombre: str, ticker: str) -> str:
    """Guarda la figura y devuelve la ruta relativa para el Markdown."""
    directorio = REPORTS_DIR / ticker
    directorio.mkdir(parents=True, exist_ok=True)
    ruta = directorio / f"{nombre}.png"
    fig.savefig(ruta, dpi=120, bbox_inches="tight", facecolor="#1a1a2e")
    plt.close(fig)
    return str(ruta)


def _estilo_oscuro(fig, ax):
    """Aplica estilo oscuro profesional a la figura."""
    fig.patch.set_facecolor("#1a1a2e")
    ax.set_facecolor("#16213e")
    ax.tick_params(colors="#e0e0e0")
    ax.xaxis.label.set_color("#e0e0e0")
    ax.yaxis.label.set_color("#e0e0e0")
    ax.title.set_color("#ffffff")
    for spine in ax.spines.values():
        spine.set_edgecolor("#333366")


def grafico_precio_historico(historico: dict, fundamental: dict, ticker: str) -> str:
    """Gráfico de precio con medias móviles y volumen."""
    precios: pd.DataFrame = historico.get("precios_df", pd.DataFrame())
    if precios.empty:
        return ""

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 7),
                                    gridspec_kw={"height_ratios": [3, 1]},
                                    sharex=True)

    cierre = precios["Close"]
    fechas = precios.index

    # Precio
    ax1.plot(fechas, cierre, color="#00d4ff", linewidth=1.5, label="Precio")

    sma50 = historico.get("sma_50")
    sma200 = historico.get("sma_200")
    if sma50:
        ax1.plot(fechas, cierre.rolling(50).mean(),
                 color="#ffd700", linewidth=1, linestyle="--", label="SMA 50")
    if sma200:
        ax1.plot(fechas, cierre.rolling(200).mean(),
                 color="#ff6b6b", linewidth=1, linestyle="--", label="SMA 200")

    ax1.fill_between(fechas, cierre, alpha=0.1, color="#00d4ff")
    ax1.set_ylabel(f"Precio ({fundamental.get('moneda', 'USD')})")
    ax1.legend(loc="upper left", facecolor="#1a1a2e", labelcolor="white")
    ax1.set_title(f"{fundamental.get('nombre', ticker)} — Evolución del Precio")
    _estilo_oscuro(fig, ax1)

    # Volumen
    ax2.bar(fechas, precios["Volume"], color="#00d4ff", alpha=0.4, width=1)
    ax2.set_ylabel("Volumen")
    _estilo_oscuro(fig, ax2)

    ax2.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax2.xaxis.set_major_locator(mdates.YearLocator())
    plt.xticks(rotation=0, color="#e0e0e0")
    plt.tight_layout()

    return _guardar_figura(fig, "precio_historico", ticker)


def grafico_prevision(prevision: dict, ticker: str, nombre: str) -> str:
    """Gráfico de previsión Prophet con bandas de confianza."""
    if prevision.get("error") or "forecast_df" not in prevision:
        return ""

    forecast = prevision["forecast_df"]
    fig, ax = plt.subplots(figsize=(12, 5))

    # Histórico
    n_hist = len(forecast) - 252
    hist_df = forecast.iloc[:n_hist]
    fut_df = forecast.iloc[n_hist:]

    ax.plot(hist_df["ds"], hist_df["yhat"], color="#00d4ff", linewidth=1.5, label="Precio histórico")
    ax.plot(fut_df["ds"], fut_df["yhat"], color="#ffd700", linewidth=2, linestyle="--", label="Previsión 12 meses")
    ax.fill_between(fut_df["ds"], fut_df["yhat_lower"], fut_df["yhat_upper"],
                    alpha=0.3, color="#ffd700", label="Intervalo de confianza 80%")

    ax.set_title(f"{nombre} — Previsión de precio a 12 meses (Prophet)")
    ax.set_ylabel("Precio")
    ax.legend(loc="upper left", facecolor="#1a1a2e", labelcolor="white")
    _estilo_oscuro(fig, ax)
    plt.tight_layout()

    return _guardar_figura(fig, "prevision", ticker)


def grafico_rsi(historico: dict, ticker: str) -> str:
    """Gráfico RSI con zonas de sobrecompra/sobreventa."""
    precios: pd.DataFrame = historico.get("precios_df", pd.DataFrame())
    if precios.empty:
        return ""

    from analysis.historical import _rsi
    cierre = precios["Close"]
    rsi = _rsi(cierre, 14)
    fechas = precios.index[-252:]  # solo último año
    rsi_reciente = rsi.iloc[-252:]

    fig, ax = plt.subplots(figsize=(12, 3))
    ax.plot(fechas, rsi_reciente, color="#a78bfa", linewidth=1.5)
    ax.axhline(70, color="#ff6b6b", linestyle="--", linewidth=1, alpha=0.7, label="Sobrecompra (70)")
    ax.axhline(30, color="#4ade80", linestyle="--", linewidth=1, alpha=0.7, label="Sobreventa (30)")
    ax.fill_between(fechas, 70, rsi_reciente, where=rsi_reciente > 70, alpha=0.2, color="#ff6b6b")
    ax.fill_between(fechas, 30, rsi_reciente, where=rsi_reciente < 30, alpha=0.2, color="#4ade80")
    ax.set_ylim(0, 100)
    ax.set_ylabel("RSI (14)")
    ax.set_title("Índice de Fuerza Relativa (RSI)")
    ax.legend(loc="upper left", facecolor="#1a1a2e", labelcolor="white")
    _estilo_oscuro(fig, ax)
    plt.tight_layout()

    return _guardar_figura(fig, "rsi", ticker)


def generar_todos_los_graficos(datos: dict, historico: dict,
                                 fundamental: dict, prevision: dict) -> dict:
    """Genera todos los gráficos y devuelve un dict de rutas."""
    ticker = datos["ticker"]
    nombre = fundamental.get("nombre", ticker)
    return {
        "precio_historico": grafico_precio_historico(historico, fundamental, ticker),
        "prevision": grafico_prevision(prevision, ticker, nombre),
        "rsi": grafico_rsi(historico, ticker),
    }
