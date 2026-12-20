# 糰子大家族研究年表

[研究首頁](../../README.md) · [選一條路線](../README.md) · [主題索引](../../INDEX.md) · [待解問題](../../OPEN_PROBLEMS.md) · [參與研究](../../CONTRIBUTING.md)

共 106 份紀錄。點編號讀原文，點「建議先讀」回到相關工作。每篇的左右箭頭按年表排列，跨主題時不表示論證相依。

初次公開時，001 至 086 一併匯入。這段年表依早期研究檔、驗證包、工作紀錄與文中引用重建，日期按臺灣時間歸檔。跨日的 003 按驗證包完成日，036 按首次成果日期。024–025、055–057、058–059 各為同批工作，先後採編輯順序。

編號一經分配就保留。[年表原始資料](catalog.tsv) · [新增一篇的方法](../../CONTRIBUTING.md)

## 2026-12-14

| 編號與文章 | 這一步做了什麼 | 建議先讀 |
|---|---|---|
| <a id="s001"></a>[001 density](../density/README.md) | 在百萬格盤面跑 BFS，區分單張盤面成績和可無限放大的下界。 | — |
| <a id="s002"></a>[002 sixth](../sixth/README.md) | 找到 55 × 71 的小圖，計入接線成本後仍超過六分之一。 | [001](../density/README.md) |

## 2026-12-15

