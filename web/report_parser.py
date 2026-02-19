"""
Parsea informes Markdown del sistema de análisis de inversiones
y extrae métricas clave para el dashboard web.
"""

import re
import sys
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, List

sys.path.insert(0, str(Path(__file__).parent.parent))
from config import REPORTS_DIR


def _extract(pattern: str, text: str, group: int = 1) -> Optional[str]:
    m = re.search(pattern, text, re.IGNORECASE)
    return m.group(group).strip() if m else None


def _to_float(val: Optional[str]) -> Optional[float]:
    """Convierte '+3.15%', '-6.67%', '0.40', 'none'... a float o None."""
    if not val:
        return None
    low = val.lower().strip()
    if "no disponible" in low or low in ("none", "n/a", "—", "-"):
        return None
    # Strip %, +, spaces; convert comma decimal to dot
    clean = re.sub(r'[%\s+]', '', val).replace(",", ".")
    # Remove thousand-separator dots before a 3-digit group
    clean = re.sub(r'\.(?=\d{3})', '', clean)
    try:
        return float(clean)
    except (ValueError, TypeError):
        return None


def _table_val(content: str, label: str) -> Optional[str]:
    """Extrae el valor de una fila de tabla Markdown: | label | value |"""
    pattern = rf'\|\s*{re.escape(label)}\s*\|\s*([^|]+?)\s*\|'
    m = re.search(pattern, content, re.IGNORECASE)
    if m:
        return m.group(1).strip().strip("*").strip()
    return None


def replace_image_path(m: re.Match) -> str:
    """Convierte rutas absolutas de imágenes a URLs web servibles."""
    alt = m.group(1)
    path = m.group(2).replace("\\", "/")
    match = re.search(r'/reports/([^/]+)/(.+)', path)
    if match:
        ticker = match.group(1)
        filename = match.group(2)
        return f"![{alt}](/reports/images/{ticker}/{filename})"
    return m.group(0)


