"""Dog model: inheritance, super(), method overriding, extra attributes."""

from __future__ import annotations

from typing import Any

from shelter.models.animal import Animal
from shelter.models.enums import Size, Species


class Dog(Animal):
    species = Species.DOG

    def __init__(
        self,
        name: str,
        age: int,
        weight_kg: float,
        animal_id: str | None = None,
        breed: str = "mixed",
        tricks: list[str] | None = None,
    ) -> None:
        super().__init__(name, age, weight_kg, animal_id)
        self.breed = breed
        self.tricks = tricks or []  # avoid the mutable-default-argument trap

    def speak(self) -> str:
        return "Woof!" if self.size is not Size.SMALL else "Yip!"

    def daily_food_grams(self) -> int:
        return int(self.weight_kg * 20)

    def learn(self, trick: str) -> None:
        if trick not in self.tricks:
            self.tricks.append(trick)

    @staticmethod
    def senior_age() -> int:  # overrides Animal.senior_age
        return 7

    def to_dict(self) -> dict[str, Any]:
        return {**super().to_dict(), "breed": self.breed, "tricks": list(self.tricks)}
