#!/usr/bin/env python3
"""Count the unknown platforms per ward at each OpenStreetMap date.

usage: snapshot.py output.ttl result.csv osm_stops.json [result.csv osm_stops.json ...]
"""
import csv, json, sys
from collections import Counter
WARD = {'北区': 'C11102', '桜区': 'C11106', '見沼区': 'C11104', '南区': 'C11108', '岩槻区': 'C11110', '西区': 'C11101'}
out, a = sys.argv[1], sys.argv[2:]
with open(out, 'w', encoding='utf-8') as f:
    f.write('''@base <https://vpgkotaro-jpg.github.io/busstop-shelter-lod/data/snapshots.ttl> .
@prefix bsv: <https://vpgkotaro-jpg.github.io/busstop-shelter-lod/vocab.ttl#> .
@prefix prov: <http://www.w3.org/ns/prov#> .
@prefix sac: <http://data.e-stat.go.jp/lod/sac/> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
''')
    for table, osm in zip(a[::2], a[1::2]):
        at = json.load(open(osm))['osm3s']['timestamp_osm_base']
        rows = list(csv.DictReader(open(table, encoding='utf-8-sig')))
        n = Counter(r['ku'] for r in rows); u = Counter(r['ku'] for r in rows if r['shelter'] not in ('yes', 'no'))
        for k, c in WARD.items():
            f.write(f'\n<#{at[:10]}-{c}> a bsv:WardSnapshot ; bsv:ward sac:{c} ; prov:atTime "{at}"^^xsd:dateTime ;\n'
                    f'  bsv:platformCount {n[k]} ; bsv:unknownCount {u[k]} .\n')
        print(at, len(rows), 'platforms', sum(u.values()), 'unknown')
