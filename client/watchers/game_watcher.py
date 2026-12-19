import asyncio
import time
from datetime import datetime
from pathlib import Path

from NetUtils import NetworkItem
from settings import get_settings
from . import treasure_watcher, ap_item_watcher, shop_watcher, alignment_watcher, quest_watcher, event_watcher
from ..inventory_handler import InventoryHandler
from ..item_tracker import ReceivedSmtItem, ItemTracker
from ..location_tracker import LocationTracker
from ...emulator.memory import memory_handler
from ...patch.patch_output import PatchOutput, Route

game_time_address = 0x82b10e0
game_time_length = 4

cutscene_length = 16
target_cutscenes = {
    Route.NEUTRAL.name: (0x82f0527, "cut_anim014"),
    Route.CHAOS.name: (0x86c72a7, "chaos_end"),
    Route.LAW.name: (0x86c72a7, "cut_anim012"),
    Route.NIHILISM.name: (0x82f0427, "cut_anim011")
}


class GameWatcher:

    def __init__(self, patch_output: PatchOutput):
        self.game_complete = False
        self.player_in_game = False
        self.likely_save_load = False
        self.stable_iterations = 0
        self.loaded_save_time = 0
        self.tentative_load_time = 0
        self.active_save = 0

        self.location_tracker = LocationTracker()
        self.item_tracker = ItemTracker()
        self.inventory_handler = InventoryHandler()
        self.patch_output = patch_output

    async def start(self) -> None:
        asyncio.create_task(memory_handler(game_time_address, game_time_length, self.game_load_check, interval=1))

        target_cutscene_entry = target_cutscenes[self.patch_output.route.name]
        cutscene_address = target_cutscene_entry[0]
        target_cutscene = target_cutscene_entry[1]
        check_completed = lambda x, y: self.check_game_completed(x, y, target_cutscene)
        asyncio.create_task(memory_handler(cutscene_address, cutscene_length, check_completed))

        asyncio.create_task(treasure_watcher.watch(self.location_tracker, self.patch_output.treasure_randomization))
        asyncio.create_task(
            shop_watcher.watch(self.location_tracker, self.inventory_handler, self.patch_output.shop_randomization))
        asyncio.create_task(ap_item_watcher.watch(self.inventory_handler))
        asyncio.create_task(alignment_watcher.watch(self.patch_output.route))
        asyncio.create_task(quest_watcher.watch())
        asyncio.create_task(event_watcher.watch(self.location_tracker, self.patch_output.event_randomization))

    async def check_game_completed(self, previous_bytes: bytes, current_bytes: bytes, target_cutscene: str) -> None:
        try:
            current_cutscene = current_bytes.decode("utf8", errors="ignore")

            self.game_complete = current_cutscene.startswith(target_cutscene)
        except Exception as e:
            print("Encountered an error while checking game completed", e)

    async def game_load_check(self, previous_bytes: bytes, current_bytes: bytes):
        previous_time = int.from_bytes(previous_bytes, "little")
        current_time = int.from_bytes(current_bytes, "little")
        time_difference = abs(current_time - previous_time)

        likely_loaded = time_difference > 5
        if likely_loaded:
            self.likely_save_load = True
            self.stable_iterations = 0
            self.tentative_load_time = current_time

            self.location_tracker.clear_locations()

            return
        else:
            self.stable_iterations += 1

        if self.likely_save_load and self.stable_iterations == 3:
            self.player_in_game = True
            self.likely_save_load = False
            self.loaded_save_time = self.tentative_load_time
            print(f"Save load detected, recording loaded time as {self.loaded_save_time}")

            self.set_active_save()
            save_timestamp = self.get_previous_saved_timestamp()

            date = datetime.fromtimestamp(save_timestamp)
            date_string = date.strftime("%Y-%m-%d %H:%M:%S")
            print(f"Recovering items since {date_string}")

            missing_items = self.item_tracker.get_items_after_time(save_timestamp)
            for item in missing_items:
                print(f"Recovered missing item: {item.ap_item_id}")
                await self.inventory_handler.receive_item(item.ap_item_id)

            self.location_tracker.clear_locations()

        if self.player_in_game and self.stable_iterations >= 3:
            await self.location_tracker.publish_locations()

    def set_active_save(self):
        save_file_1 = self.get_save_file(1)
        save_file_2 = self.get_save_file(2)

        try:
            with open(save_file_1, "rb") as save_1:
                game_time_1 = self.get_game_time_from_save(save_1)
        except FileNotFoundError:
            game_time_1 = 0

        try:
            with open(save_file_2, "rb") as save_2:
                game_time_2 = self.get_game_time_from_save(save_2)
        except FileNotFoundError:
            game_time_2 = 0

        time_difference_1 = abs(self.loaded_save_time - game_time_1)
        time_difference_2 = abs(self.loaded_save_time - game_time_2)

        if game_time_1 == 0:
            self.active_save = 2
        elif game_time_2 == 0:
            self.active_save = 1
        elif time_difference_1 <= time_difference_2:
            self.active_save = 1
        else:
            self.active_save = 2

        print(f"Active save was set to {self.active_save}")

    @classmethod
    def get_game_time_from_save(cls, save_file):
        save_file.seek(0x000000D0)
        game_time_bytes = save_file.read(4)

        return int.from_bytes(game_time_bytes, "little")

    def get_previous_saved_timestamp(self) -> int:
        save_file = self.get_save_file(self.active_save)

        return int(save_file.stat().st_mtime)

    @classmethod
    def get_save_file(cls, save_id: int):
        azahar_path = get_settings().smt4.azahar_path
        azahar_folder = Path(azahar_path).parent

        sdmc_folder = azahar_folder / "user" / "sdmc"
        save_folder = sdmc_folder / "Nintendo 3DS/00000000000000000000000000000000/00000000000000000000000000000000/title/00040000/000e5c00/data/00000001"

        return save_folder / f"sdds4game{save_id}.sav"

    async def get_location(self) -> int:
        return await self.location_tracker.get_location()

    async def give_item(self, index: int, item: NetworkItem) -> None:
        timestamp = int(time.time())

        received_smt_item = ReceivedSmtItem(index, timestamp, item.item)
        new_item = self.item_tracker.register_item(received_smt_item)

        if self.player_in_game and new_item:
            print(f"Gave item from server: {item.item}")
            await self.inventory_handler.receive_item(item.item)
