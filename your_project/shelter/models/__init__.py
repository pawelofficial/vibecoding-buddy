"""Domain models. Re-exports the public classes so callers can do ``from shelter.models import Dog``."""

from shelter.models.animal import Animal
from shelter.models.cat import Cat
from shelter.models.dog import Dog
from shelter.models.enums import Size, Species
from shelter.models.factory import create_animal

__all__ = ["Animal", "Cat", "Dog", "Size", "Species", "create_animal"]
