"""Custom exception hierarchy."""


class ShelterError(Exception):
    """Base class for all errors raised by this package."""


class CapacityError(ShelterError):
    """Raised when the shelter is full."""

    def __init__(self, capacity: int) -> None:
        super().__init__(f"Shelter is full (capacity={capacity})")
        self.capacity = capacity


class AnimalNotFoundError(ShelterError, KeyError):
    """Raised when an animal id does not exist."""

    def __init__(self, animal_id: str) -> None:
        super().__init__(f"No animal with id {animal_id!r}")
        self.animal_id = animal_id


class AdoptionError(ShelterError):
    """Raised when an adoption cannot be completed."""


class StorageError(ShelterError):
    """Raised when reading or writing persisted data fails."""
