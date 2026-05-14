"""Command-line entry point."""

from __future__ import annotations

import argparse
import asyncio
import json
from typing import Sequence

from ai_websearch_mcp.doctor import build_doctor_report
from ai_websearch_mcp.server import run_stdio
from ai_websearch_mcp.tools import provider_status, web_search


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="ai-websearch-mcp")
    subparsers = parser.add_subparsers(dest="command")
    subparsers.add_parser("serve", help="Run the MCP stdio server")
    subparsers.add_parser("doctor", help="Check provider configuration")
    search_parser = subparsers.add_parser("search", help="Run one search without MCP")
    search_parser.add_argument("query")
    search_parser.add_argument("--provider", default="auto")
    search_parser.add_argument("--limit", type=int, default=5)
    subparsers.add_parser("providers", help="Print provider status as JSON")

    args = parser.parse_args(argv)
    if args.command in {None, "serve"}:
        run_stdio()
        return 0
    if args.command == "doctor":
        print(build_doctor_report())
        return 0
    if args.command == "providers":
        print(json.dumps(asyncio.run(provider_status()), indent=2, ensure_ascii=False))
        return 0
    if args.command == "search":
        payload = asyncio.run(web_search(args.query, provider=args.provider, limit=args.limit))
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0
    parser.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
