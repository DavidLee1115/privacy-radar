#!/usr/bin/env python3
"""50%-off OpenAI Batch API analyzer for PrivacyRadar (AI Training & Privacy Clauses Audit across 238 SaaS)."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
RAW_CACHE_DIR = ROOT / "data" / "raw_cache"
ANALYSIS_DIR = ROOT / "data" / "cache" / "analysis"
BATCH_DIR = ROOT / "data" / "batch"
USAGE_LOG = ROOT / "data" / "usage_log.json"
FALLBACK_ENV = ROOT.parent / "indie-atlas" / ".env"

MODEL_PRICING: dict[str, tuple[float, float]] = {
    "gpt-6.1-terra": (1.00, 5.00),
    "gpt-6-luna": (0.10, 0.50),
}

POLICY_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": [
        "ai_training_stance",
        "opt_out_available",
        "zero_data_retention_mentioned",
        "sells_personal_data",
        "data_retention_summary_zh",
        "data_retention_summary_en",
        "ai_training_clause_zh",
        "ai_training_clause_en",
        "compliance_badges",
        "red_flags",
        "green_flags",
        "privacy_grade",
        "verdict_zh",
        "verdict_en",
        "evidence_quotes",
    ],
    "properties": {
        "ai_training_stance": {
            "type": "string",
            "enum": [
                "never_trains_on_customer_data",
                "opt_in_only",
                "trains_by_default_with_opt_out",
                "trains_on_free_or_consumer_tiers",
                "trains_without_clear_opt_out",
                "ambiguous_or_not_disclosed",
            ],
        },
        "opt_out_available": {"type": "string", "enum": ["yes", "enterprise_only", "no", "not_applicable", "unclear"]},
        "zero_data_retention_mentioned": {"type": "boolean"},
        "sells_personal_data": {"type": "string", "enum": ["explicitly_no", "ad_sharing_or_targeted", "yes", "unclear"]},
        "data_retention_summary_zh": {"type": "string"},
        "data_retention_summary_en": {"type": "string"},
        "ai_training_clause_zh": {"type": "string"},
        "ai_training_clause_en": {"type": "string"},
        "compliance_badges": {
            "type": "array",
            "items": {"type": "string", "enum": ["GDPR", "CCPA", "SOC 2", "ISO 27001", "HIPAA", "EU-US DPF", "BAA"]},
            "maxItems": 7,
        },
        "red_flags": {"type": "array", "items": {"type": "string"}, "maxItems": 4},
        "green_flags": {"type": "array", "items": {"type": "string"}, "maxItems": 4},
        "privacy_grade": {"type": "string", "enum": ["A", "B", "C", "D", "F"]},
        "verdict_zh": {"type": "string"},
        "verdict_en": {"type": "string"},
        "evidence_quotes": {
            "type": "array",
            "minItems": 1,
            "maxItems": 4,
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["topic", "quote"],
                "properties": {
                    "topic": {"type": "string", "enum": ["ai_training", "data_retention", "third_party_sharing", "deletion_rights", "ownership_license"]},
                    "quote": {"type": "string"},
                },
            },
        },
    },
}

SYSTEM_PROMPT = """你是資深的科技法律合規審計員（專攻 SaaS 隱私政策、服務條款與 AI 模型訓練授權條款）。
請嚴格根據提供的公開 Privacy Policy 與 Terms of Service 節錄，輸出客觀、可查證、絕不臆測的審計檔案。

嚴格規則：
1. **忠實於條款原文，絕不腦補未寫明的承諾**：
   - 若條款未提及 AI / ML 模型訓練，請誠實標註 `ambiguous_or_not_disclosed`，勿假設其「永不訓練」或「一定會訓練」。
   - 若僅說明「免費版／個人版會用於改進模型，付費版／企業版不訓練」，標為 `trains_on_free_or_consumer_tiers`。
   - 若明確寫出「不以客戶資料訓練模型」，標為 `never_trains_on_customer_data`。
   - 每個 evidence_quotes 必須摘錄自輸入原文（英文或原文，不超過 180 字元）。
2. **評級標準（privacy_grade）**：
   - `A`：明確承諾不拿客戶資料訓練 AI（或需主動 Opt-in）、明確不販售個資、刪除權與保留期透明、合規完整。
   - `B`：整體透明友善，或提供清楚的 Opt-out 機制，風險可控。
   - `C`：條款偏籠統（如廣泛授權「improve our services」但未明言 AI 訓練邊界），或僅限免費版訓練。
   - `D`：預設授權訓練或廣泛分享第三方且 Opt-out 門檻高（如限 Enterprise）。
   - `F`：明確允許未經明確排除即訓練或商業化再利用用戶內容，且缺乏明確退出權。
