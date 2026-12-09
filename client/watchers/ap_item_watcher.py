import asyncio

from ..inventory_handler import InventoryHandler
from ...patch.randomization import remote_ap_item_id


async def watch(inventory_handler: InventoryHandler) -> None:
    while True:
        ap_item_count = await inventory_handler.get_inventory_count(remote_ap_item_id)

        if ap_item_count > 0:
            await inventory_handler.set_item_count(remote_ap_item_id, 0)

        await asyncio.sleep(1)
