"""
Построение треугольной сетки из карты глубины.

Каждый пиксель (i, j) с глубиной > 0 становится вершиной (x=j, y=i, z=depth).
Квад из четырёх соседних пикселей разбивается на два треугольника.
Если хотя бы один из четырёх пикселей "пустой" — квад пропускается.
"""
import numpy as np


def build_mesh(data, scale_x=1.0, scale_y=1.0, scale_z=1.0):
    height, width = data.shape
    valid = data > 0

    # Координаты вершин для всех валидных пикселей
    idx = np.full((height, width), -1, dtype=np.int64)
    rows, cols = np.nonzero(valid)
    idx[rows, cols] = np.arange(len(rows))

    xs = cols * scale_x
    ys = rows * scale_y
    zs = data[rows, cols] * scale_z
    vertices = np.column_stack([xs, ys, zs]).astype(np.float64)

    # Квады, у которых все 4 угла валидны
    ok = valid[:-1, :-1] & valid[:-1, 1:] & valid[1:, :-1] & valid[1:, 1:]
    ii, jj = np.nonzero(ok)

    a = idx[ii, jj]
    b = idx[ii, jj + 1]
    c = idx[ii + 1, jj]
    d = idx[ii + 1, jj + 1]

    t1 = np.column_stack([a, b, c])
    t2 = np.column_stack([b, d, c])
    triangles = np.vstack([t1, t2]).astype(np.int32)

    return vertices, triangles