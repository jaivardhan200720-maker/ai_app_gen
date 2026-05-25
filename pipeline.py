"""
pipeline.py — Multi-Stage AI App Blueprint Generator
Uses Gemini REST API directly (no SDK needed)
"""

import json
import re
import time
import requests


# ─────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────

def call_gemini(api_key: str, prompt: str, max_retries: int = 3) -> str:
    """Call Gemini REST API directly — no SDK needed."""
    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"}
    body = {
        "model": "llama-3.1-8b-instant",
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.2
    }

    for attempt in range(max_retries):
        try:
            resp = requests.post(url, headers=headers, json=body, timeout=60)
            resp.raise_for_status()
            data = resp.json()
            return data["choices"][0]["message"]["content"]
        except Exception as e:
            if attempt == max_retries - 1:
                raise RuntimeError(f"Gemini API failed after {max_retries} retries: {e}\nResponse: {resp.text[:300] if 'resp' in dir() else ''}")
            time.sleep(2 ** attempt)


def extract_json(text: str) -> str:
    """Pull JSON out of text that might have markdown fences."""
    match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", text)
    if match:
        return match.group(1).strip()
    match = re.search(r"\{[\s\S]*\}", text)
    if match:
        return match.group(0).strip()
    return text.strip()


def safe_parse(raw: str) -> dict:
    """Parse JSON with a clear error if it fails."""
    json_str = extract_json(raw)
    try:
        return json.loads(json_str)
    except json.JSONDecodeError as e:
        raise ValueError(f"Could not parse JSON.\nError: {e}\nRaw: {raw[:400]}")


# ─────────────────────────────────────────────
# STAGE 1 — INTENT EXTRACTION
# ─────────────────────────────────────────────

def stage1_extract_intent(api_key: str, user_prompt: str) -> dict:
    prompt = f"""
You are an intent extraction engine for an app-generation system.

Analyze this app description and extract structured information.
User input: "{user_prompt}"

Return ONLY a valid JSON object. No explanation. No markdown. No extra text. Just JSON.

{{
  "app_name": "short name for the app",
  "app_type": "type (CRM / E-commerce / SaaS / Social / etc)",
  "description": "one sentence summary",
  "entities": ["main data entities e.g. User, Product, Order"],
  "features": ["features e.g. login, dashboard, payments, analytics"],
  "user_roles": ["e.g. admin, user, guest"],
  "has_payments": true,
  "has_auth": true,
  "has_analytics": false,
  "complexity": "simple | medium | complex"
}}
"""
    raw = call_gemini(api_key, prompt)
    return safe_parse(raw)


# ─────────────────────────────────────────────
# STAGE 2 — SYSTEM DESIGN
# ─────────────────────────────────────────────

def stage2_design_system(api_key: str, intent: dict) -> dict:
    prompt = f"""
You are a software architect. Design the system architecture for this app.

Intent:
{json.dumps(intent, indent=2)}

Return ONLY a valid JSON object. No explanation. No markdown. No extra text. Just JSON.

{{
  "pages": [
    {{
      "name": "Page name",
      "route": "/route",
      "description": "what this page does",
      "auth_required": true,
      "allowed_roles": ["admin", "user"]
    }}
  ],
  "api_endpoints": [
    {{
      "method": "GET",
      "path": "/api/v1/resource",
      "description": "what this does",
      "auth_required": true,
      "allowed_roles": ["admin"]
    }}
  ],
  "database_tables": [
    {{
      "name": "TableName",
      "description": "what this table stores",
      "fields": [
        {{
          "name": "field_name",
          "type": "string | integer | boolean | datetime | float",
          "required": true,
          "unique": false
        }}
      ],
      "relations": ["e.g. belongs_to User"]
    }}
  ],
  "auth_config": {{
    "type": "JWT",
    "roles": ["admin", "user"],
    "permissions": {{
      "admin": ["read:all", "write:all", "delete:all"],
      "user": ["read:own", "write:own"]
    }}
  }}
}}
"""
    raw = call_gemini(api_key, prompt)
    return safe_parse(raw)


# ─────────────────────────────────────────────
# STAGE 3 — SCHEMA GENERATION
# ─────────────────────────────────────────────

