"""
Конвертация карты глубины .dat в .amf (вариант 9) и, опционально, в .obj.

Примеры:
    python main.py -i DepthMap_Test.dat -o test.amf --obj test.obj --view
    python main.py -i variant9.dat -o variant9.amf --obj variant9.obj
"""
import argparse

from depth_reader import read_depth_map
from mesh_builder import build_mesh
from amf_writer import write_amf
from obj_writer import write_obj


def main():
    p = argparse.ArgumentParser()
    p.add_argument("-i", "--input", required=True, help="входной .dat")
    p.add_argument("-o", "--output", required=True, help="выходной .amf")
    p.add_argument("--obj", default=None, help="дополнительно сохранить .obj")
    p.add_argument("--scale-x", type=float, default=1.0)
    p.add_argument("--scale-y", type=float, default=1.0)
    p.add_argument("--scale-z", type=float, default=1.0)
    p.add_argument("--view", action="store_true", help="показать 3D-просмотр")
    args = p.parse_args()

    print(f"[1/3] Чтение {args.input} ...")
    height, width, data = read_depth_map(args.input)
    print(f"     {width} x {height}")

    print("[2/3] Построение сетки ...")
    vertices, triangles = build_mesh(
        data,
        scale_x=args.scale_x,
        scale_y=args.scale_y,
        scale_z=args.scale_z,
    )
    print(f"     вершин: {len(vertices)}, треугольников: {len(triangles)}")

    print("[3/3] Экспорт ...")
    write_amf(vertices, triangles, args.output)
    print(f"     AMF: {args.output}")
    if args.obj:
        write_obj(vertices, triangles, args.obj)
        print(f"     OBJ: {args.obj}")

    if args.view:
        from viewer import Viewer
        print("Запуск просмотра (ESC — выход, W — каркас) ...")
        Viewer(vertices, triangles, title=args.input).run()


if __name__ == "__main__":
    main()