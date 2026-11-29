# 我花 US$1.07 掃完 216 家全球 AI 與 SaaS 工具的隱私與服務條款，發現 77% 根本沒寫清楚會不會拿你的資料訓練模型

開發者和團隊每天都在把程式碼、客戶資料、會議逐字稿貼進各種 SaaS 與 AI 工具裡，但幾乎沒有人有時間逐字讀完幾百份動輒數萬字的 Privacy Policy 與 Terms of Service。

於是我直接複用 `PriceRadar` 的全球主流與 AI 開發工具名單，爬了 **238 家官網公開的 Privacy Policy 與 Terms of Service**（實測成功抓通 **220 家**，其中 **200 家同時抓到隱私政策＋服務條款**），再用 OpenAI `gpt-6.1-terra` 5 折 Batch API 逐家做證據級條款審計，總計只花了 **US$1.07**，做成一個零伺服器成本、支援 `繁 | 简 | EN` 三語切換的開源情報站：**「AI 隱私與訓練條款雷達 · PrivacyRadar」**。

每一家產品的立場分類、A–F 評級與紅綠旗標，全部附上**公開原文引句（Verbatim Quote）**與原始條款連結供人工核對。

---

## 掃完 216 家全球 SaaS 公開條款後，最震撼的 4 個發現

1. **77.3%（167 / 216 家）至今仍「未明言 AI 模型訓練邊界」**
   絕大多數 SaaS 條款仍停留在前 AI 時代的籠統寫法（例如廣泛保留「用於改善與優化我們的服務」的權利），既沒有明確承諾不訓練模型，也沒有列出 Opt-out 路徑——這也是企業採購與法務審核最大的灰色地帶。

2. **明確承諾「絕不拿客戶資料訓練／僅 Opt-in 才訓練」的廠商僅佔 10.2%（22 家）**
   包含 `Amplitude`、`Basecamp`、`Fireflies.ai`、`FlutterFlow`、`folk`、`LiveKit Cloud`、`Mintlify`、`n8n Cloud`、`Pieces`、`Readwise`、`Todoist`、`UploadThing`、`OpenRouter`、`Amp`、`Fireworks AI`、`Together AI` 等；其中更有 **12 家**在公開條款明確提及 **Zero Data Retention（ZDR，零資料保留）**。

3. **27 家明確寫明會用於模型訓練，其中 10 家在公開條款中缺乏清楚的退出權（Opt-out）**
   - **預設訓練但提供 Opt-out（14 家）**：例如 `ChatGPT`、`Claude`、`Bolt.new`、`Deepgram`、`Glide`、`Mistral AI` 等，使用前記得先去設定關閉訓練開關或改用 API / 企業方案。
   - **僅免費／個人版用於訓練（3 家）**、以及 **10 家**在抓到的公開條款中允許廣泛訓練或缺乏明確 Opt-out 說明。

4. **透明合規與資料刪除權正在成為新世代 AI 開發基礎設施的差異化賣點**
   許多面向開發者的 AI 推論與沙盒工具（如 `Fireworks AI`、`Together AI`、`OpenRouter`、`Amp`、`Pieces`）已把「零資料保留（ZDR）」與「預設不訓練」直接寫進公開條款首屏，明顯比傳統 SaaS 更快回應開發者的隱私焦慮。

---

## 這個開源情報站裡有什麼？

- **216 家 AI 訓練立場總覽與 A–F 評級**：依「明確不訓練 / 僅 Opt-in / 預設訓練可退出 / 免費版訓練 / 無明確退出權 / 條款模糊」與評級一鍵篩選。
- **ZDR（零資料保留）與合規徽章（GDPR / CCPA / SOC 2 / HIPAA）篩檢**。
- **逐家展開原文引證與紅綠旗標**：直接附上 Privacy Policy 與 Terms of Service 原網址與關鍵法律條文原句。
- **三語切換（`繁 | 简 | EN`）＋零伺服器成本純靜態架構**。

---

## 成本透明公開（總計僅 US$1.07）

| 階段 | 範圍與方式 | 實際花費 |
| :--- | :--- | ---: |
| 238 家公開 Privacy Policy ＋ Terms of Service 抓取 | 本機自動連結探測與高訊號條款節錄（220 家成功） | US$0.00 |
| 216 家完整雙語條款審計與原文引證抽取 | `gpt-6.1-terra` Batch API（5 折） | US$1.07 |
| **合計** | **216 家全球 SaaS 隱私與 AI 訓練審計庫** | **US$1.07** |

> 線上體驗：https://davidlee1115.github.io/privacy-radar/  
> 開源倉庫：https://github.com/DavidLee1115/privacy-radar
