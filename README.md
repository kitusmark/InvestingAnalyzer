# 📈 Inversiones — Herramienta de Análisis de Empresas

Genera informes ejecutivos de inversión en **español** y formato **Markdown** para cualquier empresa cotizada en bolsa (NYSE, NASDAQ, IBEX 35, Euronext, etc.).

## 🚀 Instalación

```bash
cd /Users/Marc/Documents/Inversiones
pip install -r requirements.txt
```

## 📊 Uso

```bash
# Análisis completo (datos + gráficos + previsión Prophet)
python main.py AAPL

# Sin modelo predictivo (más rápido, ~10s)
python main.py AAPL --sin-prevision

# Sin gráficos
python main.py AAPL --sin-graficos

# Empresas europeas (añadir sufijo de mercado)
python main.py SAN.MC      # Santander (IBEX 35)
python main.py ITX.MC      # Inditex (IBEX 35)
python main.py MC.PA       # LVMH (Euronext París)
python main.py SAP.DE      # SAP (XETRA)
```

## 📁 Estructura del Proyecto

```
Inversiones/
├── main.py                   # CLI principal
├── config.py                 # Configuración y parámetros
├── requirements.txt          # Dependencias Python
├── data/
│   ├── fetcher.py            # Obtención de datos (yfinance)
│   └── cache/                # Caché local (6h para precios, 24h para fundamentales)
├── analysis/
│   ├── fundamental.py        # P/E, ROE, márgenes, valoración
│   ├── historical.py         # Rendimientos, CAGR, volatilidad, RSI, MACD
│   └── forecast.py           # Previsión Prophet + consenso analistas
├── report/
│   ├── builder.py            # Constructor del informe Markdown
│   └── charts.py             # Gráficos (precio, RSI, previsión)
└── reports/
    └── {TICKER}/             # Informes generados por empresa
        ├── {TICKER}_informe_YYYYMMDD_HHMM.md
        ├── precio_historico.png
        ├── rsi.png
        └── prevision.png
```

## 📋 Contenido del Informe

1. **Resumen Ejecutivo** — Señal BUY/HOLD/SELL y KPIs clave
2. **Descripción de la Empresa** — Negocio, empleados, web
3. **Situación Actual** — Precio, rango 52 semanas, EPS, dividendo
4. **Análisis Histórico** — Rendimientos 1m/3m/6m/1y/5y, CAGR, Sharpe, Drawdown
5. **Análisis Técnico** — RSI, MACD, SMA 50/200, Bollinger
6. **Valoración** — P/E, P/B, PEG, EV/EBITDA, ROE, márgenes
7. **Consenso de Analistas** — Precio objetivo, distribución de recomendaciones
8. **Previsiones Futuras** — Modelo Prophet con bandas de confianza al 80%
9. **Evaluación de Riesgos** — Riesgos detectados automáticamente
10. **Recomendación Final** — BUY/HOLD/SELL con justificación

## ⚙️ Configuración

Edita `config.py` para ajustar:
- `AÑOS_HISTORICO`: años de datos históricos (por defecto: 5)
- `MESES_PREVISION`: meses de previsión Prophet (por defecto: 12)
- `UMBRAL_COMPRA`: % de potencial mínimo para señal de compra (por defecto: 10%)

## ⚠️ Aviso Legal

Este proyecto es de uso **personal e informativo**. No constituye asesoramiento financiero. Consulte siempre a un asesor financiero cualificado antes de tomar decisiones de inversión.
