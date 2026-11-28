import json, requests

URL = "https://api-shipx-pl.easypack24.net/v1/points"
punkty, strona = [], 1
while True:
    r = requests.get(URL, params={"city": "Wrocław", "per_page": 100, "page": strona})
    d = r.json()
    punkty += d["items"]
    if strona >= d["total_pages"]:
        break
    strona += 1

json.dump(punkty, open("inpost_wroclaw.json", "w", encoding="utf-8"), ensure_ascii=False)
pop = [p for p in punkty if p["name"].startswith("POP-")]
print("wszystkie:", len(punkty), "punkty POP:", len(pop), "paczkomaty:", len(punkty) - len(pop))

import csv
with open("inpost_wroclaw.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["name", "typ", "status", "lon", "lat", "location_type", "location_247", "street", "building", "post_code", "opening_hours"])
    for p in punkty:
        a = p["address_details"]
        w.writerow([p["name"], "punkt" if p["name"].startswith("POP-") else "paczkomat", p["status"],
                    p["location"]["longitude"], p["location"]["latitude"], p["location_type"], p["location_247"],
                    a["street"], a["building_number"], a["post_code"], p["opening_hours"]])