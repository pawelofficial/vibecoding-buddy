"""Persistence layer: Protocol (structural typing), file IO, JSON, context managers."""

from __future__ import annotations

import json
import logging
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator, Protocol, runtime_checkable

from shelter.exceptions import StorageError
from shelter.models import Animal, create_animal
from shelter.utils.decorators import retry, timed

logger = logging.getLogger(__name__)


@runtime_checkable
class Repository(Protocol):
    """Anything with load/save methods counts as a repository (duck typing)."""

    def load(self) -> list[Animal]: ...

    def save(self, animals: list[Animal]) -> None: ...


class InMemoryRepository:
    """Keeps data in a list - handy for tests."""

    def __init__(self, animals: list[Animal] | None = None) -> None:
        self._animals = list(animals or [])

    def load(self) -> list[Animal]:
        return list(self._animals)

    def save(self, animals: list[Animal]) -> None:
        self._animals = list(animals)


class JsonFileRepository:
    """Stores animals in a JSON file on disk."""

    def __init__(self, path: Path) -> None:
        self.path = Path(path)

    @timed
    @retry(times=2, exceptions=(OSError,))
    def load(self) -> list[Animal]:
        if not self.path.exists():
            logger.info("No data file at %s, starting empty", self.path)
            return []
        try:
            with self.path.open(encoding="utf-8") as fh:
                raw = json.load(fh)
        except json.JSONDecodeError as exc:
            raise StorageError(f"Corrupt data file {self.path}") from exc
        return [create_animal(item) for item in raw["animals"]]

    @timed
    def save(self, animals: list[Animal]) -> None:
        with self._atomic_write() as fh:
            json.dump({"animals": [a.to_dict() for a in animals]}, fh, indent=2)
        logger.info("Saved %d animals to %s", len(animals), self.path)

    @contextmanager
    def _atomic_write(self) -> Iterator:
        """Write to a temp file, then rename - a generator-based context manager."""
        tmp = self.path.with_suffix(".tmp")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fh = tmp.open("w", encoding="utf-8")
        try:
            yield fh
        except Exception:
            fh.close()
            tmp.unlink(missing_ok=True)
            raise
        else:
            fh.close()
            tmp.replace(self.path)
