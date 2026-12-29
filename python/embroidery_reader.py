"""
Open Embroidery Reader & Converter
Parses, analyzes, converts, and edits standard machine embroidery files
(.DST, .PES, .JEF, .HUS, .VP3, .VIP, .EXP, .PEC, .XXX, .U01) using pyembroidery.
"""

import base64
import json
import math
import os
import re
import sys
from io import BytesIO

import pyembroidery

SUPPORTED_FORMATS = {
    ".dst",
    ".pes",
    ".pec",
    ".jef",
    ".hus",
    ".vp3",
    ".vip",
    ".exp",
    ".xxx",
    ".u01",
    ".sew",
    ".pcs",
    ".tap",
}


def hex_to_rgb(hex_color):
    """Convert #RRGGBB hex string to (r, g, b) tuple."""
    hex_color = hex_color.lstrip("#")
    return tuple(int(hex_color[i : i + 2], 16) for i in (0, 2, 4))


def _ensure_threads(pattern):
    """Synthesize default thread entries when a format (e.g. DST) omits color tables."""
    if pattern.threadlist:
        return

    changes = pattern.count_stitch_commands(pyembroidery.COLOR_CHANGE)
    if changes == 0:
        changes = pattern.count_stitch_commands(pyembroidery.STOP)

    needed = max(1, changes + 1)
    default_palette = [
        (27, 75, 90),
        (200, 45, 45),
        (34, 139, 34),
        (230, 160, 20),
        (140, 40, 140),
        (20, 170, 170),
        (220, 110, 30),
    ]
    for i in range(needed):
        r, g, b = default_palette[i % len(default_palette)]
        t = pyembroidery.EmbThread()
        t.color = (r << 16) | (g << 8) | b
        t.description = f"Color {i + 1}"
        t.catalog_number = str(i + 1)
        pattern.add_thread(t)


def _normalize_thread_colors_to_int(pattern):
    """Normalize EmbThread.color values to 24-bit integer 0xRRGGBB for safe writing."""
    if not pattern.threadlist:
        return
    for t in pattern.threadlist:
        if t and isinstance(t.color, (tuple, list)):
            r = max(0, min(255, int(t.color[0])))
            g = max(0, min(255, int(t.color[1])))
            b = max(0, min(255, int(t.color[2])))
            t.color = (r << 16) | (g << 8) | b


def load_embroidery_pattern(file_path):
    """Load a standard machine embroidery file into a pyembroidery.EmbPattern."""
    if not file_path or not os.path.isfile(file_path):
        return None
    ext = os.path.splitext(file_path)[1].lower()
    if ext not in SUPPORTED_FORMATS:
        raise ValueError(f"Unsupported embroidery format: '{ext}'")
    return pyembroidery.read(file_path)


def generate_preview(pattern):
    """Render a PNG preview as a base64 data URL."""
    try:
        png_buffer = BytesIO()
        pyembroidery.write_png(
            pattern,
            png_buffer,
            {
                "background": 0xFFFFFF,
                "linewidth": 1.0,
            },
        )
        png_buffer.seek(0)
        return f"data:image/png;base64,{base64.b64encode(png_buffer.read()).decode('utf-8')}"
    except Exception:
        return None


def generate_svg(pattern):
    """Render a responsive SVG preview with padded viewBox."""
    try:
        bounds = pattern.bounds()
        svg_buffer = BytesIO()
        try:
            pyembroidery.write_svg(pattern, svg_buffer)
        except Exception:
            pyembroidery.write(pattern, svg_buffer, format="svg")
        svg_buffer.seek(0)
        raw_svg = svg_buffer.read().decode("utf-8")

        if not bounds:
            return raw_svg

        min_x, min_y, max_x, max_y = bounds
        w = max_x - min_x
        h = max_y - min_y

        pad_x = max(15.0, w * 0.06)
        pad_y = max(15.0, h * 0.06)
        vx = round(min_x - pad_x, 2)
        vy = round(min_y - pad_y, 2)
        vw = round(w + pad_x * 2, 2)
        vh = round(h + pad_y * 2, 2)

        raw_svg = re.sub(
            r'viewBox="[^"]*"', f'viewBox="{vx} {vy} {vw} {vh}"', raw_svg, count=1
        )
        raw_svg = re.sub(r'width="[^"]*"', 'width="100%"', raw_svg, count=1)
        raw_svg = re.sub(
            r'height="[^"]*"',
            'height="100%" preserveAspectRatio="xMidYMid meet"',
            raw_svg,
            count=1,
        )
        return raw_svg
    except Exception:
        return None


