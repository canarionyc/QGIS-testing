import json

p = r"C:\dev\QGIS-testing\data\Santa Cruz de Tenerife\PGO_20150811\fip.json"
with open(p, "r", encoding="utf-8", errors="ignore") as f:
    data = json.load(f)

root_ent = data["FIP"]["TRAMITE"]["ENTIDADES"]["ENTIDAD"]
print("Root ent:", root_ent.get("@codigo"), root_ent.get("@nombre"), root_ent.get("@clave"))
hijas = root_ent.get("HIJAS", {}).get("ENTIDAD", [])
if isinstance(hijas, dict):
    hijas = [hijas]
print(f"Children of root ent: {len(hijas)}")
for h in hijas:
    sub = h.get("HIJAS", {}).get("ENTIDAD", [])
    if isinstance(sub, dict):
        sub = [sub]
    print(f" - {h.get('@codigo')}: {h.get('@clave')} | {h.get('@nombre')} (children: {len(sub)})")