| 編號與文章 | 這一步做了什麼 | 建議先讀 |
|---|---|---|
| <a id="s003"></a>[003 bounds](../bounds/README.md) | 下界推到 17.2458% 以上，並證出全域上界 4/15。 | [002](../sixth/README.md) |
| <a id="s004"></a>[004 graft](../graft/README.md) | 用最小割挑出適合移植的分支，讓兩個構造互補。 | [003](../bounds/README.md) |
| <a id="s005"></a>[005 joints](../joints/README.md) | 把每次拼接的額外得分一起算進漸近下界。 | [004](../graft/README.md) |
| <a id="s006"></a>[006 windows](../windows/README.md) | 按中心與目標的相鄰方式分組，用小視窗限制全域密度。 | [003](../bounds/README.md)、[005](../joints/README.md) |
| <a id="s007"></a>[007 flow](../flow/README.md) | 要求相鄰視窗的重疊部分一致，排除無法同時出現的高分組合。 | [006](../windows/README.md) |
| <a id="s008"></a>[008 overlap](../overlap/README.md) | 要求九個相鄰視窗都能拼成同一張局部圖。 | [007](../flow/README.md) |
| <a id="s009"></a>[009 strips](../strips/README.md) | 固定高度，求峰值隨長邊增長的漸近階。 | [008](../overlap/README.md) |
| <a id="s010"></a>[010 width](../width/README.md) | 研究短邊多高時，單一回合能占全圖固定比例。 | [009](../strips/README.md) |
| <a id="s011"></a>[011 ancestors](../ancestors/README.md) | 多追溯兩步，把最短路的必要條件放進視窗。 | [008](../overlap/README.md) |
| <a id="s012"></a>[012 limit](../limit/README.md) | 證明正方形的角落起點和自由起點有相同的漸近極限。 | [010](../width/README.md)、[011](../ancestors/README.md) |
| <a id="s013"></a>[013 crossings](../crossings/README.md) | 定量限制短邊只與長邊對數同階時能達到的密度。 | [010](../width/README.md)、[012](../limit/README.md) |
| <a id="s014"></a>[014 marked](../marked/README.md) | 追蹤同一個岔路能否同時供應兩顆末層糰子。 | [011](../ancestors/README.md) |
| <a id="s015"></a>[015 neighbors](../neighbors/README.md) | 核算多條支線共用同一入口時需要的路。 | [014](../marked/README.md) |
| <a id="s016"></a>[016 radii](../radii/README.md) | 把五步和七步的祖先限制放進同一份上界證明。 | [015](../neighbors/README.md) |
| <a id="s017"></a>[017 passing](../passing/README.md) | 補充構造。保留八個模組與接縫資料，可獨立核對下界。 | [005](../joints/README.md) |
| <a id="s018"></a>[018 squaretree](../squaretree/README.md) | 從分岔的代價估計整棵最短路樹需要的總長。 | [011](../ancestors/README.md) |
| <a id="s019"></a>[019 treebounds](../treebounds/README.md) | 合併樹長估計與局部限制，構造的下界也突破 18%。 | [018](../squaretree/README.md)、[016](../radii/README.md) |
| <a id="s020"></a>[020 witness](../witness/README.md) | 檢查所有分支能否同意一顆糰子的最後兩步。 | [019](../treebounds/README.md) |
| <a id="s021"></a>[021 vacant](../vacant/README.md) | 補充構造。換一組模組後，下界超過 18.0576%。 | [005](../joints/README.md)、[020](../witness/README.md) |
| <a id="s022"></a>[022 rate](../rate/README.md) | 讓邊界出口向兩側移動，縮小有限圖與極限的誤差保證。 | [012](../limit/README.md)、[020](../witness/README.md) |
| <a id="s023"></a>[023 seams](../seams/README.md) | 逐一回溯七步，以共用分支間的相容性改善上界。 | [020](../witness/README.md)、[022](../rate/README.md) |
| <a id="s024"></a>[024 sixsteps](../sixsteps/README.md) | 在指定早期路網下算出末六步的最佳值，另給可放大的新構造。 | [023](../seams/README.md) |
| <a id="s025"></a>[025 signal](../signal/README.md) | 用 Thue–Morse 字串辨認時間差，給出極值的精確級數。 | [012](../limit/README.md)、[022](../rate/README.md) |
| <a id="s026"></a>[026 clocks](../clocks/README.md) | 只保留時間的餘數，估計無法辨別不同時刻的損失。 | [025](../signal/README.md) |
| <a id="s027"></a>[027 precision](../precision/README.md) | 給出指定誤差的算法，另研究指定起點和回合的極限。 | [025](../signal/README.md)、[022](../rate/README.md) |
| <a id="s028"></a>[028 nested](../nested/README.md) | 用重疊正方形推翻前篇關於局部同步誤差的猜想。 | [027](../precision/README.md) |
| <a id="s029"></a>[029 link](../link/README.md) | 證明出口排列能大幅改變把時間同步所需的空間。 | [028](../nested/README.md)、[022](../rate/README.md) |
| <a id="s030"></a>[030 relay](../relay/README.md) | 分析相鄰時間差與繞路空間的關係。 | [029](../link/README.md) |
| <a id="s031"></a>[031 late](../late/README.md) | 比較很晚的指定回合與自由選擇回合的密度。 | [030](../relay/README.md)、[027](../precision/README.md) |
| <a id="s032"></a>[032 branches](../branches/README.md) | 從精簡路網研究哪些最長路能同時出現。 | [031](../late/README.md)、[018](../squaretree/README.md) |
| <a id="s033"></a>[033 tilt](../tilt/README.md) | 全域上界首次嚴格低於四分之一。 | [032](../branches/README.md)、[015](../neighbors/README.md) |
| <a id="s034"></a>[034 rise](../rise/README.md) | 尋找舊構造再改善的限制，定位必須更早改動的部分。 | [024](../sixsteps/README.md)、[033](../tilt/README.md) |
| <a id="s035"></a>[035 diamond](../diamond/README.md) | 換用斜向分岔，證明漸近下界嚴格超過五分之一。 | [034](../rise/README.md)、[012](../limit/README.md) |
| <a id="s036"></a>[036 fold](../fold/README.md) | 把斜向模組接回正方形，並核對有限盤面的得分。 | [035](../diamond/README.md) |
| <a id="s037"></a>[037 atlas](../atlas/README.md) | 讓部分支線提早兩步完成，再由上一層補回時間。 | [036](../fold/README.md)、[035](../diamond/README.md) |
| <a id="s038"></a>[038 flex](../flex/README.md) | 產生兩張符合原賽面積限制且得分比例超過 20% 的盤面。 | [037](../atlas/README.md) |
| <a id="s039"></a>[039 ceiling](../ceiling/README.md) | 整合九張圖的構造，另把全域上界降到 24.9% 以下。 | [038](../flex/README.md)、[033](../tilt/README.md) |
| <a id="s040"></a>[040 seam](../seam/README.md) | 只改一張基本圖的轉彎，讓漸近下界超過 20.27%。 | [039](../ceiling/README.md)、[038](../flex/README.md) |
| <a id="s041"></a>[041 pivot](../pivot/README.md) | 把 16 張基本圖接成 96 層，留下第 54 顆的挑戰。 | [040](../seam/README.md) |
| <a id="s042"></a>[042 fiftyfour](../fiftyfour/README.md) | 指定條件下最多 53 顆，077 再檢查放寬入口的情形。 | [041](../pivot/README.md) |

