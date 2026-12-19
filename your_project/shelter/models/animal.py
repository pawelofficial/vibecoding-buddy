"""Abstract base class for every animal in the shelter."""

from __future__ import annotations

import uuid
from abc import ABC, abstractmethod
from datetime import date
from typing import Any, ClassVar

from shelter.models.enums import Size, Species


class Animal(ABC):
    """Base class showing: ABC, class attributes, properties, class/static methods, dunders."""

    species: ClassVar[Species]

    def __init__(self, name: str, age: int, weight_kg: float, animal_id: str | None = None) -> None:
        if age < 0:
            raise ValueError("age must be non-negative")
        self.id = animal_id or f"{self.species.value}-{uuid.uuid4().hex[:6]}"
        self.name = name
        self.age = age
        self.weight_kg = weight_kg
        self.adopted = False
        self.arrived_on = date.today()

    # --- abstract interface ---------------------------------------------
    @abstractmethod
    def speak(self) -> str:
        """Every subclass must say something."""

    @abstractmethod
    def daily_food_grams(self) -> int:
        """How much food this animal eats per day."""

    # --- properties ------------------------------------------------------
    @property
    def size(self) -> Size:
        return Size.from_weight(self.weight_kg)

    @property
    def is_senior(self) -> bool:
        return self.age >= self.senior_age()

    # --- class & static methods -----------------------------------------
    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Animal":
        """Build an instance from a plain dict (used when loading JSON)."""
        extra = {k: v for k, v in data.items() if k not in {"name", "age", "weight_kg", "id", "species", "adopted"}}
        animal = cls(data["name"], data["age"], data["weight_kg"], animal_id=data.get("id"), **extra)
        animal.adopted = data.get("adopted", False)
        return animal

    @staticmethod
    def senior_age() -> int:
        return 8

    # --- serialisation ---------------------------------------------------
    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "species": self.species.value,
            "name": self.name,
            "age": self.age,
            "weight_kg": self.weight_kg,
            "adopted": self.adopted,
        }

    # --- dunder methods --------------------------------------------------
    def __repr__(self) -> str:
        return f"{type(self).__name__}(id={self.id!r}, name={self.name!r}, age={self.age})"

    def __str__(self) -> str:
        return f"{self.name} the {self.species.value} ({self.age}y)"

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Animal) and self.id == other.id

    def __hash__(self) -> int:
        return hash(self.id)

    def __lt__(self, other: "Animal") -> bool:  # enables sorted(animals)
        return (self.name, self.age) < (other.name, other.age)
