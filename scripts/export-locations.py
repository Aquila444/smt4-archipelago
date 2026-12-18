import re

import orjson

from ..ap.locations import SmtLocation
from ..config.config import DATA_DIR
from ..game.shops.shop_table import shop_table
from ..utils.ids import IdGenerator

pattern = re.compile(r"(\d+): ([^;]+); ([^;]+);(.*)")
id_generator = IdGenerator()


def main():
    treasure_locations = create_treasure_locations()
    shop_locations = create_shop_locations()
    event_locations = create_event_locations()

    locations = treasure_locations + shop_locations + event_locations

    output_path = DATA_DIR / "ap-locations.json"
    with open(output_path, "wb+") as f:
        encoded_json = orjson.dumps(locations)
        f.write(encoded_json)


def create_event_locations() -> list[SmtLocation]:
    event_locations_path = DATA_DIR / "event-locations.json"

    with open(event_locations_path, "rb") as f:
        event_locations = orjson.loads(f.read())

    locations = []

    for event_location in event_locations:
        location_name = event_location["name"]
        archipelago_id = id_generator.get_new_id()
        region = location_name.split(":")[0]
        type = "event"

        event = event_location["event"]

        item_address = event_location["item_address"]
        item_address_value = int(item_address, 16)

        item_id = event_location["item_id"]

        flag_address = event_location["flag_address"]
        flag_address_value = int(flag_address, 16)

        flag_bit = event_location["flag_bit"]

        reverse_flag = event_location.get("reverse_flag")
        reverse_flag_value = reverse_flag if reverse_flag is not None else False

        properties = {
            "event": event,
            "item_address": item_address_value,
            "item_id": item_id,
            "flag_address": flag_address_value,
            "flag_bit": flag_bit,
            "reverse_flag": reverse_flag_value
        }

        location = SmtLocation(location_name, archipelago_id, region, type, properties)
        locations.append(location)

    return locations


def create_treasure_locations() -> list[SmtLocation]:
    drop_locations_path = DATA_DIR / "drop-locations.txt"

    with open(drop_locations_path, "r") as f:
        lines = f.readlines()

    locations = []
    for line in lines:
        treasure_location = map_treasure_location(line)

        if treasure_location is not None:
            locations.append(treasure_location)

    return locations


def map_treasure_location(line: str) -> SmtLocation | None:
    match = re.match(pattern, line)

    treasure_id = int(match.group(1))
    region = match.group(2)

    name = match.group(3)
    location_name = f"{region}: {name}"

    flag = match.group(4).strip()

    if "chest" in name.lower():
        treasure_type = "chest"
    elif "dead hunter" in name.lower():
        treasure_type = "corpse"
    elif "relic" in name.lower():
        treasure_type = "relic"
    else:
        treasure_type = ""

    type = "treasure"

    properties = {
        "treasure_type": treasure_type,
        "treasure_id": treasure_id,
        "flag": flag
    }

    if flag != "":
        archipelago_id = id_generator.get_new_id()

        return SmtLocation(location_name, archipelago_id, region, type, properties)
    else:
        return None


def create_shop_locations() -> list[SmtLocation]:
    with open(DATA_DIR / "shop-regions.txt", "r") as f:
        lines = f.readlines()
        shop_to_region = {int(line.split(": ")[0]): line.split(": ")[1].strip() for line in lines}

    type = "shop"

    locations = []
    for shop in shop_table.shops:
        shop_id = shop.shop_id
        region = shop_to_region.get(shop_id)

        if region is None:
            continue

        for index, item in enumerate(shop.shop_items):
            location_name = f"{region} - Item {index + 1}"
            archipelago_id = id_generator.get_new_id()

            properties = {
                "shop_id": shop_id,
                "shop_index": index
            }

            location = SmtLocation(location_name, archipelago_id, region, type, properties)
            locations.append(location)

    return locations


if __name__ == '__main__':
    main()
