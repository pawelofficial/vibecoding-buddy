import unittest

from shelter.models import Cat, Dog, Size, create_animal


class TestDog(unittest.TestCase):
    def test_speak_depends_on_size(self):
        self.assertEqual(Dog("Rex", 3, 30).speak(), "Woof!")
        self.assertEqual(Dog("Tiny", 3, 3).speak(), "Yip!")

    def test_senior_age_is_overridden(self):
        self.assertTrue(Dog("Old", 7, 10).is_senior)
        self.assertFalse(Cat("Young", 7, 4).is_senior)

    def test_round_trip(self):
        dog = Dog("Rex", 3, 30, breed="lab", tricks=["sit"])
        clone = create_animal(dog.to_dict())
        self.assertEqual(clone, dog)
        self.assertEqual(clone.tricks, ["sit"])

    def test_negative_age_rejected(self):
        with self.assertRaises(ValueError):
            Dog("Bad", -1, 5)


class TestSize(unittest.TestCase):
    def test_from_weight(self):
        self.assertIs(Size.from_weight(5), Size.SMALL)
        self.assertIs(Size.from_weight(15), Size.MEDIUM)
        self.assertIs(Size.from_weight(40), Size.LARGE)


if __name__ == "__main__":
    unittest.main()
