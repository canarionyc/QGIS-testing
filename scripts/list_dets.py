import json

p = r"C:\dev\QGIS-testing\data\Santa Cruz de Tenerife\PGO_20150811\fip.json"
with open(p, "r", encoding="utf-8", errors="ignore") as f:
    data = json.load(f)

dets = data["FIP"]["TRAMITE"]["DETERMINACIONES"]["DETERMINACION"]
if isinstance(dets, dict): dets = [dets]

def print_det_tree(node, depth=0):
    code = node.get("@codigo", "")
    name = node.get("@nombre", "")
    label = node.get("@etiqueta", "")
    indent = "  " * depth
    print(f"{indent}[{code}] {name} ({label})")
    hijas = node.get("HIJAS", {}).get("DETERMINACION", [])
    if isinstance(hijas, dict): hijas = [hijas]
    for h in hijas:
        print_det_tree(h, depth+1)

print("Top level determinations:")
for d in dets:
    print(f"Top: {d.get('@codigo')} -> {d.get('@nombre')}")
    hijas = d.get("HIJAS", {}).get("DETERMINACION", [])
    if isinstance(hijas, dict): hijas = [hijas]
    for h in hijas:
        print(f"   Sub: {h.get('@codigo')} -> {h.get('@nombre')}")