def stage3_generate_schema(api_key: str, intent: dict, design: dict) -> dict:
    prompt = f"""
You are a schema generation engine. Generate a complete application schema.

Intent:
{json.dumps(intent, indent=2)}

Architecture:
{json.dumps(design, indent=2)}

Return ONLY a valid JSON object. No explanation. No markdown. No extra text. Just JSON.

{{
  "ui_schema": {{
    "theme": {{
      "primary_color": "#3B82F6",
      "secondary_color": "#1E293B",
      "font_family": "Inter"
    }},
    "pages": [
      {{
        "name": "page name",
        "route": "/route",
        "layout": "sidebar | topbar | full",
        "components": [
          {{
            "id": "unique_id",
            "type": "form | table | chart | card | nav | button",
            "label": "label",
            "data_source": "api endpoint or table name",
            "props": {{}}
          }}
        ]
      }}
    ]
  }},
  "api_schema": {{
    "base_url": "/api/v1",
    "endpoints": [
      {{
        "method": "GET",
        "path": "/resource",
        "description": "description",
        "auth_required": true,
        "request_body": {{}},
        "response_schema": {{}},
        "db_table": "related table name"
      }}
    ]
  }},
  "db_schema": {{
    "tables": [
      {{
        "name": "TableName",
        "fields": [
          {{
            "name": "id",
            "type": "integer",
            "primary_key": true,
            "required": true,
            "unique": true
          }}
        ],
        "relations": []
      }}
    ]
  }},
  "business_logic": [
    {{
      "name": "rule name",
      "trigger": "when this happens",
      "condition": "if this is true",
      "action": "do this"
    }}
  ],
  "assumptions": [
    "Any assumptions made that were not in the original prompt"
  ]
}}
"""
    raw = call_gemini(api_key, prompt)
    return safe_parse(raw)


# ─────────────────────────────────────────────
# STAGE 4 — VALIDATION & REPAIR
# ─────────────────────────────────────────────

def stage4_validate_and_repair(api_key: str, schema: dict, intent: dict, design: dict):
    issues = []

    for key in ["ui_schema", "api_schema", "db_schema", "business_logic"]:
        if key not in schema:
            issues.append(f"MISSING KEY: '{key}' not found in schema")

    if "api_schema" in schema and "db_schema" in schema:
        db_names = {t["name"].lower() for t in schema["db_schema"].get("tables", [])}
        for ep in schema["api_schema"].get("endpoints", []):
            ref = ep.get("db_table", "").lower()
            if ref and ref not in db_names:
                issues.append(f"MISMATCH: Endpoint '{ep.get('path')}' references missing DB table '{ref}'")

    if "ui_schema" in schema:
        ui_routes = {p["route"] for p in schema["ui_schema"].get("pages", [])}
        for page in design.get("pages", []):
            if page["route"] not in ui_routes:
                issues.append(f"MISSING PAGE: Route '{page['route']}' missing from UI schema")

    if "api_schema" in schema:
        for ep in schema["api_schema"].get("endpoints", []):
            if ep.get("auth_required") and not ep.get("allowed_roles"):
                issues.append(f"MISSING ROLES: Endpoint '{ep.get('path')}' needs auth but has no allowed_roles")

    if not issues:
        return schema, [], False

    repair_prompt = f"""
A schema has the following issues. Fix them.

Issues:
{json.dumps(issues, indent=2)}

Current schema:
{json.dumps(schema, indent=2)}

Fix ONLY the listed issues. Keep everything else the same.
Return ONLY the corrected JSON. No explanation. No markdown. No extra text. Just JSON.
"""
    try:
        raw = call_gemini(api_key, repair_prompt)
        repaired = safe_parse(raw)
        return repaired, issues, True
    except Exception:
        return schema, issues, False


# ─────────────────────────────────────────────
# MAIN PIPELINE RUNNER
# ─────────────────────────────────────────────

def run_pipeline(api_key: str, user_prompt: str) -> dict:
    results = {
        "input": user_prompt,
        "stages": {},
        "final_schema": None,
        "validation": {"issues_found": [], "was_repaired": False},
        "metadata": {
            "success": False,
            "error": None,
            "latency_seconds": {},
            "total_latency_seconds": 0,
        },
    }

    total_start = time.time()

    try:
        t = time.time()
        intent = stage1_extract_intent(api_key, user_prompt)
        results["stages"]["stage_1_intent"] = intent
        results["metadata"]["latency_seconds"]["stage_1"] = round(time.time() - t, 2)
        time.sleep(10)

        t = time.time()
        design = stage2_design_system(api_key, intent)
        results["stages"]["stage_2_design"] = design
        time.sleep(10)
        results["metadata"]["latency_seconds"]["stage_2"] = round(time.time() - t, 2)

        t = time.time()
        schema = stage3_generate_schema(api_key, intent, design)
        time.sleep(10)
        results["stages"]["stage_3_schema"] = schema
        results["metadata"]["latency_seconds"]["stage_3"] = round(time.time() - t, 2)

        t = time.time()
        final, issues, repaired = stage4_validate_and_repair(api_key, schema, intent, design)
        results["stages"]["stage_4_validated"] = final
        results["validation"]["issues_found"] = issues
        results["validation"]["was_repaired"] = repaired
        results["metadata"]["latency_seconds"]["stage_4"] = round(time.time() - t, 2)

        results["final_schema"] = final
        results["metadata"]["success"] = True

    except Exception as e:
        results["metadata"]["error"] = str(e)

    results["metadata"]["total_latency_seconds"] = round(time.time() - total_start, 2)
    return results