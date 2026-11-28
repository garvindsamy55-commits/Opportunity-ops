"""Configuration settings for OpportunityOps."""
from functools import lru_cache
from typing import List, Optional
import os
from pathlib import Path
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    PROJECT_NAME: str = "OpportunityOps"
    APP_NAME: str = "OpportunityOps"
    VERSION: str = "1.0.0"
    API_V1_PREFIX: str = "/api"
    API_V1_STR: str = "/api"
    
    # Security
    SECRET_KEY: str = "opportunityops_super_secure_secret_key_hackathon_2026_change_in_prod"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days
    ALGORITHM: str = "HS256"
    
    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///./opportunityops.db"
    
    # AI & Agent
    OPENAI_API_KEY: Optional[str] = None
    OPENAI_MODEL: str = "gpt-4o"
    AGENT_MAX_RETRIES: int = 3
    MAX_AGENT_RETRIES: int = 3
    EXECUTION_TIMEOUT_SECONDS: int = 180
    
    # Safety & Kill switch
    KILL_SWITCH_ACTIVE: bool = False
    KILL_SWITCH_FILE: str = str(Path(__file__).resolve().parent.parent / "kill_switch.active")
    
    # Allowed domains for Playwright browser execution & crawling
    ALLOWED_DOMAINS: List[str] = [
        "grants.gov",
        "nsf.gov",
        "scholarships.com",
        "scholarships.gov",
        "opportunityops.internal",
        "devpost.com",
        "github.com",
        "kaggle.com",
        "arxiv.org",
        "cern.ch",
        "mit.edu",
        "stanford.edu",
        "harvard.edu",
        "ox.ac.uk",
        "cam.ac.uk",
        "gatescambridge.org",
        "rhodeshouse.ox.ac.uk",
        "daad.de",
        "fulbrightprogram.org",
        "example.com",
        "localhost",
        "127.0.0.1"
    ]
    
    # Browser Automation
    HEADLESS_BROWSER: bool = True
    BROWSER_ACTION_DELAY_MS: int = 300
    SCREENSHOT_DIR: str = "./browser_artifacts/screenshots"
    
    # Source connectors
    ENABLE_LIVE_SCRAPING: bool = True
    MAX_DISCOVERIES_PER_RUN: int = 25

    model_config = {
        "env_file": ".env",
        "case_sensitive": True,
        "extra": "ignore"
    }


settings = Settings()


@lru_cache()
def get_settings() -> Settings:
    return settings
