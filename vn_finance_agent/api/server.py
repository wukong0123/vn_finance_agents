from __future__ import annotations

import json
from http import HTTPStatus
from mimetypes import guess_type
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from ..app import build_agent
from ..config import Settings
from ..utils import parse_date, sanitize_json


def run_server() -> None:
    settings = Settings()
    agent = build_agent(settings)
    web_dir = Path(__file__).resolve().parent.parent / "web"

    class RequestHandler(BaseHTTPRequestHandler):
        def _send_json(self, payload: dict, status: int = 200) -> None:
            body = json.dumps(sanitize_json(payload), ensure_ascii=True, allow_nan=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _send_file(self, file_path: Path, status: int = 200) -> None:
            if not file_path.exists() or not file_path.is_file():
                self._send_json({"error": "Not found"}, status=404)
                return
            body = file_path.read_bytes()
            mime_type = guess_type(file_path.name)[0] or "application/octet-stream"
            self.send_response(status)
            self.send_header("Content-Type", mime_type)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _read_json_body(self) -> dict:
            content_length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(content_length) if content_length else b"{}"
            return json.loads(raw.decode("utf-8"))

        def do_GET(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            query = parse_qs(parsed.query)
            path_parts = [part for part in parsed.path.split("/") if part]

            try:
                if parsed.path == "/":
                    self._send_file(web_dir / "index.html")
                    return
                if len(path_parts) == 2 and path_parts[0] == "static":
                    self._send_file(web_dir / path_parts[1])
                    return
                if parsed.path == "/health":
                    self._send_json(
                        {
                            "status": "ok",
                            "requested_provider": settings.provider,
                            "provider": agent.provider_name,
                            "provider_warning": agent.provider_warning,
                        }
                    )
                    return
                if len(path_parts) == 2 and path_parts[0] == "company":
                    profile = agent.market_service.get_company_profile(path_parts[1])
                    self._send_json(profile.to_dict())
                    return
                if len(path_parts) == 2 and path_parts[0] == "prices":
                    bars = agent.market_service.get_price_history(
                        ticker=path_parts[1],
                        start=parse_date(query.get("start", [None])[0]),
                        end=parse_date(query.get("end", [None])[0]),
                    )
                    self._send_json({"ticker": path_parts[1].upper(), "items": [bar.to_dict() for bar in bars]})
                    return
                if len(path_parts) == 2 and path_parts[0] == "indicators":
                    sma = int(query["sma"][0]) if "sma" in query else None
                    rsi = int(query["rsi"][0]) if "rsi" in query else None
                    payload = agent.market_service.get_indicators(
                        ticker=path_parts[1],
                        start=parse_date(query.get("start", [None])[0]),
                        end=parse_date(query.get("end", [None])[0]),
                        sma_window=sma,
                        rsi_window=rsi,
                    )
                    self._send_json({"ticker": path_parts[1].upper(), "indicators": payload})
                    return
                if len(path_parts) == 2 and path_parts[0] == "news":
                    limit = int(query.get("limit", ["5"])[0])
                    items = agent.research_service.get_news(path_parts[1], limit=limit)
                    self._send_json({"ticker": path_parts[1].upper(), "items": [item.to_dict() for item in items]})
                    return
                if len(path_parts) == 2 and path_parts[0] == "financials":
                    period = query.get("period", ["quarter"])[0]
                    snapshot = agent.research_service.get_financial_snapshot(path_parts[1], period=period)
                    self._send_json(snapshot.to_dict())
                    return
            except Exception as exc:  # pragma: no cover - final safeguard for HTTP response
                self._send_json({"error": str(exc)}, status=500)
                return

            self._send_json({"error": "Not found"}, status=404)

        def do_POST(self) -> None:  # noqa: N802
            try:
                if self.path == "/advisor/report" or self.path == "/agent/answer":
                    payload = self._read_json_body()
                    answer = agent.answer(
                        ticker=payload["ticker"],
                        question=payload.get("question", ""),
                        start=parse_date(payload.get("start")),
                        end=parse_date(payload.get("end")),
                        window_size=int(payload.get("window_size", 14)),
                        period=payload.get("period", "quarter"),
                    )
                    self._send_json(answer.to_dict(), status=HTTPStatus.OK)
                    return
            except KeyError as exc:
                self._send_json({"error": f"Missing field: {exc.args[0]}"}, status=400)
                return
            except Exception as exc:  # pragma: no cover - final safeguard for HTTP response
                self._send_json({"error": str(exc)}, status=500)
                return

            self._send_json({"error": "Not found"}, status=404)

        def log_message(self, format: str, *args: object) -> None:  # noqa: A003
            return

    server = ThreadingHTTPServer((settings.host, settings.port), RequestHandler)
    print(f"VN Finance Agent listening on http://{settings.host}:{settings.port} using provider={settings.provider}")
    server.serve_forever()
