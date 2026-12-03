# BitTorrent piece-size survey

Generated 2026-12-03 by analyze.py 0.1.0 from 7305 unique torrents.

## Sample

Duplicates are counted in two passes: the same infohash, then the same content (name and size, pad files excluded) published under another infohash, such as v1, v2 and hybrid copies of one release. Each content counts once. Unique-infohash torrents before the content pass: 9496.

| Source | Files fetched | Fetch failures | Unparsable | Duplicates | Unique | Creation dates | Dated |
|---|---|---|---|---|---|---|---|
| academictorrents | 3635 | 16 | 0 | 4 | 3631 | 2007-09-15 to 2026-11-29 | 93.6% |
| fosstorrents | 4046 | 0 | 0 | 2295 | 1751 | 2014-09-15 to 2026-12-03 | 99.2% |
| internetarchive | 1213 | 319 | 0 | 0 | 1213 | 2024-01-04 to 2026-12-03 | 100.0% |
| official-archlinux | 179 | 0 | 0 | 0 | 179 | 2010-05-17 to 2026-12-01 | 100.0% |
| official-debian | 37 | 0 | 0 | 0 | 37 | 2026-11-21 to 2026-11-21 | 100.0% |
| official-debian-live | 9 | 0 | 0 | 0 | 9 | 2026-11-21 to 2026-11-21 | 100.0% |
| official-fedora | 115 | 0 | 0 | 0 | 115 | 2025-10-29 to 2026-11-10 | 100.0% |
| official-openstreetmap | 341 | 3 | 0 | 1 | 340 | 2020-01-27 to 2026-11-26 | 100.0% |
| official-ubuntu | 78 | 0 | 0 | 48 | 30 | 2019-02-28 to 2026-10-15 | 100.0% |

## Piece length by source (count of unique torrents)

| Piece length | academictorrents | fosstorrents | internetarchive | official-archlinux | official-debian | official-debian-live | official-fedora | official-openstreetmap | official-ubuntu | All | Share |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 16 KiB | 445 | 18 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 463 | 6.3% |
| 32 KiB | 430 | 62 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 492 | 6.7% |
| 64 KiB | 202 | 66 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 268 | 3.7% |
| 128 KiB | 138 | 324 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 462 | 6.3% |
| 256 KiB | 306 | 507 | 0 | 0 | 37 | 9 | 115 | 0 | 24 | 998 | 13.7% |
| 512 KiB | 210 | 377 | 1098 | 179 | 0 | 0 | 0 | 0 | 6 | 1870 | 25.6% |
| 1 MiB | 344 | 228 | 45 | 0 | 0 | 0 | 0 | 0 | 0 | 617 | 8.4% |
| 2 MiB | 541 | 128 | 43 | 0 | 0 | 0 | 0 | 0 | 0 | 712 | 9.7% |
| 4,190,208 bytes | 35 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 35 | 0.5% |
| 4 MiB | 209 | 12 | 27 | 0 | 0 | 0 | 0 | 340 | 0 | 588 | 8.0% |
| 4,880,384 bytes | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 3 | 0.0% |
| 8 MiB | 129 | 25 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 154 | 2.1% |
| 16 MiB | 321 | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 325 | 4.4% |
| 32 MiB | 184 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 184 | 2.5% |
| 64 MiB | 59 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 59 | 0.8% |
| 128,000,000 bytes | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0.0% |
| 128 MiB | 61 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 61 | 0.8% |
| 256 MiB | 12 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 12 | 0.2% |
| 1 GiB | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0.0% |

## The 2016 claims measured again

| Claim in 2016 (169 torrents, legittorrents.info) | 2016 | This sample |
|---|---|---|
| Torrents under 1 GiB | 44% | 3909 of 7305 (53.5%) |
| Under 1 GiB with a 256 KiB piece | 71 of 76 (93%) | 648 of 3909 (16.6%) |
| Torrents over 10 GiB | 7% | 1655 of 7305 (22.7%) |
| Over 10 GiB with a piece of 2 MiB or more | all | 1541 of 1655 (93.1%) |

## 256 KiB share by creation year

| Created | Torrents | At 256 KiB | Median piece | Median size |
|---|---|---|---|---|
| 2001 to 2015 | 1344 | 114 (8.5%) | 32 KiB | 490.2 KiB |
| 2016 to 2019 | 542 | 43 (7.9%) | 2 MiB | 4.2 GiB |
| 2020 to 2023 | 779 | 40 (5.1%) | 4 MiB | 36.0 GiB |
| 2024 to 2026 | 4394 | 763 (17.4%) | 512 KiB | 760.5 MiB |
| Undated | 246 | 38 (15.4%) | 512 KiB | 1.1 GiB |

## Piece length by torrent size (all sources)

| Torrent size | Torrents | Share | Median piece | Most common piece | At 256 KiB | Range |
|---|---|---|---|---|---|---|
| < 512 MiB | 3404 | 46.6% | 256 KiB | 512 KiB (32.3%) | 16.2% | 16 KiB to 64 MiB |
| 512 MiB to 1 GiB | 505 | 6.9% | 512 KiB | 512 KiB (70.9%) | 19.4% | 256 KiB to 32 MiB |
| 1 to 4 GiB | 1246 | 17.1% | 1 MiB | 512 KiB (30.7%) | 17.3% | 16 KiB to 256 MiB |
| 4 to 10 GiB | 495 | 6.8% | 1 MiB | 1 MiB (31.3%) | 23.2% | 64 KiB to 256 MiB |
| 10 to 50 GiB | 598 | 8.2% | 4 MiB | 2 MiB (33.3%) | 3.0% | 256 KiB to 256 MiB |
| >= 50 GiB | 1057 | 14.5% | 4 MiB | 4 MiB (39.7%) | 0.1% | 256 KiB to 1 GiB |

