from __future__ import annotations

import asyncio
import struct
from pathlib import Path
from typing import TYPE_CHECKING

from .patch_output import PatchOutput, remote_ap_item_id, remote_ap_item_name, ShopRandomization, \
    ShopLocation
from .rom import unpack_rom, build_rom
from ..game.items.consumables import Consumable, ItemIcon, ConsumableTarget, ConsumableEffect
from ..game.items.gear import GearType, Weapon, TargetType, StatusEffect, Element, WeaponType
from ..game.items.item_table import item_table, ItemType
from ..game.shops.shop_table import shop_table
from ..game.treasure.treasure import loot_table, LootLocation, LootDrop
from ..utils.utils import to_fullwidth

if TYPE_CHECKING:
    from ..ap.smt4_patch import SMT4PatchInfo


def patch(rom_file_path: Path, patch_info: SMT4PatchInfo, target_path: Path) -> PatchOutput:
    patch_output = PatchOutput.from_patch_info(patch_info)

    return asyncio.run(patch_inner(rom_file_path, patch_output, target_path))


async def patch_inner(rom_file_path: Path, patch_output: PatchOutput, target_path: Path) -> PatchOutput:
    print("Unpacking rom.")
    await unpack_rom(rom_file_path)

    print("Applying patches.")

    romfs_path = rom_file_path.parent / "ExtractedRomFS"

    patch_items(romfs_path)
    patch_loot(romfs_path, patch_output)
    shop_randomization = patch_shops(romfs_path, patch_output)
    patch_events(romfs_path, patch_output)

    print("Finished applying patches.")

    print("Rebuilding rom.")
    await build_rom(rom_file_path, target_path)

    return PatchOutput(shop_randomization, patch_output.treasure_randomization, patch_output.event_randomization,
                       patch_output.route)


def patch_events(romfs_path: Path, patch_output: PatchOutput):
    event_locations = patch_output.event_randomization.event_locations

    for event_location in event_locations:
        patch_event(romfs_path, event_location.event, event_location.item_address, event_location.game_item_id)


def patch_event(romfs_path: Path, event: str, address: int, item_id: int):
    script_name = f"{event}.bf"
    script_path = romfs_path / "event" / event / script_name

    #print(f"Modifying script at {script_path}")

    new_value_bytes = struct.pack("<H", item_id)

    with open(script_path, "r+b") as f:
        f.seek(address)
        current_value = int.from_bytes(f.read(2), "little")
        #print(f"Setting item id from {current_value} to {item_id}")

        f.seek(address)
        f.write(new_value_bytes)


def patch_loot(romfs_path: Path, patch_output: PatchOutput):
    treasure_locations = patch_output.treasure_randomization.treasure_locations
    new_game_locations = {
        randomized_location.treasure_id: map_loot_entry(int(randomized_location.treasure_id),
                                                        randomized_location.game_item_id)
        for randomized_location in treasure_locations
    }

    loot_table.locations = loot_table.locations | new_game_locations
    loot_table.to_file(romfs_path)


def map_loot_entry(location_id: int, item_id: int) -> LootLocation:
    drop = LootDrop(item_id, 100, "")

    return LootLocation(location_id, [drop])


def patch_items(romfs_path: Path):
    original_item = item_table.get_item_by_id(remote_ap_item_id)

    consumables = item_table.item_categories[1]

    description = to_fullwidth("Archipelago item from another player")
    new_item = Consumable(remote_ap_item_id, remote_ap_item_name, None, description, "hpup", 0, 0, 0, 0, 1,
                          100, 50, 0, 0, 0,
                          ItemIcon.QUESTION_MARK, 0, ConsumableTarget.SINGLE, ConsumableEffect.NONE,
                          original_item.unknown_1, original_item.unknown_2, original_item.unknown_3,
                          original_item.unknown_4)
    consumables.items[remote_ap_item_id - 1] = new_item

    item_table.to_file(romfs_path)


def patch_shops(romfs_path: Path, patch_output: PatchOutput) -> ShopRandomization:
    shop_locations = patch_output.shop_randomization.shop_locations

    gear_items = item_table.get_category(ItemType.GEAR)
    unused_item_names = {"予備枠", "？？？"}
    unused_gear_items = ((index, item) for index, item in enumerate(gear_items.items) if item.name in unused_item_names)

    shop_randomizations = []

    for randomized_location in shop_locations:
        item_id = randomized_location.game_item_id
        ap_location_name = randomized_location.ap_location_name
        ap_item_name = randomized_location.ap_item_name
        player_name = randomized_location.ap_player_name

        is_remote_item = randomized_location.is_remote_item
        if is_remote_item:
            index, unused_item = next(unused_gear_items)
            final_item_id = unused_item.item_id
            shop_ap_item = create_shop_ap_item(final_item_id, player_name, ap_item_name)
            gear_items.items[index] = shop_ap_item
        else:
            final_item_id = item_id

        shop_id = randomized_location.shop_id
        shop_index = randomized_location.shop_index
        shop_item = shop_table.get_shop_item(shop_id, shop_index)
        shop_item.item_id = final_item_id

        shop_randomization = ShopLocation(ap_location_name, randomized_location.ap_location_id, ap_item_name,
                                          randomized_location.ap_item_id, randomized_location.ap_game_name,
                                          player_name, final_item_id, randomized_location.location_type, is_remote_item,
                                          shop_id, shop_index)
        shop_randomizations.append(shop_randomization)

    shop_table.to_file(romfs_path)
    item_table.to_file(romfs_path)

    return ShopRandomization(shop_randomizations)


def create_shop_ap_item(item_id: int, player_name: str, item_name: str):
    if len(item_name) >= 16:
        truncated_item_name = item_name[:13] + "..."
    else:
        truncated_item_name = item_name

    description = f"{player_name}: {item_name}"
    full_width_description = to_fullwidth(description)
    cleaned_description = full_width_description.encode(encoding="shift_jis", errors="ignore").decode(
        encoding="shift_jis", errors="ignore")

    return Weapon(item_id=item_id, name=truncated_item_name, original_name=None, description=cleaned_description,
                  gear_type=GearType.MELEE, purchase_price=1000, sell_price=0,
                  unknown_1=0, unknown_2=0, unknown_3=0, unknown_4=0, unknown_5=0, unknown_6=0, unknown_7=[0, 0, 0],
                  unknown_8=0, unknown_9=0, unknown_10=0,
                  damage=0, element=Element.ALMIGHTY, min_hits=0, max_hits=0, target_type=TargetType.SINGLE_ENEMY,
                  hit_chance=0, status_effect=StatusEffect.NONE, status_chance=0, weapon_type=WeaponType.SWORD)


if __name__ == '__main__':
    patch()
