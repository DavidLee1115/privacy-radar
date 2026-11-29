import React, { useEffect, useMemo, useState } from "react";
import * as OpenCC from "opencc-js";

const t2s = OpenCC.Converter({ from: "tw", to: "cn" });
type LangMode = "zh-Hant" | "zh-Hans" | "en";

interface EvidenceQuote {
  topic: string;
  quote: string;
}

interface VendorAudit {
  slug: string;
  name: string;
  category: string;
  homepage_url: string;
  tagline: string;
  privacy_url: string | null;
  terms_url: string | null;
  ai_training_stance: string;
  opt_out_available: string;
  zero_data_retention: boolean;
  sells_personal_data: string;
  privacy_grade: "A" | "B" | "C" | "D" | "F";
  compliance_badges: string[];
  ai_clause_zh: string;
  ai_clause_en: string;
  retention_zh: string;
  retention_en: string;
  verdict_zh: string;
  verdict_en: string;
  red_flags: string[];
  green_flags: string[];
  evidence_quotes: EvidenceQuote[];
}

interface PrivacyPayload {
  updated_at: string;
  stats: {
    total_vendors: number;
    never_trains: number;
    trains_some_or_default: number;
    ambiguous: number;
    zdr_mentioned: number;
    grade_a_or_b: number;
    grade_d_or_f: number;
  };
  categories: string[];
  vendors: VendorAudit[];
}

const STANCE_LABELS: Record<string, { zh: string; en: string; tone: "green" | "amber" | "red" | "neutral" }> = {
  never_trains_on_customer_data: { zh: "明確不拿客戶資料訓練 AI", en: "Never Trains on Customer Data", tone: "green" },
  opt_in_only: { zh: "僅主動同意（Opt-in）才訓練", en: "Opt-in Only for Training", tone: "green" },
  trains_by_default_with_opt_out: { zh: "預設訓練（提供 Opt-out）", en: "Trains by Default (Opt-out)", tone: "amber" },
  trains_on_free_or_consumer_tiers: { zh: "免費／個人版用於訓練", en: "Trains on Free / Consumer Tiers", tone: "amber" },
  trains_without_clear_opt_out: { zh: "允許訓練且無明確退出權", en: "Trains Without Clear Opt-out", tone: "red" },
  ambiguous_or_not_disclosed: { zh: "條款未明言 AI 訓練邊界", en: "Ambiguous / Not Disclosed", tone: "neutral" },
};

