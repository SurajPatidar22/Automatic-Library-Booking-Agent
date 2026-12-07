# LPU Library Booking Agent

A local web interface for the Gemini + Playwright library-room booking agent.
The app analyzes natural-language requests, lets you review the booking plan,
prepares the LPU form in your logged-in Chrome session, and requires a separate
human confirmation before clicking the final button.

## Windows setup

1. Extract this folder and open it in VS Code.
2. Open a terminal in this folder and run:
   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   copy .env.example .env
   ```
3. Open `.env` and replace `paste_your_key_here` with your Gemini API key.
4. Close all Chrome windows. Start Chrome in remote-debugging mode:
   ```powershell
   & "$env:ProgramFiles\Google\Chrome\Application\chrome.exe" --remote-debugging-port=9222 --user-data-dir="$env:USERPROFILE\lpu-agent-profile"
   ```
5. In that Chrome window, sign in to LPU manually and open the site. Complete CAPTCHA yourself if prompted. Keep Chrome open.
6. Start the web interface:
   ```powershell
   python app.py
   ```
7. Open `http://127.0.0.1:5000` in your normal browser.

## Flow

- Describe the room booking in the request box and click **Analyze request**.
- Review/edit the date, time, room, seat count, and VIDs.
- Click **Prepare booking in Chrome**. The agent fills the LPU form and stops at its preview.
- Check the preview in Chrome. Only then tick the confirmation box and click **Confirm booking on LPU**.
- Verify LPU's final confirmation message/reference number. A button click alone does not prove the booking was accepted.

`python main.py` remains available for the original terminal interface.

## Notes

- Run only on your own computer; the interface binds to `127.0.0.1`.
- Do not commit `.env` or API keys to GitHub.
- The UI history records attempts and status messages locally in `booking_agent.db`.
- Website selectors may need updating if LPU changes its booking page.
