"""Factory function: picks the right class from data (registry dict + dynamic dispatch)."""

from __future__ import annotations

from typing import Any

from shelter.models.animal import Animal
from shelter.models.cat import Cat
from shelter.models.dog import Dog
from shelter.models.enums import Species

_REGISTRY: dict[Species, type[Animal]] = {
    Species.DOG: Dog,
    Species.CAT: Cat,
}


def create_animal(data: dict[str, Any]) -> Animal:
    """Create a Dog or Cat depending on ``data['species']``."""
    try:
        species = Species(data["species"])
    except (KeyError, ValueError) as exc:
        raise ValueError(f"Unknown or missing species in {data!r}") from exc
    return _REGISTRY[species].from_dict(data)
