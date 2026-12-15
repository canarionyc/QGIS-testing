import json

path = r"C:\dev\QGIS-testing\data\Santa Cruz de Tenerife\PGO_20150811\fip.json"

with open(path, "r", encoding="utf-8", errors="ignore") as f:
    data = json.load(f)

def collect_entities(node, depth=0):
    res = []
    if isinstance(node, dict):
        if "@codigo" in node and "@nombre" in node:
            res.append(node)
        for k, v in node.items():
            if k == "HIJAS":
                res.extend(collect_entities(v, depth+1))
            elif k == "ENTIDAD":
                if isinstance(v, list):
                    for item in v:
                        res.extend(collect_entities(item, depth+1))
                elif isinstance(v, dict):
                    res.extend(collect_entities(v, depth+1))
    elif isinstance(node, list):
        for item in node:
            res.extend(collect_entities(item, depth))
    return res

all_ents = collect_entities(data["FIP"]["TRAMITE"]["ENTIDADES"])
print("Total entities collected recursively:", len(all_ents))

ua_ents = []
for e in all_ents:
    name = e.get("@nombre", "")
    if any(k in name.upper() for k in ["UNIDAD DE ACTUACI", "UA", "AMB", "SECTOR", "POLGONO", "SUNC", "SUSO"]):
        ua_ents.append(e)

print(f"Matching UA/AMB entities: {len(ua_ents)}")
for e in ua_ents[:20]:
    geom = "YES" if "GEOMETRIA" in e else "NO"
    print(f" - {e.get('@codigo')}: {e.get('@nombre')} (geom={geom})")
