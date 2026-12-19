from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import TYPE_CHECKING
from collections import defaultdict

import orjson

from ..ap import items, locations

if TYPE_CHECKING:
    from ..ap.smt4_patch import SMT4PatchInfo, SMT4Location
    from ..ap.smt_types import SmtLocation, SmtItem

remote_ap_item_id = 15
remote_ap_item_name = "AP Item"


@dataclass
class PatchOutput:
    shop_randomization: ShopRandomization
    treasure_randomization: TreasureRandomization
    event_randomization: EventRandomization
    route: Route

    def to_json(self) -> bytes:
        return orjson.dumps(self)

    @classmethod
    def from_json(cls, json_data: bytes) -> PatchOutput:
        data = orjson.loads(json_data)

        shop_randomization = ShopRandomization.from_dict(data["shop_randomization"])
        treasure_randomization = TreasureRandomization.from_dict(data["treasure_randomization"])
        event_randomization = EventRandomization.from_dict(data["event_randomization"])
        route = Route(data["route"])

        return PatchOutput(shop_randomization, treasure_randomization, event_randomization, route)

    @classmethod
    def from_patch_info(cls, patch_info: SMT4PatchInfo) -> PatchOutput:
        ap_location_map = {location.name: location for location in locations.locations}
        ap_item_map = {item.name: item for item in items.items}

        mapped_locations = [cls.map_location(ap_location_map, ap_item_map, location)
                            for location in patch_info.check_map.values()]
        shop_randomization = ShopRandomization.from_locations(ap_location_map, mapped_locations)
        treasure_randomization = TreasureRandomization.from_locations(ap_location_map, mapped_locations)
        event_randomization = EventRandomization.from_locations(ap_location_map, mapped_locations)

        route = patch_info.route

        return PatchOutput(shop_randomization, treasure_randomization, event_randomization, route)

    @classmethod
    def map_location(cls,
                     ap_location_map: dict[str, SmtLocation],
                     ap_item_map: dict[str, SmtItem],
                     location: SMT4Location) -> PatchedLocation:
        ap_location_name = location.location_name
        ap_item_name = location.item_name
        ap_game_name = location.game_name

        ap_location = ap_location_map[ap_location_name]
        ap_location_id = ap_location.archipelago_id
        location_type = ap_location.type

        game_item = ap_item_map.get(ap_item_name)
        game_item_id = game_item.game_id if game_item else remote_ap_item_id
        ap_item_id = game_item.archipelago_id if game_item else 0

        is_remote_item = game_item_id == remote_ap_item_id

        return PatchedLocation(ap_location_name, ap_location_id, ap_item_name, ap_item_id,
                               ap_game_name, location.player_name,
                               game_item_id, location_type, is_remote_item)


@dataclass
class ShopRandomization:

    def __init__(self, shop_locations: list[ShopLocation]):
        self.shop_locations = shop_locations
        self._game_item_id_to_location = {location.game_item_id: location for location in shop_locations}

    def get_location_from_game_item_id(self, game_item_id: int) -> ShopLocation:
        return self._game_item_id_to_location[game_item_id]

    @classmethod
    def from_dict(cls, data: dict) -> ShopRandomization:
        shop_locations = [ShopLocation(**location) for location in data["shop_locations"]]

        return ShopRandomization(shop_locations)

    @classmethod
    def from_locations(cls, ap_location_map: dict[str, SmtLocation],
                       mapped_locations: list[PatchedLocation]) -> ShopRandomization:
        shop_locations = []

        for location in mapped_locations:
            if location.location_type != "shop":
                continue

            ap_location = ap_location_map[location.ap_location_name]
            properties = ap_location.properties
            shop_id = properties["shop_id"]
            shop_index = properties["shop_index"]

            shop_location = ShopLocation(**vars(location), shop_id=shop_id, shop_index=shop_index)
            shop_locations.append(shop_location)

        return ShopRandomization(shop_locations)


@dataclass
class TreasureRandomization:

    def __init__(self, treasure_locations: list[TreasureLocation]):
        self.treasure_locations = treasure_locations
        self.flag_to_treasure = {location.flag: location for location in self.treasure_locations}

    def get_location_from_flag(self, flag: str) -> TreasureLocation | None:
        return self.flag_to_treasure.get(flag)

    @classmethod
    def from_dict(cls, data: dict) -> TreasureRandomization:
        treasure_locations = [TreasureLocation(**location) for location in data["treasure_locations"]]

        return TreasureRandomization(treasure_locations)

    @classmethod
    def from_locations(cls, ap_location_map: dict[str, SmtLocation],
                       mapped_locations: list[PatchedLocation]) -> TreasureRandomization:
        treasure_locations = []

        for location in mapped_locations:
            if location.location_type != "treasure":
                continue

            ap_location = ap_location_map[location.ap_location_name]
            properties = ap_location.properties
            treasure_type = properties["treasure_type"]
            treasure_id = properties["treasure_id"]
            flag = properties["flag"]

            treasure_location = TreasureLocation(**vars(location), treasure_type=treasure_type, treasure_id=treasure_id,
                                                 flag=flag)
            treasure_locations.append(treasure_location)

        return TreasureRandomization(treasure_locations)


@dataclass
class EventRandomization:

    def __init__(self, event_locations: list[EventLocation]):
        self.event_locations = event_locations

        self.flag_to_location = defaultdict(list)
        for location in self.event_locations:
            key = self._get_flag_key(location.flag_address, location.flag_bit)
            self.flag_to_location[key].append(location)

    def get_location_from_flag(self, flag_address: int, flag_bit: int) -> list[EventLocation]:
        key = self._get_flag_key(flag_address, flag_bit)

        return self.flag_to_location.get(key, [])

    def _get_flag_key(self, flag_address: int, flag_bit: int) -> str:
        return f"{flag_address}-{flag_bit}"

    @classmethod
    def from_dict(cls, data: dict) -> EventRandomization:
        event_locations = [EventLocation(**location) for location in data["event_locations"]]

        return EventRandomization(event_locations)

    @classmethod
    def from_locations(cls, ap_location_map: dict[str, SmtLocation],
                       mapped_locations: list[PatchedLocation]) -> EventRandomization:
        event_locations = []

        for location in mapped_locations:
            if location.location_type != "event":
                continue

            ap_location = ap_location_map[location.ap_location_name]
            properties = ap_location.properties
            event = properties["event"]
            item_address = properties["item_address"]
            flag_address = properties["flag_address"]
            flag_bit = properties["flag_bit"]
            reverse_flag = properties["reverse_flag"]

            event_location = EventLocation(**vars(location), event=event, item_address=item_address,
                                           flag_address=flag_address, flag_bit=flag_bit, reverse_flag=reverse_flag)
            event_locations.append(event_location)

        return EventRandomization(event_locations)


@dataclass
class PatchedLocation:
    ap_location_name: str
    ap_location_id: int
    ap_item_name: str
    ap_item_id: int
    ap_game_name: str
    ap_player_name: str
    game_item_id: int
    location_type: str
    is_remote_item: bool


@dataclass
class ShopLocation(PatchedLocation):
    shop_id: int
    shop_index: int


@dataclass
class TreasureLocation(PatchedLocation):
    treasure_type: str
    treasure_id: int
    flag: str


@dataclass
class EventLocation(PatchedLocation):
    event: str
    item_address: int
    flag_address: int
    flag_bit: int
    reverse_flag: bool


class Route(Enum):
    NEUTRAL = 0
    CHAOS = 1
    LAW = 2
    NIHILISM = 3
