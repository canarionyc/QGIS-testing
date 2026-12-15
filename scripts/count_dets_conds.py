import json

p = r"C:\dev\QGIS-testing\data\Santa Cruz de Tenerife\PGO_20150811\fip.json"
with open(p, "r", encoding="utf-8", errors="ignore") as f:
    data = json.load(f)

def count_dets(node):
    count = 1
    hijas = node.get("HIJAS", {}).get("DETERMINACION", [])
    if isinstance(hijas, dict): hijas = [hijas]
    for h in hijas:
        count += count_dets(h)
    return count

dets = data["FIP"]["TRAMITE"]["DETERMINACIONES"]["DETERMINACION"]
if isinstance(dets, dict): dets = [dets]

print("Determination counts per top block:")
for d in dets:
    c = count_dets(d)
    print(f"[{d.get('@codigo')}] {d.get('@nombre')}: {c} determinations")

conds = data["FIP"]["TRAMITE"]["CONDICIONES-URBANISTICAS"]["CONDICION-URBANISTICA"]
print(f"Total CONDICIONES-URBANISTICAS: {len(conds)}")