## 2026-12-16

| 編號與文章 | 這一步做了什麼 | 建議先讀 |
|---|---|---|
| <a id="s043"></a>[043 cycles](../cycles/README.md) | 扣掉小四邊形造成的重複計數，收緊全域上界。 | [039](../ceiling/README.md) |
| <a id="s044"></a>[044 slope](../slope/README.md) | 量化連通圖形往外擴張時周長與洞的影響。 | [043](../cycles/README.md) |
| <a id="s045"></a>[045 routes](../routes/README.md) | 放寬最後兩步，再刪掉多餘中心，把上界降到 24% 以下。 | [044](../slope/README.md)、[018](../squaretree/README.md) |
| <a id="s046"></a>[046 arches](../arches/README.md) | 從局部形狀辨認哪些地方不可能形成洞。 | [045](../routes/README.md) |
| <a id="s047"></a>[047 lamps](../lamps/README.md) | 追蹤目標與岔路的距離，要求相鄰視窗對窗外格子的判斷一致。 | [046](../arches/README.md) |
| <a id="s048"></a>[048 terrace](../terrace/README.md) | 記下離核心的距離，限制每一圈邊界。 | [047](../lamps/README.md) |
| <a id="s049"></a>[049 ferry](../ferry/README.md) | 讓目標帶著座標回溯，經過同一路口仍能分開計數。 | [048](../terrace/README.md) |
| <a id="s050"></a>[050 compass](../compass/README.md) | 從兩個方向的距離變化推斷最近的核心點，檢查對角相接的視窗。 | [049](../ferry/README.md) |
| <a id="s051"></a>[051 lagoon](../lagoon/README.md) | 同時計入兩圈邊界能圍出的洞。 | [050](../compass/README.md) |
| <a id="s052"></a>[052 inlet](../inlet/README.md) | 合算四扇窗，讓相鄰角落的低分抵銷高分。 | [051](../lagoon/README.md) |
| <a id="s053"></a>[053 pearl](../pearl/README.md) | 檢查對角相接的視窗之間，路徑能否通過。 | [052](../inlet/README.md) |
| <a id="s054"></a>[054 dune](../dune/README.md) | 四扇窗中只有部分達到門檻時，利用相鄰兩窗的聯集收緊估計。 | [053](../pearl/README.md) |
| <a id="s055"></a>[055 stone](../stone/README.md) | 追到倒數第 21 步，全域上界降至 22.998953825%。 | [054](../dune/README.md)、[045](../routes/README.md) |
| <a id="s056"></a>[056 switches](../switches/README.md) | 找到任選兩個位置都可行、三個卻不能同選的例子。 | [045](../routes/README.md) |
| <a id="s057"></a>[057 overnight](../overnight/README.md) | 彙整 14 次上界估計。當時的下界後來由 076 改進。 | [055](../stone/README.md)、[041](../pivot/README.md) |
| <a id="s058"></a>[058 tricolor](../tricolor/README.md) | 證明只檢查成對相容時，最壞仍能保住三分之二，並給出達界例。 | [056](../switches/README.md) |
| <a id="s059"></a>[059 eight](../eight/README.md) | 固定原圖前段後，即使重畫最後八步也無法增加目標數。 | [041](../pivot/README.md) |
| <a id="s060"></a>[060 nine](../nine/README.md) | 將限制推進到最後九步，並找出重畫十步時的必要條件。 | [059](../eight/README.md) |
| <a id="s061"></a>[061 ten](../ten/README.md) | 算出最後十步的最佳交換率，附可達例子。 | [060](../nine/README.md) |
| <a id="s062"></a>[062 exchange](../exchange/README.md) | 分開計算外圍開放和保留接線空間兩種情況。 | [061](../ten/README.md) |
| <a id="s063"></a>[063 core](../core/README.md) | 保留入口與原斜框，淨增一顆至少要放棄 28 個舊目標。 | [062](../exchange/README.md) |
| <a id="s064"></a>[064 hinge](../hinge/README.md) | 將同一問題的必要損失從 28 提高到 88。 | [063](../core/README.md) |
| <a id="s065"></a>[065 crossing](../crossing/README.md) | 納入跨接縫的兩個出口，把必要損失提高到 116。 | [064](../hinge/README.md) |
| <a id="s066"></a>[066 still](../still/README.md) | 在該前段、入口與斜框下，重畫最後十步仍無法多拿一顆。 | [065](../crossing/README.md) |
| <a id="s067"></a>[067 delay](../delay/README.md) | 改追晚一回合的目標，估計接縫能提供多少支援。 | [066](../still/README.md) |
| <a id="s068"></a>[068 balance](../balance/README.md) | 合算內部與接縫，收緊晚一回合的上界。 | [067](../delay/README.md) |
| <a id="s069"></a>[069 ledger](../ledger/README.md) | 追蹤相鄰區域何時到達，核算跨區前驅的成本。 | [068](../balance/README.md) |
| <a id="s070"></a>[070 coupled](../coupled/README.md) | 先配對舊目標，再追蹤改圖時必須拆掉的配對。 | [069](../ledger/README.md) |
| <a id="s071"></a>[071 parity](../parity/README.md) | 在相同前段限制下證明晚一回合無法追平原峰值。 | [070](../coupled/README.md) |
| <a id="s072"></a>[072 bridge](../bridge/README.md) | 改看晚兩回合。一格共用邊就能讓指定配對從 122 增到 123。 | [071](../parity/README.md) |
| <a id="s073"></a>[073 tide](../tide/README.md) | 分類 13 個位置的全部 8,192 種開法，指定配對最多 124 顆。 | [072](../bridge/README.md) |

