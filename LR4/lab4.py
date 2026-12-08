import sys
import json
import struct
import math

# Векторная математика 
def normalize(v):
    l = math.sqrt(sum(x * x for x in v))
    if l == 0.0:
        return (0.0, 0.0, 0.0)
    return tuple(x / l for x in v)

def dot(a, b):
    return sum(x * y for x, y in zip(a, b))

def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1],
            a[2] * b[0] - a[0] * b[2],
            a[0] * b[1] - a[1] * b[0])

def sub(a, b):
    return tuple(x - y for x, y in zip(a, b))

def look_at(eye, target, up):
    f = normalize(sub(target, eye))
    s = normalize(cross(f, up))
    u = cross(s, f)
    M = [
        [s[0], s[1], s[2], -dot(s, eye)],
        [u[0], u[1], u[2], -dot(u, eye)],
        [-f[0], -f[1], -f[2], dot(f, eye)],
        [0.0, 0.0, 0.0, 1.0]
    ]
    return M

# Чтение карты глубины
def read_depth_map(filename):
    with open(filename, 'rb') as f:
        data = f.read()
    # Пробуем прочитать Height, Width как int32
    height, width = struct.unpack_from('<ii', data, 0)
    if 0 < width < 10000 and 0 < height < 10000:
        offset = 8
    else:
        # Если не получилось — пробуем как double
        height_d, width_d = struct.unpack_from('<dd', data, 0)
        height, width = int(height_d), int(width_d)
        offset = 16
    count = width * height
    depths = struct.unpack_from('<' + 'd' * count, data, offset)
    return width, height, depths

# Построение сетки
def build_mesh(depth, width, height, xy_scale=1.0, depth_scale=1.0):
    vertices = []
    index_map = {}
    for j in range(height):
        for i in range(width):
            d = depth[j * width + i]
            if abs(d) < 1e-12:          # нулевая глубина — нет объекта
                continue
            x = i * xy_scale
            y = -j * xy_scale           # инвертируем Y, чтобы ось Y шла вверх
            z = d * depth_scale
            index_map[(i, j)] = len(vertices)
            vertices.append((x, y, z))

    triangles = []
    for j in range(height - 1):
        for i in range(width - 1):
            idx00 = index_map.get((i, j))
            idx10 = index_map.get((i + 1, j))
            idx01 = index_map.get((i, j + 1))
            idx11 = index_map.get((i + 1, j + 1))

            # Треугольник 1: (i,j), (i,j+1), (i+1,j)
            if idx00 is not None and idx01 is not None and idx10 is not None:
                triangles.append((idx00, idx01, idx10))
            # Треугольник 2: (i+1,j), (i,j+1), (i+1,j+1)
            if idx10 is not None and idx01 is not None and idx11 is not None:
                triangles.append((idx10, idx01, idx11))

    # Нормали
    vertex_normals = [[0.0, 0.0, 0.0] for _ in vertices]
    face_normals = []
    for tri in triangles:
        v0 = vertices[tri[0]]
        v1 = vertices[tri[1]]
        v2 = vertices[tri[2]]
        e1 = (v1[0] - v0[0], v1[1] - v0[1], v1[2] - v0[2])
        e2 = (v2[0] - v0[0], v2[1] - v0[1], v2[2] - v0[2])
        n = cross(e1, e2)
        length = math.sqrt(n[0] ** 2 + n[1] ** 2 + n[2] ** 2)
        if length > 0.0:
            n = (n[0] / length, n[1] / length, n[2] / length)
        else:
            n = (0.0, 0.0, 1.0)
        face_normals.append(n)
        for idx in tri:
            vertex_normals[idx][0] += n[0]
            vertex_normals[idx][1] += n[1]
            vertex_normals[idx][2] += n[2]

    for i in range(len(vertex_normals)):
        n = vertex_normals[i]
        length = math.sqrt(n[0] ** 2 + n[1] ** 2 + n[2] ** 2)
        if length > 0.0:
            vertex_normals[i] = [n[0] / length, n[1] / length, n[2] / length]
        else:
            vertex_normals[i] = [0.0, 0.0, 1.0]

    return vertices, vertex_normals, triangles, face_normals

