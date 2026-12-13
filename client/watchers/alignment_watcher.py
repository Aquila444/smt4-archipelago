import asyncio

from ...emulator.azahar import azahar
from ...patch.patch_output import Route

alignment_address = 0x8291d04
alignment_length = 2

alignment_map = {
    Route.NEUTRAL.name: 0,
    Route.CHAOS.name: -50,
    Route.LAW.name: 50,
    Route.NIHILISM.name: 0
}


async def watch(route: Route) -> None:
    target_value = alignment_map[route.name]
    alignment_bytes = target_value.to_bytes(alignment_length, signed=True)

    print(f"Active route: {route.name}.\nSetting alignment to {target_value}.")

    while True:
        try:
            await azahar.write(alignment_address, alignment_bytes)

            await asyncio.sleep(1)
        except Exception as e:
            print("Encountered an error in alignment watcher", e)
