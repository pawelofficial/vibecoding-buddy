"""Shelter: a small example application for managing an animal shelter.

This package is a *demo project* meant to exercise the typical building blocks
of a Python codebase (packages, classes, inheritance, decorators, generators,
context managers, exceptions, async, file IO, logging, CLI, tests) so that a
visualization tool has something realistic to analyze.
"""

from shelter.models import Animal, Cat, Dog, Species
from shelter.services.shelter import Shelter

__version__ = "0.1.0"
__all__ = ["Animal", "Cat", "Dog", "Species", "Shelter", "__version__"]