# Модели освещения
def shade(model, P, N, C, L, params):
    V = normalize(sub(C, P))
    if dot(N, V) < 0.0:
        N = (-N[0], -N[1], -N[2])    # двусторонняя поверхность

    NdotL = max(0.0, dot(N, L))
    NdotV = max(0.0, dot(N, V))

    ambient = params.get('ambient', 0.1)
    diffuse_coef = params.get('diffuse', 0.8)
    specular_coef = params.get('specular', 0.5)
    light_color = params.get('light_color', [1.0, 1.0, 1.0])
    light_intensity = params.get('light_intensity', 1.0)
    obj_color = params.get('object_color', [0.8, 0.8, 0.8])

    if model == 'lambert':
        diff = NdotL
        color = [obj_color[i] * (ambient + diff * light_intensity * light_color[i])
                 for i in range(3)]
    elif model == 'phong':
        R = [2.0 * NdotL * N[i] - L[i] for i in range(3)]
        RdotV = max(0.0, dot(R, V))
        shininess = params.get('shininess', 32.0)
        diff = NdotL
        spec = specular_coef * (RdotV ** shininess)
        color = [
            obj_color[i] * (ambient + diff * diffuse_coef * light_intensity * light_color[i])
            + spec * light_intensity * light_color[i]
            for i in range(3)
        ]
    elif model == 'torrance':
        diff = NdotL
        base = [obj_color[i] * (ambient + diff * diffuse_coef * light_intensity * light_color[i])
                for i in range(3)]
        if NdotL > 0.0 and NdotV > 0.0:
            H = normalize([L[i] + V[i] for i in range(3)])
            NdotH = max(0.0, dot(N, H))
            VdotH = max(0.0, dot(V, H))
            m = params.get('roughness', 0.2)
            F0 = params.get('F0', 0.04)
            if NdotH > 0.0 and VdotH > 0.0:
                alpha = math.acos(min(1.0, NdotH))
                tan_alpha = math.tan(alpha)
                cos_alpha = math.cos(alpha)
                if cos_alpha > 0.0:
                    D = math.exp(-(tan_alpha ** 2) / (m ** 2)) / \
                        (math.pi * m ** 2 * cos_alpha ** 4)
                else:
                    D = 0.0
                G = min(1.0,
                        2.0 * NdotH * NdotV / VdotH,
                        2.0 * NdotH * NdotL / VdotH)
                F = F0 + (1.0 - F0) * (1.0 - VdotH) ** 5
                spec = (F * D * G) / (4.0 * NdotV * NdotL) * light_intensity
                for i in range(3):
                    base[i] += spec * light_color[i]
        color = base
    else:
        color = [1.0, 0.0, 1.0]         # ошибка — ярко-розовый

    return [max(0.0, min(1.0, c)) for c in color]

# Запись BMP
def write_bmp(filename, width, height, pixels):
    row_padded = (width * 3 + 3) & (~3)
    image_size = row_padded * height
    file_size = 54 + image_size
    with open(filename, 'wb') as f:
        f.write(b'BM')
        f.write(struct.pack('<I', file_size))
        f.write(struct.pack('<HH', 0, 0))
        f.write(struct.pack('<I', 54))
        f.write(struct.pack('<I', 40))
        f.write(struct.pack('<i', width))
        f.write(struct.pack('<i', -height))  # отрицательная высота — top-down
        f.write(struct.pack('<H', 1))
        f.write(struct.pack('<H', 24))
        f.write(struct.pack('<I', 0))
        f.write(struct.pack('<I', image_size))
        f.write(struct.pack('<i', 2835))
        f.write(struct.pack('<i', 2835))
        f.write(struct.pack('<I', 0))
        f.write(struct.pack('<I', 0))
        for y in range(height):
            row = bytearray()
            for x in range(width):
                r, g, b = pixels[y][x]
                row.append(b)
                row.append(g)
                row.append(r)
            row.extend(b'\x00' * (row_padded - len(row)))
            f.write(row)

