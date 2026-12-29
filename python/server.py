"""
Lightweight HTTP API Server for Open Embroidery Reader.
Provides /api/health, /api/sample, /api/parse, /api/convert, and /api/edit endpoints
with zero external dependencies beyond pyembroidery.
"""

import base64
import json
import math
import os
import sys
import tempfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pyembroidery

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
if CURRENT_DIR not in sys.path:
    sys.path.insert(0, CURRENT_DIR)

from embroidery_reader import (
    SUPPORTED_FORMATS,
    convert_file,
    edit_file,
    parse_embroidery_file,
)


def create_sample_pattern():
    """Generate a synthetic 3-color geometric rosette pattern for demo purposes."""
    pattern = pyembroidery.EmbPattern()

    # Color 1: Deep Teal outer star/rosette
    t1 = pyembroidery.EmbThread()
    t1.color = 0x0EA5E9
    t1.description = "Sky Blue"
    t1.catalog_number = "101"
    pattern.add_thread(t1)

    # Color 2: Coral inner petals
    t2 = pyembroidery.EmbThread()
    t2.color = 0xF43F5E
    t2.description = "Coral Rose"
    t2.catalog_number = "202"
    pattern.add_thread(t2)

    # Color 3: Gold center ring
    t3 = pyembroidery.EmbThread()
    t3.color = 0xF59E0B
    t3.description = "Amber Gold"
    t3.catalog_number = "303"
    pattern.add_thread(t3)

    # Outer star (satin-like zigzag along 8-point star)
    points = 16
    for i in range(points * 6 + 1):
        ang = (i / (points * 6)) * 2 * math.pi
        r_base = 220 + 75 * math.cos(8 * ang)
        offset = 18 if i % 2 == 0 else -18
        r = r_base + offset
        x = int(round(r * math.cos(ang)))
        y = int(round(r * math.sin(ang)))
        cmd = pyembroidery.STITCH
        pattern.add_stitch_absolute(cmd, x, y)

    pattern.add_stitch_absolute(pyembroidery.COLOR_CHANGE, 0, 0)

    # Inner rosette
    for i in range(96):
        ang = (i / 96) * 2 * math.pi
        r = 120 + 35 * math.sin(6 * ang) + (12 if i % 2 == 0 else -12)
        x = int(round(r * math.cos(ang)))
        y = int(round(r * math.sin(ang)))
        pattern.add_stitch_absolute(pyembroidery.STITCH, x, y)

    pattern.add_stitch_absolute(pyembroidery.COLOR_CHANGE, 0, 0)

    # Center circle
    for i in range(48):
        ang = (i / 48) * 2 * math.pi
        r = 45 + (10 if i % 2 == 0 else -10)
        x = int(round(r * math.cos(ang)))
        y = int(round(r * math.sin(ang)))
        pattern.add_stitch_absolute(pyembroidery.STITCH, x, y)

    pattern.add_stitch_absolute(pyembroidery.END, 0, 0)
    return pattern


class EmbroideryAPIHandler(BaseHTTPRequestHandler):
    """HTTP request handler for embroidery parsing, conversion, and editing."""

    def _send_json(self, status_code, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()
        self.wfile.write(body)

    def _read_json_body(self):
        length = int(self.headers.get("Content-Length", 0))
        if length <= 0 or length > 25 * 1024 * 1024:
            return None
        raw = self.rfile.read(length)
        return json.loads(raw.decode("utf-8"))

    def do_OPTIONS(self):
        self._send_json(204, {})

    def do_GET(self):
        if self.path == "/api/health":
            self._send_json(
                200,
                {
                    "status": "ok",
                    "formats": sorted(SUPPORTED_FORMATS),
                },
            )
            return

        if self.path == "/api/sample":
            with tempfile.TemporaryDirectory() as tmpdir:
                sample_path = os.path.join(tmpdir, "sample_rosette.pes")
                pattern = create_sample_pattern()
                pyembroidery.write(pattern, sample_path)
                with open(sample_path, "rb") as f:
                    b64 = base64.b64encode(f.read()).decode("utf-8")
                parsed = parse_embroidery_file(sample_path)
                parsed["filename"] = "sample_rosette.pes"
                parsed["fileBase64"] = b64
                self._send_json(200, parsed)
                return

        self._send_json(404, {"success": False, "error": "Not found"})

    def do_POST(self):
        try:
            body = self._read_json_body()
            if not body:
                self._send_json(400, {"success": False, "error": "Invalid or empty JSON body"})
                return

            filename = os.path.basename(body.get("filename", "design.dst"))
            data_b64 = body.get("dataBase64", "")
            if not data_b64:
                self._send_json(400, {"success": False, "error": "Missing dataBase64"})
                return

            if "," in data_b64:
                data_b64 = data_b64.split(",", 1)[1]
            raw_bytes = base64.b64decode(data_b64)

            with tempfile.TemporaryDirectory() as tmpdir:
                in_path = os.path.join(tmpdir, filename)
                with open(in_path, "wb") as f:
                    f.write(raw_bytes)

                if self.path == "/api/parse":
                    res = parse_embroidery_file(in_path)
                    res["filename"] = filename
                    self._send_json(200 if res.get("success") else 400, res)
                    return

                if self.path == "/api/convert":
                    out_fmt = str(body.get("outputFormat", "pes")).lower().lstrip(".")
                    base = os.path.splitext(filename)[0]
                    out_name = f"{base}.{out_fmt}"
                    out_path = os.path.join(tmpdir, out_name)
                    res = convert_file(in_path, out_fmt, out_path)
                    if res.get("success") and os.path.isfile(out_path):
                        with open(out_path, "rb") as f:
                            out_b64 = base64.b64encode(f.read()).decode("utf-8")
                        self._send_json(
                            200,
                            {
                                "success": True,
                                "filename": out_name,
                                "format": out_fmt,
                                "dataBase64": out_b64,
                            },
                        )
                    else:
                        self._send_json(400, res)
                    return

                if self.path == "/api/edit":
                    operations = body.get("operations", [])
                    ext = os.path.splitext(filename)[1] or ".dst"
                    base = os.path.splitext(filename)[0]
                    out_name = f"{base}_edited{ext}"
                    out_path = os.path.join(tmpdir, out_name)
                    edit_res = edit_file(in_path, operations, out_path)
                    if not edit_res.get("success") or not os.path.isfile(out_path):
                        self._send_json(400, edit_res)
                        return

                    parsed = parse_embroidery_file(out_path)
                    with open(out_path, "rb") as f:
                        out_b64 = base64.b64encode(f.read()).decode("utf-8")
                    parsed["filename"] = filename
                    parsed["editedFilename"] = out_name
                    parsed["fileBase64"] = out_b64
                    self._send_json(200, parsed)
                    return

            self._send_json(404, {"success": False, "error": "Not found"})
        except Exception as e:
            self._send_json(500, {"success": False, "error": str(e)})

    def log_message(self, format, *args):
        # Keep server output clean
        pass


def run_server(host="127.0.0.1", port=8000):
    server = ThreadingHTTPServer((host, port), EmbroideryAPIHandler)
    print(f"Open Embroidery API running at http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8000"))
    run_server(port=port)