def extract_3d_data(pattern):
    """Extract stitch coordinates grouped by color for WebGL 3D rendering."""
    try:
        fios = []
        bounds = pattern.bounds()
        if not bounds:
            return [], ["#1b4b5a"]

        cx = (bounds[0] + bounds[2]) / 2.0
        cy = (bounds[1] + bounds[3]) / 2.0

        current_points = []
        current_color_idx = 0

        colors_list = []
        for t in pattern.threadlist:
            if t is not None:
                c = t.color
                if isinstance(c, int):
                    r = (c >> 16) & 0xFF
                    g = (c >> 8) & 0xFF
                    b = c & 0xFF
                    colors_list.append("#%02x%02x%02x" % (r, g, b))
                else:
                    colors_list.append("#1b4b5a")
            else:
                colors_list.append("#1b4b5a")

        if not colors_list:
            colors_list = ["#1b4b5a"]

        def _flush_segment(pts, c_idx):
            if len(pts) < 6:
                return
            num_pts = len(pts) // 3
            tipo = "run"
            if num_pts > 10:
                dists = []
                for i in range(1, num_pts):
                    dx = pts[i * 3] - pts[(i - 1) * 3]
                    dy = pts[i * 3 + 1] - pts[(i - 1) * 3 + 1]
                    dists.append((dx**2 + dy**2) ** 0.5)
                avg_dist = sum(dists) / len(dists) if dists else 0
                if avg_dist > 3.0:
                    tipo = "satin"
                elif avg_dist < 1.5 and num_pts > 50:
                    tipo = "tatami"
            fios.append({"type": tipo, "points": pts, "colorIdx": c_idx})

        for stitch in pattern.stitches:
            x, y, cmd = stitch[0], stitch[1], stitch[2]
            nx = (x - cx) / 10.0
            ny = -(y - cy) / 10.0

            if cmd == pyembroidery.STITCH:
                current_points.extend([nx, ny, 0.0])
            elif cmd in (pyembroidery.JUMP, pyembroidery.TRIM):
                _flush_segment(current_points, current_color_idx)
                current_points = []
            elif cmd in (pyembroidery.COLOR_CHANGE, pyembroidery.STOP):
                _flush_segment(current_points, current_color_idx)
                current_points = []
                current_color_idx = min(current_color_idx + 1, len(colors_list) - 1)

        _flush_segment(current_points, current_color_idx)
        return fios, colors_list
    except Exception:
        return [], ["#1b4b5a"]


def parse_embroidery_file(file_path):
    """Parse a machine embroidery file and return metrics, colors, SVG, PNG, and 3D data."""
    try:
        pattern = load_embroidery_pattern(file_path)
        if pattern is None:
            return {"success": False, "error": "Failed to read file"}

        stitch_count = pattern.count_stitch_commands(pyembroidery.STITCH)
        if stitch_count == 0:
            return {"success": False, "error": "No stitches found"}

        bounds = pattern.bounds()
        width_mm = 0.0
        height_mm = 0.0
        if bounds:
            min_x, min_y, max_x, max_y = bounds
            width_mm = round((max_x - min_x) / 10.0, 2)
            height_mm = round((max_y - min_y) / 10.0, 2)

        _ensure_threads(pattern)
        _normalize_thread_colors_to_int(pattern)

        colors = []
        color_hexes = []
        for idx, t in enumerate(pattern.threadlist or []):
            if t is None:
                continue
            c = getattr(t, "color", None)
            hex_col = "#1b4b5a"
            if isinstance(c, int):
                hex_col = "#%02x%02x%02x" % ((c >> 16) & 0xFF, (c >> 8) & 0xFF, c & 0xFF)
            elif hasattr(t, "hex_color"):
                try:
                    hex_col = t.hex_color()
                except Exception:
                    pass

            name = getattr(t, "description", None) or f"Color {idx + 1}"
            catalog = getattr(t, "brand", None) or getattr(t, "chart", None) or "Standard"
            code = getattr(t, "catalog_number", None) or str(idx + 1)

            colors.append(
                {
                    "color_index": idx,
                    "needle": idx + 1,
                    "hex": hex_col,
                    "name": name,
                    "catalog": catalog,
                    "brand": catalog,
                    "code": code,
                }
            )
            color_hexes.append(hex_col)

        if not colors:
            colors.append(
                {
                    "color_index": 0,
                    "needle": 1,
                    "hex": "#1b4b5a",
                    "name": "Color 1",
                    "catalog": "Standard",
                    "brand": "Standard",
                    "code": "1",
                }
            )
            color_hexes.append("#1b4b5a")

        color_count = len(colors)
        jumps = pattern.count_stitch_commands(pyembroidery.JUMP)
        trims = pattern.count_stitch_commands(pyembroidery.TRIM)
        fios_data, _ = extract_3d_data(pattern)

        return {
            "success": True,
            "stitches": stitch_count,
            "jumps": jumps,
            "trims": trims,
            "stops": color_count,
            "colors": colors,
            "color_count": color_count,
            "widthMM": width_mm,
            "heightMM": height_mm,
            "previewBase64": generate_preview(pattern),
            "previewSVG": generate_svg(pattern),
            "fios": fios_data,
            "colorPalette": color_hexes,
            "metrics": {
                "width_mm": width_mm,
                "height_mm": height_mm,
                "stitch_count": stitch_count,
                "color_changes": color_count,
                "jumps": jumps,
                "trims": trims,
                "estimated_machine_time_min": max(1, round(stitch_count / 800)),
            },
        }
    except Exception as e:
        return {"success": False, "error": str(e)}