# Экспорт сетки 
def export_obj(filename, vertices, normals, triangles):
    with open(filename, 'w') as f:
        for v in vertices:
            f.write(f"v {v[0]} {v[1]} {v[2]}\n")
        for n in normals:
            f.write(f"vn {n[0]} {n[1]} {n[2]}\n")
        for tri in triangles:
            f.write(f"f {tri[0]+1}//{tri[0]+1} {tri[1]+1}//{tri[1]+1} {tri[2]+1}//{tri[2]+1}\n")

def export_stl(filename, vertices, triangles, face_normals):
    with open(filename, 'w') as f:
        f.write("solid mesh\n")
        for i, tri in enumerate(triangles):
            n = face_normals[i]
            f.write(f"  facet normal {n[0]} {n[1]} {n[2]}\n")
            f.write("    outer loop\n")
            for idx in tri:
                v = vertices[idx]
                f.write(f"      vertex {v[0]} {v[1]} {v[2]}\n")
            f.write("    endloop\n")
            f.write("  endfacet\n")
        f.write("endsolid mesh\n")

def export_ply(filename, vertices, normals, triangles):
    with open(filename, 'w') as f:
        f.write("ply\n")
        f.write("format ascii 1.0\n")
        f.write(f"element vertex {len(vertices)}\n")
        f.write("property float x\n")
        f.write("property float y\n")
        f.write("property float z\n")
        f.write("property float nx\n")
        f.write("property float ny\n")
        f.write("property float nz\n")
        f.write(f"element face {len(triangles)}\n")
        f.write("property list uchar int vertex_indices\n")
        f.write("end_header\n")
        for v, n in zip(vertices, normals):
            f.write(f"{v[0]} {v[1]} {v[2]} {n[0]} {n[1]} {n[2]}\n")
        for tri in triangles:
            f.write(f"3 {tri[0]} {tri[1]} {tri[2]}\n")

