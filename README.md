# FreeConnect Demo

**Super small + actionable live demo**

Flask app that scrapes free stuff you can connect to (public APIs, tools, etc.)

- GitHub as the persistent backend (JSON file with your marks + scraped additions)
- Touch-friendly mobile dashboard (big tap targets, works great in Safari on iPhone)
- Designed to run in **Pythonista** or **iSH** on iOS

## Quick Start (iSH or Pythonista)

1. **Get a GitHub token** (repo or public_repo scope)
   https://github.com/settings/tokens

2. **Clone or download this repo** (or just grab `app.py` raw)

3. **Set token + run** (iSH recommended for full pip):
   ```bash
   export GITHUB_TOKEN=ghp_yourtokenhere
   pip install flask requests
   python app.py
   ```

   In **Pythonista**: install flask + requests if needed (StaSh), then
   ```python
   import os
   os.environ['GITHUB_TOKEN'] = 'ghp_...'
   # then exec the app.py or paste and run
   ```

4. **Open the dashboard** in Safari:
   - http://localhost:5000   (or http://127.0.0.1:5000)
   - Or find your iOS IP (`ifconfig` in iSH) and use that:5000

5. **Play**:
   - Tap **Scrape More Free Stuff** → adds fresh entries from public-apis list (persisted to GitHub)
   - Tap **Mark Connected** on any card → instantly saved to your repo
   - Tap **Add Custom** to manually add your own free resources
   - Search works live, connected items get green treatment

Everything you do writes back to `free_resources.json` in this repo in real time.

## Files
- `app.py` — the complete single-file Flask demo (copy-paste ready)
- `free_resources.json` — your live data (7 seed items + whatever you scrape/add)

## Why this demo?
- Tiny scope, fully working end-to-end
- Shows Flask local server on iOS + GitHub as backend
- Scraper + interactive UI + persistence in < 250 lines
- Perfect 15-min hyperfocus build / live test

Made for you, Asa. Now go touch some free stuff. 🚀

---

Repo created + seeded + app deployed live: 2026-07-06