#!/usr/bin/env python3
"""Turn the bus stop table into Linked Data.

usage: build_lod.py result.csv osm_stops.json output_dir
needs: rdflib
"""
import csv, json, math, os, sys
from collections import defaultdict
from rdflib import Graph, Literal, Namespace, URIRef, RDF, RDFS, OWL, XSD, SKOS, DCTERMS

SRC, OSM, OUT = sys.argv[1:4]
BASE = 'https://vpgkotaro-jpg.github.io/busstop-shelter-lod/'
V = Namespace(BASE + 'vocab.ttl#')
GTFS = Namespace('http://vocab.gtfs.org/terms#')
GEO = Namespace('http://www.w3.org/2003/01/geo/wgs84_pos#')
SCHEMA = Namespace('https://schema.org/')
PROV = Namespace('http://www.w3.org/ns/prov#')
DCAT = Namespace('http://www.w3.org/ns/dcat#')
SAC = Namespace('http://data.e-stat.go.jp/lod/sac/')
WD = Namespace('http://www.wikidata.org/entity/')
OSMN = Namespace('https://www.openstreetmap.org/node/')
# ward: (file, e-Stat standard area code, Wikidata item)
WARD = {'北区': ('kita', 'C11102', 'Q542542'), '桜区': ('sakura', 'C11106', 'Q1062270'),
        '見沼区': ('minuma', 'C11104', 'Q1154570'), '南区': ('minami', 'C11108', 'Q1029251'),
        '岩槻区': ('iwatsuki', 'C11110', 'Q1184508'), '西区': ('nishi', 'C11101', 'Q1075040')}
RECORD = {'yes': V.recordYes, 'no': V.recordNo, '記録なし': V.recordMissing, 'OSMに停留所なし': V.recordNoStop}

def new():
    g = Graph()
    for p, n in dict(bsv=V, gtfs=GTFS, pos=GEO, schema=SCHEMA, dcterms=DCTERMS, skos=SKOS, prov=PROV, dcat=DCAT,
                     sac=SAC, wd=WD, osmn=OSMN, owl=OWL).items():
        g.bind(p, n, override=True)
    return g

rows = list(csv.DictReader(open(SRC, encoding='utf-8-sig')))
osm = [e for e in json.load(open(OSM))['elements'] if e['tags'].get('highway') == 'bus_stop']
def dist(a, b, c, d):
    x = (d-b)*math.cos(math.radians((a+c)/2))*111320; y = (c-a)*110540
    return math.hypot(x, y)
grid = defaultdict(list)
for e in osm: grid[(round(e['lat'], 2), round(e['lon'], 2))].append(e)
def nearest(lat, lon):
    best = None
    for i in (-0.01, 0, 0.01):
        for j in (-0.01, 0, 0.01):
            for e in grid.get((round(lat+i, 2), round(lon+j, 2)), []):
                d = dist(lat, lon, e['lat'], e['lon'])
                if best is None or d < best[0]: best = (d, e)
    return best

dec = lambda s: Literal(s, datatype=XSD.decimal)
num = lambda s: Literal(int(float(s)), datatype=XSD.integer)
allg, meshes, rank, view = new(), new(), 0, []
graphs = {k: new() for k in WARD}
for r in rows:                       # rows are sorted by priority, highest first
    f, sac, wd = WARD[r['ku']]
    g = graphs[r['ku']]
    s = URIRef(f"{BASE}data/{f}.ttl#s{r['stop_id']}")
    m = URIRef(f"{BASE}data/mesh.ttl#m{r['mesh']}")
    lat, lon = float(r['lat']), float(r['lon'])
    g += [(s, RDF.type, GTFS.Stop), (s, RDF.type, V.Platform), (s, RDF.type, SCHEMA.BusStop),
          (s, RDFS.label, Literal(r['name'], lang='ja')), (s, DCTERMS.identifier, Literal(r['stop_id'])),
          (s, GEO.lat, dec(r['lat'])), (s, GEO.long, dec(r['lon'])),
          (s, V.ward, SAC[sac]), (s, V.mesh, m), (s, DCTERMS.source, URIRef(BASE + 'data/dataset.ttl#gtfs-' + f)),
          (s, V.departuresPerWeekday, num(r['n_day'])), (s, V.departuresDaytime, num(r['n_win'])),
          (s, V.shelterRecord, RECORD[r['shelter']]), (s, V.benchRecord, RECORD[r['bench']])]
    if r['wait']: g += [(s, V.meanWaitDaytime, dec(r['wait'])), (s, V.longestGapDaytime, num(r['max_gap']))]
    osm_id = None
    if r['osm_m']:
        d, e = nearest(lat, lon)
        assert round(d) == int(r['osm_m']), (r, d)
        osm_id = e['id']
        g += [(s, V.matchedNode, OSMN[str(osm_id)]), (s, V.matchDistance, num(r['osm_m']))]
    if int(r['score']) > 0:
        rank += 1
        g += [(s, V.priorityScore, num(r['score'])), (s, V.priorityRank, Literal(rank, datatype=XSD.integer))]
    meshes += [(m, RDF.type, V.MeshCell), (m, DCTERMS.identifier, Literal(r['mesh'])),
               (m, V.population, num(r['pop'])), (m, V.population65plus, num(r['p65']))]
    view.append({'uri': str(s), 'ward': r['ku'], 'name': r['name'], 'lat': lat, 'lon': lon, 'perDay': int(r['n_day']),
                 'wait': float(r['wait']) if r['wait'] else None, 'gap': float(r['max_gap']) if r['max_gap'] else None,
                 'shelter': RECORD[r['shelter']].split('#')[1], 'bench': RECORD[r['bench']].split('#')[1],
                 'p65': int(r['p65']), 'score': int(r['score']), 'osm': osm_id})
for ku, g in graphs.items():
    g.serialize(os.path.join(OUT, WARD[ku][0] + '.ttl'), format='turtle', encoding='utf-8'); allg += g
meshes.serialize(os.path.join(OUT, 'mesh.ttl'), format='turtle', encoding='utf-8'); allg += meshes
wards = new()
for ku, (f, sac, wd) in WARD.items():
    wards += [(SAC[sac], RDFS.label, Literal('さいたま市' + ku, lang='ja')), (SAC[sac], SKOS.exactMatch, WD[wd])]
wards.serialize(os.path.join(OUT, 'wards.ttl'), format='turtle', encoding='utf-8'); allg += wards
allg.serialize(os.path.join(OUT, 'all.ttl'), format='turtle', encoding='utf-8')
json.dump(view, open(os.path.join(OUT, 'stops.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print('platforms', len(rows), 'triples', len(allg), 'ranked', rank, 'matched', sum(1 for v in view if v['osm']))
