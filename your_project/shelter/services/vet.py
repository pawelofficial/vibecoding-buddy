"""Async vet check-ups: asyncio, coroutines, gather, async generators, semaphores."""

from __future__ import annotations

import asyncio
import logging
import random
from dataclasses import dataclass
from typing import AsyncIterator, Iterable

from shelter.models import Animal

logger = logging.getLogger(__name__)


@dataclass
class CheckupResult:
    animal_id: str
    healthy: bool
    notes: str


async def examine(animal: Animal, rng: random.Random) -> CheckupResult:
    """Pretend to examine an animal (I/O-bound work simulated with sleep)."""
    await asyncio.sleep(rng.uniform(0.01, 0.05))
    healthy = rng.random() > 0.2
    notes = "all good" if healthy else f"{animal.name} needs follow-up"
    return CheckupResult(animal.id, healthy, notes)


async def checkup_all(animals: Iterable[Animal], max_parallel: int = 3, seed: int = 42) -> list[CheckupResult]:
    """Examine many animals concurrently, at most ``max_parallel`` at a time."""
    rng = random.Random(seed)
    semaphore = asyncio.Semaphore(max_parallel)

    async def limited(animal: Animal) -> CheckupResult:
        async with semaphore:
            return await examine(animal, rng)

    return await asyncio.gather(*(limited(a) for a in animals))


async def stream_checkups(animals: Iterable[Animal], seed: int = 42) -> AsyncIterator[CheckupResult]:
    """Async generator: yields results one by one as they are produced."""
    rng = random.Random(seed)
    for animal in animals:
        yield await examine(animal, rng)
