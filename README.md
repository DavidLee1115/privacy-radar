# AI 隱私與訓練條款雷達 · PrivacyRadar

> 逐家實測掃描全球 **216 款熱門 AI 開發與 SaaS 產品**公開 Privacy Policy 與 Terms of Service：拆解誰明確承諾不拿客戶資料訓練模型、誰預設訓練但提供 Opt-out、誰支援 Zero Data Retention（ZDR）、資料保留期與合規認證（GDPR / CCPA / SOC 2 / HIPAA），每項判定均附原文法律條款引證與原頁連結。

## 快速啟動

雙擊根目錄的 `啟動 PrivacyRadar.command`，或於終端機執行：

```bash
cd web && npm install && npm run build && npm run preview
# 開啟 http://127.0.0.1:4182
```

## 資料管線

```bash
# 1. 抓取 238 家全球 SaaS 公開 Privacy Policy 與 Terms of Service（零 API 成本）
python3 pipeline/crawl_policies.py --workers 3

# 2. 預估並送出 5 折 OpenAI Batch API 條款審計（實測僅 US$1.07）
python3 pipeline/analyze_batch.py --dry-run
python3 pipeline/analyze_batch.py --action submit

# 3. 收割結果並匯出靜態 JSON
python3 pipeline/analyze_batch.py --action collect --batch-id <batch_id>
python3 pipeline/export_privacy.py
```
