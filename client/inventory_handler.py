import struct
from itertools import batched

from ..emulator.azahar import azahar
from ..config.config import DATA_DIR
from ..emulator.memory import read_memory
from ..ap.items import items

base_inventory_address = 0x829b474
inventory_length = 3900
item_cap = 255


class InventoryHandler:

    def __init__(self):
        self.inventory_id_to_item_id = self.get_inventory_map_from_file()
        self.item_id_to_inventory_index = {item_id: inventory_id for inventory_id, item_id in
                                           self.inventory_id_to_item_id.items()}
        self.ap_id_to_item_id = {item.archipelago_id: item.game_id for item in items}

    async def receive_item(self, ap_item_id: int) -> None:
        item_id = self.ap_id_to_item_id[ap_item_id]
        current_item_count = await self.get_inventory_count(item_id)

        new_item_count = min(current_item_count + 1, item_cap)

        await self.set_item_count(item_id, new_item_count)

    async def set_item_count(self, item_id: int, item_count: int) -> None:
        address = self.get_address_for_item_id(item_id)

        item_count_bytes = struct.pack("<H", item_count)
        await azahar.write(address, item_count_bytes)

    async def get_inventory_counts(self) -> dict[int, int]:
        inventory_bytes = await read_memory(base_inventory_address, inventory_length)

        inventory_counts = [int.from_bytes(byte_value, "little") for byte_value in batched(inventory_bytes, 2)]

        return {self.get_item_id_from_inventory_id(i): count for i, count in enumerate(inventory_counts)}

    async def get_inventory_count(self, item_id: int) -> int:
        address = self.get_address_for_item_id(item_id)

        item_count_bytes = await read_memory(address, 1)
        return int.from_bytes(item_count_bytes, byteorder="little")

    def get_item_id_from_inventory_id(self, inventory_id: int) -> int:
        return self.inventory_id_to_item_id[inventory_id]

    def get_inventory_id_from_item_id(self, item_id: int) -> int:
        return self.item_id_to_inventory_index[item_id]

    def get_address_for_item_id(self, item_id: int) -> int:
        inventory_index = self.item_id_to_inventory_index[item_id]

        return self.get_address_for_inventory_index(inventory_index)

    def get_address_for_inventory_index(self, inventory_index: int) -> int:
        offset = 2 * inventory_index

        return base_inventory_address + offset

    def get_inventory_map_from_file(self) -> dict[int, int]:
        file_path = DATA_DIR / "inventory-index-to-item-id.txt"

        with open(file_path, "r") as mapping_file:
            lines = mapping_file.readlines()

            return {int(line.split(": ")[0].strip()): int(line.split(": ")[1].strip()) for line in lines}
