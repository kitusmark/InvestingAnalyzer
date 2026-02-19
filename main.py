"""
Punto de entrada principal del análisis de inversiones.
Uso: python main.py --ticker AAPL
"""

import sys
from pathlib import Path

import typer
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table
from rich import print as rprint

app = typer.Typer(help="📈 Herramienta de análisis de inversiones")
console = Console()


@app.command()
def analizar(
    ticker: str = typer.Argument(..., help="Símbolo de la acción (ej: AAPL, SAN.MC, MSFT)"),
    sin_graficos: bool = typer.Option(False, "--sin-graficos", help="Omite la generación de gráficos"),
    sin_prevision: bool = typer.Option(False, "--sin-prevision", help="Omite el modelo Prophet (más rápido)"),
    sin_cnmv: bool = typer.Option(False, "--sin-cnmv", help="Omite el enriquecimiento CNMV para empresas españolas"),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Muestra información detallada"),
):
    """
    Genera un informe ejecutivo completo de análisis de inversión para un ticker.

    Ejemplos:
      python main.py AAPL           # Apple (NASDAQ)
      python main.py SAN.MC         # Santander (IBEX 35)
      python main.py LVMH.PA        # LVMH (Euronext París)
      python main.py 7203.T         # Toyota (Tokio)
    """
    ticker = ticker.upper().strip()

    console.print(Panel.fit(
        f"[bold cyan]📊 Análisis de Inversión[/bold cyan]\n[white]Ticker: [bold]{ticker}[/bold][/white]",
        border_style="cyan"
    ))

    from data.fetcher import es_ticker_espanol
    es_espanol = es_ticker_espanol(ticker)

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:

        # 1. Datos base
        task = progress.add_task("📡 Obteniendo datos de mercado...", total=None)
        from data.fetcher import obtener_datos_completos
        try:
            datos = obtener_datos_completos(ticker)
        except Exception as e:
            progress.stop()
            console.print(f"[red]❌ Error al obtener datos para '{ticker}': {e}[/red]")
            console.print("[yellow]Verifica que el ticker sea válido. Ejemplos: AAPL, SAN.MC, AMZN[/yellow]")
            raise typer.Exit(1)
        progress.update(task, description="✅ Datos obtenidos")

        # 1.5 Enriquecimiento CNMV (solo empresas españolas)
        if es_espanol and not sin_cnmv:
            progress.update(task, description="🇪🇸 Consultando CNMV (puede tardar ~30s)...")
            from data.scraper_es import enriquecer_datos_empresa_española
            try:
                datos["datos_espanoles"] = enriquecer_datos_empresa_española(
                    ticker, datos["info"]
                )
            except Exception as e:
                if verbose:
                    progress.stop()
                    console.print(f"[yellow]  ⚠️ No se pudieron obtener datos CNMV: {e}[/yellow]")
                    progress.start()

        # 2. Análisis fundamental
        progress.update(task, description="🔍 Analizando fundamentales...")
        from analysis.fundamental import analizar_fundamentales
        fundamental = analizar_fundamentales(datos)

        nombre = fundamental.get("nombre", ticker)
        progress.stop()
        console.print(f"[green]  → {nombre}[/green]")
        progress.start()

        # 3. Análisis histórico
        progress.update(task, description="📈 Calculando métricas históricas...")
        from analysis.historical import analizar_historico
        historico = analizar_historico(datos)

        # 4. Previsión Prophet
        if not sin_prevision:
            progress.update(task, description="🔮 Generando previsión con Prophet (puede tardar ~30s)...")
            from analysis.forecast import generar_prevision
            prevision = generar_prevision(datos)
        else:
            prevision = {"error": "Previsión desactivada por el usuario."}

        # 5. Consenso analistas
        progress.update(task, description="📡 Procesando consenso de analistas...")
        from analysis.forecast import resumir_consenso_analistas
        consenso = resumir_consenso_analistas(datos)

        # 6. Gráficos
        if not sin_graficos:
            progress.update(task, description="📊 Generando gráficos...")
            from report.charts import generar_todos_los_graficos
            graficos = generar_todos_los_graficos(datos, historico, fundamental, prevision)
        else:
            graficos = {}

        # 7. Informe
        progress.update(task, description="📝 Redactando informe...")
        from report.builder import construir_informe, guardar_informe
        contenido = construir_informe(datos, fundamental, historico, prevision, consenso, graficos)
        ruta = guardar_informe(contenido, ticker)
        progress.update(task, description="✅ Informe generado")

    # ── Resumen en consola ─────────────────────────────────────────
    console.print()
    tabla = Table(title=f"📋 Resumen — {nombre} ({ticker})", border_style="cyan")
    tabla.add_column("Indicador", style="cyan")
    tabla.add_column("Valor", style="white")

    moneda = fundamental.get("moneda", "USD")
    precio = fundamental.get("precio_actual")
    if precio:
        tabla.add_row("Precio Actual", f"{moneda} {precio:,.2f}")

    tendencia = historico.get("tendencia_tecnica", "N/D")
    tabla.add_row("Tendencia Técnica", tendencia)

    upside = consenso.get("upside_analistas")
    if upside is not None:
        color = "green" if upside > 0 else "red"
        tabla.add_row("Potencial Analistas", f"[{color}]{upside:+.1f}%[/{color}]")

    pot_prophet = prevision.get("potencial_previsto")
    if pot_prophet is not None:
        color = "green" if pot_prophet > 0 else "red"
        tabla.add_row("Previsión Prophet 12m", f"[{color}]{pot_prophet:+.1f}%[/{color}]")

    rec = consenso.get("recomendacion", "N/D")
    tabla.add_row("Consenso Analistas", rec)

    # Datos CNMV si disponibles
    datos_es = datos.get("datos_espanoles") or {}
    if datos_es.get("fuente"):
        tabla.add_row("Fuente adicional", datos_es["fuente"])
    if datos_es.get("nif"):
        tabla.add_row("NIF/CIF", datos_es["nif"])

    console.print(tabla)
    console.print()
    console.print(Panel(
        f"[bold green]✅ Informe guardado en:[/bold green]\n[cyan]{ruta}[/cyan]",
        border_style="green"
    ))


if __name__ == "__main__":
    app()
