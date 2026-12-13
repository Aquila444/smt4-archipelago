import asyncio

from ..inventory_handler import InventoryHandler
from ..location_tracker import LocationTracker
from ...patch.patch_output import ShopRandomization

inventory_address = 0x829b474
inventory_length = 3913


async def watch(location_tracker: LocationTracker,
                inventory_handler: InventoryHandler,
                shop_randomization: ShopRandomization):
    shop_ap_item_ids = {randomization.game_item_id for randomization in shop_randomization.shop_locations
                        if randomization.is_remote_item}

    previous_inventory_state = {}
    while True:
        try:
            current_inventory_state = await inventory_handler.get_inventory_counts()

            for item_id, current_count in current_inventory_state.items():
                if item_id not in shop_ap_item_ids:
                    continue

                previous_count = previous_inventory_state.get(item_id, 0)

                if previous_count == 0 and current_count > 0:
                    shop_location = shop_randomization.get_location_from_game_item_id(item_id)
                    location_tracker.check_location(shop_location.ap_location_id)

            previous_inventory_state = current_inventory_state
            await asyncio.sleep(1)
        except Exception as e:
            print("Encountered an error while checking inventory state", e)