def parse_report(filepath: Path) -> Dict:
    """Parsea un fichero .md y devuelve un dict con las métricas clave."""
    try:
        content = filepath.read_text(encoding="utf-8")
    except Exception:
        return {}

    # ── Ticker y fecha desde el nombre de fichero ─────────────────────
    ticker = filepath.parent.name
    name = filepath.stem  # e.g. "TSLA_informe_20260219_1628"
    dt_match = re.search(r'_(\d{8})_(\d{4})$', name)
    generated_at = None
    generated_at_str = "—"
    if dt_match:
        try:
            generated_at = datetime.strptime(
                dt_match.group(1) + dt_match.group(2), "%Y%m%d%H%M"
            )
            generated_at_str = generated_at.strftime("%d/%m/%Y %H:%M")
        except Exception:
            pass

    # ── Nombre empresa ────────────────────────────────────────────────
    title_m = re.search(
        r'# 📊 Informe de Análisis de Inversión: (.+?) \((.+?)\)', content
    )
    company_name = title_m.group(1).strip() if title_m else ticker

    # ── Señal de inversión (sección 10) ──────────────────────────────
    signal_m = re.search(r'###\s*(✅ COMPRA|⚠️ MANTENER|🔴 VENTA)', content)
    signal_raw = signal_m.group(1) if signal_m else ""
    if "COMPRA" in signal_raw:
        signal, signal_score = "COMPRA", 2
    elif "VENTA" in signal_raw:
        signal, signal_score = "VENTA", -2
    else:
        signal, signal_score = "MANTENER", 0

    # ── Métricas del Resumen Ejecutivo ────────────────────────────────
    price_str      = _table_val(content, "💰 Precio Actual")
    market_cap_str = _table_val(content, "📊 Capitalización Bursátil")
    trend_raw      = _table_val(content, "📈 Tendencia Técnica")
    upside_str     = _table_val(content, "📡 Potencial según Analistas")
    prophet_str    = _table_val(content, "🔮 Previsión Prophet 12m")

    # ── RSI ───────────────────────────────────────────────────────────
    rsi_m = re.search(r'\|\s*RSI \(14\)\s*\|\s*([\d\.]+)\s*\|', content)
    rsi = float(rsi_m.group(1)) if rsi_m else None

    # ── Histórico ─────────────────────────────────────────────────────
    volatility_str = _table_val(content, "Volatilidad Anual")
    sharpe_str     = _table_val(content, "Sharpe Ratio")
    cagr_str       = _table_val(content, "CAGR 5 años")
    ytd_str        = _table_val(content, "YTD (año en curso)")
    drawdown_str   = _table_val(content, "Drawdown Máximo")

    # ── Valoración ────────────────────────────────────────────────────
    pe_ttm_str     = _table_val(content, "P/E (TTM)")
    pe_fwd_str     = _table_val(content, "P/E (Forward)")
    margen_neto_str = _table_val(content, "Margen Neto")
    ev_ebitda_str  = _table_val(content, "EV/EBITDA")

    # ── Metadatos ─────────────────────────────────────────────────────
    currency = _extract(r'\*\*Moneda:\*\*\s*(\w+)', content)
    country  = _extract(r'\*\*Pa[ií]s:\*\*\s*(.+)', content)
    sector   = _extract(r'\*\*Sector:\*\*\s*(.+)', content)

    # ── Tendencia limpia ──────────────────────────────────────────────
    if trend_raw and "Alcista" in trend_raw:
        trend = "Alcista"
    elif trend_raw and "Lateral" in trend_raw:
        trend = "Lateral"
    else:
        trend = "Bajista"

    # ── Precio numérico ───────────────────────────────────────────────
    price = None
    if price_str and "no disponible" not in (price_str or "").lower():
        p = re.sub(r'^[A-Z]{3}\s*', '', price_str or "")
        try:
            price = float(p.replace(",", "."))
        except (ValueError, TypeError):
            pass

    return {
        "ticker":           ticker,
        "company_name":     company_name,
        "signal":           signal,
        "signal_score":     signal_score,
        "upside_pct":       _to_float(upside_str),
        "price_str":        price_str,
        "price":            price,
        "market_cap_str":   market_cap_str,
        "currency":         currency,
        "country":          country,
        "sector":           sector,
        "trend":            trend,
        "rsi":              rsi,
        "volatility_pct":   _to_float(volatility_str),
        "sharpe":           _to_float(sharpe_str),
        "cagr_5y_pct":      _to_float(cagr_str),
        "ytd_pct":          _to_float(ytd_str),
        "drawdown_pct":     _to_float(drawdown_str),
        "pe_ttm":           _to_float(pe_ttm_str),
        "pe_fwd":           _to_float(pe_fwd_str),
        "margen_neto_pct":  _to_float(margen_neto_str),
        "ev_ebitda":        _to_float(ev_ebitda_str),
        "prophet_str":      prophet_str,
        "generated_at":     generated_at.isoformat() if generated_at else None,
        "generated_at_str": generated_at_str,
        "report_path":      str(filepath),
        "report_filename":  filepath.name,
    }


def get_latest_report_path(ticker_dir: Path) -> Optional[Path]:
    reports = sorted(ticker_dir.glob("*_informe_*.md"), reverse=True)
    return reports[0] if reports else None


def get_all_companies() -> List[Dict]:
    """Devuelve las métricas del último informe de cada empresa."""
    companies = []
    if not REPORTS_DIR.exists():
        return companies
    for ticker_dir in sorted(REPORTS_DIR.iterdir()):
        if not ticker_dir.is_dir():
            continue
        latest = get_latest_report_path(ticker_dir)
        if latest:
            data = parse_report(latest)
            if data:
                companies.append(data)
    return companies


def get_reports_for_ticker(ticker: str) -> List[Dict]:
    """Todos los informes de un ticker, del más reciente al más antiguo."""
    ticker_dir = REPORTS_DIR / ticker
    if not ticker_dir.exists():
        return []
    return [parse_report(r) for r in sorted(
        ticker_dir.glob("*_informe_*.md"), reverse=True
    )]
