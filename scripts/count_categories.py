import json
from collections import Counter

p = r"C:\dev\QGIS-testing\data\Santa Cruz de Tenerife\PGO_20150811\fip.json"
with open(p, "r", encoding="utf-8", errors="ignore") as f:
    data = json.load(f)

def collect_all_ents(node):
    res = [node]
    hijas = node.get("HIJAS", {}).get("ENTIDAD", [])
    if isinstance(hijas, dict): hijas = [hijas]
    for h in hijas: res.extend(collect_all_ents(h))
    return res

root_ent = data["FIP"]["TRAMITE"]["ENTIDADES"]["ENTIDAD"]
all_ents = collect_all_ents(root_ent)

claves = []
for e in all_ents:
    clave = e.get("@clave", "")
    prefix = "-".join(clave.split("-")[:3])
    claves.append(prefix)

c = Counter(claves)
print("Entity clave categories:")
for k, count in c.most_common():
    print(f"  {k}: {count}")
