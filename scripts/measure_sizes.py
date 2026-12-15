import json

p = r"C:\dev\QGIS-testing\data\Santa Cruz de Tenerife\PGO_20150811\fip.json"
with open(p, "r", encoding="utf-8", errors="ignore") as f:
    data = json.load(f)

tramite = data["FIP"]["TRAMITE"]
for k in tramite:
    s = json.dumps(tramite[k])
    print(f"Section {k}: {len(s):,} bytes ({len(s)/(1024*1024):.2f} MB)")
