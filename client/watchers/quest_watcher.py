import struct
from itertools import batched

from ...emulator.memory import memory_handler
from ...game.quests.quests import quest_table

game_state_address = 0x8291b4c

quest_offset = 0x0000BC28 + 52
quest_address = game_state_address + quest_offset
quest_section_length = 920

quest_id_to_quest = {quest.quest_id: quest for quest in quest_table.quests}


async def watch():
    await memory_handler(quest_address, quest_section_length, quest_handler)


async def quest_handler(previous_bytes: bytes, current_bytes: bytes):
    try:
        previous_state = [bytes(byte_value) for byte_value in batched(previous_bytes, 4)]
        current_state = [bytes(byte_value) for byte_value in batched(current_bytes, 4)]

        updated_quests = [(i + 1, v1, v2) for i, (v1, v2) in enumerate(zip(previous_state, current_state)) if
                          v1 != v2]

        for quest_id, previous_value, current_value in updated_quests:
            current_value_ints = struct.unpack("<4B", current_value)
            previous_value_ints = struct.unpack("<4B", previous_value)

            quest = quest_id_to_quest.get(quest_id)

            print(f"Quest {quest.name} ({quest.quest_id}) changed state from {previous_value_ints} to {current_value_ints}")

    except Exception as e:
        print("Encountered an error while checking quests", e)