## Piece length by source and torrent size (median piece length)

| Source | < 512 MiB | 512 MiB to 1 GiB | 1 to 4 GiB | 4 to 10 GiB | 10 to 50 GiB | >= 50 GiB |
|---|---|---|---|---|---|---|
| academictorrents | 32 KiB (n=1555) | 512 KiB (n=144) | 1 MiB (n=401) | 2 MiB (n=262) | 4,190,208 bytes (n=543) | 8 MiB (n=726) |
| fosstorrents | 128 KiB (n=798) | 512 KiB (n=144) | 512 KiB (n=618) | 1 MiB (n=169) | 8 MiB (n=22) |  |
| internetarchive | 512 KiB (n=1028) | 512 KiB (n=74) | 1 MiB (n=67) | 2 MiB (n=21) | 4 MiB (n=22) | 4 MiB (n=1) |
| official-archlinux | 512 KiB (n=16) | 512 KiB (n=131) | 512 KiB (n=32) |  |  |  |
| official-debian | 256 KiB (n=1) | 256 KiB (n=7) | 256 KiB (n=3) | 256 KiB (n=25) | 256 KiB (n=1) |  |
| official-debian-live |  |  | 256 KiB (n=8) | 256 KiB (n=1) |  |  |
| official-fedora | 256 KiB (n=6) |  | 256 KiB (n=102) | 256 KiB (n=7) |  |  |
| official-openstreetmap |  |  |  |  | 4 MiB (n=10) | 4 MiB (n=330) |
| official-ubuntu |  | 512 KiB (n=5) | 256 KiB (n=15) | 256 KiB (n=10) |  |  |

## Creating tool (from the 'created by' key)

| Tool | Torrents | Share | Sources | Median piece | Median pieces |
|---|---|---|---|---|---|
| ia_make_torrent | 1312 | 18.0% | academictorrents, internetarchive | 512 KiB | 72 |
| py3createtorrent | 1310 | 17.9% | academictorrents, fosstorrents | 32 KiB | 13 |
| FOSS Torrents | 1195 | 16.4% | fosstorrents | 256 KiB | 1543 |
| mktorrent | 1121 | 15.3% | academictorrents, fosstorrents, official-archlinux, official-debian, official-debian-live, official-fedora, official-openstreetmap, official-ubuntu | 512 KiB | 12547 |
| Transmission | 807 | 11.0% | academictorrents, fosstorrents | 2 MiB | 2683 |
| qBittorrent | 582 | 8.0% | academictorrents, fosstorrents | 2 MiB | 2481 |
| (absent) | 401 | 5.5% | academictorrents, fosstorrents, official-ubuntu | 1 MiB | 1837 |
| sciop-cli | 188 | 2.6% | academictorrents | 1 MiB | 26200 |
| ruTorrent (PHP Class - Adrien Gibrat) | 59 | 0.8% | academictorrents | 4 MiB | 2686 |
| torrenttools | 49 | 0.7% | academictorrents, fosstorrents | 16 MiB | 3250 |
| uTorrent | 45 | 0.6% | academictorrents, fosstorrents | 1 MiB | 741 |
| Nikolaus Mayer | 32 | 0.4% | academictorrents | 16 MiB | 2386 |
| Enhanced-CTorrent | 23 | 0.3% | academictorrents | 256 KiB | 1993 |
| BitTorrent | 22 | 0.3% | academictorrents | 2 MiB | 3068 |
| kimbatt.github.io | 19 | 0.3% | academictorrents | 128 KiB | 1088 |
| pavroo | 15 | 0.2% | fosstorrents | 2 MiB | 1461 |
| Onehack.us | 14 | 0.2% | academictorrents | 512 KiB | 3228 |
| AcademicTorrents Zenodo Importer | 11 | 0.2% | academictorrents | 4 MiB | 498 |
| Azureus | 8 | 0.1% | academictorrents | 32 KiB | 34 |
| Martin Ruskov | 8 | 0.1% | academictorrents | 256 KiB | 1637 |
| mac | 8 | 0.1% | academictorrents | 1 MiB | 1692 |
| MirrorBrain | 7 | 0.1% | academictorrents, fosstorrents | 256 KiB | 1183 |
| BitComet | 6 | 0.1% | academictorrents | 32 KiB | 669 |
| torrentool | 5 | 0.1% | academictorrents | 256 KiB | 11537 |
| AcademicTorrents Mendeley Importer | 5 | 0.1% | academictorrents | 8 MiB | 177 |

## Pieces per torrent

| Statistic | Value |
|---|---|
| Median pieces per torrent | 1280 |
| 10th to 90th percentile | 10 to 20332 |
| Most pieces | 542772 (1060.1 GiB, piece 2 MiB) |
| Largest torrent | 32277960956 KiB (piece 128 MiB) |

## Format details

| Property | Torrents | Share |
|---|---|---|
| v1 only | 5892 | 80.7% |
| Hybrid v1+v2 (BEP 52) | 1413 | 19.3% |
| v2 only | 0 | 0.0% |
| Power-of-two piece length | 7266 | 99.5% |
| Exactly 250 KB (256,000 bytes) | 0 |  |
| Exactly 256 KiB (262,144 bytes) | 998 | 13.7% |
| Private flag set | 95 | 1.3% |
| Web seeds (url-list) | 6815 | 93.3% |