## 2026-12-17

| 編號與文章 | 這一步做了什麼 | 建議先讀 |
|---|---|---|
| <a id="s074"></a>[074 chain](../chain/README.md) | 在固定外框、留白和前 64 回合下，第 76 回合最多 462 顆。 | [073](../tide/README.md) |
| <a id="s075"></a>[075 strands](../strands/README.md) | 把多個八圖組接起來，研究有限開口怎樣分配最有效。 | [074](../chain/README.md)、[073](../tide/README.md) |
| <a id="s076"></a>[076 summit](../summit/README.md) | 同樣拿到 79 顆，兩支各提早兩回合，漸近下界提高至 20.278922534816666% 以上。 | [041](../pivot/README.md)、[037](../atlas/README.md) |
| <a id="s077"></a>[077 north](../north/README.md) | 解掉 076 的兩個小挑戰，也釐清放寬入口後第 54 顆的限制。 | [076](../summit/README.md)、[042](../fiftyfour/README.md) |
| <a id="s078"></a>[078 latch](../latch/README.md) | 在指定前段下，第 38 回合的 131 顆恰有 96 種位置集合。 | [077](../north/README.md) |
| <a id="s079"></a>[079 tern](../tern/README.md) | 放開第 23 回合，575 種可行配置中只有一種能達到 131 顆。 | [078](../latch/README.md) |
| <a id="s080"></a>[080 delta](../delta/README.md) | 固定第 23 回合，求出第 21 回合所有 144 種配置的最佳值。 | [079](../tern/README.md) |
| <a id="s081"></a>[081 reed](../reed/README.md) | 保留指定的 31 個外邊位置，放開第 23 回合後有 20 種配置能多拿一顆。 | [080](../delta/README.md) |
| <a id="s082"></a>[082 bay](../bay/README.md) | 探索外邊有缺口時，哪些配置仍能保住 127 顆。 | [081](../reed/README.md) |
| <a id="s083"></a>[083 cove](../cove/README.md) | 合併 96 種末層得到 143 個舊位置，推出 132 顆的必要條件。 | [082](../bay/README.md)、[078](../latch/README.md) |

