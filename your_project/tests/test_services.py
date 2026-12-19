import asyncio
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from shelter.events import EventBus
from shelter.exceptions import AdoptionError, AnimalNotFoundError, CapacityError
from shelter.models import Cat, Dog
from shelter.services import AdoptionService, Shelter
from shelter.services.adoption import Adopter
from shelter.services.vet import checkup_all
from shelter.storage import JsonFileRepository


class TestShelter(unittest.TestCase):
    def setUp(self):
        self.events = EventBus()
        self.shelter = Shelter("Test", capacity=2, events=self.events)

    def test_admit_emits_event(self):
        handler = mock.Mock()
        self.events.subscribe("animal.admitted", handler)
        dog = Dog("Rex", 3, 30)
        self.shelter.admit(dog)
        handler.assert_called_once_with(animal=dog)
        self.assertIn(dog.id, self.shelter)

    def test_capacity(self):
        self.shelter.admit(Dog("A", 1, 5))
        self.shelter.admit(Dog("B", 1, 5))
        with self.assertRaises(CapacityError):
            self.shelter.admit(Dog("C", 1, 5))

    def test_missing_animal(self):
        with self.assertRaises(AnimalNotFoundError):
            self.shelter["nope"]


class TestAdoption(unittest.TestCase):
    def test_outdoor_cat_needs_garden(self):
        shelter = Shelter("Test", events=EventBus())
        cat = Cat("Tom", 2, 4, indoor_only=False)
        shelter.admit(cat)
        service = AdoptionService(shelter)
        with self.assertRaises(AdoptionError):
            service.adopt(cat.id, Adopter("Ann", "ann@example.com"))
        record = service.adopt(cat.id, Adopter("Bob", "bob@example.com", has_garden=True))
        self.assertEqual(record.fee, 90.0)


class TestPersistence(unittest.TestCase):
    def test_context_manager_saves(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "animals.json"
            with Shelter("S", repository=JsonFileRepository(path), events=EventBus()) as s:
                s.admit(Dog("Rex", 3, 30))
            with Shelter("S", repository=JsonFileRepository(path), events=EventBus()) as s:
                self.assertEqual(len(s), 1)


class TestVet(unittest.TestCase):
    def test_checkup_all(self):
        animals = [Dog("A", 1, 5), Cat("B", 2, 4)]
        results = asyncio.run(checkup_all(animals))
        self.assertEqual([r.animal_id for r in results], [a.id for a in animals])


if __name__ == "__main__":
    unittest.main()
