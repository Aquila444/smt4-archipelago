from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from .. import items
from .. import locations

if TYPE_CHECKING:
    from ..smt4_patch import SMT4PatchInfo, SMT4Location
    from ..smt_types import SmtLocation, SmtItem

remote_ap_item_id = 15
remote_ap_item_name = "AP Item"


class RandomizationTable:

    def __init__(self, patch_info: SMT4PatchInfo):
        ap_location_map = {location.name: location for location in locations.locations}
        ap_item_map = {item.name: item for item in items.items}
        self.randomized_locations = {
            location.location_name: RandomizationTable.map_location(ap_location_map, ap_item_map, location)
            for location in patch_info.check_map.values()
        }
        self.route = patch_info.route

    @classmethod
    def map_location(cls,
                     ap_location_map: dict[str, SmtLocation],
                     ap_item_map: dict[str, SmtItem],
                     location: SMT4Location) -> RandomizedLocationInfo:
        ap_location_name = location.location_name
        ap_item_name = location.item_name
        ap_game_name = location.game_name

        ap_location = ap_location_map[ap_location_name]
        ap_location_id = ap_location.archipelago_id
        game_location_id = ap_location.game_id
        location_type = ap_location.type

        game_item = ap_item_map.get(ap_item_name)
        game_item_id = game_item.game_id if game_item else remote_ap_item_id
        ap_item_id = game_item.archipelago_id if game_item else 0

        is_remote_item = game_item_id == remote_ap_item_id

        return RandomizedLocationInfo(ap_location_name, ap_location_id, ap_item_name, ap_item_id,
                                      ap_game_name, location.player_name,
                                      game_location_id, game_item_id, location_type, is_remote_item)

    def get_locations_by_type(self, location_type: str) -> list[RandomizedLocationInfo]:
        return [location for location in self.randomized_locations.values() if location.location_type == location_type]


@dataclass
class RandomizedLocationInfo:
    ap_location_name: str
    ap_location_id: int
    ap_item_name: str
    ap_item_id: int
    ap_game_name: str
    ap_player_name: str
    game_location_id: str
    game_item_id: int
    location_type: str
    is_remote_item: bool
