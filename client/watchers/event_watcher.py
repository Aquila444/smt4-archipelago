import asyncio

from ..location_tracker import LocationTracker
from ...emulator.azahar import azahar
from ...patch.patch_output import EventRandomization

game_state_address = 0x8291B80


async def watch(location_tracker: LocationTracker, event_randomization: EventRandomization):
    flag_addresses = {location.flag_address for location in event_randomization.event_locations}

    previous_flags = {}
    while True:
        try:
            for flag_address in flag_addresses:
                address = game_state_address + flag_address
                flag_value = await azahar.read(address, 1)

                bitmap = reversed([(b >> shift) & 1 for b in flag_value for shift in range(7, -1, -1)])
                previous_bitmap = previous_flags.get(flag_address, [0] * 8)
                changed_bits = [(i, v2) for i, (v1, v2) in enumerate(zip(previous_bitmap, bitmap)) if
                                v1 != v2]

                for bit_number, bit_value in changed_bits:
                    #print(f"Address 0x{address:x} changed bit {bit_number}: {bit_value}")
                    event_locations = event_randomization.get_location_from_flag(flag_address, bit_number)

                    for event_location in event_locations:
                        bit_bool = True if bit_value == 1 else False
                        is_bit_set = not bit_bool if event_location.reverse_flag else bit_bool

                        ap_location_id = event_location.ap_location_id

                        if is_bit_set:
                            print(f"Event location checked: {event_location.ap_location_name} ({ap_location_id})")
                            location_tracker.check_location(ap_location_id)

                previous_flags[flag_address] = bitmap

            await asyncio.sleep(1)
        except Exception as e:
            print("Encountered an error while checking event state", e)
