"""
FastAPI web application for InvestAnalyzer.
Exposes reports dashboard, individual report viewer, and report generator with SSE.
"""

import asyncio
import json
import re
import sys
import uuid
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, StreamingResponse
from fastapi.templating import Jinja2Templates
from markupsafe import Markup

# ── Paths ─────────────────────────────────────────────────────────────────────
ROOT_DIR = Path(__file__).parent.parent
WEB_DIR  = Path(__file__).parent

sys.path.insert(0, str(ROOT_DIR))
from config import REPORTS_DIR
from web.report_parser import (
    get_all_companies,
    get_reports_for_ticker,
    get_latest_report_path,
    parse_report,
    replace_image_path,
)

# ── App & templates ────────────────────────────────────────────────────────────
app = FastAPI(title="InvestAnalyzer")

templates = Jinja2Templates(directory=str(WEB_DIR / "templates"))
templates.env.filters["tojson"] = lambda v: Markup(
    json.dumps(v, ensure_ascii=False, default=str)
)

# ── ANSI stripping ─────────────────────────────────────────────────────────────
_ANSI = re.compile(r'\x1b\[[0-9;]*[mGKHF]|\x1b\([A-Z]|[\x00-\x08\x0b-\x1f\x7f]')

def _strip_ansi(text: str) -> str:
    return _ANSI.sub("", text)

# ── In-memory job store ────────────────────────────────────────────────────────
# { job_id: { "status": "pending|running|done", "queue": asyncio.Queue } }
_jobs: dict = {}


# ── Image serving ──────────────────────────────────────────────────────────────
@app.get("/reports/images/{ticker}/{filename}")
async def serve_image(ticker: str, filename: str):
    if ".." in ticker or ".." in filename:
        raise HTTPException(status_code=400, detail="Invalid path")
    img_path = REPORTS_DIR / ticker / filename
    if not img_path.is_file():
        raise HTTPException(status_code=404)
    return FileResponse(img_path)


# ── Dashboard ──────────────────────────────────────────────────────────────────
@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request):
    companies = get_all_companies()

    buy_count  = sum(1 for c in companies if c["signal"] == "COMPRA")
    sell_count = sum(1 for c in companies if c["signal"] == "VENTA")
    hold_count = sum(1 for c in companies if c["signal"] == "MANTENER")

    # Top rankings: based on upside_pct thresholds (companies must have data)
    with_upside = [c for c in companies if c["upside_pct"] is not None]
    top_buy  = sorted(
        [c for c in with_upside if c["upside_pct"] >= 20],
        key=lambda x: x["upside_pct"], reverse=True
    )[:5]
    top_sell = sorted(
        [c for c in with_upside if c["upside_pct"] < 10],
        key=lambda x: x["upside_pct"]
    )[:5]

    return templates.TemplateResponse("index.html", {
        "request":     request,
        "companies":   companies,
        "buy_count":   buy_count,
        "sell_count":  sell_count,
        "hold_count":  hold_count,
        "top_buy":     top_buy,
        "top_sell":    top_sell,
        "total":       len(companies),
    })


# ── Individual report ──────────────────────────────────────────────────────────
@app.get("/report/{ticker}", response_class=HTMLResponse)
async def view_report(request: Request, ticker: str):
    ticker = ticker.upper()
    ticker_dir = REPORTS_DIR / ticker
    if not ticker_dir.exists():
        raise HTTPException(status_code=404, detail=f"No hay informes para {ticker}")

    reports_paths = sorted(ticker_dir.glob("*_informe_*.md"), reverse=True)
    if not reports_paths:
        raise HTTPException(status_code=404, detail=f"No hay informes para {ticker}")

    latest = reports_paths[0]
    raw_content = latest.read_text(encoding="utf-8")

    # Replace absolute image paths with web-servable URLs
    content = re.sub(r'!\[([^\]]*)\]\(([^)]+)\)', replace_image_path, raw_content)

    data = parse_report(latest)
    history = [parse_report(r) for r in reports_paths]

    return templates.TemplateResponse("report.html", {
        "request":      request,
        "ticker":       ticker,
        "company_name": data.get("company_name", ticker),
        "data":         data,
        "content":      content,
        "history":      history,
    })


