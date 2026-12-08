"""
Чтение карты глубины из файла .dat.

Формат файла:
    double Height
    double Width
    double data[Height][Width]   (построчно)

Нулевые значения считаются "пустыми" пикселями.
"""
import struct
from pathlib import Path

import numpy as np


def read_depth_map(path):
    raw = Path(path).read_bytes()

    # Первые 16 байт — Height и Width, оба записаны как double
    height, width = struct.unpack_from("<dd", raw, 0)
    height = int(height)
    width = int(width)

    # Проверка, что размер файла соответствует заголовку
    expected = 16 + height * width * 8
    if len(raw) != expected:
        raise ValueError(
            f"Размер файла {len(raw)} не совпадает с ожидаемым {expected} "
            f"(Height={height}, Width={width})"
        )

    data = np.frombuffer(raw, dtype="<f8", count=height * width, offset=16)
    data = data.reshape((height, width))
    return height, width, data