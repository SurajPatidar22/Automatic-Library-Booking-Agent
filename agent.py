import json
import os
import re
from datetime import datetime

from dotenv import load_dotenv
from google import genai


load_dotenv(override=True)


class GeminiAgent:

    def __init__(self):
        api_key = os.getenv("GEMINI_API_KEY")

        if not api_key:
            raise RuntimeError(
                "GEMINI_API_KEY is missing in .env"
            )

        self.model = os.getenv(
            "GEMINI_MODEL",
            "gemini-3.6-flash"
        )

        self.client = genai.Client(
            api_key=api_key
        )

    def extract_json(self, text):
        text = text.strip()

        text = re.sub(
            r"^```(?:json)?\s*",
            "",
            text,
            flags=re.IGNORECASE
        )

        text = re.sub(
            r"\s*```$",
            "",
            text
        )

        start = text.find("{")
        end = text.rfind("}")

        if start == -1 or end == -1:
            raise ValueError(
                f"Gemini returned invalid JSON:\n{text}"
            )

        json_text = text[start:end + 1]

        try:
            return json.loads(json_text)

        except json.JSONDecodeError as e:
            raise ValueError(
                f"Gemini returned invalid JSON:\n{json_text}"
            ) from e

    def parse(self, user_request):
        today = datetime.now().strftime("%Y-%m-%d")

        prompt = f"""
You extract discussion room booking information from a user's request.

Today is {today}.

Return ONLY valid JSON.
Do not use markdown.
Do not add explanations before or after the JSON.

Use exactly this structure:

{{
    "action": "book",
    "date": null,
    "from_time": null,
    "to_time": null,
    "seat_count": 0,
    "vids": [],
    "names": [],
    "room_type": "Discussion Room",
    "location": "Central Library",
    "room": null,
    "seat_numbers": [],
    "needs_clarification": false,
    "clarification": null
}}

Rules:

1. Convert all dates to YYYY-MM-DD.

2. Convert all times to 24-hour HH:MM format.

3. Extract VID numbers explicitly provided by the user into "vids".

4. Extract the names of students into "names", in the same order
as their corresponding VIDs when both are provided.

5. If a student's name is provided but their VID is not provided,
STILL include the name in "names".

Example:
"Book for Akash and Piyush"

must produce:

"names": ["Akash", "Piyush"],
"vids": []

6. Do NOT set needs_clarification to true merely because VIDs
are missing. The Python program checks memory.json and may already
know the VIDs.

7. Convert room names as follows:

4D1 -> "4D1: Discussion Room 1"
4D2 -> "4D2: Discussion Room 2"
4D3 -> "4D3: Discussion Room 3"

8. If specific seats are mentioned, extract them into "seat_numbers".

Example:
"seat 2 and 3"

becomes:

"seat_numbers": [2, 3]

9. Set "seat_count" based on the number of students, VIDs,
or requested seats.

10. Use:
"room_type": "Discussion Room"

and:

"location": "Central Library"

unless the user explicitly requests something different.

11. Only set needs_clarification to true if important booking
information OTHER THAN A VID is missing, such as date, time,
room, or number of seats.

12. If clarification is needed, explain exactly what information
is missing.

Example:

User:
Book room 4D2, seats 2 and 3, for Akash and Piyush,
on 27-08-2026 from 4:10 PM to 5:10 PM

Return:

{{
    "action": "book",
    "date": "2026-08-27",
    "from_time": "16:10",
    "to_time": "17:10",
    "seat_count": 2,
    "vids": [],
    "names": ["Akash", "Piyush"],
    "room_type": "Discussion Room",
    "location": "Central Library",
    "room": "4D2: Discussion Room 2",
    "seat_numbers": [2, 3],
    "needs_clarification": false,
    "clarification": null
}}

User request:

{user_request}
"""

        response = self.client.models.generate_content(
            model=self.model,
            contents=prompt
        )

        result = self.extract_json(response.text)

        result.setdefault("action", "book")
        result.setdefault("date", None)
        result.setdefault("from_time", None)
        result.setdefault("to_time", None)
        result.setdefault("seat_count", 0)
        result.setdefault("vids", [])
        result.setdefault("names", [])
        result.setdefault(
            "room_type",
            "Discussion Room"
        )
        result.setdefault(
            "location",
            "Central Library"
        )
        result.setdefault("room", None)
        result.setdefault("seat_numbers", [])
        result.setdefault(
            "needs_clarification",
            False
        )
        result.setdefault(
            "clarification",
            None
        )

        return result