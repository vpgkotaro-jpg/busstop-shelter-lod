# バス停の屋根「分からない」LOD

さいたま市の区コミュニティバス（6区・6フィード）の400のりばについて、待ち時間、屋根とベンチの記録、周りの65歳以上人口をつないだLinked Open Data。

地図とSPARQL: https://vpgkotaro-jpg.github.io/busstop-shelter-lod/

## 分かったこと

- 屋根の有無が分からないのりばは400のうち223（停留所の点はあるが屋根の記録なし75、停留所の点そのものが地図にない148）。
- 223のりばがある500mメッシュは83。そこに住む65歳以上は37,376人（2020年国勢調査。`queries/9_people_nearby.rq` で区ごとに出る）。近くに住む人の数で、バスを使う人の数ではない。
- 分からない割合は、岩槻区97%、見沼区96%、西区94%、桜区15%、北区6%、南区0%。岩槻区の75のうち68は、停留所の点そのものがない。
- 平日日中の平均待ちを区ごとに中央値で比べると、一番長いのは岩槻区の45.7分。分からない割合も一番高い。
- 平均待ちの中央値は、分からないのりば35.5分、分かるのりば28.9分。これは待ちの長い区に「分からない」が多いため。区の中で比べようにも、岩槻・見沼・西では記録のあるのりばが2〜4しかなく、記録がないことと待ちの長さの関係はこのデータでは判断できない。
- 75のりばは、OpenStreetMapに点がある。現地を見て `shelter` に yes か no を書けば「分からない」ではなくなる。
- 2026年10月29日と12月28日のOpenStreetMapで同じ集計をした。その間に範囲内のバス停の点は16増えて3消えたが（`data/osm_changes.csv`）、分からないのりばは223のまま、400のりばの記録は1件も変わっていない（区ごとの数は `data/snapshots.ttl`、のりばごとの記録は `data/compare_osm.csv`）。待っていて埋まるものではなさそうなので、確認用の表を作った。

## OpenStreetMapだけで足りないのか

屋根の記録だけならOpenStreetMapにある。ただ、記録がないところは何も返ってこないので、どこから見に行くかは決められない。

| 知りたいこと | OpenStreetMap | 市のGTFS | 国勢調査 | このデータ |
|---|---|---|---|---|
| 屋根があるか | 記録があるところだけ | 載っていない | − | 4つの状態で全400件 |
| 記録が抜けている公式ののりばはどれか | 分からない | のりばの一覧だけ | − | 223件 |
| そこで何分待つか | − | 計算すれば出る | − | 計算済み |
| 周りに65歳以上が何人いるか | − | − | メッシュごと | のりばから引ける |

## なぜLODにしたか

CSVでは、shelterが空のバス停と no のバス停を同じ「屋根なし」に数えてしまいやすい。記録の状態を4つの概念（SKOS）にした。`recordMissing` と `recordNoStop` は `recordUnknown` の下にある。

| つなぎ先 | 述語 |
|---|---|
| 統計LODの標準地域コード | `bsv:ward` |
| Wikidataの区 | 区のノードから `skos:exactMatch` |
| OpenStreetMapの点 | `bsv:matchedNode`（近さだけの対応なので `owl:sameAs` にしない） |
| GTFS語彙、schema.org | `rdf:type` |
| 路線（GTFSのroutes） | `bsv:servedBy` |
| 停留所（stop_idの前半が同じのりばのまとまり） | `bsv:stopPlace` |

## ファイル

- `data/all.ttl` 全部（9,821トリプル）。`data/<区>.ttl` 区ごと。のりばのURIは `data/iwatsuki.ttl#s17_1` の形
- `data/routes.ttl` 路線8本　`data/snapshots.ttl` 時点ごとの集計
- `data/compare_osm.csv` 10月29日と12月28日のOpenStreetMapの記録を、のりばごとに並べた表（`tools/compare_osm.py` で作り直せる）
- `data/osm_changes.csv` その間に増えた16点と消えた3点の一覧
- `data/survey.csv` 分からない223のりばの確認用の表。見た日・屋根・ベンチの欄が空いている
- `data/dataset.ttl` 出どころとライセンス（DCAT、PROV、VoID）
- `vocab.ttl` 語彙　`shapes.ttl` SHACL　`queries/` SPARQLの例
- `tools/` 作り直しと検査のスクリプト

## 作り直す

```
pip install rdflib pyshacl
python tools/fetch.py src                                   # 時刻表とOpenStreetMapを取る（10秒ほど）
python tools/analyze.py src data/result.csv
python tools/build_lod.py data/result.csv src/osm/stops.json data src/gtfs
python tools/check.py .
```

国勢調査のメッシュだけは手で置く（e-Statの表T001141、1次メッシュ5339を `src/mesh/tblT001141H5339.txt` に）。GTFS-JPがある市なら、フィード名と区の対応表を書き換えれば同じものを作れる。

## 使い道

- 地元の人：`data/survey.csv` を印刷して近所ののりばを見て回り、OpenStreetMapに `shelter` を書き足す。点がすでにある75のりばは `queries/4_add_tag_only.rq` で出る。
- 市や事業者：`queries/3_confirmed_no_shelter.rq` で、本数があり屋根もベンチもないと記録された場所を拾い、現地で確かめる。

- 見に行く順は、平均待ち×500mメッシュの65歳以上人口。1日5本以下の17のりばは時刻を調べて来る人が多いと考え、SPARQLの例とページの一覧から外した。`bsv:priorityRank` も付けず、確認用の表では最後に置いた（`bsv:priorityScore` は付けてある）。

## 更新

データや語彙を変えるたびに、GitHub ActionsがSHACLの検査と全部のSPARQLを回し、このREADMEの主な数字がデータと合うかも確かめる（`.github/workflows/check.yml`）。間違いの報告はGitHubのIssueで受ける。

版は `data/dataset.ttl` の `owl:versionInfo` とGitHubのリリースで管理する。今は1.2.1。作り直しの目安は、市のフィードが更新されたときと、OpenStreetMapの書き足しを反映するとき。のりばのURIはフィードのstop_idから作るので、作り直しても変わらない（市がstop_idを変えた場合を除く）。

## 限界

- 時刻表は2026年11月11日（水）の1日分で計算した。土日の本数とは違う。
- 待ち時間は9〜16時に時刻を見ずに来た人の平均。時刻を調べて来る人の待ちはこれより短い。
- 9時と16時で区切って計算したので、16時より後の便は見ていない。日中に1本しか来ないのりばが6つあり、その数字は特に粗い。
- 「停留所が地図にない」は30m以内に点が見つからないという意味で、現地に屋根がないという意味ではない。
- 対応は距離だけ。向かい合うのりばが同じ点に当たったものが8組ある。
- OpenStreetMapは2026年12月28日、時刻表は12月29日に取得した（時刻表は10月29日のものと同じ中身）。現地の確認はしていない。

## ライセンスと出典

データはODbL 1.0（OpenStreetMapから作ったため）、語彙はCC0、コードはMIT。
出典：さいたま市 区コミュニティバスGTFS-JP（GTFSデータリポジトリ、CC BY 4.0）／© OpenStreetMap contributors（ODbL）／総務省統計局 2020年国勢調査 地域メッシュ統計（加工して作成。人口は T001141001、65歳以上は T001141019 の列）。

集計とコードの作成にはAI（Claude）を使った。同じ待ち時間の集計を、アーバンデータチャレンジ2026に表の形で応募している。
