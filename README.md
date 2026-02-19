# 📈 Inversiones — Herramienta de Análisis de Empresas

Genera informes ejecutivos de inversión en **español** y formato **Markdown** para cualquier empresa cotizada en bolsa (NYSE, NASDAQ, IBEX 35, Euronext, etc.). Incluye una **aplicación web** con dashboard interactivo, streaming de progreso en tiempo real y visor de informes.

---

## 🚀 Instalación

```bash
cd /Users/Marc/Documents/Inversiones
pip install -r requirements.txt
```

---

## 🖥️ Aplicación Web (Dashboard)

Lanza el servidor web para acceder al dashboard desde el navegador:

```bash
python run_web.py                     # http://127.0.0.1:8000 (por defecto)
python run_web.py --port 8080         # Puerto personalizado
python run_web.py --host 0.0.0.0      # Escuchar en todas las interfaces
```

### Funcionalidades del Dashboard

- **Listado de empresas analizadas** con señal de inversión (COMPRA / MANTENER / VENDER), precio actual y potencial de revalorización
- **Top 5 candidatas a COMPRA** (potencial ≥ 20%) y **Top 5 candidatas a VENTA** (<10% de potencial)
- **Visor de informes individuales** con historial de versiones anteriores por empresa
- **Generador de informes** con formulario web y opciones avanzadas (sin previsión, sin gráficos, sin CNMV)
- **Progreso en tiempo real** mediante Server-Sent Events (SSE) — muestra el avance del análisis sin recargar la página
- **API JSON** en `/api/companies` con métricas de todas las empresas analizadas

### Rutas Disponibles

| Ruta | Descripción |
|------|-------------|
| `GET /` | Dashboard principal con todas las empresas |
| `GET /report/{ticker}` | Visor del informe de una empresa |
| `GET /generate` | Formulario para generar un nuevo informe |
| `POST /generate/start` | Inicia la generación del informe (asíncrono) |
| `GET /generate/stream/{job_id}` | Stream SSE con el progreso del análisis |
| `GET /api/companies` | API JSON con todas las empresas y sus métricas |

---

## 📊 Uso por Línea de Comandos (CLI)

```bash
# Análisis completo (datos + gráficos + previsión Prophet)
python main.py AAPL

# Sin modelo predictivo (más rápido, ~10s)
python main.py AAPL --sin-prevision

# Sin gráficos
python main.py AAPL --sin-graficos

# Sin enriquecimiento CNMV (para empresas no españolas)
python main.py AAPL --sin-cnmv

# Empresas europeas (añadir sufijo de mercado)
python main.py SAN.MC      # Santander (IBEX 35)
python main.py ITX.MC      # Inditex (IBEX 35)
python main.py MC.PA       # LVMH (Euronext París)
python main.py SAP.DE      # SAP (XETRA)
```

---

## 📁 Estructura del Proyecto

```
Inversiones/
├── main.py                   # CLI principal (Typer)
├── run_web.py                # Lanzador del servidor web
├── config.py                 # Configuración centralizada
├── requirements.txt          # Dependencias Python
│
├── data/
│   ├── fetcher.py            # Obtención de datos (yfinance) con caché inteligente
│   ├── scraper_es.py         # Enriquecimiento de empresas españolas (CNMV)
│   └── cache/                # Caché local (JSON y CSV)
│
├── analysis/
│   ├── fundamental.py        # P/E, ROE, márgenes, valoración (25+ métricas)
│   ├── historical.py         # Rendimientos, CAGR, volatilidad, RSI, MACD
│   └── forecast.py           # Previsión Prophet + consenso analistas
│
├── report/
│   ├── builder.py            # Constructor del informe Markdown
│   ├── charts.py             # Gráficos PNG (precio, RSI, previsión)
│   └── templates/            # Plantillas (uso futuro)
│
├── web/
│   ├── app.py                # Aplicación FastAPI
│   ├── report_parser.py      # Parser de informes para la web
│   └── templates/
│       ├── base.html         # Layout base
│       ├── index.html        # Dashboard principal
│       ├── report.html       # Visor de informe individual
│       └── generate.html     # Formulario de generación
│
└── reports/
    └── {TICKER}/             # Informes generados por empresa
        ├── {TICKER}_informe_YYYYMMDD_HHMM.md
        ├── precio_historico.png
        ├── rsi.png
        └── prevision.png
```

