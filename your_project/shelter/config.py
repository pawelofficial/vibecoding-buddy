"""Application configuration: module-level constants, env vars and a frozen dataclass."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

# Module-level constants
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DATA_FILE = PROJECT_ROOT / "data" / "animals.json"
MAX_CAPACITY = 20
ADOPTION_FEE = {"dog": 150.0, "cat": 90.0}


@dataclass(frozen=True)
class Settings:
    """Immutable runtime settings, built from environment variables."""

    data_file: Path = DEFAULT_DATA_FILE
    capacity: int = MAX_CAPACITY
    log_level: str = "INFO"
    fees: dict[str, float] = field(default_factory=lambda: dict(ADOPTION_FEE))

    @classmethod
    def from_env(cls) -> "Settings":
        """Alternative constructor reading SHELTER_* environment variables."""
        return cls(
            data_file=Path(os.getenv("SHELTER_DATA_FILE", str(DEFAULT_DATA_FILE))),
            capacity=int(os.getenv("SHELTER_CAPACITY", MAX_CAPACITY)),
            log_level=os.getenv("SHELTER_LOG_LEVEL", "INFO").upper(),
        )