def convert_file(file_path, output_format, output_path=None):
    """Convert an embroidery file to another supported machine format."""
    try:
        fmt = output_format.lower().lstrip(".")
        if f".{fmt}" not in SUPPORTED_FORMATS:
            return {"success": False, "error": f"Unsupported output format: '{output_format}'"}

        pattern = load_embroidery_pattern(file_path)
        if pattern is None:
            return {"success": False, "error": "Failed to read input file"}

        if not output_path:
            base_name = os.path.splitext(file_path)[0]
            output_path = f"{base_name}_converted.{fmt}"

        _normalize_thread_colors_to_int(pattern)
        pyembroidery.write(pattern, output_path)

        return {
            "success": True,
            "output_path": output_path,
            "format": fmt,
        }
    except Exception as e:
        return {"success": False, "error": str(e)}


def edit_file(file_path, operations, output_path=None):
    """Apply geometric, color, or stitch-level operations to a machine embroidery file."""
    try:
        pattern = load_embroidery_pattern(file_path)
        if pattern is None:
            return {"success": False, "error": "Failed to read input file"}

        bounds = pattern.bounds()
        if bounds:
            cx = (bounds[0] + bounds[2]) / 2.0
            cy = (bounds[1] + bounds[3]) / 2.0
        else:
            cx, cy = 0.0, 0.0

        _ensure_threads(pattern)

        for op in operations:
            op_type = op.get("type")

            if op_type == "center":
                cur_bounds = pattern.bounds()
                if cur_bounds:
                    cur_cx = (cur_bounds[0] + cur_bounds[2]) / 2.0
                    cur_cy = (cur_bounds[1] + cur_bounds[3]) / 2.0
                    for stitch in pattern.stitches:
                        stitch[0] -= cur_cx
                        stitch[1] -= cur_cy
                    cx, cy = 0.0, 0.0

            elif op_type == "color_change":
                idx = int(op.get("index", 0))
                new_hex = op.get("hex")
                if 0 <= idx < len(pattern.threadlist) and new_hex:
                    rgb = hex_to_rgb(new_hex)
                    pattern.threadlist[idx].color = (rgb[0] << 16) | (rgb[1] << 8) | rgb[2]
                    pattern.threadlist[idx].description = op.get("name") or new_hex
                    if op.get("code"):
                        pattern.threadlist[idx].catalog_number = str(op.get("code"))

            elif op_type == "rotate":
                angle_deg = float(op.get("angle", op.get("value", 0)))
                angle_rad = math.radians(angle_deg)
                cos_a = math.cos(angle_rad)
                sin_a = math.sin(angle_rad)
                for stitch in pattern.stitches:
                    dx = stitch[0] - cx
                    dy = stitch[1] - cy
                    stitch[0] = int(round(cx + dx * cos_a - dy * sin_a))
                    stitch[1] = int(round(cy + dx * sin_a + dy * cos_a))

            elif op_type == "flip":
                axis = op.get("axis", "x").lower()
                if axis == "x":
                    for stitch in pattern.stitches:
                        stitch[0] = int(round(cx - (stitch[0] - cx)))
                elif axis == "y":
                    for stitch in pattern.stitches:
                        stitch[1] = int(round(cy - (stitch[1] - cy)))

            elif op_type == "scale":
                sx = float(op.get("scaleX", op.get("value", 1.0)))
                sy = float(op.get("scaleY", op.get("value", 1.0)))
                for stitch in pattern.stitches:
                    stitch[0] = int(round(cx + (stitch[0] - cx) * sx))
                    stitch[1] = int(round(cy + (stitch[1] - cy) * sy))

            elif op_type == "clean_short_stitches":
                min_len_units = float(op.get("min_length_mm", 0.4)) * 10.0
                new_stitches = []
                last_pt = None
                for s in pattern.stitches:
                    cmd = s[2]
                    if cmd == pyembroidery.STITCH and last_pt is not None:
                        if math.hypot(s[0] - last_pt[0], s[1] - last_pt[1]) < min_len_units:
                            continue
                    new_stitches.append(s)
                    if cmd == pyembroidery.STITCH:
                        last_pt = (s[0], s[1])
                    elif cmd in (pyembroidery.JUMP, pyembroidery.TRIM, pyembroidery.COLOR_CHANGE):
                        last_pt = None
                pattern.stitches = new_stitches

            elif op_type == "pull_compensation":
                comp_units = float(op.get("value_mm", 0.2)) * 10.0
                for s in pattern.stitches:
                    if s[2] == pyembroidery.STITCH:
                        dx = s[0] - cx
                        dy = s[1] - cy
                        dist = math.hypot(dx, dy)
                        if dist > 0.1:
                            s[0] = int(round(s[0] + (dx / dist) * comp_units))
                            s[1] = int(round(s[1] + (dy / dist) * comp_units))

            elif op_type == "move_stitch":
                idx = int(op.get("index", -1))
                if 0 <= idx < len(pattern.stitches):
                    pattern.stitches[idx][0] = int(round(float(op.get("x", 0))))
                    pattern.stitches[idx][1] = int(round(float(op.get("y", 0))))

            elif op_type == "delete_stitch":
                idx = int(op.get("index", -1))
                if 0 <= idx < len(pattern.stitches):
                    pattern.stitches.pop(idx)

            elif op_type == "insert_stitch":
                idx = int(op.get("index", -1))
                x = int(round(float(op.get("x", 0))))
                y = int(round(float(op.get("y", 0))))
                cmd = int(op.get("command", pyembroidery.STITCH))
                if 0 <= idx <= len(pattern.stitches):
                    pattern.stitches.insert(idx, [x, y, cmd])

        if not output_path:
            base_name, ext = os.path.splitext(file_path)
            output_path = f"{base_name}_edited{ext}"

        pattern.move_center_to_origin()
        _normalize_thread_colors_to_int(pattern)
        pyembroidery.write(pattern, output_path)

        bounds = pattern.bounds()
        w = round((bounds[2] - bounds[0]) / 10.0, 2) if bounds else 0.0
        h = round((bounds[3] - bounds[1]) / 10.0, 2) if bounds else 0.0

        current_colors = []
        for thread in pattern.threadlist or []:
            if thread:
                c = thread.color
                hex_col = (
                    "#%02x%02x%02x" % ((c >> 16) & 0xFF, (c >> 8) & 0xFF, c & 0xFF)
                    if isinstance(c, int)
                    else thread.hex_color()
                )
                current_colors.append(
                    {
                        "hex": hex_col,
                        "name": thread.description,
                        "catalog": thread.catalog_number,
                    }
                )

        return {
            "success": True,
            "output_path": output_path,
            "previewSVG": generate_svg(pattern),
            "widthMM": w,
            "heightMM": h,
            "stitches": pattern.count_stitch_commands(pyembroidery.STITCH),
            "jumps": pattern.count_stitch_commands(pyembroidery.JUMP),
            "trims": pattern.count_stitch_commands(pyembroidery.TRIM),
            "colors": current_colors,
        }
    except Exception as e:
        return {"success": False, "error": str(e)}


