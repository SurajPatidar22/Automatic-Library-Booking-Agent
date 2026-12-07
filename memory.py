import json
import os

MEMORY_FILE = "memory.json"


def normalize_name(name):
    return " ".join(
        str(name).strip().lower().split()
    )


def load_memory():
    if not os.path.exists(MEMORY_FILE):
        return {}

    try:
        with open(MEMORY_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)

            if isinstance(data, dict):
                return data

    except Exception as e:
        print("Memory load error:", e)

    return {}


def save_memory(memory):
    with open(MEMORY_FILE, "w", encoding="utf-8") as file:
        json.dump(
            memory,
            file,
            indent=4
        )


def remember_person(name, vid):
    if not name or not vid:
        return

    name = normalize_name(name)
    vid = str(vid).strip()

    memory = load_memory()

    memory[name] = vid

    save_memory(memory)

    print(f"Remembered: {name} -> {vid}")


def get_vid(name):
    if not name:
        return None

    name = normalize_name(name)

    memory = load_memory()

    return memory.get(name)


def get_vids_from_names(names):
    vids = []
    missing_names = []

    for name in names:
        vid = get_vid(name)

        if vid:
            print(f"Found in memory: {name} -> {vid}")
            vids.append(str(vid))
        else:
            missing_names.append(name)

    return vids, missing_names


def remember_people_from_plan(plan):
    names = plan.get("names", [])
    vids = plan.get("vids", [])

    if isinstance(names, str):
        names = [names]

    if isinstance(vids, str):
        vids = [vids]

    for name, vid in zip(names, vids):
        remember_person(name, vid)


def save_booking(plan, result):
    print(f"Booking result: {result}")