---

## 📋 Contenido del Informe

Cada informe consta de 10 secciones:

1. **Resumen Ejecutivo** — Señal COMPRA/MANTENER/VENDER y KPIs clave
2. **Descripción de la Empresa** — Negocio, sector, empleados, web
3. **Situación Actual** — Precio, rango 52 semanas, EPS, dividendo
4. **Análisis Histórico** — Rendimientos 1m/3m/6m/1y/5y, CAGR, Sharpe, Drawdown máximo
5. **Análisis Técnico** — RSI, MACD, SMA 50/200, Bandas de Bollinger
6. **Valoración** — P/E, P/B, PEG, EV/EBITDA, Price/Sales, ROE, ROA, márgenes, deuda
7. **Consenso de Analistas** — Precio objetivo (mínimo/medio/máximo), distribución de recomendaciones
8. **Previsiones Futuras** — Modelo Prophet con bandas de confianza al 80%
9. **Evaluación de Riesgos** — Riesgos detectados automáticamente
10. **Recomendación Final** — COMPRA/MANTENER/VENDER con justificación detallada

### Algoritmo de Señal de Inversión

La señal final se calcula mediante un sistema de puntuación:

| Condición | Puntos |
|-----------|--------|
| Potencial analistas ≥ 10% | +2 |
| Potencial analistas ≤ −5% | −2 |
| RSI < 40 (sobreventa) | +1 |
| RSI > 75 (sobrecompra) | −1 |
| Tendencia técnica alcista | +1 |
| Tendencia técnica bajista | −1 |
| Previsión Prophet ≥ 10% | +1 |
| Previsión Prophet ≤ −5% | −1 |
| Beneficios crecientes (forward P/E < trailing P/E) | +1 |

**Resultado:** ≥ 3 puntos → ✅ COMPRA · ≤ −2 puntos → 🔴 VENDER · resto → ⚠️ MANTENER

---

## 🔍 Módulos de Datos

### Caché Inteligente (`data/fetcher.py`)
- Precios históricos: caché de **24 horas**
- Datos fundamentales: caché de **6 horas**
- Datos de analistas: caché de **12 horas**
- Formato CSV y JSON para disponibilidad offline

### Enriquecimiento CNMV (`data/scraper_es.py`)
Para empresas españolas (IBEX 35, Euronext), obtiene datos adicionales de la CNMV mediante:
1. Búsqueda del NIF/CIF de la empresa vía DuckDuckGo
2. Scraping de la página de Relación con Inversores
3. Acceso al repositorio de informes financieros de la CNMV
4. Extracción de texto de documentos PDF oficiales

---

## ⚙️ Configuración

Edita `config.py` para ajustar los parámetros globales:

| Parámetro | Valor por defecto | Descripción |
|-----------|-------------------|-------------|
| `IDIOMA` | `"es"` | Idioma de los informes |
| `AÑOS_HISTORICO` | `5` | Años de datos históricos |
| `MESES_PREVISION` | `12` | Horizonte de previsión Prophet |
| `UMBRAL_COMPRA` | `10%` | Potencial mínimo para señal de compra |
| `UMBRAL_VENTA` | `−5%` | Potencial máximo para señal de venta |

---

## 🛠️ Tecnologías

| Capa | Tecnologías |
|------|-------------|
| **Datos** | yfinance, BeautifulSoup4, Requests |
| **Análisis** | Pandas, NumPy, Prophet |
| **Gráficos** | Matplotlib, Plotly |
| **Web** | FastAPI, Uvicorn, Jinja2, SSE |
| **CLI** | Typer, Rich |

---

## ⚠️ Aviso Legal

Este proyecto es de uso **personal e informativo**. No constituye asesoramiento financiero. Consulte siempre a un asesor financiero cualificado antes de tomar decisiones de inversión.
