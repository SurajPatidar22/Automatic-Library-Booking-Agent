from dataclasses import dataclass
from datetime import datetime


@dataclass
class BookingRequest:
    date: str
    from_time: str
    to_time: str
    seat_count: int
    vids: list[str]
    room_type: str = "Discussion Room"
    location: str = "Central Library"
    room: str = "4D3: Discussion Room 3"
    seat_numbers: list[int] = None


class LPUBooking:

    def __init__(self, page):
        self.page = page

    def wait(self, milliseconds=500):
        self.page.wait_for_timeout(milliseconds)

    def first_visible(self, candidates):
        for locator in candidates:
            try:
                if locator.count() > 0 and locator.first.is_visible():
                    return locator.first
            except Exception:
                pass

        raise RuntimeError(
            "Expected page control was not found."
        )

    def open(self):
        print("\nNavigating to Discussion Room Booking...")

        if "Discussion-Room-Booking" in self.page.url:
            print("Already on the Discussion Room Booking page.")
            return

        print("Opening Academics menu...")

        academics = self.page.locator(
            'a.nav-link.dropdown-toggle'
        ).filter(
            has_text="Academics"
        )

        if academics.count() == 0:
            academics = self.page.get_by_text(
                "Academics",
                exact=True
            )

        if academics.count() == 0:
            raise RuntimeError(
                "Could not find the Academics menu."
            )

        academics.first.click()

        self.wait(700)

        print("Finding Discussion Room Booking link...")

        booking_link = self.page.locator(
            'a[href*="Discussion-Room-Booking"]'
        )

        if booking_link.count() == 0:
            booking_link = self.page.get_by_text(
                "Discussion Room Booking",
                exact=False
            )

        if booking_link.count() == 0:
            raise RuntimeError(
                "Could not find Discussion Room Booking link."
            )

        print("Opening Discussion Room Booking...")

        booking_link.first.click()

        try:
            self.page.wait_for_url(
                "**/Discussion-Room-Booking*",
                timeout=30000
            )
        except Exception:
            pass

        self.wait(3000)

        print("Current URL:", self.page.url)

        if "Discussion-Room-Booking" not in self.page.url:
            raise RuntimeError(
                "Navigation to Discussion Room Booking failed. "
                f"Current URL: {self.page.url}"
            )

        print(
            "Discussion Room Booking page opened successfully!"
        )

    def normalize(self, text):
        return " ".join(
            str(text).strip().lower().split()
        )

    def select_visible_option(self, option_text):
        options = self.page.locator(
            '[role="option"]'
        )

        target = self.normalize(option_text)

        print("Looking for option:", option_text)

        for index in range(options.count()):
            option = options.nth(index)

            try:
                if not option.is_visible():
                    continue

                text = option.inner_text().strip()

                if self.normalize(text) == target:
                    option.click()

                    print("Selected:", text)

                    self.wait(700)

                    return True

            except Exception:
                pass

        return False

    def wait_for_option(self, option_text, timeout=10000):
        elapsed = 0

        while elapsed < timeout:

            if self.select_visible_option(option_text):
                return True

            self.wait(500)

            elapsed += 500

        return False

    def get_dropdowns(self):
        return self.page.locator(
            '[role="combobox"]'
        )

    def find_dropdown(
        self,
        exclude_elements=None
    ):
        exclude_elements = exclude_elements or []

        dropdowns = self.get_dropdowns()

        for index in range(dropdowns.count()):

            dropdown = dropdowns.nth(index)

            try:
                if not dropdown.is_visible():
                    continue

                should_skip = False

                for excluded in exclude_elements:
                    try:
                        if dropdown == excluded:
                            should_skip = True
                            break
                    except Exception:
                        pass

                if not should_skip:
                    return dropdown

            except Exception:
                pass

        return None

    def find_dropdown_by_id(self, dropdown_id):
        dropdown = self.page.locator(
            f'#{dropdown_id}'
        )

        if dropdown.count() > 0:
            return dropdown.first

        return None

    def get_visible_dropdown_list(self):
        dropdowns = []

        all_dropdowns = self.get_dropdowns()

        for index in range(all_dropdowns.count()):
            dropdown = all_dropdowns.nth(index)

            try:
                if dropdown.is_visible():
                    dropdowns.append(dropdown)
            except Exception:
                pass

        return dropdowns

    def select_dropdown_option(
        self,
        dropdown,
        option_text,
        timeout=10000
    ):
        if dropdown is None:
            raise RuntimeError(
                f"Dropdown for '{option_text}' was not found."
            )

        try:
            dropdown.scroll_into_view_if_needed()
        except Exception:
            pass

        dropdown.click()

        self.wait(500)

        if not self.wait_for_option(
            option_text,
            timeout
        ):
            self.page.keyboard.press("Escape")

            raise RuntimeError(
                f"Option '{option_text}' was not found."
            )

        self.wait(1000)

    def select_room_option(
        self,
        dropdown,
        requested_room,
        timeout=10000
    ):
        if dropdown is None:
            raise RuntimeError(
                "Room / Carrel dropdown was not found."
            )

        dropdown.scroll_into_view_if_needed()

        dropdown.click()

        self.wait(700)

        room_code = requested_room.split(
            ":"
        )[0].strip().upper()

        normalized_requested = self.normalize(
            requested_room
        )

        elapsed = 0

        while elapsed < timeout:

            options = self.page.locator(
                '[role="option"]'
            )

            available_rooms = []

            for index in range(options.count()):
                option = options.nth(index)

                try:
                    if not option.is_visible():
                        continue

                    text = option.inner_text().strip()

                    available_rooms.append(text)

                    normalized_text = self.normalize(text)

                    if normalized_text == normalized_requested:
                        print("Selected room:", text)

                        option.click()

                        self.wait(1000)

                        return

                    if text.upper().startswith(room_code):
                        print("Selected room:", text)

                        option.click()

                        self.wait(1000)

                        return

                except Exception:
                    pass

            self.wait(500)

            elapsed += 500

        self.page.keyboard.press("Escape")

        raise RuntimeError(
            f"Room '{requested_room}' was not found. "
            f"Available rooms: {available_rooms}"
        )

    def select_room_details(self, request):
        print("\n" + "=" * 45)
        print("SELECTING ROOM DETAILS")
        print("=" * 45)

        # ------------------------------------------
        # STEP 1: ROOM TYPE
        # ------------------------------------------

        print("\nSTEP 1: Selecting Room Type...")

        room_type_dropdown = self.find_dropdown_by_id(
            "mui-component-select-roomType"
        )

        if room_type_dropdown is None:
            raise RuntimeError(
                "Room Type dropdown was not found."
            )

        current_room_type = ""

        try:
            current_room_type = (
                room_type_dropdown.inner_text().strip()
            )
        except Exception:
            pass

        if self.normalize(
            current_room_type
        ) != self.normalize(
            request.room_type
        ):

            self.select_dropdown_option(
                room_type_dropdown,
                request.room_type
            )

        print(
            "Room Type ready:",
            request.room_type
        )

        self.wait(1500)

        # ------------------------------------------
        # STEP 2: LOCATION
        # ------------------------------------------

        print("\nSTEP 2: Selecting Location...")

        dropdowns = self.get_visible_dropdown_list()

        if len(dropdowns) < 2:
            raise RuntimeError(
                "Location dropdown is not available yet."
            )

        location_dropdown = None

        for dropdown in dropdowns:

            try:
                dropdown_id = (
                    dropdown.get_attribute("id")
                    or ""
                )

                if dropdown_id == (
                    "mui-component-select-roomType"
                ):
                    continue

                location_dropdown = dropdown

                break

            except Exception:
                pass

        if location_dropdown is None:
            raise RuntimeError(
                "Could not identify Location dropdown."
            )

        current_location = ""

        try:
            current_location = (
                location_dropdown.inner_text().strip()
            )
        except Exception:
            pass

        if self.normalize(
            current_location
        ) != self.normalize(
            request.location
        ):

            self.select_dropdown_option(
                location_dropdown,
                request.location,
                timeout=15000
            )

        print(
            "Location ready:",
            request.location
        )

        self.wait(2000)

        # ------------------------------------------
        # STEP 3: ROOM / CARREL
        # ------------------------------------------

        print("\nSTEP 3: Selecting Room / Carrel...")

        dropdowns = self.get_visible_dropdown_list()

        if len(dropdowns) < 3:
            raise RuntimeError(
                "Room / Carrel dropdown is not available yet."
            )

        room_dropdown = None

        visible_count = 0

        for dropdown in dropdowns:

            try:
                visible_count += 1

                if visible_count == 3:
                    room_dropdown = dropdown
                    break

            except Exception:
                pass

        if room_dropdown is None:
            raise RuntimeError(
                "Could not identify Room / Carrel dropdown."
            )

        self.select_room_option(
            room_dropdown,
            request.room,
            timeout=15000
        )

        print(
            "Room ready:",
            request.room
        )

        self.wait(1000)

        print("\nAll room details selected successfully.")

    def convert_date(self, date_string):
        try:
            date_object = datetime.strptime(
                date_string,
                "%Y-%m-%d"
            )

            return date_object.strftime(
                "%m/%d/%Y"
            )

        except ValueError:
            return date_string

    def fill_booking_details(self, request):
        print("\nSTEP: Filling booking details...")

        booking_date = self.page.locator(
            'input[name="bookingDate"]'
        )

        if booking_date.count() == 0:
            booking_date = self.page.locator(
                'input[placeholder="MM/DD/YYYY"]'
            )

        if booking_date.count() == 0:
            raise RuntimeError(
                "Booking Date input not found."
            )

        formatted_date = self.convert_date(
            request.date
        )

        booking_date.first.click()

        booking_date.first.fill(
            formatted_date
        )

        booking_date.first.press("Tab")

        print("Date filled:", formatted_date)

        self.wait(500)

        from_time = self.page.locator(
            'input[name="fromTime"]'
        )

        if from_time.count() == 0:
            from_time = self.page.locator(
                'input[placeholder="hh:mm"]'
            ).nth(0)

        to_time = self.page.locator(
            'input[name="toTime"]'
        )

        if to_time.count() == 0:
            to_time = self.page.locator(
                'input[placeholder="hh:mm"]'
            ).nth(1)

        if from_time.count() == 0:
            raise RuntimeError(
                "From Time input not found."
            )

        if to_time.count() == 0:
            raise RuntimeError(
                "To Time input not found."
            )

        from_time.first.click()

        from_time.first.fill(
            request.from_time
        )

        from_time.first.press("Tab")

        print(
            "From time:",
            request.from_time
        )

        self.wait(500)

        to_time.first.click()

        to_time.first.fill(
            request.to_time
        )

        to_time.first.press("Tab")

        print(
            "To time:",
            request.to_time
        )

        self.wait(1000)

        # IMPORTANT:
        # Always select Room Type -> Location -> Room
        self.select_room_details(request)

        self.wait(1000)

        print(
            "\nBooking details completed."
        )

        self.next_button().click()

        self.wait(2000)

    def next_button(self):
        return self.first_visible([
            self.page.get_by_role(
                "button",
                name="Next",
                exact=True
            ),
            self.page.get_by_text(
                "Next",
                exact=True
            )
        ])

    def get_seat_cards(self):
        cards = self.page.locator(
            'div.MuiPaper-root'
        )

        result = []

        seen_numbers = set()

        for index in range(cards.count()):
            card = cards.nth(index)

            try:
                if not card.is_visible():
                    continue

                text = card.inner_text().strip()

                lines = [
                    line.strip()
                    for line in text.splitlines()
                    if line.strip()
                ]

                if not lines:
                    continue

                try:
                    number = int(lines[0])
                except ValueError:
                    continue

                if number < 1 or number > 100:
                    continue

                if number in seen_numbers:
                    continue

                seen_numbers.add(number)

                result.append({
                    "number": number,
                    "text": text,
                    "locator": card
                })

            except Exception:
                pass

        return sorted(
            result,
            key=lambda seat: seat["number"]
        )

    def seat_is_booked(self, seat):
        text = seat["text"].lower()

        return (
            "booked" in text
            or "unavailable" in text
        )

    def choose_seats(
        self,
        count,
        requested_seats=None
    ):
        print("\nSTEP 2: SELECTING SEATS")
        print("=" * 35)

        self.wait(1000)

        seats = self.get_seat_cards()

        if not seats:
            raise RuntimeError(
                "No seat cards were found."
            )

        for seat in seats:

            status = (
                "BOOKED"
                if self.seat_is_booked(seat)
                else "AVAILABLE"
            )

            print(
                f"Seat {seat['number']}: {status}"
            )

        selected = []

        requested_seats = requested_seats or []

        if requested_seats:

            print(
                "\nTrying requested seats:",
                requested_seats
            )

            for number in requested_seats:

                number = int(number)

                matching = [
                    seat
                    for seat in seats
                    if seat["number"] == number
                ]

                if not matching:

                    print(
                        f"Seat {number}: NOT FOUND"
                    )

                    continue

                seat = matching[0]

                if self.seat_is_booked(seat):

                    print(
                        f"Seat {number}: BOOKED"
                    )

                    continue

                try:
                    print(
                        f"Selecting seat {number}"
                    )

                    seat["locator"].click()

                    selected.append(number)

                    self.wait(500)

                except Exception as e:
                    print(
                        f"Could not select "
                        f"seat {number}: {e}"
                    )

                if len(selected) >= count:
                    break

        if len(selected) < count:

            print(
                "\nSelecting available seats automatically..."
            )

            for seat in seats:

                if len(selected) >= count:
                    break

                if seat["number"] in selected:
                    continue

                if self.seat_is_booked(seat):
                    continue

                try:
                    print(
                        f"Selecting seat "
                        f"{seat['number']}"
                    )

                    seat["locator"].click()

                    selected.append(
                        seat["number"]
                    )

                    self.wait(500)

                except Exception as e:
                    print(
                        f"Could not select "
                        f"seat {seat['number']}: {e}"
                    )

        if len(selected) < count:

            raise RuntimeError(
                f"Only {len(selected)} seats could "
                f"be selected, but {count} were requested."
            )

        print(
            "\nSelected seats:",
            selected
        )

        self.next_button().click()

        self.wait(2000)

    def get_vid_inputs(self):

        selectors = [
            'input[placeholder*="VID" i]',
            'input[name*="vid" i]',
            'input[id*="vid" i]'
        ]

        for selector in selectors:

            fields = self.page.locator(
                selector
            )

            usable = []

            for index in range(
                fields.count()
            ):
                field = fields.nth(index)

                try:
                    if (
                        field.is_visible()
                        and field.is_enabled()
                    ):
                        usable.append(field)

                except Exception:
                    pass

            if usable:
                return usable

        all_inputs = self.page.locator(
            'input[type="text"]'
        )

        usable = []

        for index in range(
            all_inputs.count()
        ):
            field = all_inputs.nth(index)

            try:
                if (
                    field.is_visible()
                    and field.is_enabled()
                ):
                    usable.append(field)

            except Exception:
                pass

        return usable

    def fill_vids(self, vids):

        print("\nSTEP 3: FILLING VIDs")
        print("=" * 35)

        fields = self.get_vid_inputs()

        print(
            "Enabled input fields found:",
            len(fields)
        )

        if len(fields) < len(vids):

            raise RuntimeError(
                f"Not enough VID fields. "
                f"Need {len(vids)}, "
                f"found {len(fields)}."
            )

        for index, vid in enumerate(vids):

            field = fields[index]

            print(
                f"Filling VID {index + 1}: {vid}"
            )

            field.click()

            field.fill(
                str(vid)
            )

            field.press("Tab")

            self.wait(500)

        print(
            "\nAll VIDs filled."
        )

    def prepare(self, request):

        # Navigation
        self.open()

        # Booking form:
        # Date -> Time -> Room Type -> Location -> Room
        self.fill_booking_details(
            request
        )

        # Seats
        self.choose_seats(
            request.seat_count,
            request.seat_numbers
        )

        # VIDs
        self.fill_vids(
            request.vids
        )

        # Preview
        print("\nMoving to Preview...")

        self.next_button().click()

        self.wait(2000)

        print(
            "\nPreview page ready."
        )

    def submit(self):

        print(
            "\nSTEP 4: FINAL SUBMISSION"
        )

        print("=" * 35)

        print(
            "Looking for Confirm & Save Booking button..."
        )

        final_button = self.first_visible([
            self.page.get_by_role(
                "button",
                name="Confirm & Save Booking",
                exact=True
            ),
            self.page.get_by_text(
                "Confirm & Save Booking",
                exact=True
            )
        ])

        print(
            "Confirm & Save Booking button found."
        )

        final_button.click()

        self.wait(3000)

        print(
            "\nBooking submitted successfully."
        )

        return "submitted"