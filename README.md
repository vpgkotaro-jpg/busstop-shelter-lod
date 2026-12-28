# バス停の屋根「分からない」LOD

さいたま市の区コミュニティバス（6区・6フィード）の400のりばについて、待ち時間、屋根とベンチの記録、周りの65歳以上人口をつないだLinked Open Data。

地図とSPARQL: https://vpgkotaro-jpg.github.io/busstop-shelter-lod/

## 分かったこと

- 屋根の有無が分からないのりばは400のうち223（停留所はあるが記録なし75、停留所が地図にない148）。
- 分からない割合は、岩槻区97%、見沼区96%、西区94%、桜区15%、北区6%、南区0%。
- 平均待ちの中央値が一番長いのは岩槻区の45.7分。分からない割合も一番高い。
- 全体で比べると、分からないのりば（35.5分）は分かるのりば（28.9分）より待ちが長い。ただし岩槻区が多く入るためで、同じ区の中では差がほとんどない。記録がないことと待ちの長さに関係があるとは言えない。
- 75のりばは、OpenStreetMapに点があるので `shelter` タグを1つ足せば埋まる。

## なぜLODにしたか

CSVでは、shelterが空のバス停と no のバス停を同じ「屋根なし」に数えてしまいやすい。記録の状態を4つの概念（SKOS）にした。`recordMissing` と `recordNoStop` は `recordUnknown` の下にある。

| つなぎ先 | 述語 |
|---|---|
| 統計LODの標準地域コード | `bsv:ward` |
| Wikidataの区 | 区のノードから `skos:exactMatch` |
| OpenStreetMapの点 | `bsv:matchedNode`（近さだけの対応なので `owl:sameAs` にしない） |
| GTFS語彙、schema.org | `rdf:type` |

## ファイル

- `data/all.ttl` 全部（8,226トリプル）。`data/<区>.ttl` 区ごと。のりばのURIは `data/iwatsuki.ttl#s17_1` の形
- `data/dataset.ttl` 出どころとライセンス（DCAT、PROV、VoID）
- `vocab.ttl` 語彙　`shapes.ttl` SHACL　`queries/` SPARQLの例
- `tools/` 作り直しと検査のスクリプト

## 作り直す

```
pip install rdflib pyshacl
python tools/analyze.py <元データのフォルダ> data/result.csv
python tools/build_lod.py data/result.csv <osmのstops.json> data
python tools/check.py .
```

元データのフォルダには、`gtfs/`（GTFSデータリポジトリの6フィード）、`osm/stops.json`（Overpass APIの `highway=bus_stop`）、`mesh/`（e-Statの500mメッシュ）を置く。GTFS-JPがある市なら、フィード名と区の対応表を書き換えれば同じものを作れる。

## 使い道

- 地元の人：`queries/4_add_tag_only.rq` の75のりばから、近所のものを見て `shelter` を書き足す。
- 市や事業者：`queries/3_confirmed_no_shelter.rq` で、本数があり屋根もベンチもないと記録された場所を拾い、現地で確かめる。

## 更新

版は `data/dataset.ttl` の `owl:versionInfo` とGitHubのリリースで管理する。今は1.0.0。作り直しの目安は、市のフィードが更新されたときと、OpenStreetMapの書き足しを反映するとき。のりばのURIはフィードのstop_idから作るので、作り直しても変わらない（市がstop_idを変えた場合を除く）。

## 限界

- 待ち時間は9〜16時に時刻を見ずに来た人の平均。1日5本以下ののりばでは、実際の待ちはこれより短い。
- 「停留所が地図にない」は30m以内に点が見つからないという意味で、現地に屋根がないという意味ではない。
- 対応は距離だけ。向かい合うのりばが同じ点に当たったものが8組ある。
- 元データは2026年10月29日取得。現地の確認はしていない。

## ライセンスと出典

データはODbL 1.0（OpenStreetMapから作ったため）、語彙はCC0、コードはMIT。
出典：さいたま市 区コミュニティバスGTFS-JP（GTFSデータリポジトリ、CC BY 4.0）／© OpenStreetMap contributors（ODbL）／総務省統計局 2020年国勢調査 地域メッシュ統計（加工して作成。人口は T001141001、65歳以上は T001141019 の列）。

集計とコードの作成にはAI（Claude）を使った。同じ待ち時間の集計を、アーバンデータチャレンジ2026に表の形で応募している。
