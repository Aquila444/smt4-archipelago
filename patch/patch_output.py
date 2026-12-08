from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

import orjson


@dataclass
class PatchOutput:
    shop_randomization: ShopRandomization
    route: Route

    def to_json(self) -> bytes:
        return orjson.dumps(self)

    @classmethod
    def from_json(cls, json_data: bytes) -> PatchOutput:
        data = orjson.loads(json_data)

        shop_randomization = ShopRandomization.from_dict(data["shop_randomization"])
        route = Route(data["route"])

        return PatchOutput(shop_randomization, route)


@dataclass
class ShopRandomization:

    def __init__(self, shop_locations: list[PatchedLocation]):
        self.shop_locations = shop_locations
        self._game_item_id_to_location = {location.game_item_id: location for location in shop_locations}

    def get_location_from_game_item_id(self, game_item_id: int) -> PatchedLocation:
        return self._game_item_id_to_location[game_item_id]

    @classmethod
    def from_dict(cls, data: dict) -> ShopRandomization:
        shop_locations = [PatchedLocation(**location) for location in data["shop_locations"]]

        return ShopRandomization(shop_locations)


@dataclass
class PatchedLocation:
    ap_location_name: str
    ap_location_id: int
    ap_item_name: str
    ap_item_id: int
    ap_game_name: str
    ap_player_name: str
    game_location_id: str
    game_item_id: int
    is_remote_item: bool


class Route(Enum):
    NEUTRAL = 0
    CHAOS = 1
    LAW = 2
    NIHILISM = 3
