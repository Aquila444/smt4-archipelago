from __future__ import annotations

from enum import Enum
from typing import TYPE_CHECKING

from BaseClasses import Region
from .smt_types import SmtRegion
from .utils.utils import load_data_file_as_json

if TYPE_CHECKING:
    from .world import SMT4World


def create_and_connect_regions(world: SMT4World) -> None:
    create_all_regions(world)
    connect_regions(world)


def create_all_regions(world: SMT4World) -> None:
    for smt_region in regions:
        required_routes = smt_region.required_routes
        selected_route = Route(world.options.route)
        valid_route = selected_route.name in required_routes or len(required_routes) == 0

        if valid_route:
            region = Region(smt_region.name, world.player, world.multiworld)
            world.multiworld.regions.append(region)


def connect_regions(world: SMT4World) -> None:
    for smt_region in regions:
        try:
            source_region = world.get_region(smt_region.name)
        except KeyError:
            continue

        if source_region:
            for entrance in smt_region.entrances:
                try:
                    destination_region = world.get_region(entrance.region)
                    source_region.connect(destination_region)
                except KeyError:
                    continue


def load_regions():
    region_file_name = "ap-regions.json"
    data = load_data_file_as_json(region_file_name)

    return [SmtRegion.from_dict(entry) for entry in data]


regions = load_regions()


class Route(Enum):
    NEUTRAL = 0
    CHAOS = 1
    LAW = 2
    NIHILISM = 3
