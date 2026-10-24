"""Ищет на Wikimedia Commons фото по запросу и печатает 4 варианта: url, лицензия"""
import json, sys, urllib.request, urllib.parse
q = sys.argv[1]
u = ("https://commons.wikimedia.org/w/api.php?action=query&generator=search&gsrnamespace=6&gsrlimit=12"
     "&prop=imageinfo&iiprop=url|size|extmetadata&iiurlwidth=1280&format=json&gsrsearch=" + urllib.parse.quote(q + " filetype:bitmap"))
import time, urllib.error
for attempt in range(4):        # Wikimedia отвечает 429 на частые запросы — ждём и пробуем снова
    try:
        d = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "mellgen-research/1.0"})))
        break
    except urllib.error.HTTPError as e:
        if e.code != 429 or attempt == 3:
            raise
        time.sleep(10 * (attempt + 1))
n = 0
for p in d.get("query", {}).get("pages", {}).values():
    i = p["imageinfo"][0]
    lic = i.get("extmetadata", {}).get("LicenseShortName", {}).get("value", "")
    if i["width"] < 1000 or not i.get("thumburl", "").split("?")[0].endswith((".jpg", ".jpeg", ".JPG")):
        continue
    print(i["thumburl"].split("?")[0], "|", lic, "|", p["title"][5:60])
    n += 1
    if n == 4: break
