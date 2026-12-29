#!/usr/bin/env python3
"""Download the inputs (city timetables and OpenStreetMap bus stops) into a folder.

usage: fetch.py output_dir
The census mesh table (e-Stat T001141, mesh 5339) is not downloaded: put
mesh/tblT001141H5339.txt there by hand. It does not change until the next census release.
"""
import io, json, os, sys, urllib.parse, urllib.request, zipfile
from concurrent.futures import ThreadPoolExecutor
OUT = sys.argv[1]
FEEDS = ['kitakucommunitybus', 'sakurakucommunitybus', 'minumakucommunitybus',
         'minamikucommunitybus', 'iwatsukikucommunitybus', 'nisikucommunitybus']
FEED_URL = 'https://api.gtfs-data.jp/v2/organizations/saitamacity/feeds/%s/files/feed.zip'
QUERY = '[out:json][timeout:90];node["highway"="bus_stop"](35.80,139.52,36.02,139.82);out;'

def get(url, data=None):
    req = urllib.request.Request(url, data=data, headers={'User-Agent': 'busstop-shelter-lod/1.1'})
    with urllib.request.urlopen(req, timeout=100) as r: return r.read()

def feed(f):
    d = os.path.join(OUT, 'gtfs', f); os.makedirs(d, exist_ok=True)
    z = zipfile.ZipFile(io.BytesIO(get(FEED_URL % f)))
    for n in z.namelist():
        if n.endswith('.txt') and '/' not in n: open(os.path.join(d, n), 'wb').write(z.read(n))
    return f
osm = ThreadPoolExecutor(1).submit(get, 'https://overpass-api.de/api/interpreter', urllib.parse.urlencode({'data': QUERY}).encode())
with ThreadPoolExecutor(3) as ex: print(*ex.map(feed, FEEDS))
os.makedirs(os.path.join(OUT, 'osm'), exist_ok=True)
raw = osm.result()
j = json.loads(raw)
if len(j['elements']) < 5000: sys.exit('too few stops, the Overpass answer is probably incomplete')
open(os.path.join(OUT, 'osm', 'stops.json'), 'wb').write(raw)
print('osm', len(j['elements']), 'stops at', j['osm3s']['timestamp_osm_base'])