3. **中英雙語輸出**：
   - 所有 `*_zh`、red_flags、green_flags 以精練客觀的**繁體中文**撰寫（專有名詞保留英文）。
   - 所有 `*_en` 以簡明專業的**英文**撰寫，供國際讀者直接使用。"""


def load_dotenv_chain() -> None:
    for path in (ROOT / ".env", FALLBACK_ENV):
        if not path.exists():
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            val = v.strip().strip("\"'")
            if val:
                os.environ.setdefault(k.strip(), val)


def estimate_tokens(text: str) -> int:
    non_ascii = sum(1 for ch in text if ord(ch) > 127)
    ascii_chars = len(text) - non_ascii
    return int(non_ascii * 1.1 + ascii_chars * 0.3)


def calc_cost(model: str, in_tok: int, out_tok: int) -> float:
    in_rate, out_rate = MODEL_PRICING.get(model, (1.00, 5.00))
    return (in_tok / 1_000_000) * in_rate + (out_tok / 1_000_000) * out_rate


def record_usage(kind: str, model: str, in_tok: int, out_tok: int, cost_usd: float) -> None:
    USAGE_LOG.parent.mkdir(parents=True, exist_ok=True)
    log = json.loads(USAGE_LOG.read_text(encoding="utf-8")) if USAGE_LOG.exists() else {"total_usd": 0.0, "runs": []}
    log["runs"].append(
        {
            "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "kind": kind,
            "model": model,
            "input_tokens": in_tok,
            "output_tokens": out_tok,
            "cost_usd": round(cost_usd, 6),
        }
    )
    log["total_usd"] = round(sum(r["cost_usd"] for r in log["runs"]), 6)
    USAGE_LOG.write_text(json.dumps(log, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def build_user_prompt(rec: dict[str, Any]) -> str:
    v = rec["vendor"]
    p = rec.get("privacy")
    t = rec.get("terms")
    payload = {
        "vendor_name": v["name"],
        "category": v["category"],
        "homepage_url": v.get("homepage_url", ""),
        "privacy_policy": {"url": p["url"], "text": p["excerpt"][:12_000]} if p else None,
        "terms_of_service": {"url": t["url"], "text": t["excerpt"][:10_000]} if t else None,
    }
    return json.dumps(payload, ensure_ascii=False)


def build_request_body(rec: dict[str, Any], model: str) -> dict[str, Any]:
    body: dict[str, Any] = {
        "model": model,
        "instructions": SYSTEM_PROMPT,
        "input": build_user_prompt(rec),
        "text": {
            "format": {
                "type": "json_schema",
                "name": "saas_privacy_audit",
                "strict": True,
                "schema": POLICY_SCHEMA,
            }
        },
        "max_output_tokens": 2200,
        "store": False,
    }
    if model.startswith(("gpt-6", "gpt-5")):
        body["reasoning"] = {"effort": "none"}
    return body


def load_pending(limit: int = 0, force: bool = False) -> list[dict[str, Any]]:
    if not RAW_CACHE_DIR.exists():
        return []
    out: list[dict[str, Any]] = []
    for p in sorted(RAW_CACHE_DIR.glob("*.json")):
        rec = json.loads(p.read_text(encoding="utf-8"))
        slug = rec["vendor"]["slug"]
        if (ANALYSIS_DIR / f"{slug}.json").exists() and not force:
            continue
        if not rec.get("privacy") and not rec.get("terms"):
            continue
        out.append(rec)
        if limit > 0 and len(out) >= limit:
            break
    return out


def _extract_output_text(body: dict[str, Any]) -> str | None:
    if isinstance(body.get("output_text"), str) and body["output_text"]:
        return body["output_text"]
    for item in body.get("output", []):
        for part in item.get("content", []):
            if part.get("type") == "output_text" and part.get("text"):
                return part["text"]
    return None


def main() -> None:
    parser = argparse.ArgumentParser(description="Analyze SaaS Privacy & AI Training Policies via 50%%-off Batch API")
    parser.add_argument("--model", default="gpt-6.1-terra")
    parser.add_argument("--action", default="submit", choices=["submit", "status", "collect"])
    parser.add_argument("--batch-id", default="")
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    load_dotenv_chain()

    if args.action == "status":
        from openai import OpenAI

        client = OpenAI()
        b = client.batches.retrieve(args.batch_id)
        print(json.dumps({"id": b.id, "status": b.status, "counts": b.request_counts.model_dump()}, indent=2))
        return

    if args.action == "collect":
        from openai import OpenAI

        BATCH_DIR.mkdir(parents=True, exist_ok=True)
        ANALYSIS_DIR.mkdir(parents=True, exist_ok=True)
        client = OpenAI()
        out_path = BATCH_DIR / f"{args.batch_id}.output.jsonl"
        meta_path = BATCH_DIR / f"{args.batch_id}.meta.json"
        meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
        if out_path.exists() and out_path.stat().st_size > 0:
            content = out_path.read_text(encoding="utf-8")
        else:
            b = client.batches.retrieve(args.batch_id)
            if b.status != "completed" or not b.output_file_id:
                raise SystemExit(f"Batch {args.batch_id} not completed (status={b.status})")
            tmp = out_path.with_suffix(".tmp.jsonl")
            with client.files.with_streaming_response.content(b.output_file_id) as resp:
                with tmp.open("wb") as fh:
                    for chunk in resp.iter_bytes(chunk_size=262_144):
                        fh.write(chunk)
            tmp.replace(out_path)
            content = out_path.read_text(encoding="utf-8")

        model_used = meta.get("model", args.model)
        saved = failed = total_in = total_out = 0
        for line in content.splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            slug = row.get("custom_id", "")
            body = (row.get("response") or {}).get("body") or {}
            usage = body.get("usage") or {}
            total_in += usage.get("input_tokens", 0)
            total_out += usage.get("output_tokens", 0)
            txt = _extract_output_text(body)
            if not txt:
                failed += 1
                continue
            try:
                data = json.loads(txt)
                data["slug"] = slug
                data["model_used"] = model_used
                data["analyzed_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
                (ANALYSIS_DIR / f"{slug}.json").write_text(
                    json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
                )
                saved += 1
            except Exception:
                failed += 1
        cost = calc_cost(model_used, total_in, total_out) * 0.5
        record_usage("batch_privacy_audit", model_used, total_in, total_out, cost)
        print(f"[privacy:collect] saved={saved} failed={failed} in={total_in:,} out={total_out:,} batch_cost=US${cost:.4f}", flush=True)
        return

    pending = load_pending(limit=args.limit, force=args.force)
    if not pending:
        print("[privacy] No pending SaaS policies to analyze.")
        return

    if args.dry_run:
        sys_tok = estimate_tokens(SYSTEM_PROMPT) + 220
        in_tok = sum(sys_tok + estimate_tokens(build_user_prompt(r)) for r in pending)
        out_tok = len(pending) * 720
        sync_cost = calc_cost(args.model, in_tok, out_tok)
        print(f"=== PrivacyRadar Dry Run ({args.model}) ===")
        print(f"Vendors to audit    : {len(pending)}")
        print(f"Est. input tokens   : {in_tok:,}")
        print(f"Est. output tokens  : {out_tok:,}")
        print(f"Est. sync cost      : US${sync_cost:.4f}")
        print(f"Est. Batch API (50%): US${sync_cost * 0.5:.4f}")
        return

    from openai import OpenAI

    client = OpenAI()
    BATCH_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    jsonl_path = BATCH_DIR / f"privacy-radar-{stamp}.jsonl"
    with jsonl_path.open("w", encoding="utf-8") as fh:
        for rec in pending:
            line = {
                "custom_id": rec["vendor"]["slug"],
                "method": "POST",
                "url": "/v1/responses",
                "body": build_request_body(rec, args.model),
            }
            fh.write(json.dumps(line, ensure_ascii=False) + "\n")

    uploaded = client.files.create(file=jsonl_path.open("rb"), purpose="batch")
    batch = client.batches.create(
        input_file_id=uploaded.id,
        endpoint="/v1/responses",
        completion_window="24h",
        metadata={"project": "privacy-radar", "model": args.model, "count": str(len(pending))},
    )
    meta = {"batch_id": batch.id, "model": args.model, "count": len(pending), "input_file_id": uploaded.id, "jsonl": str(jsonl_path)}
    (BATCH_DIR / f"{batch.id}.meta.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    print(f"[privacy:submit] Submitted Batch API job: {batch.id} ({len(pending)} vendors, model={args.model})", flush=True)


if __name__ == "__main__":
    main()
