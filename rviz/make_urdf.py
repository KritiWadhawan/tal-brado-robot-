"""Write a clean URDF for RViz. Dimensions, axes and limits come from brabo.xacro in
github.com/sudhirpratapyadav/TAL_BRABO.   Usage: python3 make_urdf.py MESH_DIR OUT_FILE"""
import math
import sys
from pathlib import Path

H = math.pi / 2
D = math.pi / 180
# link, mesh, mesh xyz, mesh rpy, colour
LINKS = [
    ("base_link", "base_link.dae", (0, 0, 0), (0, 0, 0), "0.2 0.2 0.2 1"),
    ("link_1", "Link_01.dae", (0, 0, 0), (0, 0, 0), "0.8 0 0 1"),
    ("link_2", "Link_02.dae", (-0.459797, 0, 0), (0, H, 0), "0.9 0.9 0.9 1"),
    ("link_3", "Link_03.dae", (0.834731, 0, 0), (0, -H, 0), "0.2 0.2 0.2 1"),
    ("link_4", "Link_04.dae", (1.209797, 0, 0), (0, -H, 0), "0.8 0 0 1"),
    ("link_5", "Link_05.dae", (0, 0, -1.209797), (0, 0, 0), "0.2 0.2 0.2 1"),
]
# origin xyz, origin rpy, lower, upper
JOINTS = [
    ((0, 0, 0), (0, 0, 0), -170 * D, 170 * D),
    ((0, 0, 0.459797), (0, -H, 0), -135 * D, 135 * D),
    ((0.374934, 0, 0), (0, math.pi, 0), -135 * D, 135 * D),
    ((-0.375066, 0, 0), (0, 0, 0), -2 * math.pi, 2 * math.pi),
    ((0, 0, 0), (0, -H, 0), -2.617994, 2.612881),
]


def text(values):
    return " ".join(f"{v:.6f}" for v in values)


def build(mesh_dir):
    out = ['<?xml version="1.0"?>', '<robot name="brabo">']
    for name, mesh, xyz, rpy, colour in LINKS:
        uri = (Path(mesh_dir).resolve() / mesh).as_uri()
        out.append(f'''  <link name="{name}"><visual>
    <origin xyz="{text(xyz)}" rpy="{text(rpy)}"/>
    <geometry><mesh filename="{uri}" scale="0.001 0.001 0.001"/></geometry>
    <material name="{name}_colour"><color rgba="{colour}"/></material>
  </visual></link>''')
    for i, (xyz, rpy, low, high) in enumerate(JOINTS, 1):
        parent = "base_link" if i == 1 else f"link_{i - 1}"
        out.append(f'''  <joint name="link_{i}_joint" type="revolute">
    <parent link="{parent}"/><child link="link_{i}"/>
    <origin xyz="{text(xyz)}" rpy="{text(rpy)}"/><axis xyz="0 0 1"/>
    <limit lower="{low:.6f}" upper="{high:.6f}" effort="300" velocity="1"/>
  </joint>''')
    out.append("</robot>\n")
    return "\n".join(out)


if __name__ == "__main__":
    Path(sys.argv[2]).write_text(build(sys.argv[1]))
