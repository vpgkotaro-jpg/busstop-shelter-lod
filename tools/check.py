#!/usr/bin/env python3
"""Validate the data with SHACL and run every query.  usage: check.py repo_dir"""
import glob, os, sys
from rdflib import Graph
from pyshacl import validate
R = sys.argv[1]
g = Graph()
for f in ('data/all.ttl', 'data/dataset.ttl', 'data/snapshots.ttl', 'vocab.ttl'): g.parse(os.path.join(R, f))
ok, _, text = validate(g, shacl_graph=Graph().parse(os.path.join(R, 'shapes.ttl')))
print('SHACL', 'OK' if ok else text)
for f in sorted(glob.glob(os.path.join(R, 'queries', '*.rq'))):
    q = open(f, encoding='utf-8').read()
    rows = list(g.query(q))
    print(os.path.basename(f), len(rows), 'rows'); [print('   ', *[str(c) for c in r]) for r in rows[:7]]
    assert rows

# the main numbers in README.md and index.html, recomputed from the graph
NS = 'PREFIX bsv: <https://vpgkotaro-jpg.github.io/busstop-shelter-lod/vocab.ttl#> '
one = lambda q: int(next(iter(g.query(NS + q)))[0])
UNK = '?s bsv:shelterRecord ?r FILTER(?r IN (bsv:recordMissing, bsv:recordNoStop)) '
got = {
    'platforms': one('SELECT (COUNT(?s) AS ?n) { ?s a bsv:Platform }'),
    'unknown': one('SELECT (COUNT(?s) AS ?n) { ' + UNK + '}'),
    'tag missing': one('SELECT (COUNT(?s) AS ?n) { ?s bsv:shelterRecord bsv:recordMissing }'),
    'not on the map': one('SELECT (COUNT(?s) AS ?n) { ?s bsv:shelterRecord bsv:recordNoStop }'),
    'meshes with unknown': one('SELECT (COUNT(DISTINCT ?m) AS ?n) { ' + UNK + '. ?s bsv:mesh ?m }'),
    'residents 65+ there': one('SELECT (SUM(?p) AS ?n) { { SELECT DISTINCT ?m { ' + UNK + '. ?s bsv:mesh ?m } } ?m bsv:population65plus ?p }'),
    'triples': len(Graph().parse(os.path.join(R, 'data/all.ttl'))),
}
want = {'platforms': 400, 'unknown': 223, 'tag missing': 75, 'not on the map': 148,
        'meshes with unknown': 83, 'residents 65+ there': 37376, 'triples': 9821}
print(got); assert got == want, 'README numbers differ from the data'
# ranks: 1..n without gaps, only 6+ departures a day, highest score first, never where a shelter is recorded
r = sorted((int(a), int(b), int(c), str(d)) for a, b, c, d in g.query(
    NS + 'SELECT ?k ?p ?n ?r { ?s bsv:priorityRank ?k ; bsv:priorityScore ?p ; bsv:departuresPerWeekday ?n ; bsv:shelterRecord ?r }'))
assert [x[0] for x in r] == list(range(1, len(r) + 1)) and all(x[2] >= 6 and not x[3].endswith('recordYes') for x in r)
assert all(a[1] >= b[1] for a, b in zip(r, r[1:]))
print('ranks OK', len(r))
sys.exit(0 if ok else 1)
