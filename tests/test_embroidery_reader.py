import base64
import json
import os
import sys
import threading
from http.server import ThreadingHTTPServer
from urllib.request import Request, urlopen

import pyembroidery

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "python")))

from embroidery_reader import (
    convert_file,
    edit_file,
    parse_embroidery_file,
)
from server import EmbroideryAPIHandler


def _create_sample_dst(path):
    pattern = pyembroidery.EmbPattern()
    pattern.add_stitch_absolute(pyembroidery.STITCH, 0, 0)
    pattern.add_stitch_absolute(pyembroidery.STITCH, 100, 0)
    pattern.add_stitch_absolute(pyembroidery.STITCH, 100, 100)
    pattern.add_stitch_absolute(pyembroidery.STITCH, 0, 100)
    pattern.add_stitch_absolute(pyembroidery.END, 0, 0)
    pyembroidery.write(pattern, str(path))


def test_parse_dst(tmp_path):
    dst_file = tmp_path / "sample.dst"
    _create_sample_dst(dst_file)

    res = parse_embroidery_file(str(dst_file))
    assert res["success"] is True
    assert res["stitches"] >= 4
    assert res["widthMM"] == 10.0
    assert res["heightMM"] == 10.0
    assert res["previewSVG"] is not None
    assert len(res["fios"]) >= 1


def test_convert_dst_to_pes(tmp_path):
    dst_file = tmp_path / "sample.dst"
    pes_file = tmp_path / "sample.pes"
    _create_sample_dst(dst_file)

    res = convert_file(str(dst_file), "pes", str(pes_file))
    assert res["success"] is True
    assert pes_file.exists()


def test_edit_scale_and_rotate(tmp_path):
    dst_file = tmp_path / "sample.dst"
    edited_file = tmp_path / "edited.dst"
    _create_sample_dst(dst_file)

    res = edit_file(
        str(dst_file),
        [
            {"type": "scale", "scaleX": 2.0, "scaleY": 2.0},
            {"type": "rotate", "angle": 90},
        ],
        str(edited_file),
    )
    assert res["success"] is True
    assert edited_file.exists()
    assert res["widthMM"] == 20.0
    assert res["heightMM"] == 20.0


def test_rejects_proprietary_emb(tmp_path):
    emb_file = tmp_path / "design.emb"
    emb_file.write_bytes(b"dummy")

    res = parse_embroidery_file(str(emb_file))
    assert res["success"] is False
    assert "Unsupported" in res["error"]


def test_http_api_endpoints(tmp_path):
    server = ThreadingHTTPServer(("127.0.0.1", 0), EmbroideryAPIHandler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    try:
        # 1. Health check
        with urlopen(f"http://127.0.0.1:{port}/api/health") as resp:
            health = json.loads(resp.read().decode("utf-8"))
            assert health["status"] == "ok"
            assert ".dst" in health["formats"]

        # 2. Sample generation
        with urlopen(f"http://127.0.0.1:{port}/api/sample") as resp:
            sample = json.loads(resp.read().decode("utf-8"))
            assert sample["success"] is True
            assert sample["stitches"] > 100
            assert len(sample["colors"]) == 3
            assert sample["fileBase64"]

        # 3. Parse + Convert + Edit via POST
        dst_file = tmp_path / "api_test.dst"
        _create_sample_dst(dst_file)
        b64_data = base64.b64encode(dst_file.read_bytes()).decode("utf-8")

        req_parse = Request(
            f"http://127.0.0.1:{port}/api/parse",
            data=json.dumps({"filename": "api_test.dst", "dataBase64": b64_data}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urlopen(req_parse) as resp:
            parsed = json.loads(resp.read().decode("utf-8"))
            assert parsed["success"] is True
            assert parsed["widthMM"] == 10.0

        req_edit = Request(
            f"http://127.0.0.1:{port}/api/edit",
            data=json.dumps(
                {
                    "filename": "api_test.dst",
                    "dataBase64": b64_data,
                    "operations": [{"type": "scale", "scaleX": 2.0, "scaleY": 2.0}],
                }
            ).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urlopen(req_edit) as resp:
            edited = json.loads(resp.read().decode("utf-8"))
            assert edited["success"] is True
            assert edited["widthMM"] == 20.0

        req_convert = Request(
            f"http://127.0.0.1:{port}/api/convert",
            data=json.dumps(
                {
                    "filename": "api_test.dst",
                    "dataBase64": b64_data,
                    "outputFormat": "pes",
                }
            ).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urlopen(req_convert) as resp:
            converted = json.loads(resp.read().decode("utf-8"))
            assert converted["success"] is True
            assert converted["filename"] == "api_test.pes"
            assert converted["dataBase64"]
    finally:
        server.shutdown()
        server.server_close()
