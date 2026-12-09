import asyncio
from collections import deque
from pathlib import Path

from settings import get_settings


class LocationTracker:

    def __init__(self):
        self.check_queue = asyncio.Queue()
        self.pending_locations = deque()
        self.checked_locations = self.get_locations_from_file()

    def check_location(self, location_id: int):
        if location_id not in self.checked_locations:
            self.pending_locations.append(location_id)

    async def get_location(self) -> int:
        return await self.check_queue.get()

    def clear_locations(self) -> None:
        self.pending_locations.clear()

    async def publish_locations(self) -> None:
        while self.pending_locations:
            location = self.pending_locations.popleft()
            self.check_queue.put_nowait(location)
            self.checked_locations.add(location)
            self.write_to_file(location)

    @classmethod
    def write_to_file(cls, location_id: int) -> None:
        file_path = cls.get_data_file_path()

        with open(file_path, "a+") as file:
            file.write(str(location_id) + "\n")
            file.flush()

    @classmethod
    def get_data_file_path(cls) -> Path:
        azahar_path = get_settings().smt4.azahar_path
        azahar_folder = Path(azahar_path).parent

        return azahar_folder / "location-data.csv"

    @classmethod
    def get_locations_from_file(cls) -> set[int]:
        file_path = cls.get_data_file_path()

        try:
            print(f"Reading location data from {file_path}")

            with open(file_path, "r") as file:
                lines = file.readlines()
                return {int(line.strip()) for line in lines}
        except FileNotFoundError:
            return set()
