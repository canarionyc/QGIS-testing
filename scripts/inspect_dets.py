import json

path = r"C:\dev\QGIS-testing\data\Santa Cruz de Tenerife\PGO_20150811\fip.json"

with open(path, "r", encoding="utf-8", errors="ignore") as f:
    data = json.load(f)

dets = data["FIP"]["TRAMITE"]["DETERMINACIONES"]["DETERMINACION"]
if isinstance(dets, dict):
    dets = [dets]

print(f"Top-level DETERMINACION items: {len(dets)}")
for d in dets:
    name = d.get("@nombre", "")
    code = d.get("@codigo", "")
    print(f"Top Det: {code} -> {name}")
    # inspect child branches
    hijas = d.get("HIJAS", {}).get("DETERMINACION", [])
    if isinstance(hijas, dict):
        hijas = [hijas]
    for h in hijas:
        h_name = h.get("@nombre", "")
        h_code = h.get("@codigo", "")
        print(f"   Sub Det: {h_code} -> {h_name}")
        sub_hijas = h.get("HIJAS", {}).get("DETERMINACION", [])
        if isinstance(sub_hijas, dict):
            sub_hijas = [sub_hijas]
        for sh in sub_hijas[:5]:
            sh_name = sh.get("@nombre", "")
            sh_code = sh.get("@codigo", "")
            print(f"      L3 Det: {sh_code} -> {sh_name}")
