# 可以接手的研究問題

[研究首頁](README.md) · [研究年表](studies/00-timeline/README.md) · [參與研究](CONTRIBUTING.md) · [現有討論](https://github.com/aacpschool/mochi-bfs/issues)

截至 2026-12-18，[087](studies/sprout/README.md) 解答 Q1，[088](studies/loft/README.md) 解答 Q4，[089](studies/harbor/README.md) 解答 Q1a 與 Q2，[090](studies/nook/README.md) 解答 Q4a，[092](studies/wharf/README.md) 解答 Q1b，[093](studies/lantern/README.md) 解答 Q2a，[094](studies/ford/README.md) 解答 Q1c。下面列出後續問題。討論時請附問題編號、盤面條件與能重現結果的檔案。反例或排除一個分支也很有用。

| 問題 | 適合的方向 | 可以先做的一步 |
|---|---|---|
| Q1d 留住 69 個新位置，能吃到 95 顆嗎？ | 小盤搜尋、前緣 DP | 左右各加一個角，試著留下 26 個舊位置。 |
| Q2b 再放開第 19 回合，能拿 132 顆嗎？ | 前緣 DP、排除證明 | 保留兩個原位，在第 19 回合多加一格。 |
| Q3 漸近下界能到 20.28% 嗎？ | 構造、同步與拼接 | 找同分卻能提早接回上一層的模組。 |
| Q4b 全域上界能低於 22.97% 嗎？ | 組合證明、整數驗證 | 找出邊長 6 的高分窗裡，哪些無法向外延伸。 |

## Q1d　留住 69 個新位置，能吃到 95 顆嗎？

**固定斜框。** 沿用 [086 plume](studies/plume/README.md) 的條件。把 [078](studies/latch/README.md) 的 96 種滿分末層取聯集，得到 143 個舊位置。第 38 回合落在聯集內、外的格數分別記為 $O,M$，總顆數是 $F=O+M$。第 21 回合的加枝會擋住 $d$ 個舊位置。除了這筆代價以外，多讓的格數是 $e=131-d-O$。

**Q1c 已解。** [094 ford](studies/ford/README.md) 給出[每個 $e$ 的最大 $M$](studies/ford/ford.html)。第 41 個新位置需要 $e=39$，最多的 69 個恰在 $101\le e\le127$ 能達到。要有 69 個，左右都得加枝，所以 $d\ge4$，最多還能保留 26 個舊位置。

```bash
python3 -B tools/frame.py studies/ford/high.txt
```

這張圖有 69 新、25 舊，$d=5$。想多保留一個舊位置，必須 $e=101,d=4$，左右各加一個角，新位置分成左 32、右 37。能做到嗎？更一般地，給定新位置數 $M$，舊位置數 $O$ 最大能有多少？[092](studies/wharf/README.md) 的取等清單可以處理其中一部分。

## Q2b　再放開第 19 回合，能拿 132 顆嗎？

**Q2 與 Q2a 已解。** [089](studies/harbor/README.md) 證明固定原先兩個第 21 回合的位置時最多 131 顆。[093](studies/lantern/README.md) 再放開第 21 回合。每缺一個指定位置，最高分就少一顆。滿分末層仍恰有 96 種。

現在保留斜框、入口與早到九格，要求它們仍在距離 18 之前抵達。讓 $L_{18}$ 和 $L_{20}$ 都自由。第 38 回合能否吃到 132 顆？可以先從[九種達標排法](studies/lantern/lantern.html)出發，要求第 19 回合吃到 $(16,-4),(14,4)$ 和一個額外位置。

```bash
python3 -B tools/frame.py --free-l18 studies/lantern/early.txt
```

這張[130 顆實盤](studies/lantern/early.txt)的第 19 回合多吃了 $(12,4)$。只要從 093 左側原位、右側上移的範例多開一格即可。其他格子的最短距離完全不變。

## Q3　漸近下界能到 20.28% 嗎？

**任意大盤面。** [091 crest](studies/crest/README.md) 將 [076](studies/summit/README.md) 的下界再提高約 $2.27\times10^{-30}$ 個百分點，離目標仍差約 0.00107747 個百分點。用 [041 的 4,371 張基本圖](studies/pivot/library.txt) 和現有的分岔、八圖規則，即使左右子樹任意不同高也無法到 20.28%。可以找新圖、改接線，或換一種放大的方式。

請給出可無限延伸的構造、起點、同步方式、接線面積和完整分母。比較時用精確分數 $507/2500$。一張高分有限圖可以作為搜尋線索。[038 flex](studies/flex/README.md)另處理原賽尺寸。

## Q4b　全域上界能低於 22.97% 嗎？

**所有單一起點的四鄰盤面。** 原 Q4 要求低於 [055 stone](studies/stone/README.md) 的 22.998953825%。[088 loft](studies/loft/README.md) 將高分窗重複拼接兩次，得到 22.9848828125%。[090 nook](studies/nook/README.md) 再利用兩邊的重疊資訊估計缺角，得到 $58827/256000$，即 22.979296875%，跨過了 Q4a 的 22.98%。

在[整數報告](studies/nook/upper-report.txt)裡，邊長 6 有 1,061,946 類高分窗，最高估分來自帶缺角的一類。能否排除無法出現在實盤上的類別？要跨過 22.97%，在目前分母下最後的分子必須嚴格小於 29,401,600,000。只靠收緊最後一層的缺角估計，仍要面對四角齊全的高分窗。

一個可試的方向是從 [056 switches](studies/switches/README.md) 和 [058 tricolor](studies/tricolor/README.md) 的三點衝突出發，找出能加入 [045 routes](studies/routes/README.md) 的必要條件。請證明條件對所有合法盤面都成立，並交付可重跑的整數檢查或完整推導。局部反例本身還不能推出全域改善。

## 有些舊文的問題已有後續

- [041 pivot](studies/pivot/README.md) 的第 54 顆與 [076 summit](studies/summit/README.md) 的兩個小挑戰，請先看 [077 north](studies/north/README.md) 排除的範圍。
- [066 still](studies/still/README.md) 與 [071 parity](studies/parity/README.md) 分別處理固定前段後重畫末十步、晚一回合的限制。若更動前段，請列出放寬了哪些條件。
- [057 overnight](studies/overnight/README.md) 的比較表保留當時的下界。最新兩界與差距見[研究首頁](README.md)。