def main():
    if len(sys.argv) < 2:
        print(json.dumps({"success": False, "error": "No arguments provided"}))
        sys.exit(1)

    first_arg = sys.argv[1]
    is_command = first_arg in ("parse", "convert", "edit", "analyze")

    command = first_arg if is_command else "parse"
    file_idx = 2 if is_command else 1

    if len(sys.argv) <= file_idx:
        print(json.dumps({"success": False, "error": "File path required"}))
        sys.exit(1)

    file_path = sys.argv[file_idx]

    if command in ("parse", "analyze"):
        result = parse_embroidery_file(file_path)
    elif command == "convert":
        if len(sys.argv) <= file_idx + 1:
            result = {"success": False, "error": "Output format required"}
        else:
            out_fmt = sys.argv[file_idx + 1]
            out_path = sys.argv[file_idx + 2] if len(sys.argv) > file_idx + 2 else None
            result = convert_file(file_path, out_fmt, out_path)
    elif command == "edit":
        if len(sys.argv) <= file_idx + 1:
            result = {"success": False, "error": "Operations JSON required"}
        else:
            try:
                ops = json.loads(sys.argv[file_idx + 1])
                out_path = sys.argv[file_idx + 2] if len(sys.argv) > file_idx + 2 else None
                result = edit_file(file_path, ops, out_path)
            except json.JSONDecodeError:
                result = {"success": False, "error": "Invalid JSON for operations"}
    else:
        result = {"success": False, "error": f"Unknown command: {command}"}

    print(json.dumps(result))


if __name__ == "__main__":
    main()
