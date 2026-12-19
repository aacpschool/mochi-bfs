# 糰子大家族 · 一個 BFS 距離層能佔多少面積？

*A single-source BFS layer in a rectangular grid with obstacles. Constructions, bounds, interactive examples and reproducible certificates.*

[原始題目](PROBLEM.md) · [研究年表](studies/00-timeline/README.md) · [主題索引](INDEX.md) · [待解問題](OPEN_PROBLEMS.md) · [參與研究](CONTRIBUTING.md) · [重跑驗證](REPRODUCE.md) · [離線互動圖集](index.html)

這份研究源自 **AA 競程 2026 TOI 特訓營 Day 1 E 題[《糰子大家族》](PROBLEM.md)**。原賽中，只要盤面符合規定，且有一回合吃掉的糰子數達到總格數的 10%，就能拿滿分。

給你一張長方形方格紙，可以挖掉任意格子，再從一個起點出發。每一步只能往上下左右移動。能不能讓全圖超過五分之一的格子，在**同一步第一次被走到**？

**可以。** 甚至可以從角落出發。現在還不知道能逼近的最高比例是多少。

想看我們怎麼從六分之一走到五分之一，可以沿著[研究年表](studies/00-timeline/README.md)讀 [002](studies/sixth/README.md) → [034](studies/rise/README.md) → [035](studies/diamond/README.md)。也可以按興趣[選一條閱讀路線](studies/README.md)。

## 一分鐘看懂題目

`S` 是第一顆糰子，`#` 是糯米粉，`.` 是空地。每回合吃掉所有糰子，旁邊還有糯米粉的格子就各自變成一顆新糰子，等下一回合被吃。被吃過的格子不會再長出糰子。右圖標出各格被吃掉的回合。

```text
初始盤面     回合
#..          3..
##.          23.
S##          123
##.          23.
#..          3..
```

三回合分別有 1、3、5 顆，峰值 $T=5$，整張圖的面積是 15，比例為 $1/3$。這張示意圖小於原賽的面積下限，實際提交會得 0 分。小圖的邊界很有利，把紙換成任意大的長方形還能維持多高的比例？

用 $L_d$ 表示從起點出發最短距離是 $d$ 的格子。第 $d+1$ 回合恰好吃到 $L_d$。對每個給定的 $H,W$，任選起點及障礙，定義

$$
M(H,W)=\max_{\text{盤面}}\max_d |L_d|,\qquad
R_*=\limsup_{HW\to\infty}\frac{M(H,W)}{HW}.
$$

**分母包含空地。** 原賽另有面積限制 $10^6\le HW\le 3.2\times 10^7$。上面的漸近問題移除了這項限制。

## 研究進度

截至 2026-12-20，已證明的範圍為

```math
\boxed{20.381233743807243\%\ \le R_*\le\ 22.96907487890625\%}.
```

下界向下截取，精確值為 $152101483873019/746282024851584$。兩界相差約 **2.58784114 個百分點**，$`R_*`$ 的精確數值仍未知。

| 想知道什麼 | 結論與證明 |
|---|---|
| 為什麼有一個共同的極限？ | [正方形與角落起點](studies/limit/README.md)都收斂到同一個值。極窄的長方形另見[短邊條件](studies/crossings/README.md)。 |
| 如何超過五分之一？ | [斜向分岔](studies/diamond/README.md)給出漸近構造。[原賽可輸出的盤面](studies/flex/README.md)在 $5645\times5645$ 格裡，第 13,896 回合拿到 6,376,492 顆。 |
| 最新下界怎麼來的？ | [讓接縫與分岔錯開](studies/assembly/README.md)，同一批 281 顆可以晚兩步抵達。[挑一顆看路線](studies/assembly/acorn/acorn.html) · [八圖驗證](studies/assembly/acorn/verify.py) |
| 如何限制任何盤面的得分？ | [最後三步與七格窗](studies/panes/README.md)排除無法同時接上的最短路。[試選四個入口](studies/panes/sieve.html) · [整數報告](studies/panes/upper-report.txt) · [歷史比較](studies/overnight/README.md) |
| Thue–Morse 序列為何出現？ | [五種符號與精確級數](studies/signal/README.md)用它辨別時間差。這個證明沒有要求最佳盤面本身呈現這個序列。 |
| 固定斜框的第 38 回合能吃幾顆？ | [固定斜框的 6,259 種配對](studies/frontiers/README.md)，拿到 69 個新位置時最多再留 25 個舊位置。[點分數取實盤](studies/frontiers/mist/mist.html)。[能少改幾格？](studies/rewire/README.md) |
| 拼圖的出口決定哪些位置？ | [四個出口與一圈目標](studies/exits/README.md)給出 296 種滿分末層。[剪下 100 格](studies/exits/quilt/quilt.html)可以切換整張盤的時間。 |
| 盤面很窄，還能同時走到幾格？ | [分岔與路長](studies/branching/README.md) → [兩個出口共用等待路](studies/passage/README.md) → [固定高度與最晚回合](studies/heights/README.md) → [對數高度的 85.29% 保證](studies/logarithm/README.md)。 |