## 2026-12-18

| 編號與文章 | 這一步做了什麼 | 建議先讀 |
|---|---|---|
| <a id="s084"></a>[084 shoal](../shoal/README.md) | 列完保留最多舊位置的末層，並證明 132 顆至少要 13 個新位置。 | [083](../cove/README.md) |
| <a id="s085"></a>[085 kite](../kite/README.md) | 額外讓一格有 4,462,764 種末層，讓兩格可得第五個新位置。 | [084](../shoal/README.md) |
| <a id="s086"></a>[086 plume](../plume/README.md) | 額外讓兩格的末層共 271,357,114 種，拿第六個新位置至少要讓三格。 | [085](../kite/README.md) |
| <a id="s087"></a>[087 sprout](../sprout/README.md) | 額外讓三格最多六個新位置，讓四格就能拿八個。144 種加枝都有上限公式與實盤。 | [086](../plume/README.md)、[084](../shoal/README.md) |
| <a id="s088"></a>[088 loft](../loft/README.md) | 把高分視窗從 4×4 逐層拼到 7×7，將全域上界降至 22.9848828125%。 | [055](../stone/README.md)、[052](../inlet/README.md) |
| <a id="s089"></a>[089 harbor](../harbor/README.md) | 放開第 23 回合和外邊，144 種加枝的最高分與保留指定 31 格時相同。斜框最多 131 顆。 | [087](../sprout/README.md)、[081](../reed/README.md)、[080](../delta/README.md) |
| <a id="s090"></a>[090 nook](../nook/README.md) | 從相鄰兩窗重建缺角，將 4,741 類帶缺角的高分窗送進下一輪。全域上界降至 22.979296875%。 | [088](../loft/README.md)、[055](../stone/README.md) |
| <a id="s091"></a>[091 crest](../crest/README.md) | 第 97 層多 4 顆，列完到第 352 層尺度的 557 次刷新。任意樹形的家族界鎖定 105 位小數。 | [076](../summit/README.md)、[041](../pivot/README.md) |
| <a id="s092"></a>[092 wharf](../wharf/README.md) | 七組加枝的 85 種配對列完所有等號。額外讓 31 格可換 35 新，讓 37 格可換 40 新。 | [089](../harbor/README.md)、[087](../sprout/README.md) |
| <a id="s093"></a>[093 lantern](../lantern/README.md) | 第 21 回合的 575 種排法都能接到最後。每缺一個原位，末層上限就少一顆，九種排法達標。 | [089](../harbor/README.md)、[079](../tern/README.md) |
| <a id="s094"></a>[094 ford](../ford/README.md) | 列出 132 種讓格數的完整答案。末層最多有 69 個新位置，兩種分配必經同一段路，方向相反。 | [092](../wharf/README.md)、[093](../lantern/README.md) |