# ── Report generator – form ────────────────────────────────────────────────────
@app.get("/generate", response_class=HTMLResponse)
async def generate_page(request: Request):
    return templates.TemplateResponse("generate.html", {"request": request})


# ── Report generator – start ───────────────────────────────────────────────────
@app.post("/generate/start")
async def start_generation(
    ticker:        str           = Form(...),
    sin_prevision: Optional[str] = Form(None),
    sin_graficos:  Optional[str] = Form(None),
    sin_cnmv:      Optional[str] = Form(None),
):
    ticker = ticker.upper().strip()
    if not re.match(r'^[A-Z0-9\.\-]{1,20}$', ticker):
        raise HTTPException(status_code=400, detail="Ticker inválido")

    job_id = uuid.uuid4().hex[:10]
    queue: asyncio.Queue = asyncio.Queue()
    _jobs[job_id] = {"status": "pending", "ticker": ticker, "queue": queue}

    cmd_args = [ticker]
    if sin_prevision:
        cmd_args.append("--sin-prevision")
    if sin_graficos:
        cmd_args.append("--sin-graficos")
    if sin_cnmv:
        cmd_args.append("--sin-cnmv")

    asyncio.create_task(_run_generation(job_id, cmd_args))
    return {"job_id": job_id, "ticker": ticker}


async def _run_generation(job_id: str, cmd_args: list):
    job = _jobs[job_id]
    job["status"] = "running"
    queue: asyncio.Queue = job["queue"]

    try:
        proc = await asyncio.create_subprocess_exec(
            sys.executable, str(ROOT_DIR / "main.py"), *cmd_args,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT,
            cwd=str(ROOT_DIR),
        )

        async for raw_line in proc.stdout:
            line = _strip_ansi(raw_line.decode("utf-8", errors="replace")).rstrip()
            # Strip spinner chars
            line = re.sub(r'^[⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏✅⠿]\s*', '', line).strip()
            # Skip noisy/irrelevant lines
            if not line:
                continue
            if any(skip in line for skip in [
                "NotOpenSSLWarning", "warnings.warn", "urllib3",
                "╭─", "╰─", "│ 📊", "│ Ticker",
            ]):
                continue
            # Skip pure box-drawing structure lines (table borders)
            if re.match(r'^[┏┗┡┘┐└─━╇╆╈┼┬┴╭╰\s]+$', line):
                continue
            await queue.put({"type": "log", "text": line})

        await proc.wait()

        if proc.returncode == 0:
            await queue.put({"type": "done", "ticker": job["ticker"]})
        else:
            await queue.put({
                "type": "error",
                "text": f"El proceso terminó con código {proc.returncode}",
            })

    except Exception as exc:
        await queue.put({"type": "error", "text": str(exc)})
    finally:
        await queue.put(None)   # sentinel – closes SSE stream
        job["status"] = "done"


# ── Report generator – SSE stream ─────────────────────────────────────────────
@app.get("/generate/stream/{job_id}")
async def stream_generation(job_id: str):
    if job_id not in _jobs:
        raise HTTPException(status_code=404, detail="Job no encontrado")

    async def event_gen():
        queue: asyncio.Queue = _jobs[job_id]["queue"]
        # Replay already-queued events for clients that connect slightly late
        while True:
            try:
                item = await asyncio.wait_for(queue.get(), timeout=120.0)
            except asyncio.TimeoutError:
                yield "data: {\"type\": \"error\", \"text\": \"Timeout\"}\n\n"
                break
            if item is None:
                yield "data: {\"type\": \"end\"}\n\n"
                break
            yield f"data: {json.dumps(item, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        event_gen(),
        media_type="text/event-stream",
        headers={
            "Cache-Control":    "no-cache",
            "X-Accel-Buffering": "no",
            "Connection":       "keep-alive",
        },
    )


# ── JSON API ───────────────────────────────────────────────────────────────────
@app.get("/api/companies")
async def api_companies():
    return get_all_companies()
