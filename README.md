# Open Embroidery Reader & Studio

Open-source reader, analyzer, converter, editor, and 3D WebGL viewer for standard machine embroidery files, built on top of [`pyembroidery`](https://github.com/EmbroidePy/pyembroidery) (MIT License).

![Open Embroidery Studio](docs/screenshot.png)

## Supported Formats

| Format | Extension | Read | Write / Convert |
|--------|-----------|------|-----------------|
| Tajima | `.dst` | Yes | Yes |
| Brother | `.pes`, `.pec` | Yes | Yes |
| Janome | `.jef` | Yes | Yes |
| Husqvarna Viking | `.hus`, `.vp3`, `.vip` | Yes | Yes (`.vp3` R/W) |
| Melco | `.exp` | Yes | Yes |
| Singer | `.xxx` | Yes | Yes |
| Barudan | `.u01` | Yes | Yes |
| Generic / Vector | `.svg`, `.png` | - | Export preview |

> **Note:** Proprietary CAD project containers (such as `.emb`, `.esa`, `.dsg`, or OLE2/CFB formats) are intentionally **not** included.

## Quick Start (Web Studio UI)

### 1. Start the Python API Server
```bash
pip install -r requirements.txt
python python/server.py
```

### 2. Start the React 3D Studio
```bash
cd web-viewer
npm install
npm run dev
```

Open `http://localhost:5173` in your browser. You can drag-and-drop any supported embroidery file or click **Load Sample** to explore the 3D stitch simulator, 2D SVG/PNG previews, color palette, geometric transforms, and format converter.

## CLI Usage

### Analyze / Parse a file (JSON output)
```bash
python python/embroidery_reader.py parse path/to/design.dst
```

### Convert between formats
```bash
python python/embroidery_reader.py convert path/to/design.dst pes path/to/output.pes
```

### Edit a design (rotate, flip, scale)
```bash
python python/embroidery_reader.py edit path/to/design.dst '[{"type":"rotate","angle":90},{"type":"scale","scaleX":1.1,"scaleY":1.1}]' path/to/edited.dst
```

## Running Tests

```bash
pip install pytest
pytest tests/ -v
```

## License

MIT License — see [LICENSE](LICENSE).
