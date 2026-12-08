"""
Экспорт сетки в формат Wavefront OBJ (ASCII).

Формат:
    v x y z    — вершина
    f i j k    — треугольник, индексы вершин (1-based)
"""
from pathlib import Path


def write_obj(vertices, triangles, path, name="depth_mesh"):
    with Path(path).open("w", encoding="utf-8", newline="\n") as f:
        f.write(f"# vertices: {len(vertices)}, triangles: {len(triangles)}\n")
        f.write(f"o {name}\n")

        for x, y, z in vertices:
            f.write(f"v {x:.6f} {y:.6f} {z:.6f}\n")

        for a, b, c in triangles:
            f.write(f"f {a+1} {b+1} {c+1}\n")