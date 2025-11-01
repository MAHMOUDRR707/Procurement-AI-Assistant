from __future__ import annotations
import os, re, yaml
from dataclasses import dataclass
from typing import Any, Dict
from src.class_types import AppConfig , AppSettings , MongoConfig ,LLMConfig,SchemaConfig
from dotenv import load_dotenv

load_dotenv()    
_ENV_PATTERN = re.compile(r"\$\{([A-Z0-9_]+)(?::([^}]*))?\}")

def _expand_env(value: Any) -> Any:
    """
    Supports ${VAR} and ${VAR:default} inside strings.
    Recursively expands inside dicts/lists.
    """
    if isinstance(value, dict):
        return {k: _expand_env(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_expand_env(v) for v in value]
    if isinstance(value, str):
        def repl(m):
            var, default = m.group(1), m.group(2)
            val = os.getenv(var)
            # Treat empty string like missing; fall back to default if provided
            if (val is None or val == "") and default is not None:
                return default
            return val if val is not None else ""
        return _ENV_PATTERN.sub(repl, value)
    return value

def load_yaml_config(path: str = "config/config.yaml") -> Dict[str, Any]:
    """Load Config yaml"""
    with open(path, "r", encoding="utf-8") as f:
        raw = yaml.safe_load(f) or {}
    return _expand_env(raw)


def _normalize_app_cfg(cfg: Dict[str, Any]) -> Dict[str, Any]:
    env = cfg.get("env") or "dev"
    log_level = (cfg.get("log_level") or "INFO").upper()
    return {"env": env, "log_level": log_level}

def load_settings(path: str = "config/config.yaml") -> AppSettings:
    cfg = load_yaml_config(path)
    app_cfg = _normalize_app_cfg(cfg.get("app", {}))
    settings = AppSettings(
        app=AppConfig(**app_cfg),
        mongo=MongoConfig(**cfg["mongo"]),
        llm=LLMConfig(**cfg["llm"]),
        schema=SchemaConfig(**cfg["schema"]),
    )
    # --- guardrails ---
    for fname, val in {
        "date_field": settings.schema.date_field,
        "amount_field": settings.schema.amount_field,
        "desc_field": settings.schema.desc_field,
        "vendor_field": settings.schema.vendor_field,
    }.items():
        if not val:
            raise RuntimeError(f"Schema mapping '{fname}' is empty. Set it in config.yaml or .env.")
    if not settings.llm.api_key:
        raise RuntimeError("LLM API key is empty.")
    if not settings.llm.model_name:
        raise RuntimeError("Model name is empty.")
    return settings



