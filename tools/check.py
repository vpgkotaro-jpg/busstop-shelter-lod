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
sys.exit(0 if ok else 1)