## 2026-12-19

| 編號與文章 | 這一步做了什麼 | 建議先讀 |
|---|---|---|
| <a id="s095"></a>[095 entropy](../entropy/README.md) | 用二元熵估計任意 BFS 樹的分岔代價。逼近最佳密度時，每一段跨度夠大的尺度都要有足夠多的祖先。 | [018](../squaretree/README.md)、[012](../limit/README.md)、[091](../crest/README.md) |
| <a id="s096"></a>[096 sectors](../sectors/README.md) | 固定 64 個目標，求出距離 98 至 106 的五個最少格數。每一個最省格的方案都必須左右分組。 | [032](../branches/README.md)、[095](../entropy/README.md) |
| <a id="s097"></a>[097 river](../river/README.md) | 用兩個入口限制接線，算出 4,371 款基本圖在等比例放大模型下的最小外框。兩種路網恰好足夠。 | [096](../sectors/README.md)、[091](../crest/README.md) |

## 2026-12-20

| 編號與文章 | 這一步做了什麼 | 建議先讀 |
|---|---|---|
| <a id="s098"></a>[098 panes](../panes/README.md) | 解答 Q4b。由最後三步的衝突與逐圈面積計費，七格窗給出 22.96907487890625% 的全域上界。 | [090](../nook/README.md)、[045](../routes/README.md)、[048](../terrace/README.md) |
| <a id="s099"></a>[099 assembly](../assembly/README.md) | 解答 Q3。將 32 張基本圖拼成同步八圖，下界超過 20.38123%。再給出六個各自足以達到 20.4% 的小圖問題。 | [040](../seam/README.md)、[091](../crest/README.md)、[098](../panes/README.md) |
| <a id="s100"></a>[100 frontiers](../frontiers/README.md) | 解答 Q1d。新舊位置恰有 6,259 種非零配對。分類四組高分末層，並讓每張實盤可以按編號取出。 | [094](../ford/README.md)、[089](../harbor/README.md)、[099](../assembly/README.md) |
| <a id="s101"></a>[101 rewire](../rewire/README.md) | 保住 67 新，途中可少留零、一、兩個舊位置，所需步長分別是 67、62、52。列出最短改法與可核對的距離下界。 | [100](../frontiers/README.md) |
| <a id="s102"></a>[102 exits](../exits/README.md) | 兩種框合計 296 種滿分末層，實盤可分區剪貼。每步保分換四顆就能走遍同框清單，換五顆也走不出去。求出任意步長下的換圖距離。 | [099](../assembly/README.md)、[100](../frontiers/README.md) |
| <a id="s103"></a>[103 branching](../branching/README.md) | 把方形分岔樹的覆蓋係數降到 8/7，給出最佳樹長的有限逼近算法，並求直線上同步抵達的費用曲線。 | [018](../squaretree/README.md)、[028](../nested/README.md)、[095](../entropy/README.md)、[098](../panes/README.md) |
| <a id="s104"></a>[104 passage](../passage/README.md) | 共用等待路讓兩側同時得分。從冪次目標反求最少高度，統一高度趨於無限且小於對數階的長廊。 | [103](../branching/README.md)、[099](../assembly/README.md)、[010](../width/README.md)、[013](../crossings/README.md) |
| <a id="s105"></a>[105 heights](../heights/README.md) | 給出所有固定高度的峰值首項、指定回合與可走格限制下的過渡公式，以及大長方形最晚回合的精確值。 | [104](../passage/README.md)、[099](../assembly/README.md)、[031](../late/README.md) |
| <a id="s106"></a>[106 logarithm](../logarithm/README.md) | 對任意固定正對數高度，共用等待路至少保住最佳值的 85.29%。再加入指定回合和可走格限制，求極窄區間的第二項。 | [104](../passage/README.md)、[105](../heights/README.md)、[103](../branching/README.md) |
