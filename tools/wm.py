"""Ищет на Wikimedia Commons фото по запросу и печатает 4 варианта: url, лицензия"""
import json, sys, urllib.request, urllib.parse
q = sys.argv[1]
u = ("https://commons.wikimedia.org/w/api.php?action=query&generator=search&gsrnamespace=6&gsrlimit=12"
     "&prop=imageinfo&iiprop=url|size|extmetadata&iiurlwidth=1280&format=json&gsrsearch=" + urllib.parse.quote(q + " filetype:bitmap"))
d = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "memes-research/1.0"})))
n = 0
for p in d.get("query", {}).get("pages", {}).values():
    i = p["imageinfo"][0]
    lic = i.get("extmetadata", {}).get("LicenseShortName", {}).get("value", "")
    if i["width"] < 1000 or not i.get("thumburl", "").split("?")[0].endswith((".jpg", ".jpeg", ".JPG")):
        continue
    print(i["thumburl"].split("?")[0], "|", lic, "|", p["title"][5:60])
    n += 1
    if n == 4: break
