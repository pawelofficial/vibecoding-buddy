"""Command-line interface: argparse subcommands and structural pattern matching."""

from __future__ import annotations

import argparse
import asyncio
import logging
from typing import Sequence

from shelter import __version__
from shelter.config import Settings
from shelter.events import bus
from shelter.exceptions import ShelterError
from shelter.models import Cat, Dog, Species
from shelter.services import AdoptionService, Shelter
from shelter.services.adoption import Adopter
from shelter.services.vet import checkup_all
from shelter.storage import JsonFileRepository
from shelter.utils import format_table
from shelter.utils.logging_setup import setup_logging

logger = logging.getLogger(__name__)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="shelter", description="Manage a tiny animal shelter.")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("-v", "--verbose", action="store_true", help="debug logging")
    sub = parser.add_subparsers(dest="command", required=True)

    list_p = sub.add_parser("list", help="list animals")
    list_p.add_argument("--species", choices=[s.value for s in Species])

    add_p = sub.add_parser("add", help="admit a new animal")
    add_p.add_argument("species", choices=[s.value for s in Species])
    add_p.add_argument("name")
    add_p.add_argument("age", type=int)
    add_p.add_argument("weight", type=float)

    adopt_p = sub.add_parser("adopt", help="adopt an animal")
    adopt_p.add_argument("animal_id")
    adopt_p.add_argument("adopter_name")
    adopt_p.add_argument("adopter_email")
    adopt_p.add_argument("--garden", action="store_true")

    sub.add_parser("stats", help="show statistics")
    sub.add_parser("checkup", help="run async vet check-ups")
    return parser


@bus.on("animal.admitted")
def _announce_admission(animal, **_) -> None:
    print(f"Welcome, {animal}! {animal.speak()}")


@bus.on("animal.adopted")
def _announce_adoption(animal, record, **_) -> None:
    print(f"{animal.name} found a home with {record.adopter.name} (fee {record.fee:.2f})")


def run(args: argparse.Namespace, settings: Settings) -> None:
    repo = JsonFileRepository(settings.data_file)
    with Shelter("Happy Paws", settings.capacity, repo) as shelter:
        match args.command:
            case "list":
                animals = shelter.by_species(Species(args.species)) if args.species else sorted(shelter)
                print(format_table([a.to_dict() for a in animals]))
            case "add":
                cls = Dog if args.species == Species.DOG.value else Cat
                shelter.admit(cls(args.name, args.age, args.weight))
            case "adopt":
                adopter = Adopter(args.adopter_name, args.adopter_email, has_garden=args.garden)
                AdoptionService(shelter).adopt(args.animal_id, adopter)
            case "stats":
                for key, value in shelter.stats().items():
                    print(f"{key:>15}: {value}")
            case "checkup":
                results = asyncio.run(checkup_all(shelter.available()))
                print(format_table([vars(r) for r in results]))
            case other:
                raise ValueError(f"Unknown command {other}")


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    settings = Settings.from_env()
    setup_logging("DEBUG" if args.verbose else settings.log_level)
    try:
        run(args, settings)
    except ShelterError as exc:
        logger.error("%s", exc)
        return 1
    except KeyboardInterrupt:
        return 130
    return 0
