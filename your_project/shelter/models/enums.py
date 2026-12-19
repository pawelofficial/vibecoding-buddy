"""Enumerations used across the models."""

from enum import Enum, auto


class Species(str, Enum):
    DOG = "dog"
    CAT = "cat"


class Size(Enum):
    SMALL = auto()
    MEDIUM = auto()
    LARGE = auto()

    @classmethod
    def from_weight(cls, weight_kg: float) -> "Size":
        if weight_kg < 10:
            return cls.SMALL
        if weight_kg < 25:
            return cls.MEDIUM
        return cls.LARGE