export default function App() {
  const [lang, setLang] = useState<LangMode>("zh-Hant");
  const [data, setData] = useState<PrivacyPayload | null>(null);
  const [query, setQuery] = useState("");
  const [stanceFilter, setStanceFilter] = useState("ALL");
  const [gradeFilter, setGradeFilter] = useState("ALL");
  const [catFilter, setCatFilter] = useState("ALL");
  const [expanded, setExpanded] = useState<string | null>(null);

  const tx = (zhHant: string, en: string) => (lang === "en" ? en : lang === "zh-Hans" ? t2s(zhHant) : zhHant);
  const zhOnly = (zhHant: string) => (lang === "zh-Hans" ? t2s(zhHant) : zhHant);

  useEffect(() => {
    const base = (import.meta.env.BASE_URL || "./").replace(/\/+$/, "");
    fetch(`${base}/data/privacy.json`)
      .then((r) => r.json())
      .then((d) => setData(d as PrivacyPayload));
  }, []);

  const filtered = useMemo(() => {
    if (!data) return [];
    const q = query.trim().toLowerCase();
    return data.vendors.filter((v) => {
      if (stanceFilter !== "ALL" && v.ai_training_stance !== stanceFilter) return false;
      if (gradeFilter !== "ALL" && v.privacy_grade !== gradeFilter) return false;
      if (catFilter !== "ALL" && v.category !== catFilter) return false;
      if (q) {
        const hay = `${v.name} ${v.category} ${v.tagline} ${v.verdict_zh} ${v.verdict_en} ${v.ai_clause_zh} ${v.ai_clause_en}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });
  }, [data, query, stanceFilter, gradeFilter, catFilter]);

  if (!data) {
    return (
      <div className="page">
        <p>{tx("正在載入 AI 隱私與模型訓練條款檔案庫…", "Loading AI privacy & model-training clauses archive…")}</p>
      </div>
    );
  }

  return (
    <div className="page">
      <nav className="eco-bar" aria-label="Open Data Series">
        <span style={{ fontWeight: 700, fontFamily: "var(--font-mono)", fontSize: 11.5 }}>
          OPEN DATA SERIES
        </span>
        <div className="eco-links">
          <a href="https://davidlee1115.github.io/rebuttal-atlas/">RebuttalAtlas (18.5k ICLR)</a>
          <a href="https://davidlee1115.github.io/price-radar/">PriceRadar (231 SaaS)</a>
          <a href="https://davidlee1115.github.io/privacy-radar/" className="current">PrivacyRadar (216 Audits)</a>
          <a href="https://github.com/DavidLee1115/indie-atlas" target="_blank" rel="noreferrer">Indie Atlas (3.8k)</a>
        </div>
      </nav>

      <header className="masthead">
        <div>
          <div className="kicker">GLOBAL SAAS & AI DEV TOOLS · PRIVACY & TRAINING CLAUSE AUDIT</div>
          <h1>{tx("AI 隱私與訓練條款雷達 · PrivacyRadar", "PrivacyRadar · AI Training & Data Policy Audit")}</h1>
          <p className="subtitle">
            {tx(
              "逐家實測掃描全球熱門 AI 開發與 SaaS 產品公開 Privacy Policy 與 Terms of Service：誰明確承諾不訓練模型、誰預設拿免費版資料訓練、誰支援 Zero Data Retention，每項判定均附條款原文引證。",
              "Evidence-backed audit of public Privacy Policies and Terms of Service across top AI & SaaS tools: model-training defaults, opt-out rights, zero data retention, and verbatim legal quotes."
            )}
          </p>
        </div>
        <div className="lang-switch">
          <button className={lang === "zh-Hant" ? "active" : ""} onClick={() => setLang("zh-Hant")}>繁</button>
          <button className={lang === "zh-Hans" ? "active" : ""} onClick={() => setLang("zh-Hans")}>简</button>
          <button className={lang === "en" ? "active" : ""} onClick={() => setLang("en")}>EN</button>
        </div>
      </header>

      <section className="kpi-grid">
        <div className="kpi-card">
          <div className="kpi-label">{tx("已審計全球 SaaS", "Audited SaaS Tools")}</div>
          <div className="kpi-value">{data.stats.total_vendors}</div>
          <div className="kpi-sub">{tx("全附公開隱私／條款原連結", "Grounded in public legal docs")}</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">{tx("明確不訓練／僅 Opt-in", "No Training / Opt-in")}</div>
          <div className="kpi-value green">{data.stats.never_trains}</div>
          <div className="kpi-sub">{tx(`其中 ${data.stats.zdr_mentioned} 家提及 Zero Data Retention`, `${data.stats.zdr_mentioned} mention Zero Data Retention`)}</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">{tx("會訓練（預設或免費版）", "Trains (Default / Free)")}</div>
          <div className="kpi-value red">{data.stats.trains_some_or_default}</div>
          <div className="kpi-sub">{tx("採購與貼碼前務必核對 Opt-out", "Verify opt-out before sharing code")}</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">{tx("條款未明言 AI 訓練", "Ambiguous / Undisclosed")}</div>
          <div className="kpi-value amber">{data.stats.ambiguous}</div>
          <div className="kpi-sub">{tx(`A/B 評級 ${data.stats.grade_a_or_b} 家 · D/F ${data.stats.grade_d_or_f} 家`, `Grade A/B: ${data.stats.grade_a_or_b} · D/F: ${data.stats.grade_d_or_f}`)}</div>
        </div>
      </section>

      <div className="method-box">
        <strong>{tx("審計口徑與可信度聲明：", "Methodology & Scope Disclaimer: ")}</strong>
        {tx(
          "本檔案庫嚴格依據 2026-11-29 抓取的各廠商公開 Privacy Policy 與 Terms of Service 原文進行評級（所有 D/F 高風險評級均經中度推理複核，避免將一般官網訪客條款誤判為 F 級）。企業版 DPA、獨立產品附加條款（如 Copilot Business / Enterprise）可能提供更嚴格的不訓練保障，採購前請點開每家附帶的原頁連結核對。",
          "All grades strictly reflect public Privacy Policy & Terms of Service pages captured on 2026-11-29 (every D/F grade underwent a second-pass reasoning review to eliminate false positives on generic website-visitor terms). Enterprise DPAs and product-specific addenda (e.g., Copilot Business / Enterprise) may offer stricter no-training guarantees — always verify via the linked official URLs."
        )}
      </div>

      <div className="filters-bar">
        <input
          type="search"
          placeholder={tx("搜尋廠商名稱、AI 訓練條款、資料保留或合規標籤…", "Search vendor, AI training stance, retention, or compliance…")}
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
        <select value={stanceFilter} onChange={(e) => setStanceFilter(e.target.value)}>
          <option value="ALL">{tx("全部 AI 訓練立場", "All AI Training Stances")}</option>
          {Object.entries(STANCE_LABELS).map(([k, v]) => (
            <option key={k} value={k}>{lang === "en" ? v.en : zhOnly(v.zh)}</option>
          ))}
        </select>
        <select value={gradeFilter} onChange={(e) => setGradeFilter(e.target.value)}>
          <option value="ALL">{tx("全部評級", "All Grades")}</option>
          {["A", "B", "C", "D", "F"].map((g) => (
            <option key={g} value={g}>{tx(`評級 ${g}`, `Grade ${g}`)}</option>
          ))}
        </select>
        <select value={catFilter} onChange={(e) => setCatFilter(e.target.value)}>
          <option value="ALL">{tx("全部分類", "All Categories")}</option>
          {data.categories.map((c) => (
            <option key={c} value={c}>{zhOnly(c)}</option>
          ))}
        </select>
      </div>

      <div style={{ fontSize: 13, color: "var(--ink-muted)", marginBottom: 12 }}>
        {tx(`共篩選出 ${filtered.length} 家 SaaS 條款審計報告`, `${filtered.length} SaaS audits shown`)}
      </div>

      {filtered.map((v) => {
        const st = STANCE_LABELS[v.ai_training_stance] || STANCE_LABELS.ambiguous_or_not_disclosed;
        const isOpen = expanded === v.slug;
        return (
          <article key={v.slug} className="vendor-card">
            <div className="vendor-top">
              <div style={{ display: "flex", gap: 12, alignItems: "flex-start" }}>
                <span className={`grade-badge grade-${v.privacy_grade}`}>{v.privacy_grade}</span>
                <div>
                  <h3 className="vendor-title">{v.name}</h3>
                  <div className="meta-row">
                    <span className={`pill ${st.tone}`}>{lang === "en" ? st.en : zhOnly(st.zh)}</span>
                    <span className="pill neutral">{zhOnly(v.category)}</span>
                    {v.zero_data_retention && <span className="pill green">ZDR</span>}
                    {v.compliance_badges.map((b) => (
                      <span key={b} className="pill neutral">{b}</span>
                    ))}
                    {v.privacy_url && (
                      <a href={v.privacy_url} target="_blank" rel="noreferrer" style={{ fontSize: 12 }}>
                        Privacy ↗
                      </a>
                    )}
                    {v.terms_url && (
                      <a href={v.terms_url} target="_blank" rel="noreferrer" style={{ fontSize: 12 }}>
                        Terms ↗
                      </a>
                    )}
                  </div>
                </div>
              </div>
              <button
                onClick={() => setExpanded(isOpen ? null : v.slug)}
                style={{
                  padding: "6px 12px", border: "1px solid var(--border-strong)", borderRadius: 6,
                  background: "var(--bg)", cursor: "pointer", fontSize: 12.5, fontWeight: 600,
                }}
              >
                {isOpen ? tx("收合原文引證", "Hide Clauses") : tx("檢視條款原句", "Inspect Quotes")}
              </button>
            </div>

            <p style={{ margin: "8px 0 6px", fontSize: 14 }}>{lang === "en" ? v.verdict_en : zhOnly(v.verdict_zh)}</p>
            <div className="clause-box">
              <strong>{tx("AI 訓練條款：", "AI Training Clause: ")}</strong>
              {lang === "en" ? v.ai_clause_en : zhOnly(v.ai_clause_zh)}
            </div>

            {isOpen && (
              <>
                <div className="clause-box">
                  <strong>{tx("資料保留與刪除：", "Retention & Deletion: ")}</strong>
                  {lang === "en" ? v.retention_en : zhOnly(v.retention_zh)}
                </div>
                <div className="flags-grid">
                  {v.green_flags.length > 0 && (
                    <div className="flag-list green">
                      <strong>{tx("加分保障", "Green Flags")}</strong>
                      <ul>
                        {v.green_flags.map((f, i) => <li key={i}>{zhOnly(f)}</li>)}
                      </ul>
                    </div>
                  )}
                  {v.red_flags.length > 0 && (
                    <div className="flag-list red">
                      <strong>{tx("風險留意", "Red Flags")}</strong>
                      <ul>
                        {v.red_flags.map((f, i) => <li key={i}>{zhOnly(f)}</li>)}
                      </ul>
                    </div>
                  )}
                </div>
                {v.evidence_quotes.map((eq, i) => (
                  <div key={i} className="clause-box" style={{ fontSize: 12.5, color: "var(--ink-muted)" }}>
                    <span className="pill neutral" style={{ marginRight: 6 }}>{eq.topic}</span>
                    "{eq.quote}"
                  </div>
                ))}
              </>
            )}
          </article>
        );
      })}
    </div>
  );
}