# Главная функция
def main():
    if len(sys.argv) < 2:
        print("Usage: python lab4.py config.json")
        return

    with open(sys.argv[1], 'r', encoding='utf-8') as f:
        config = json.load(f)

    # 1. Чтение карты глубины
    input_file = config['input']['file_name']
    width, height, depth = read_depth_map(input_file)

    xy_scale = config['input'].get('xy_scale', 1.0)
    depth_scale = config['input'].get('depth_scale', 1.0)

    vertices, vertex_normals, triangles, face_normals = build_mesh(
        depth, width, height, xy_scale, depth_scale
    )

    # 2. Экспорт сетки
    mesh_file = config['output']['mesh_file']
    mesh_format = config['output']['mesh_format'].lower()

    if mesh_format == 'obj':
        export_obj(mesh_file, vertices, vertex_normals, triangles)
    elif mesh_format == 'stl':
        export_stl(mesh_file, vertices, triangles, face_normals)
    elif mesh_format == 'ply':
        export_ply(mesh_file, vertices, vertex_normals, triangles)
    else:
        print(f"Unsupported mesh format: {mesh_format}")
        return

    # 3. Рендеринг изображения
    img_width = config['output']['image_width']
    img_height = config['output']['image_height']

    # Камера
    cam_cfg = config['camera']
    minx = min(v[0] for v in vertices)
    maxx = max(v[0] for v in vertices)
    miny = min(v[1] for v in vertices)
    maxy = max(v[1] for v in vertices)
    minz = min(v[2] for v in vertices)
    maxz = max(v[2] for v in vertices)
    center = ((minx + maxx) / 2.0, (miny + maxy) / 2.0, (minz + maxz) / 2.0)

    if cam_cfg.get('position') is None or cam_cfg.get('position') == 'auto':
        dist = max(maxx - minx, maxy - miny, maxz - minz) * 2.0 + 10.0
        eye = (center[0], center[1], maxz + dist)
    else:
        eye = tuple(cam_cfg['position'])

    if cam_cfg.get('target') is None or cam_cfg.get('target') == 'auto':
        target = center
    else:
        target = tuple(cam_cfg['target'])

    up = tuple(cam_cfg.get('up', [0.0, 1.0, 0.0]))
    fov = cam_cfg.get('fov', 60.0)
    near = cam_cfg.get('near', 0.1)
    far = cam_cfg.get('far', 10000.0)

    view = look_at(eye, target, up)

    # Перевод вершин в пространство камеры
    cam_verts = []
    for v in vertices:
        p = [v[0], v[1], v[2], 1.0]
        cp = [sum(view[r][c] * p[c] for c in range(4)) for r in range(4)]
        cam_verts.append((cp[0], cp[1], cp[2]))

    aspect = img_width / img_height
    f = 1.0 / math.tan(math.radians(fov) / 2.0)

    screen_verts = []
    for cp in cam_verts:
        cam_x, cam_y, cam_z = cp[0], cp[1], cp[2]
        if -cam_z < near:
            screen_verts.append(None)
            continue
        x_ndc = (f / aspect) * cam_x / (-cam_z)
        y_ndc = f * cam_y / (-cam_z)
        sx = (x_ndc + 1.0) * 0.5 * img_width
        sy = (1.0 - y_ndc) * 0.5 * img_height
        depth_val = -cam_z
        screen_verts.append((sx, sy, depth_val))

    # Z-буфер и буфер пикселей
    zbuffer = [[float('inf')] * img_width for _ in range(img_height)]
    pixels = [[(0, 0, 0)] * img_width for _ in range(img_height)]

    # Параметры освещения
    model = config['reflection_model']['name'].lower()
    params = config['reflection_model']
    L = normalize(config['light']['direction'])

    # Растеризация треугольников
    for tri in triangles:
        sv0 = screen_verts[tri[0]]
        sv1 = screen_verts[tri[1]]
        sv2 = screen_verts[tri[2]]
        if sv0 is None or sv1 is None or sv2 is None:
            continue

        x0, y0, d0 = sv0
        x1, y1, d1 = sv1
        x2, y2, d2 = sv2

        min_x = max(0, int(math.floor(min(x0, x1, x2))))
        max_x = min(img_width - 1, int(math.ceil(max(x0, x1, x2))))
        min_y = max(0, int(math.floor(min(y0, y1, y2))))
        max_y = min(img_height - 1, int(math.ceil(max(y0, y1, y2))))
        if min_x > max_x or min_y > max_y:
            continue

        denom = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if abs(denom) < 1e-6:
            continue

        w0 = vertices[tri[0]]
        w1 = vertices[tri[1]]
        w2 = vertices[tri[2]]
        n0 = vertex_normals[tri[0]]
        n1 = vertex_normals[tri[1]]
        n2 = vertex_normals[tri[2]]

        for py in range(min_y, max_y + 1):
            for px in range(min_x, max_x + 1):
                alpha = ((y1 - y2) * (px - x2) + (x2 - x1) * (py - y2)) / denom
                beta = ((y2 - y0) * (px - x2) + (x0 - x2) * (py - y2)) / denom
                gamma = 1.0 - alpha - beta
                if alpha < 0.0 or beta < 0.0 or gamma < 0.0:
                    continue

                d = alpha * d0 + beta * d1 + gamma * d2
                if d >= zbuffer[py][px]:
                    continue
                zbuffer[py][px] = d

                # Интерполяция мировых координат
                wx = alpha * w0[0] + beta * w1[0] + gamma * w2[0]
                wy = alpha * w0[1] + beta * w1[1] + gamma * w2[1]
                wz = alpha * w0[2] + beta * w1[2] + gamma * w2[2]

                # Интерполяция нормали
                nx = alpha * n0[0] + beta * n1[0] + gamma * n2[0]
                ny = alpha * n0[1] + beta * n1[1] + gamma * n2[1]
                nz = alpha * n0[2] + beta * n1[2] + gamma * n2[2]
                nlen = math.sqrt(nx * nx + ny * ny + nz * nz)
                if nlen > 0.0:
                    nx /= nlen
                    ny /= nlen
                    nz /= nlen
                else:
                    nx, ny, nz = 0.0, 0.0, 1.0

                color = shade(model, (wx, wy, wz), (nx, ny, nz), eye, L, params)
                r = int(color[0] * 255)
                g = int(color[1] * 255)
                b = int(color[2] * 255)
                pixels[py][px] = (r, g, b)

    write_bmp(config['output']['image_file'], img_width, img_height, pixels)
    print("Done.")

if __name__ == '__main__':
    main()