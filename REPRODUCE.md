# 如何重現結果

[研究首頁](README.md) · [研究年表](studies/00-timeline/README.md) · [主題索引](INDEX.md) · [待解問題](OPEN_PROBLEMS.md)

每一篇的程式和輸入都在 `studies/目錄名/`。原文提到的驗證包已展開到該目錄，原先的下載連結已改為倉庫內的檔案。請依各篇指示選擇從根目錄或單篇目錄執行。若要保留乾淨的工作目錄，可以用下方的打包指令，直接在副本執行。

建議使用 Linux、Bash、Python 3.10 以上及支援 GNU C++17 的 g++。快速檢查只需 Python 標準函式庫。完整驗證需要保留斷言，請勿使用 Python 的 `-O` 或 C++ 的 `-DNDEBUG`。有些研究程式會編譯執行檔或輸出中間表，磁碟或記憶體有限時請逐項執行。

## 快速核對

在倉庫根目錄執行

```bash
python3 tools/check.py
```

這會在範例和 [895 × 1151 的盤面](studies/density/board.txt)上重跑 BFS，比對目前上下界的整數報告、研究資料的 SHA-256、索引和本機檔案連結。檔案指紋只能確認資料是否一致。要重建數學證明中的枚舉，請分別執行下列指令。

## 按主題重跑

以下指令從根目錄執行，列出每篇的一個入口。完整推導與其他重算指令可從篇名旁的連結查閱。請保留完整倉庫，跨篇共用的圖庫與係數表只存一份。長表若以 `.xz` 儲存，程式會自動解壓。要讀原始文字可用 `xz -dc 檔名`。

