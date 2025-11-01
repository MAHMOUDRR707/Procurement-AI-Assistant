from typing import Any, Dict
from dataclasses  import dataclass


@dataclass
class MongoOptions:
    authSource: str | None = None

@dataclass
class MongoConfig:
    uri: str
    db: str
    collection: str
    options: MongoOptions | Dict[str, Any] | None =  None
    
@dataclass
class LLMConfig:
    provider: str
    model_name: str
    temperature: float
    api_key: str

@dataclass
class AppConfig:
    env: str           # "dev" | "stage" | "prod"
    log_level: str 

@dataclass
class SchemaConfig:
    date_field: str
    amount_field: str
    desc_field: str
    vendor_field: str
    date_format: str
    currency_symbol: str


@dataclass
class AppSettings:
    app: AppConfig
    mongo: MongoConfig
    llm: LLMConfig
    schema:SchemaConfig

