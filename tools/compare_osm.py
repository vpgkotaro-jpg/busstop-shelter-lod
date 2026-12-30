#!/usr/bin/env python3
"""Compare the shelter and bench record of every platform at two OpenStreetMap dates.

usage: compare_osm.py result.csv 2026-10-29T07:44:49Z 2026-12-28T20:36:08Z out.csv changes.csv
Past states come from the Overpass API with the [date:...] setting.
"""
import csv, json, math, sys, urllib.parse, urllib.request
TABLE, T1, T2, OUT, LOG = sys.argv[1:6]
def load(t):
    q = f'[out:json][timeout:150][date:"{t}"];node["highway"="bus_stop"](35.80,139.52,36.02,139.82);out;'
    req = urllib.request.Request('https://overpass-api.de/api/interpreter', urllib.parse.urlencode({'data': q}).encode(),
                                 {'User-Agent': 'busstop-shelter-lod/1.2'})
    with urllib.request.urlopen(req, timeout=170) as r: return {e['id']: e for e in json.load(r)['elements']}
def record(nodes, lat, lon):      # nearest bus stop within 30 m, same rule as analyze.py
    def d(e): return math.hypot((e['lon']-lon)*math.cos(math.radians((lat+e['lat'])/2))*111320, (e['lat']-lat)*110540)
    e = min(nodes.values(), key=d)
    if d(e) > 30: return '', 'OSMに停留所なし', 'OSMに停留所なし'
    return e['id'], e['tags'].get('shelter', '記録なし'), e['tags'].get('bench', '記録なし')
A, B = load(T1), load(T2)
print('added', len(B.keys()-A.keys()), 'removed', len(A.keys()-B.keys()))
with open(LOG, 'w', encoding='utf-8-sig', newline='') as f:     # bus stop nodes that appeared or disappeared in the search box
    w = csv.writer(f); w.writerow(['変化', 'OSMの点', '緯度', '経度', '名前', '屋根'])
    for label, ids, src in (('増えた', B.keys()-A.keys(), B), ('消えた', A.keys()-B.keys(), A)):
        for i in sorted(ids):
            e = src[i]; w.writerow([label, f'https://www.openstreetmap.org/node/{i}', e['lat'], e['lon'], e['tags'].get('name', ''), e['tags'].get('shelter', '記録なし')])
rows = []
for r in csv.DictReader(open(TABLE, encoding='utf-8-sig')):
    p = float(r['lat']), float(r['lon'])
    rows.append([r['ku'], r['stop_id'], r['name'], *record(A, *p), *record(B, *p)])
print('platforms', len(rows), 'changed', sum(r[4:6] != r[7:9] for r in rows))
D = [f'{int(t[5:7])}/{int(t[8:10])}' for t in (T1, T2)]
with open(OUT, 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.writer(f)
    w.writerow(['区', 'stop_id', 'のりば'] + [x for d in D for x in (d+'のOSMの点', d+'の屋根', d+'のベンチ')])
    w.writerows(sorted(rows))
