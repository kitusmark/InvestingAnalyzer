#!/usr/bin/env python3
"""
Arranca el servidor web de InvestAnalyzer.
Uso: python3 run_web.py
     python3 run_web.py --port 8080
"""
import argparse
import uvicorn

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--reload", action="store_true", default=True)
    args = parser.parse_args()

    print(f"\n  📊 InvestAnalyzer → http://{args.host}:{args.port}\n")
    uvicorn.run(
        "web.app:app",
        host=args.host,
        port=args.port,
        reload=args.reload,
        reload_dirs=["web"],
    )
