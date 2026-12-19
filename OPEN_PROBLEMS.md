# 可以接手的研究問題

[研究首頁](README.md) · [研究年表](studies/00-timeline/README.md) · [參與研究](CONTRIBUTING.md) · [現有討論](https://github.com/aacpschool/mochi-bfs/issues)

截至 2026-12-20，[087](studies/sprout/README.md) 解答 Q1，[088](studies/loft/README.md) 解答 Q4，[089](studies/harbor/README.md) 解答 Q1a 與 Q2，[090](studies/nook/README.md) 解答 Q4a，[092](studies/wharf/README.md) 解答 Q1b，[093](studies/lantern/README.md) 解答 Q2a，[094](studies/ford/README.md) 解答 Q1c。[095](studies/entropy/README.md) 至 [097](studies/river/README.md) 從分岔與指定目標研究同步，衍生出 Q5、Q6。[098](studies/panes/README.md) 解答 Q4b，[099](studies/assembly/README.md) 解答 Q3，[100](studies/frontiers/README.md) 解答 Q1d。討論時請附問題編號、盤面條件與能重現結果的檔案。反例或排除一個分支也很有用。

| 問題 | 適合的方向 | 可以先做的一步 |
|---|---|---|
| Q1e 途中保住 67 新、30 舊，能把步長降到 51 格嗎？ | 盤面搜尋、連通分量 | 從 52 格的 144 種改法出發，試著再省一格。 |
| Q2b 再放開第 19 回合，能拿 132 顆嗎？ | 前緣 DP、排除證明 | 保留兩個原位，在第 19 回合多加一格。 |
| Q3a 漸近下界能到 20.4% 嗎？ | 構造、同步與拼接 | 用寬框吃到 282 顆，或窄框吃到 273 顆。 |
| Q4c 全域上界能低於 22.96% 嗎？ | 組合證明、整數驗證 | 選七格窗裡仍拿高分的一種，找出接不上去的原因。 |
| Q5 同步走到 64 點，等到第 108 步能再省格嗎？ | 平面分區、子集合 DP | 找一張 1,304 格以內的盤面，或排除所有這樣的盤面。 |
| Q6 同步接上 64 份模組，能只挪擁擠的入口嗎？ | 構造、局部改線 | 用第 222 款維持 5,056 顆，挑戰面積小於 709²。 |
| Q7 高度夠時，純折返還能改進嗎？ | 長廊、同步、構造 | 在扣掉一批長路的正方形中，試著提高其餘面積的得分密度。 |

## Q1e　途中保住 67 新、30 舊，能把步長降到 51 格嗎？

**固定斜框。** 沿用 [086 plume](studies/plume/README.md) 的條件。把 [078](studies/latch/README.md) 的 96 種滿分末層取聯集，得到 143 個舊位置。第 38 回合落在聯集內、外的格數分別記為 $O,M$，總顆數是 $F=O+M$。第 21 回合的加枝會擋住 $d$ 個舊位置。除了這筆代價以外，多讓的格數是 $e=131-d-O$。

**Q1d 已解。** [094](studies/ford/README.md) 證明新位置最多 69 個。[100](studies/frontiers/README.md) 證明此時最多留 25 舊，總共 94 顆。若改成 67 新，最多留 33 舊，恰有 164 種末層。

兩端任取 67 新、33 舊的滿分盤。每一步同時開關若干格，下一張仍須合法。全程都要 67 新，中途至少留 33、32、31 舊時，能連起所有滿分盤的最小步長分別是 [67、62、52 格](studies/rewire/README.md)。放寬到 30 舊，能否連起原來的兩群？可以試改[一條 52 格的路線](studies/rewire/marsh/marsh.html)，或找出迫使某一步改至少 52 格的限制。

## Q2b　再放開第 19 回合，能拿 132 顆嗎？

**Q2 與 Q2a 已解。** [089](studies/harbor/README.md) 證明固定原先兩個第 21 回合的位置時最多 131 顆。[093](studies/lantern/README.md) 再放開第 21 回合。每缺一個指定位置，最高分就少一顆。滿分末層仍恰有 96 種。

現在保留斜框、入口與早到九格，要求它們仍在距離 18 之前抵達。讓 $L_{18}$ 和 $L_{20}$ 都自由。第 38 回合能否吃到 132 顆？可以先從[九種達標排法](studies/lantern/lantern.html)出發，要求第 19 回合吃到 $(16,-4),(14,4)$ 和一個額外位置。

```bash
python3 -B tools/frame.py --free-l18 studies/lantern/early.txt
```

這張[130 顆實盤](studies/lantern/early.txt)的第 19 回合多吃了 $(12,4)$。只要從 093 左側原位、右側上移的範例多開一格即可。其他格子的最短距離完全不變。

## Q3a　漸近下界能到 20.4% 嗎？

**Q3 已解。** [099](studies/assembly/README.md) 用錯開兩格的接縫超過 20.28%，再讓同一批糰子在兩種時間抵達，得到 $152101483873019/746282024851584$，超過 20.38123%。

單張圖的比值 $281/(43\times32)$ 已超過 20.42%。怎樣讓八張成品的平均達到 $51/250$？[六組留空的拼法](studies/assembly/proofs.md#acorn)任一組補齊就夠了。從 [102 的 296 種末層](studies/exits/README.md) 出發，在同一物理框內若每步都保住分數，則至少有一步要[換掉六個原有得分位置](studies/exits/proofs.md#closure)才能多吃一顆。

其他接法也歡迎。請給出可無限延伸的構造、起點、同步方式、接線面積和完整分母。[038 flex](studies/flex/README.md) 另處理原賽尺寸。

## Q4c　全域上界能低於 22.96% 嗎？

**所有單一起點的四鄰盤面。** 原 Q4 要求低於 [055 stone](studies/stone/README.md) 的 22.998953825%。[088 loft](studies/loft/README.md) 將高分窗重複拼接兩次，得到 22.9848828125%。[090 nook](studies/nook/README.md) 再利用兩邊的重疊資訊估計缺角，得到 $58827/256000$，即 22.979296875%，跨過了 Q4a 的 22.98%。

**Q4b 已解。** [098](studies/panes/README.md) 由最短路衝突和面積增量得到 22.96907487890625%。[整數報告](studies/panes/upper-report.txt)中七格窗有 14,952 種超標，全部已排除。若沿用目前分母，下一個門檻要求分子嚴格小於 29,388,800,000。可以檢查剩下的高分窗能否一起出現在同一張盤面，或重選邊費用與保留門檻。

一個可試的方向是從 [056 switches](studies/switches/README.md) 和 [058 tricolor](studies/tricolor/README.md) 的三點衝突出發，找出能加入 [045 routes](studies/routes/README.md) 的必要條件。請證明條件對所有合法盤面都成立，並交付可重跑的整數檢查或完整推導。局部反例本身還不能推出全域改善。

### 能用分岔代價收緊 Q4c 嗎？

[095](studies/entropy/README.md) 給出距離層祖先數的加權下界。單靠這個下界還不能推出更小的峰值比例。可以先找兩組祖先數相同、目標分配不同的例子，用 [096](studies/sectors/README.md) 的平面路徑相交條件排除一組，再研究能否將排除條件加入局部視窗。

## Q5　固定 64 個目標，多等兩步能再省格嗎？

固定 [096 的起點和目標](studies/sectors/README.md)，外框不限。計入起點和所有可走格，讓 64 個目標從起點出發的最短距離**全都等於 108**。是否能少於 [106 步的 1,305 格](studies/sectors/boards/106.txt)？若不指定時間，能否在某個更晚的共同距離再省一格？如果能，最早是哪一步？

可以先檢查 [096 的分區枚舉](studies/sectors/sectors.cpp) 哪些限制依賴於最多繞八步。放寬成十步後，同一欄能回頭的範圍和四個目標換區時的取等條件都要重推。請附盤面、起點、目標座標及四鄰 BFS 距離，或提供對任意路網成立的下界。只比較峰值無法確認是哪 64 顆。

## Q6　只調整局部間距，能縮小第 222 款的外框嗎？

[097 的第 222 款](studies/river/README.md) 在整數等比例放大模型下最少要 709 × 709 格。保留同一款 64 份、八種方向、入口以外不可接觸的規則，改成允許移動入口和重畫接線。要求 64 個入口仍在相同距離，檢查最遠層仍有 5,056 顆。能讓包含空地的矩形面積嚴格小於 502,681 格嗎？

第一個實驗可以從下列指令產生的 `222-new.txt` 出發。先固定四角入口，保留原先八行八列的次序，試著把部分相鄰的斜座標間隔縮短兩格。找到仍能同步的改線後，再將外側入口一起往內移。固定四角只用來測試局部接線，最後比較面積時可以移動四角。

```bash
python3 -B tools/verify_routes.py --examples --out .work/q6
```

請附新舊外框、64 個入口的座標與距離、每份模組的方向，以及實際盤面的 BFS 結果。這是測試接線方法的小問題。要改善 Q3a 還要給出能延伸到任意大盤面的構造。

## Q7　高度夠時，純折返還能改進嗎？

令 $W\to\infty$、 $H/\ln W\to c\gt0$。從角落出發，[103](studies/branching/proofs.md#turn) 的純折返至少保住正方形密度的 $1-1/(c\ln2)$。[104](studies/passage/README.md) 在 $1\lt c\ln2\lt3$ 時能嚴格改進。若 $c\ln2\ge3$，能否找到任何嚴格改善，或證明不可能？

[106](studies/logarithm/README.md) 將差距拆成接線與[局部扣路問題](studies/logarithm/proofs.md#ribbon)。若要改進純折返，局部極限 $`U_*`$ 必須大於 $`R_*`$。可以先檢查兩者能否相等。

## 有些舊文的問題已有後續

- [041 pivot](studies/pivot/README.md) 的第 54 顆與 [076 summit](studies/summit/README.md) 的兩個小挑戰，請先看 [077 north](studies/north/README.md) 排除的範圍。
- [066 still](studies/still/README.md) 與 [071 parity](studies/parity/README.md) 分別處理固定前段後重畫末十步、晚一回合的限制。若更動前段，請列出放寬了哪些條件。
- [057 overnight](studies/overnight/README.md) 的比較表保留當時的下界。最新兩界與差距見[研究首頁](README.md)。
