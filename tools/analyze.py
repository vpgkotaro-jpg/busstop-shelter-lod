"""Compute waiting times and match each platform to OpenStreetMap.

usage: analyze.py source_dir result.csv [start_hour end_hour radius_m]
source_dir: gtfs/ and osm/stops.json from fetch.py, and mesh/tblT001141H5339.txt from e-Stat
census columns: T001141001 = total population, T001141019 = population aged 65 and over
"""
import csv, json, math, sys, os, statistics
from collections import defaultdict
base = sys.argv[1]; out = sys.argv[2]
G = os.path.join(base, 'gtfs')
FEEDS = {'kitakucommunitybus':'北区','sakurakucommunitybus':'桜区','minumakucommunitybus':'見沼区',
         'minamikucommunitybus':'南区','iwatsukikucommunitybus':'岩槻区','nisikucommunitybus':'西区'}
DAY = '20261111'  # 水曜（平日）
W0, W1 = 9*60, 16*60  # 日中 9:00-16:00
R = 30  # OSM照合の半径(m)
if len(sys.argv) > 3:  # 感度確認用：開始時 終了時 半径m
    W0, W1, R = int(sys.argv[3])*60, int(sys.argv[4])*60, int(sys.argv[5])

def rd(p):
    with open(p, encoding='utf-8-sig') as f: return list(csv.DictReader(f))
def tmin(s):
    h, m, *_ = s.split(':'); return int(h)*60+int(m)

def active(feed):
    on = set()
    for r in rd(os.path.join(G, feed, 'calendar.txt')):
        if r['start_date'] <= DAY <= r['end_date'] and r['wednesday'] == '1': on.add(r['service_id'])
    p = os.path.join(G, feed, 'calendar_dates.txt')
    if os.path.exists(p):
        for r in rd(p):
            if r['date'] == DAY:
                (on.add if r['exception_type'] == '1' else on.discard)(r['service_id'])
    return on

stops = []
for feed, ku in FEEDS.items():
    on = active(feed)
    trips = {t['trip_id'] for t in rd(os.path.join(G, feed, 'trips.txt')) if t['service_id'] in on}
    deps = defaultdict(list)
    for r in rd(os.path.join(G, feed, 'stop_times.txt')):
        if r['trip_id'] in trips and r.get('pickup_type', '0') != '1':
            deps[r['stop_id']].append(tmin(r['departure_time']))
    for s in rd(os.path.join(G, feed, 'stops.txt')):
        if s.get('location_type', '0') not in ('', '0'): continue
        d = sorted(deps.get(s['stop_id'], []))
        win = [x for x in d if W0 <= x <= W1]
        # 日中の待ち時間：ランダムに来た人の平均待ち = Σh²/(2Σh)。窓の両端も区間に含める
        pts = [W0] + win + [W1]
        hs = [b-a for a, b in zip(pts, pts[1:]) if b > a]
        wait = sum(h*h for h in hs)/(2*sum(hs)) if hs else None
        stops.append(dict(ku=ku, stop_id=s['stop_id'], name=s['stop_name'], lat=float(s['stop_lat']), lon=float(s['stop_lon']),
                          n_day=len(d), n_win=len(win), max_gap=max(hs) if hs else None, wait=wait))

# OSM 照合（30m以内の最寄り bus_stop）
osm = [e for e in json.load(open(os.path.join(base, 'osm', 'stops.json')))['elements'] if e['tags'].get('highway') == 'bus_stop']
def dist(a, b, c, d):
    x = (d-b)*math.cos(math.radians((a+c)/2))*111320; y = (c-a)*110540; return math.hypot(x, y)
grid = defaultdict(list)
for e in osm: grid[(round(e['lat'], 2), round(e['lon'], 2))].append(e)
for s in stops:
    best = None
    for dl in (-0.01, 0, 0.01):
        for dn in (-0.01, 0, 0.01):
            for e in grid.get((round(s['lat']+dl, 2), round(s['lon']+dn, 2)), []):
                dd = dist(s['lat'], s['lon'], e['lat'], e['lon'])
                if best is None or dd < best[0]: best = (dd, e)
    if best and best[0] <= R:
        s['osm_m'] = round(best[0]); s['shelter'] = best[1]['tags'].get('shelter', '記録なし'); s['bench'] = best[1]['tags'].get('bench', '記録なし')
    else:
        s['osm_m'] = None; s['shelter'] = s['bench'] = 'OSMに停留所なし'

# 500mメッシュの65歳以上人口（2020年国勢調査、停留所を含むメッシュ）
def mesh500(lat, lon):
    p = lat*1.5; a = int(p); u = lon-100; b = int(u)
    c = int((p-a)*8); d = int((u-b)*8)
    e = int(((p-a)*8-c)*10); f = int(((u-b)*8-d)*10)
    g = ((p-a)*8-c)*10-e; h = ((u-b)*8-d)*10-f
    q = 1 + (1 if h >= 0.5 else 0) + (2 if g >= 0.5 else 0)
    return f'{a:02d}{b:02d}{c}{d}{e}{f}{q}'
pop = {}
with open(os.path.join(base, 'mesh', 'tblT001141H5339.txt'), encoding='cp932') as f:
    r = csv.reader(f); hdr = next(r); next(r)
    i65 = hdr.index('T001141019'); itot = hdr.index('T001141001')
    for row in r:
        v = row[i65]; pop[row[0]] = (int(row[itot]) if row[itot].isdigit() else 0, int(v) if v.isdigit() else 0)
for s in stops:
    s['mesh'] = mesh500(s['lat'], s['lon']); s['pop'], s['p65'] = pop.get(s['mesh'], (0, 0))
    s['score'] = round(s['wait']*s['p65']) if s['wait'] and s['shelter'] != 'yes' else 0

with open(out, 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(stops[0].keys())); w.writeheader()
    for s in sorted(stops, key=lambda s: -s['score']):
        s2 = dict(s); s2['wait'] = round(s['wait'], 1) if s['wait'] else ''; w.writerow(s2)

# 集計
print('停留所(のりば)数', len(stops), {k: sum(1 for s in stops if s['ku']==k) for k in FEEDS.values()})
from collections import Counter
print('shelter', Counter(s['shelter'] for s in stops)); print('bench', Counter(s['bench'] for s in stops))
ws = [s['wait'] for s in stops if s['wait']]
print('日中平均待ち 中央値 %.1f 分 / 最大 %.1f 分 / 30分以上 %d / 60分以上 %d' % (statistics.median(ws), max(ws), sum(w>=30 for w in ws), sum(w>=60 for w in ws)))
print('日中0本', sum(1 for s in stops if s['n_win']==0), '1日の便数中央値', statistics.median([s['n_day'] for s in stops]))
for k in FEEDS.values():
    x = [s['wait'] for s in stops if s['ku']==k and s['wait']]; print(k, '待ち中央値 %.1f' % statistics.median(x), '最大間隔', max(s['max_gap'] or 0 for s in stops if s['ku']==k))
print('メッシュ一致', sum(1 for s in stops if s['pop']>0))
print('--- 上位15')
for s in sorted(stops, key=lambda s: -s['score'])[:15]:
    print(s['ku'], s['name'], s['stop_id'], 'wait%.0f' % s['wait'], 'gap', s['max_gap'], '65+', s['p65'], s['shelter'], s['bench'], s['score'])
