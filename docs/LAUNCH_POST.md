# 我花 US$1.25 做完 216 家全球 AI 與 SaaS 工具的雙輪隱私條款審計，發現 78% 至今仍未寫明是否拿你的資料訓練模型

開發者和團隊每天都在把程式碼、客戶資料、會議逐字稿貼進各種 SaaS 與 AI 工具裡，但幾乎沒有人有時間逐字讀完幾百份動輒數萬字的 Privacy Policy 與 Terms of Service。

於是我直接複用 `PriceRadar` 的全球主流與 AI 開發工具名單，抓取 **238 家官網公開的 Privacy Policy 與 Terms of Service**（實測成功抓通 **220 家**，其中 **200 家同時抓到隱私政策＋服務條款**），再採用**雙輪驗證審計（Two-Pass Evidence Audit）**：
1. **第一輪（US$1.07）**：用 `gpt-6.1-terra` 5 折 Batch API 對 216 家公開條款做結構化抽取與原文引證（Verbatim Quotes）。
2. **第二輪（US$0.18）**：用 `gpt-6.1-terra (reasoning=medium)` 對所有初評 D / F 的 17 家產品逐一複核，剔除把「一般官網行銷訪客條款」誤判為「拿客戶產品資料訓練 AI」的假警報。

總計只花了 **US$1.25**，做成一個零伺服器成本、支援 `繁 | 简 | EN` 三語切換的開源情報站：**「AI 隱私與訓練條款雷達 · PrivacyRadar」**。每一家產品的立場分類、B–F 評級與紅綠旗標，全部附上**公開原文引句（Verbatim Quote）**與原始條款連結供人工核對。

---

## 掃完 216 家全球 SaaS 公開條款後，最關鍵的 4 個發現

1. **78.2%（169 / 216 家）至今仍「未明言 AI 模型訓練邊界」**
   絕大多數 SaaS 條款仍停留在前 AI 時代的籠統寫法（例如廣泛保留「用於改善與優化我們的服務」的權利），既沒有明確承諾不訓練模型，也沒有列出 Opt-out 路徑——這正是企業採購與法務審核最大的灰色地帶。

2. **明確承諾「絕不拿客戶資料訓練／僅 Opt-in 才訓練」的廠商僅佔 10.2%（22 家）**
   包含 `Amplitude`、`Basecamp`、`Fireflies.ai`、`FlutterFlow`、`folk`、`LiveKit Cloud`、`Mintlify`、`n8n Cloud`、`Pieces`、`Readwise`、`Todoist`、`UploadThing`、`OpenRouter`、`Amp`、`Fireworks AI`、`Together AI` 等（15 家絕不訓練＋7 家僅 Opt-in）；其中更有 **12 家**在公開條款明確提及 **Zero Data Retention（ZDR，零資料保留）**。

3. **25 家明確寫明會用於模型訓練，經雙輪複核後僅 9 家落在 D / F 風險檔（8 家 D、1 家 F）**
   - **預設訓練但提供 Opt-out（14 家）**：例如 `ChatGPT`、`Claude`、`Bolt.new`、`Deepgram`、`Glide`、`Mistral AI` 等，使用前記得在設定關閉訓練開關或改用 API / 企業方案。
   - **僅免費／個人版用於訓練（3 家）**、以及 **8 家**在已抓取的公開標準條款中仍缺乏清楚的 Opt-out 路徑（評級 D：`Ahrefs`、`Apollo.io`、`Exa`、`GitHub`、`Otter.ai`、`Snowflake`、`Suno`；唯一維持 F 級的 `Spline` 在公開條款中明載授權第三方 AI 訓練且未提供退出機制）。

4. **雙輪複核本身就是最值得分享的教訓：LLM 初評很容易把一般官網條款誤判為 F**
   初審時有 12 家被標成 F，經過 `reasoning=medium` 第二輪逐條核對後，發現像 `Cloudflare`、`Datadog`、`E2B`、`GitHub Copilot`、`Help Scout` 只是公開條款未涵蓋產品專屬 DPA 或僅寫了標準服務改善條款，因此全數校正為 C（模糊／未揭露）而非不公平的 F——**做開源審計站，寧可保守標「未明言」，也絕不能冤枉任何一家廠商**。

---

## 這個開源情報站裡有什麼？

- **216 家 AI 訓練立場總覽與雙輪校準評級**：依「明確不訓練 / 僅 Opt-in / 預設訓練可退出 / 免費版訓練 / 無明確退出權 / 條款模糊」與評級一鍵篩選。
- **ZDR（零資料保留）與合規徽章（GDPR / CCPA / SOC 2 / HIPAA）篩檢**。
- **逐家展開原文引證與紅綠旗標**：直接附上 Privacy Policy 與 Terms of Service 原網址與關鍵法律條文原句。
- **方法論與適用範圍聲明**：明確標註快照日期（2026-11-29）、僅涵蓋公開網頁條款（不含企業專屬 DPA / MSA），並提供 GitHub Issue 勘誤入口。

---

## 成本透明公開（總計僅 US$1.25）

| 階段 | 範圍與方式 | 實際花費 |
| :--- | :--- | ---: |
| 238 家公開 Privacy Policy ＋ Terms of Service 抓取 | 本機自動連結探測與高訊號條款節錄（220 家成功） | US$0.00 |
| 第一輪：216 家完整雙語條款審計與原文引證抽取 | `gpt-6.1-terra` Batch API（5 折） | US$1.07 |
| 第二輪：17 家初評 D / F 條款深度複核與去誤報校正 | `gpt-6.1-terra (reasoning=medium)` | US$0.18 |
| **合計** | **216 家全球 SaaS 隱私與 AI 訓練雙輪審計庫** | **US$1.25** |

> 線上體驗：https://davidlee1115.github.io/privacy-radar/  
> 開源倉庫：https://github.com/DavidLee1115/privacy-radar
