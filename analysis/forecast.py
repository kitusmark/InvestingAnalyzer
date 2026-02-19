"""
Módulo de previsiones futuras con Prophet y consenso de analistas.
"""

import warnings
warnings.filterwarnings("ignore")

import pandas as pd
from config import MESES_PREVISION, TEXTOS


def generar_prevision(datos: dict) -> dict:
    """
    Genera predicción de precio a 12 meses usando Prophet.
    Devuelve el DataFrame de previsión y métricas resumidas.
    """
    precios: pd.DataFrame = datos.get("precios", pd.DataFrame())

    if precios.empty:
        return {"error": "Sin datos de precios"}

    try:
        from prophet import Prophet

        df = precios[["Close"]].copy().reset_index()
        df.columns = ["ds", "y"]
        df["ds"] = pd.to_datetime(df["ds"]).dt.tz_localize(None)

        modelo = Prophet(
            daily_seasonality=False,
            weekly_seasonality=True,
            yearly_seasonality=True,
            changepoint_prior_scale=0.05,
            interval_width=0.80,
        )
        modelo.fit(df)

        futuro = modelo.make_future_dataframe(periods=MESES_PREVISION * 21)
        forecast = modelo.predict(futuro)

        ultimo_precio = float(df["y"].iloc[-1])
        precio_previsto_12m = float(forecast["yhat"].iloc[-1])
        banda_alta = float(forecast["yhat_upper"].iloc[-1])
        banda_baja = float(forecast["yhat_lower"].iloc[-1])
        potencial_previsto = ((precio_previsto_12m - ultimo_precio) / ultimo_precio) * 100

        return {
            "forecast_df": forecast,
            "precio_actual": ultimo_precio,
            "precio_previsto_12m": precio_previsto_12m,
            "banda_alta_12m": banda_alta,
            "banda_baja_12m": banda_baja,
            "potencial_previsto": potencial_previsto,
            "error": None,
        }

    except Exception as e:
        return {
            "error": f"Prophet no disponible: {e}",
            "precio_previsto_12m": None,
            "potencial_previsto": None,
        }


def resumir_consenso_analistas(datos: dict) -> dict:
    """Formatea el consenso de analistas para el informe."""
    analistas = datos.get("analistas", {})
    info = datos.get("info", {})

    # Traducir clave de recomendación
    claves_es = {
        "strong_buy": "Compra Fuerte",
        "buy": "Compra",
        "hold": "Mantener",
        "underperform": "Mantener/Infraponderar",
        "sell": "Venta",
    }
    clave_raw = analistas.get("recomendacion_clave", "")
    recomendacion_texto = claves_es.get(clave_raw, clave_raw or TEXTOS["sin_datos"])

    # Calcular upside desde precio actual
    info_precio = info.get("currentPrice") or info.get("regularMarketPrice")
    precio_obj = analistas.get("precio_objetivo_medio")
    upside = None
    if info_precio and precio_obj:
        upside = ((precio_obj - info_precio) / info_precio) * 100

    return {
        "precio_objetivo_medio": precio_obj,
        "precio_objetivo_bajo": analistas.get("precio_objetivo_bajo"),
        "precio_objetivo_alto": analistas.get("precio_objetivo_alto"),
        "num_analistas": analistas.get("num_analistas"),
        "recomendacion": recomendacion_texto,
        "recomendacion_numerica": analistas.get("recomendacion_media"),
        "upside_analistas": upside,
        "historial": analistas.get("historial_recomendaciones", {}),
    }
