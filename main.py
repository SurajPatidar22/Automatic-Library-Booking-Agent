import os
import json

from dotenv import load_dotenv
from playwright.sync_api import sync_playwright

from agent import GeminiAgent
from lpu_booking import BookingRequest, LPUBooking

from memory import (
    get_vids_from_names,
    remember_people_from_plan,
    save_booking
)


load_dotenv(override=True)


def merge_vids_from_memory(plan):
    names = plan.get("names", [])
    vids = plan.get("vids", [])

    if isinstance(names, str):
        names = [names]

    if isinstance(vids, str):
        vids = [vids]

    names = [
        str(name).strip()
        for name in names
        if str(name).strip()
    ]

    vids = [
        str(vid).strip()
        for vid in vids
        if str(vid).strip()
    ]

    plan["names"] = names
    plan["vids"] = vids

    seat_count = int(plan.get("seat_count", 0))

    print("\nChecking saved VID memory...")

    remembered_vids, missing_names = get_vids_from_names(names)

    final_vids = []

    for index, name in enumerate(names):
        if index < len(vids):
            final_vids.append(vids[index])

        elif index < len(remembered_vids):
            final_vids.append(remembered_vids[index])

    plan["vids"] = final_vids

    if missing_names:
        plan["needs_clarification"] = True
        plan["clarification"] = (
            "Please provide the VID for: "
            + ", ".join(missing_names)
        )

    elif len(final_vids) >= seat_count:
        plan["needs_clarification"] = False
        plan["clarification"] = None

    return plan


def get_current_page(context):
    print("\nChecking open Chrome tabs...")

    if not context.pages:
        return context.new_page()

    for page in context.pages:
        print("Found page:", page.url)

        if "ums.lpu.in" in page.url.lower():
            print("\nUsing UMS page for automatic navigation.")
            return page

    return context.pages[-1]


def main():

    print("=" * 45)
    print("LPU GEMINI BOOKING AGENT")
    print("=" * 45)

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        print("\nERROR: GEMINI_API_KEY not found.")
        print("Make sure .env is in the same folder.")
        return

    try:
        agent = GeminiAgent()
    except Exception as e:
        print("\nCould not start Gemini Agent:")
        print(e)
        return

    chrome_url = os.getenv(
        "CHROME_CDP_URL",
        "http://127.0.0.1:9222"
    )

    with sync_playwright() as p:

        try:
            browser = p.chromium.connect_over_cdp(chrome_url)
            print("\nConnected to Chrome.")

        except Exception as e:
            print("\nCannot connect to Chrome:")
            print(e)
            return

        if not browser.contexts:
            print("\nNo Chrome context found.")
            return

        context = browser.contexts[0]

        while True:

            text = input(
                "\nBooking request (or exit): "
            ).strip()

            if text.lower() in {"exit", "quit"}:
                print("\nGoodbye.")
                return

            if not text:
                continue

            try:
                print("\nUnderstanding your request...")

                plan = agent.parse(text)

                plan = merge_vids_from_memory(plan)

                print("\nAI UNDERSTOOD:")

                print(json.dumps(plan, indent=2))

                if plan.get("needs_clarification"):
                    print("\nClarification needed:")
                    print(
                        plan.get(
                            "clarification",
                            "Please provide more details."
                        )
                    )
                    continue

                count = int(plan.get("seat_count", 0))
                vids = plan.get("vids", [])

                if count <= 0:
                    print("\nInvalid seat count.")
                    continue

                if len(vids) < count:
                    print(
                        f"\nNot enough VIDs. "
                        f"Need {count}, found {len(vids)}."
                    )
                    continue

                remember_people_from_plan(plan)

                prepare = input(
                    "\nType PREPARE to start booking: "
                ).strip()

                if prepare.upper() != "PREPARE":
                    print("\nBooking cancelled.")
                    continue

                page = get_current_page(context)

                request = BookingRequest(
                    date=plan["date"],
                    from_time=plan["from_time"],
                    to_time=plan["to_time"],
                    seat_count=count,
                    vids=vids[:count],
                    room_type=plan.get(
                        "room_type",
                        "Discussion Room"
                    ),
                    location=plan.get(
                        "location",
                        "Central Library"
                    ),
                    room=plan.get(
                        "room",
                        "4D3: Discussion Room 3"
                    ),
                    seat_numbers=plan.get(
                        "seat_numbers",
                        []
                    )
                )

                booking = LPUBooking(page)

                print("\n" + "=" * 45)
                print("STARTING AUTOMATIC BOOKING")
                print("=" * 45)

                booking.prepare(request)

                result = booking.submit()

                save_booking(plan, result)

                print("\n" + "=" * 45)
                print("BOOKING COMPLETED")
                print("STATUS:", result)
                print("=" * 45)

            except Exception as e:
                print("\nError:", e)


if __name__ == "__main__":
    main()