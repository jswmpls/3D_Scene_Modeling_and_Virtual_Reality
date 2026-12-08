"""
Экспорт сетки в формат AMF (Additive Manufacturing File Format, XML).

Структура минимально валидного AMF:
    <amf unit="millimeter" version="1.1">
      <object id="1">
        <mesh>
          <vertices><vertex><coordinates><x/><y/><z/></coordinates></vertex>...</vertices>
          <triangles><triangle><v1/><v2/><v3/></triangle>...</triangles>
        </mesh>
      </object>
    </amf>
"""
from pathlib import Path


def write_amf(vertices, triangles, path, unit="millimeter"):
    with Path(path).open("w", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n')
        f.write(f'<amf unit="{unit}" version="1.1">\n')
        f.write('  <object id="1">\n')
        f.write('    <mesh>\n')
        f.write('      <vertices>\n')
        for x, y, z in vertices:
            f.write("        <vertex><coordinates>"
                    f"<x>{x:.6f}</x><y>{y:.6f}</y><z>{z:.6f}</z>"
                    "</coordinates></vertex>\n")
        f.write('      </vertices>\n')
        f.write('      <triangles>\n')
        for v1, v2, v3 in triangles:
            f.write(f"        <triangle><v1>{int(v1)}</v1>"
                    f"<v2>{int(v2)}</v2><v3>{int(v3)}</v3></triangle>\n")
        f.write('      </triangles>\n')
        f.write('    </mesh>\n')
        f.write('  </object>\n')
        f.write('</amf>\n')