## 新方向　如果指定 64 顆糰子的位置呢？

同一批目標，規定在第 99 回合同時吃到，至少需要 **1,349 個可走格**。改到第 107 回合，竟然只需 **1,305 格**。為什麼多等八回合反而能省下 44 格？看[兩張路網的對照圖](studies/sectors/routes.svg)，就能找到換邊的四顆糰子。

- [095 分岔的空間與時間](studies/entropy/README.md)用二元熵證明，接近最佳密度的正方形盤面在各段尺度上都必須保留足夠多條路。
- [096 固定 64 個目標](studies/sectors/README.md)證明，在研究的五個距離，每一張最省格的盤面都會被迫左右分組。
- [097 兩種接線](studies/river/README.md)把 64 個目標當作入口。只用兩張底圖，就能讓 4,371 款模組各自達到其最小外框。可用[互動圖](studies/river/explore.html)試試第 222 款。

096 計算可走格數，097 限定整數等比例放大與模組安裝方式。這兩個精確解都沒有改變上面的全域密度界。

## 動手試試

複製倉庫後，用瀏覽器開啟根目錄的 **index.html** 就能用研究編號、篇名或目錄名搜尋離線互動圖。在 GitHub 上點 HTML 連結會看到原始碼。也可以直接[下載整份 ZIP](https://github.com/aacpschool/mochi-bfs/archive/refs/heads/main.zip)，解壓後開啟。

```bash
git clone https://github.com/aacpschool/mochi-bfs.git
cd mochi-bfs
python3 tools/check.py
```

快速檢查會實際跑範例和百萬格盤面的 BFS，並核對兩端的有理數、檔案指紋及站內連結。若要重算證明，請見[重現指南](REPRODUCE.md)。

## 一起研究

[待解問題](OPEN_PROBLEMS.md)從小盤到大盤都有。放開[第 19 回合](studies/lantern/README.md)能拿 132 顆嗎？[六組留空的小圖](studies/assembly/proofs.md#acorn)任填一種，即可把下界推到 20.4%。Q5、Q6 則分別問 64 個目標的路長和外框。

第一次參加，可以先驗[這張有九個新位置的盤面](studies/harbor/nine.txt)。改幾格再跑一次，看看總顆數和新位置數是否一起增加。

```bash
python3 -B tools/frame.py studies/harbor/nine.txt
```

[共同研究指南](CONTRIBUTING.md)說明如何提交盤面、證明、排除結果或驗證錯誤。討論時用「086 plume」這樣的編號與目錄名，就能找到同一篇研究。

## 從哪一篇讀起

- 想看猜想怎麼被推翻，可以從[超過六分之一的那一格](studies/sixth/README.md)讀到[突破五分之一](studies/diamond/README.md)。
- 想找更好的圖，可以先試[兩個 79 顆的構造](studies/summit/README.md)，再看[第 72 顆](studies/north/README.md)和[131 顆的兩群排法](studies/latch/README.md)。
- 想研究上界，可以從[相鄰視窗](studies/flow/README.md)讀到[最後兩步的放寬](studies/routes/README.md)，再核對[倒數第 21 步](studies/stone/README.md)、[逐層拼窗](studies/loft/README.md)、[缺角估計](studies/nook/README.md)與[七格窗](studies/panes/README.md)。

## 來源與範圍

[AA 競程 2026 TOI 特訓營 Day 1 E 題《糰子大家族》](PROBLEM.md)要求選手輸出一張初始盤面。原始題面依賽時內容重新排版，保留逐回合範例與計分公式。本研究沿用遊戲規則，移除面積限制與分數上限，直接探討單一回合的最高比例。

早期比較基準為 [ShikChen 分享的 144/988 構造](https://gist.github.com/ShikChen/fed89b77524e7a606cda99fdecfc7b15)。本倉庫以繁體中文整理人與 AI 共同探索的結果、證明、公開用程式與驗證資料。早期文章保留當時的數值和猜想，現況以本頁連結的最新證明為準。