| 主題 | 指令 | 核對範圍 |
|---|---|---|
| [098 七格窗的全域上界](studies/panes/README.md) | `python3 -B studies/panes/verify.py --quick` | 核對實盤和報告。省略 `--quick` 重建全部視窗，建議預留 6 GiB 記憶體。 |
| [099 八圖合併的漸近下界](studies/assembly/README.md) · [推導](studies/assembly/proofs.md) | `python3 -B studies/assembly/acorn/verify.py` | 1,093 個節點，六組充分條件。另跑 [audit.py](studies/assembly/acorn/audit.py) 檢查小圖與合併骨架。 |
| [100 第 38 回合的得分表](studies/frontiers/README.md) · [推導](studies/frontiers/proofs.md) | `python3 -B studies/frontiers/mist/verify.py --all` | 核對 6,259 組非零配對。`--full` 另重建五張表與三個上界。 |
| [101 滿分盤的跨群距離](studies/rewire/README.md) · [推導](studies/rewire/proofs.md) | `python3 -B studies/rewire/marsh/verify.py` | 重組 109,966 種候選，核對 4,908 對實例。`--full` 重算分群，排除證明見[推導 E](studies/rewire/proofs.md#marsh)。 |
| [102 四出口的分區表](studies/exits/README.md) · [推導](studies/exits/proofs.md) | `python3 -B studies/exits/quilt/verify.py` | 重建 416 組和 42 行分區表。`--scan` 另做兩次完整排除，預留 12 GiB。另見[提前兩步](studies/exits/proofs.md#earlier)、[五顆交換的排除證明](studies/exits/proofs.md#closure)和[換圖距離公式](studies/exits/proofs.md#distance)。 |
| [103 分岔的路長](studies/branching/README.md) · [推導](studies/branching/proofs.md) | `python3 -B studies/branching/axis/verify.py` | 核對一維接線。方塊交疊、樹長與整數驗證另見推導 A 至 D。 |
| [104 兩個出口共用等待路](studies/passage/README.md) · [推導](studies/passage/proofs.md) | `python3 -B studies/passage/twins/verify.py` | 重畫雙出口，核對構造的保留比例。 |
| [105 固定高度與最晚回合](studies/heights/README.md) · [推導](studies/heights/proofs.md) | `python3 -B studies/heights/snake/verify.py` | 核對大長方形的週期和餘數表。指定回合與格數見推導 H、I。 |
| [106 對數高度的統一保證](studies/logarithm/README.md) · [推導](studies/logarithm/proofs.md) | `python3 -B studies/logarithm/fern/bound.py` | 驗 2,938 個內點單價和 85.29% 保證。另跑 [audit.py](studies/logarithm/fern/audit.py) 核對橫穿路。 |

## 095 至 097　分岔、64 點與最小外框

以下都從倉庫根目錄執行。[驗證程式](tools/verify_routes.py) 在暫存目錄逐項重建，結束時自動清理。三篇共用 [091](studies/crest/README.md) 的程式、圖庫或證書，請保留完整倉庫結構。

```bash
python3 -B tools/verify_routes.py --examples
python3 -B tools/verify_routes.py
```

第一行只用 Python。兩種整數驗算分別用 97 和 197,173 個區塊確認 [095](studies/entropy/README.md) 的兩正方形引理。接著比對 [096](studies/sectors/README.md) 的五張盤面和路網圖，再依已收錄的 CSV 重畫 [097](studies/river/README.md) 的離線互動圖，以四鄰 BFS 核對四款模組各兩張盤面。加上 `--out .work/river-boards` 可將盤面存入新目錄。

第二行另需 GNU C++17。它會逐一檢查 487,094 個小盤前綴、重算 091 的 557 筆紀錄、枚舉 236,196 對分區，再從頭重算 4,371 款基本圖，逐位元組比對兩份整數報告、[逐款結果](studies/river/results.csv)與互動圖。成功時顯示 `Studies 095–097 reproduced.`。單程序依序執行，在開發機含編譯約一分鐘，最高常駐記憶體約 153 MiB。程式檢查有限計算，極限推導、平面分區和必要條件請對照各篇證明。

## 檢查自己畫的斜框

針對[問題 Q1e 與 Q2b](OPEN_PROBLEMS.md)，可直接檢查一張盤面。把指令末尾的路徑換成你自己的檔案即可。

```bash
python3 -B tools/frame.py studies/plume/six0.txt
```

若要放開第 21 回合，可以加上 `--free-l20`。這個模式只列總分、第 21 回合的位置及缺少的原位，仍檢查第 19 回合。

```bash
python3 -B tools/frame.py --free-l20 studies/lantern/both.txt
```

要連第 19 回合也放開，改用 `--free-l18`。這個模式保留前九格的早到要求，列出總分、第 19 和第 21 回合的位置。

```bash
python3 -B tools/frame.py --free-l18 studies/lantern/early.txt
```

輸入沿用 [086 的盤面](studies/plume/six0.txt)。原點自動加入，不寫尺寸與起點。第 $i$ 列對應斜座標 $i=1,\ldots,29$，依序寫出 $-19$ 至 $19$ 中與 $i$ 同奇偶的 $j$。因此奇數列長 20，偶數列長 19。`#` 可走，`.` 留空。

工具沿用 [078 的解碼與 BFS](studies/latch/shapes.py)，依 [086 的範圍](studies/plume/README.md)檢查入口、連通、早到格、距離 18、20 與最遠距離。它會列出總數 `F`、保留的舊位置數 `old`、新位置數 `M`、額外損失 `e`、加枝封鎖的舊位置數 `|D_A|`、加枝座標 `A` 和新位置座標 `new`。兩張 `six` 範例的前五項都是 126、120、6、3、8。要重建分類請用下表的完整驗證。

## 重跑主要結果

下列每一行都從根目錄開始，括號使執行完畢後回到根目錄。

| 目標 | 指令 | 成功時要看到什麼 |
|---|---|---|
| [原賽大盤](studies/flex/README.md) | `(cd studies/flex && bash run.sh)` | 兩張盤面都超過 20%，佇列與位元模擬一致。 |
| [舊分岔拼法的極限](studies/crest/README.md) | `(cd studies/crest && python3 -B verify.py)` | `candidate packs 21303 records 557` 和 `All checks passed.`。加 `--lower` 可只驗構造。 |
| [第 96 層下界](studies/summit/README.md) | `(cd studies/summit && python3 -B verify.py)` | 兩種第 96 層構造得到相同分數，最後顯示 `All independent checks passed.` |
| [逐層拼窗](studies/loft/README.md) | `(cd studies/loft && python3 -B verify.py)` | 重新解壓、編譯並枚舉，結果為 `588413/2560000`。 |
| [缺角上界](studies/nook/README.md) | `python3 -B studies/nook/verify.py` | 比對四份報告，得到 `58827/256000`。加 `--quick` 可只跑三色小圖與報告算術。 |
| [固定斜框](studies/plume/README.md) | `(cd studies/plume && bash replay.sh)` | `all 2 271357114` 和 `Only optimal first probe [(29, -1)]`。 |
| [固定斜框的加枝上限](studies/sprout/README.md) | `python3 -B studies/sprout/verify.py` | 實盤 2,160 組，720 個上界全部吻合，依序得到 4、4、5、6、8。 |
| [放開第 23 回合和外邊](studies/harbor/README.md) | `python3 -B studies/harbor/verify.py` | 144 組上下界相符，20 組繞路可多拿一顆，總數最多 131。加 `--examples` 可只驗盤面和分區。 |
| [新位置上限的所有等號](studies/wharf/README.md) | `python3 -B studies/wharf/verify.py` | 逐組核對七組加枝的 85 種配對，得到 `All seven sets match exactly.`。加 `--examples` 可快驗 90 張實盤和分區。 |
| [第 21 回合自由](studies/lantern/README.md) | `python3 -B studies/lantern/verify.py` | 575 種排法都有實盤，四個上限是 131、130、130、129。加 `--examples` 可只驗盤面、可達範圍和分區。 |
| [69 個新位置的兩條路](studies/ford/README.md) | `python3 -B studies/ford/verify.py` | 對上 132 種讓格數和 25 張反向實盤。加 `--examples` 可快驗幾何、實盤與儲存的上界。 |
| [歷史上界的變化](studies/overnight/README.md) | `(cd studies/overnight && python3 -B interval.py)` | 讀入 14 份整數報告。這張歷史表使用當時的 pivot 下界。 |

### 下界怎麼驗？

[099](studies/assembly/acorn/verify.py) 從 32 張基本圖開始，按證書重做每次合併。[八張成品](studies/assembly/acorn/checks.txt)在同一距離合計 152,101,483,873,019 顆，除以 $8W_0B_0=746282024851584$。最後六行是條件式計算，未計入下界。

[091 的驗證器](studies/crest/verify.py) 對 4,371 張基本圖跑 BFS，再沿著共用的 11,107 個節點重算 557 組八圖。第 352 層的 [完整分數](studies/crest/checks.txt) 由最後一組的 `total` 除以 $8W_0B_0$ 得到。接著 [upper.py](studies/crest/upper.py) 檢查任意樹形，證明這套拼法的極限與第 352 層的下界相差至多 $10^{-106}$ 個百分點。這一步的上界只適用於該家族。整套重跑約 10 至 15 秒，另跑 `(cd studies/crest && python3 -B find.py)` 可重建證書。

作為比較，[076 的驗證器](studies/summit/verify.py) 算出的第 96 層下界是

$$
\frac{1875540489953098994293643422263}{9248718647319666452716314411088}.
$$

[原始紀錄](studies/summit/checks.txt)也包含假設找到新盤面後可能得到的數值，標為 CONDITIONAL。這些假設值不計入已知下界。

### 上界怎麼驗？

[098](studies/panes/verify.py) 從 [090 的係數表](studies/nook/README.md) 開始重算。兩個保留門檻與最後上限給出 $29400415845/128000000000=5880083169/25600000000$。詳見[枚舉報告](studies/panes/upper-report.txt)。

[090 的驗證器](studies/nook/verify.py) 解開四張係數表，重跑三色小圖、實盤、座標與完整枚舉。它沿用 [055](studies/stone/README.md) 的 1,847,613,186 種距離標記，重算邊長 5、6、7 的費用和上限，並把 4,741 類帶缺角的 6×6 窗送進下一輪。Apple Silicon 上完整重算約需 8 分鐘，視負載而定。

只想核對數值時，可讀[完整報告](studies/nook/upper-report.txt)最後三個 `upper`。每多拼一次，分母乘四。最後得到 $29413500000/128000000000=58827/256000$，即 22.979296875%。

### 斜框的 131 顆怎麼驗？

[089 的輕量驗證](studies/harbor/verify.py) 加上 `--examples` 只需要 Python 標準函式庫。省略此參數就會編譯三支 C++17 程式，從空表重建[全部上界](studies/harbor/checks.txt)。每個掃描程序的兩張主表合計約 1.52 GiB。在 Apple Silicon 上以 `--jobs 2` 同時跑兩批下段，實測約 50 分鐘，實際耗時依機器及其他負載而異。

[092 的驗證器](studies/wharf/verify.py) 另記錄同一最高分下所有新位置數。每個掃描程序兩張主表合計約 2.02 GiB，另請留 2 GiB 暫存空間。加 `--jobs 2` 在同一台機器實測約 40 分鐘。

[093 的驗證器](studies/lantern/verify.py) 把九種時間放在同一張分數表。上段主表合計約 3.1 GiB，下段每批約 1.6 GiB，另需分數表和約 1 GiB 暫存空間。下段可加 `--jobs 2` 同時跑兩批。

[094 的驗證器](studies/ford/verify.py) 在每份邊界保存一整條新舊位置取捨曲線，單批主表最多約 4.03 GiB，另需曲線表與暫存檔。重算要數小時，記憶體足夠時可加 `--jobs 2` 同時跑兩批下段。

### 兩億多種末層怎麼驗？

[末層分類](studies/plume/README.md)先以 BFS 驗證 2,961 張半盤與 8,944 張整盤，核對半盤接合及可刪去的末層格，再以兩種方法計數。重建時只需儲存集合族的決策圖。沒有逐一產生兩億張完整盤面。

## 只打包一篇

若已用 Git 複製整個倉庫，可在根目錄執行下列指令。把 `summit` 換成[索引](INDEX.md)中的目錄名即可。這會使用當前提交的版本。單篇 ZIP 僅包含該目錄。若要跟著跨篇連結閱讀，或重跑會用到其他篇圖庫和程式的驗證，請保留完整倉庫。

```bash
mkdir -p dist
git archive --format=zip --prefix=summit/ -o dist/summit.zip HEAD:studies/summit
```

若只想看互動圖，下載完整倉庫後用瀏覽器開啟 [index.html](index.html)。請保留原始目錄結構。部分互動圖需支援 DecompressionStream 的瀏覽器。
