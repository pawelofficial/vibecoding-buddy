"""The Shelter aggregate: composition, iteration protocol, generators, class-based context manager."""

from __future__ import annotations

import logging
from collections import Counter
from typing import Callable, Iterator

from shelter.events import EventBus, bus as default_bus
from shelter.exceptions import AnimalNotFoundError, CapacityError
from shelter.models import Animal, Species
from shelter.storage import InMemoryRepository, Repository
from shelter.utils.decorators import log_calls

logger = logging.getLogger(__name__)


class Shelter:
    """Holds animals, persists them through a Repository and announces changes on an EventBus."""

    def __init__(self, name: str, capacity: int = 20, repository: Repository | None = None,
                 events: EventBus | None = None) -> None:
        self.name = name
        self.capacity = capacity
        self.repository = repository or InMemoryRepository()  # composition / dependency injection
        self.events = events or default_bus
        self._animals: dict[str, Animal] = {}

    # --- context manager: load on enter, save on exit --------------------
    def __enter__(self) -> "Shelter":
        for animal in self.repository.load():
            self._animals[animal.id] = animal
        logger.info("Opened %s with %d animals", self.name, len(self))
        return self

    def __exit__(self, exc_type, exc, tb) -> bool:
        if exc_type is None:
            self.repository.save(list(self._animals.values()))
        else:
            logger.error("Not saving %s because of %s", self.name, exc_type.__name__)
        return False  # never swallow exceptions

    # --- container protocol ---------------------------------------------
    def __len__(self) -> int:
        return len(self._animals)

    def __iter__(self) -> Iterator[Animal]:
        return iter(self._animals.values())

    def __contains__(self, animal_id: object) -> bool:
        return animal_id in self._animals

    def __getitem__(self, animal_id: str) -> Animal:
        try:
            return self._animals[animal_id]
        except KeyError:
            raise AnimalNotFoundError(animal_id) from None

    # --- commands --------------------------------------------------------
    @log_calls
    def admit(self, animal: Animal) -> str:
        if len(self.available()) >= self.capacity:
            raise CapacityError(self.capacity)
        self._animals[animal.id] = animal
        self.events.emit("animal.admitted", animal=animal)
        return animal.id

    def remove(self, animal_id: str) -> Animal:
        animal = self[animal_id]
        del self._animals[animal_id]
        return animal

    # --- queries ---------------------------------------------------------
    def available(self) -> list[Animal]:
        return [a for a in self if not a.adopted]

    def find(self, predicate: Callable[[Animal], bool]) -> Iterator[Animal]:
        """Lazy generator: yields animals matching a predicate (higher-order function)."""
        for animal in self:
            if predicate(animal):
                yield animal

    def by_species(self, species: Species) -> list[Animal]:
        return sorted(self.find(lambda a: a.species is species))

    def stats(self) -> dict[str, object]:
        animals = list(self)
        return {
            "total": len(animals),
            "available": len(self.available()),
            "by_species": dict(Counter(a.species.value for a in animals)),
            "seniors": sum(1 for a in animals if a.is_senior),
            "daily_food_kg": round(sum(a.daily_food_grams() for a in self.available()) / 1000, 2),
        }
