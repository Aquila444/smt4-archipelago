from itertools import batched

from ..location_tracker import LocationTracker
from ...emulator.memory import memory_handler
from ...patch.patch_output import ShopRandomization

inventory_address = 0x829b564
inventory_length = 3913


async def watch(location_tracker: LocationTracker, shop_randomization: ShopRandomization):
    handler = lambda x, y: shop_handler(x, y, location_tracker, shop_randomization)

    await memory_handler(inventory_address, inventory_length, handler)


async def shop_handler(previous_bytes: bytes, current_bytes: bytes,
                       location_tracker: LocationTracker, shop_randomization: ShopRandomization):
    previous_state = [int.from_bytes(byte_value, "little") for byte_value in batched(previous_bytes, 2)]
    current_state = [int.from_bytes(byte_value, "little") for byte_value in batched(current_bytes, 2)]

    shop_ap_item_ids = {randomization.game_item_id for randomization in shop_randomization.shop_locations
                        if randomization.is_remote_item}

    updated_items = [(i + 1, v1, v2) for i, (v1, v2) in enumerate(zip(previous_state, current_state)) if
                     v1 == 0 and v2 > 0 and i + 1 in shop_ap_item_ids]

    for item_id, old_value, new_value in updated_items:
        shop_location = shop_randomization.get_location_from_game_item_id(item_id)
        location_tracker.check_location(shop_location.ap_location_id)
