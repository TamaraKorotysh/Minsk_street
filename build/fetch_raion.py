# Границы девяти районов Минска (OSM, boundary=administrative, admin_level=9) — для района каждой улицы по карте.
# Запуск: cd build/raw && python3 ../fetch_raion.py   → raion.json (производная база данных OSM, ODbL)
import urllib.request,urllib.parse
Q='[out:json][timeout:180];rel(59195);map_to_area->.m;rel(area.m)["boundary"="administrative"]["admin_level"="9"];out geom;'
req=urllib.request.Request('https://overpass-api.de/api/interpreter',data=urllib.parse.urlencode({'data':Q}).encode(),headers={'User-Agent':'minsk-streets-build/1.0'})
open('raion.json','wb').write(urllib.request.urlopen(req,timeout=240).read())
print('raion.json сохранён')
