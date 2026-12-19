"""Adoption workflow: dataclasses, validation, cross-module calls and events."""

from __future__ import annotations

import logging
from dataclasses import asdict, dataclass, field
from datetime import datetime

from shelter.config import ADOPTION_FEE
from shelter.exceptions import AdoptionError
from shelter.services.shelter import Shelter

logger = logging.getLogger(__name__)


@dataclass
class Adopter:
    name: str
    email: str
    has_garden: bool = False

    def __post_init__(self) -> None:
        if "@" not in self.email:
            raise ValueError(f"Invalid email: {self.email}")


@dataclass(order=True)
class AdoptionRecord:
    timestamp: datetime
    animal_id: str
    adopter: Adopter = field(compare=False)
    fee: float = 0.0


class AdoptionService:
    SENIOR_DISCOUNT = 0.5

    def __init__(self, shelter: Shelter) -> None:
        self.shelter = shelter
        self.history: list[AdoptionRecord] = []

    def quote_fee(self, animal_id: str) -> float:
        animal = self.shelter[animal_id]
        fee = ADOPTION_FEE[animal.species.value]
        return fee * self.SENIOR_DISCOUNT if animal.is_senior else fee

    def adopt(self, animal_id: str, adopter: Adopter) -> AdoptionRecord:
        animal = self.shelter[animal_id]
        if animal.adopted:
            raise AdoptionError(f"{animal.name} has already been adopted")
        # duck typing: only cats have needs_garden(), so check with getattr
        if getattr(animal, "needs_garden", lambda: False)() and not adopter.has_garden:
            raise AdoptionError(f"{animal.name} needs a home with a garden")

        animal.adopted = True
        record = AdoptionRecord(datetime.now(), animal_id, adopter, self.quote_fee(animal_id))
        self.history.append(record)
        self.shelter.events.emit("animal.adopted", animal=animal, record=record)
        logger.info("%s adopted by %s for %.2f", animal.name, adopter.name, record.fee)
        return record

    def report(self) -> list[dict]:
        return [asdict(r) for r in sorted(self.history)]
