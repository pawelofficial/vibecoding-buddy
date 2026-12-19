"""Cat model: a second subclass, plus a mixin (multiple inheritance)."""

from __future__ import annotations

from typing import Any

from shelter.models.animal import Animal
from shelter.models.enums import Species


class IndoorMixin:
    """Mixin adding behaviour for animals that should stay indoors."""

    indoor_only: bool = True

    def needs_garden(self) -> bool:
        return not self.indoor_only


class Cat(IndoorMixin, Animal):
    species = Species.CAT

    def __init__(
        self,
        name: str,
        age: int,
        weight_kg: float,
        animal_id: str | None = None,
        indoor_only: bool = True,
        lives_left: int = 9,
    ) -> None:
        super().__init__(name, age, weight_kg, animal_id)
        self.indoor_only = indoor_only
        self.lives_left = lives_left

    def speak(self) -> str:
        return "Meow."

    def daily_food_grams(self) -> int:
        return int(self.weight_kg * 15) + 10

    def to_dict(self) -> dict[str, Any]:
        return {**super().to_dict(), "indoor_only": self.indoor_only, "lives_left": self.lives_left}
