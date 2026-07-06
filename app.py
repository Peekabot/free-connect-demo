#!/usr/bin/env python3
"""
FreeConnect Demo - Super small actionable Flask + GitHub backend
Scrapes free stuff you can connect to (public APIs/tools)
Data persisted in GitHub repo as free_resources.json
Touch-friendly dashboard for Pythonista / iSH (run in iSH or Pythonista, view in Safari)
"""

import os
import json
import base64
import datetime
import re
from flask import Flask, request, render_template_string, jsonify

import requests

app = Flask(__name__)

# === CONFIG - EDIT IF NEEDED ===
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "")
OWNER = "Peekabot"
REPO = "free-connect-demo"
DATA_FILE = "free_resources.json"
BRANCH = "main"
GITHUB_API = "https://api.github.com"
# ===============================

def get_headers():
    h = {"Accept": "application/vnd.github.v3+json"}
    if GITHUB_TOKEN:
        h["Authorization"] = f"token {GITHUB_TOKEN}"
    return h

def fetch_data():
    """Read current resources + sha from GitHub (public repo = no token needed for read)"""
    url = f"{GITHUB_API}/repos/{OWNER}/{REPO}/contents/{DATA_FILE}?ref={BRANCH}"
    r = requests.get(url, headers=get_headers(), timeout=12)
    if r.status_code == 200:
        j = r.json()
        content = base64.b64decode(j["content"]).decode("utf-8")
        return json.loads(content), j.get("sha")
    return {"last_updated": "never", "resources": []}, None

def save_data(data, sha, commit_msg="Update from FreeConnect demo"):
    """Write back to GitHub. Requires GITHUB_TOKEN with repo/public_repo scope."""
    if not GITHUB_TOKEN:
        return {"error": "GITHUB_TOKEN not set - cannot write changes"}
    url = f"{GITHUB_API}/repos/{OWNER}/{REPO}/contents/{DATA_FILE}"
    payload = {
        "message": commit_msg,
        "content": base64.b64encode(json.dumps(data, indent=2).encode("utf-8")).decode("utf-8"),
        "branch": BRANCH,
    }
    if sha:
        payload["sha"] = sha
    r = requests.put(url, json=payload, headers=get_headers(), timeout=15)
    if r.status_code in (200, 201):
        return {"ok": True, "url": r.json().get("commit", {}).get("html_url", "")}
    return {"error": r.text[:300]}

def scrape_public_apis(resources):
    """Super simple scraper for public-apis list. Adds up to 4 new unique entries."""
    try:
        raw = requests.get(
            "https://raw.githubusercontent.com/public-apis/public-apis/master/README.md",
            timeout=10,
            headers={"User-Agent": "FreeConnect-Demo/1.0"},
        ).text
    except Exception as e:
        return [], f"Fetch failed: {e}"

    # Match markdown table rows: | [Name](https://url) | ...
    pattern = r'\|\s*\[([A-Za-z0-9][^\]]*?)\]\((https?://[^\s\)]+?)\)\s*\|'
    matches = re.findall(pattern, raw)
    existing_urls = {r.get("url") for r in resources}
    added = []
    next_id = max([r.get("id", 0) for r in resources] or [0]) + 1

    for name, url in matches:
        name = name.strip()
        if len(name) < 5 or url in existing_urls or "github.com" in url.lower():
            continue
        resources.append({
            "id": next_id,
            "name": name,
            "url": url,
            "description": "Free public API / tool scraped live from public-apis list",
            "category": "API",
            "connected": False,
            "connected_at": None,
        })
        added.append(name)
        next_id += 1
        if len(added) >= 4:  # keep demo small & fast
            break
    return added, None

# === TOUCH-FRIENDLY DASHBOARD (Tailwind + big tap targets) ===
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>FreeConnect • Demo</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.1/css/all.min.css">
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Space+Grotesk:wght@500;600&display=swap');
        body { font-family: 'Inter', system_ui, sans-serif; }
        .font-display { font-family: 'Space Grotesk', 'Inter', sans-serif; }
        .resource-card { transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1); }
        .resource-card:hover { transform: translateY(-2px); box-shadow: 0 10px 15px -3px rgb(0 0 0 / 0.1); }
        .connected { border-color: #10b981; background-color: #052e16; }
        .section-header { font-size: 0.75rem; letter-spacing: -.5px; }
        .big-tap { min-height: 44px; }
    </style>
</head>
<body class="bg-zinc-950 text-zinc-200">
    <div class="max-w-2xl mx-auto px-4 py-6">
        <!-- Header -->
        <div class="flex items-center justify-between mb-6">
            <div>
                <div class="flex items-center gap-x-3">
                    <div class="w-9 h-9 bg-emerald-500 rounded-2xl flex items-center justify-center">
                        <i class="fa-solid fa-link text-white text-xl"></i>
                    </div>
                    <div>
                        <h1 class="font-display text-3xl font-semibold tracking-tighter">FreeConnect</h1>
                        <p class="text-xs text-zinc-500 -mt-1">Flask + GitHub + Pythonista/iSH</p>
                    </div>
                </div>
            </div>
            <div class="text-right">
                <div class="text-[10px] px-2.5 py-1 bg-zinc-900 rounded-full text-emerald-400 inline-flex items-center gap-x-1">
                    <div class="w-1.5 h-1.5 bg-emerald-400 rounded-full animate-pulse"></div>
                    LIVE DEMO
                </div>
            </div>
        </div>

        <!-- Status -->
        <div class="bg-zinc-900 border border-zinc-800 rounded-3xl p-4 mb-5">
            <div class="flex items-center justify-between text-sm">
                <div>
                    <span class="font-medium">{{ stats }}</span>
                </div>
                <div class="text-xs text-zinc-500">
                    {{ last_updated }}
                </div>
            </div>
            {% if not has_token %}
            <div class="mt-3 text-xs bg-amber-950 border border-amber-900 text-amber-400 px-3 py-2 rounded-2xl">
                <i class="fa-solid fa-exclamation-triangle mr-1"></i> 
                Read-only mode — set <span class="font-mono">GITHUB_TOKEN</span> env var + restart to enable Mark/Scrape/Add
            </div>
            {% endif %}
        </div>

        <!-- Actions -->
        <div class="flex flex-wrap gap-2 mb-5">
            <button onclick="scrapeMore()" 
                    class="big-tap flex-1 sm:flex-none items-center justify-center gap-x-2 px-5 py-3 bg-white text-zinc-950 hover:bg-zinc-100 active:bg-zinc-200 transition-colors font-semibold rounded-3xl text-sm flex">
                <i class="fa-solid fa-sync fa-fw mr-2"></i>
                <span>Scrape More Free Stuff</span>
            </button>
            
            <button onclick="showAddModal()" 
                    class="big-tap flex-1 sm:flex-none items-center justify-center gap-x-2 px-5 py-3 bg-zinc-900 hover:bg-zinc-800 border border-zinc-700 active:bg-zinc-950 transition-colors font-medium rounded-3xl text-sm flex">
                <i class="fa-solid fa-plus fa-fw mr-2"></i>
                <span>Add Custom</span>
            </button>
            
            <button onclick="window.location.reload()" 
                    class="big-tap px-4 py-3 bg-zinc-900 hover:bg-zinc-800 border border-zinc-700 active:bg-zinc-950 transition-colors font-medium rounded-3xl text-sm flex items-center">
                <i class="fa-solid fa-redo fa-fw"></i>
            </button>
        </div>

        <!-- Search -->
        <div class="relative mb-4">
            <input id="search-input" type="text" oninput="filterCards()" 
                   class="w-full bg-zinc-900 border border-zinc-800 focus:border-zinc-700 placeholder:text-zinc-600 text-sm rounded-3xl pl-11 py-3.5 outline-none"
                   placeholder="Search APIs, tools, free stuff...">
            <i class="fa-solid fa-search absolute left-5 top-4 text-zinc-600"></i>
        </div>

        <!-- Resources -->
        <div class="space-y-3" id="resource-list">
            {% for r in resources %}
            <div class="resource-card bg-zinc-900 border {% if r.connected %}border-emerald-600 connected{% else %}border-zinc-800{% endif %} rounded-3xl p-4"
                 data-id="{{ r.id }}" data-name="{{ r.name|lower }}" data-desc="{{ r.description|lower }}">
                
                <div class="flex items-start justify-between gap-3">
                    <div class="flex-1 min-w-0">
                        <div class="flex items-center gap-x-2 mb-1">
                            <span class="font-semibold text-lg tracking-tight">{{ r.name }}</span>
                            <span class="text-[10px] px-2 py-px rounded-full bg-zinc-800 text-zinc-400 font-mono">{{ r.category }}</span>
                            {% if r.connected %}
                            <span class="ml-auto text-emerald-400 text-xs flex items-center gap-x-1">
                                <i class="fa-solid fa-check-circle"></i> 
                                <span class="font-medium">CONNECTED</span>
                            </span>
                            {% endif %}
                        </div>
                        <p class="text-sm text-zinc-400 line-clamp-2 pr-2">{{ r.description }}</p>
                    </div>
                </div>

                <div class="flex items-center gap-x-2 mt-4">
                    <a href="{{ r.url }}" target="_blank" 
                       class="big-tap flex-1 text-center py-2.5 text-sm font-medium bg-zinc-800 hover:bg-zinc-700 active:bg-zinc-950 transition-colors rounded-2xl flex items-center justify-center gap-x-2">
                        <span>Open</span> <i class="fa-solid fa-external-link-alt text-xs"></i>
                    </a>
                    
                    {% if not r.connected %}
                    <button onclick="markConnected({{ r.id }}, this)"
                            class="big-tap flex-1 text-center py-2.5 text-sm font-semibold bg-emerald-600 hover:bg-emerald-500 active:bg-emerald-700 transition-colors text-white rounded-2xl">
                        Mark Connected
                    </button>
                    {% else %}
                    <div class="flex-1 text-center py-2.5 text-xs text-emerald-400 font-mono bg-emerald-950/60 rounded-2xl border border-emerald-900">
                        {{ r.connected_at or 'just now' }}
                    </div>
                    {% endif %}
                </div>
            </div>
            {% endfor %}
        </div>

        <div class="mt-8 text-center">
            <p class="text-[10px] text-zinc-600">
                Data lives in <a href="https://github.com/{{ owner }}/{{ repo }}" class="underline hover:text-zinc-400" target="_blank">Peekabot/free-connect-demo</a><br>
                Changes you make here persist to GitHub instantly.
            </p>
        </div>
    </div>

    <!-- Add Modal -->
    <div id="add-modal" class="hidden fixed inset-0 bg-black/70 flex items-end sm:items-center justify-center z-50">
        <div class="bg-zinc-900 w-full sm:w-[420px] sm:rounded-3xl sm:m-4 rounded-t-3xl p-5 border border-zinc-800">
            <div class="flex justify-between items-center mb-4">
                <div class="font-semibold">Add new free resource</div>
                <button onclick="hideAddModal()" class="text-zinc-500 hover:text-white text-xl leading-none">&times;</button>
            </div>
            
            <div class="space-y-3">
                <input id="add-name" type="text" placeholder="Name (e.g. My Free API)" 
                       class="w-full bg-zinc-950 border border-zinc-800 rounded-2xl px-4 py-3 text-sm outline-none focus:border-zinc-700">
                <input id="add-url" type="url" placeholder="https://..." 
                       class="w-full bg-zinc-950 border border-zinc-800 rounded-2xl px-4 py-3 text-sm outline-none focus:border-zinc-700">
                <input id="add-desc" type="text" placeholder="Short description (optional)" 
                       class="w-full bg-zinc-950 border border-zinc-800 rounded-2xl px-4 py-3 text-sm outline-none focus:border-zinc-700">
                
                <select id="add-cat" class="w-full bg-zinc-950 border border-zinc-800 rounded-2xl px-4 py-3 text-sm outline-none">
                    <option value="API">API</option>
                    <option value="Tool">Tool</option>
                    <option value="Dataset">Dataset</option>
                    <option value="Other">Other</option>
                </select>
            </div>
            
            <div class="flex gap-3 mt-5">
                <button onclick="hideAddModal()" 
                        class="flex-1 py-3 text-sm font-medium bg-zinc-800 hover:bg-zinc-700 rounded-2xl">Cancel</button>
                <button onclick="addCustomResource()" 
                        class="flex-1 py-3 text-sm font-semibold bg-white text-zinc-950 hover:bg-zinc-100 active:bg-white rounded-2xl">Add to GitHub</button>
            </div>
            <p class="text-[10px] text-center text-zinc-600 mt-3">Will be saved to your free_resources.json</p>
        </div>
    </div>

    <script>
        function filterCards() {
            const term = document.getElementById('search-input').value.toLowerCase().trim();
            document.querySelectorAll('.resource-card').forEach(card => {
                const name = card.dataset.name || '';
                const desc = card.dataset.desc || '';
                card.style.display = (name.includes(term) || desc.includes(term)) ? '' : 'none';
            });
        }

        async function markConnected(id, btn) {
            btn.disabled = true;
            btn.innerHTML = '<i class="fa-solid fa-spinner fa-spin mr-2"></i> Saving...';
            
            try {
                const res = await fetch(`/mark/${id}`, { method: 'POST' });
                const json = await res.json();
                if (json.error) throw new Error(json.error);
                // Simple: reload to reflect new state from server
                setTimeout(() => window.location.reload(), 420);
            } catch (e) {
                alert('Failed to mark: ' + e.message);
                btn.disabled = false;
                btn.innerHTML = 'Mark Connected';
            }
        }

        async function scrapeMore() {
            const btns = document.querySelectorAll('button');
            btns.forEach(b => b.disabled = true);
            
            try {
                const res = await fetch('/scrape', { method: 'POST' });
                const json = await res.json();
                if (json.error) throw new Error(json.error);
                
                if (json.added && json.added.length > 0) {
                    alert('Added ' + json.added.length + ' new resources:\\n' + json.added.join('\\n'));
                } else {
                    alert('No new unique resources found (or parser limited)');
                }
                window.location.reload();
            } catch (e) {
                alert('Scrape failed: ' + e.message);
            } finally {
                btns.forEach(b => b.disabled = false);
            }
        }

        function showAddModal() {
            document.getElementById('add-modal').classList.remove('hidden');
            document.getElementById('add-modal').classList.add('flex');
        }
        
        function hideAddModal() {
            const m = document.getElementById('add-modal');
            m.classList.remove('flex');
            m.classList.add('hidden');
        }

        async function addCustomResource() {
            const name = document.getElementById('add-name').value.trim();
            const url = document.getElementById('add-url').value.trim();
            const desc = document.getElementById('add-desc').value.trim();
            const cat = document.getElementById('add-cat').value;

            if (!name || !url) {
                alert('Name and URL are required');
                return;
            }

            try {
                const res = await fetch('/add', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({ name, url, description: desc, category: cat })
                });
                const json = await res.json();
                if (json.error) throw new Error(json.error);
                hideAddModal();
                window.location.reload();
            } catch (e) {
                alert('Add failed: ' + e.message);
            }
        }

        // Keyboard support
        document.addEventListener('keydown', function(e) {
            if (e.key === '/' && document.activeElement.tagName === 'BODY') {
                e.preventDefault();
                document.getElementById('search-input').focus();
            }
        });
        
        // Boot hint
        console.log('%c[FreeConnect] Touch-friendly dashboard ready. Tap cards or use buttons.', 'color:#3f3f46');
    </script>
</body>
</html>
"""

@app.route("/")
def dashboard():
    data, _ = fetch_data()
    resources = data.get("resources", [])
    # Sort: connected last, then by id
    resources = sorted(resources, key=lambda x: (bool(x.get("connected")), x.get("id", 999)))
    
    connected_count = sum(1 for r in resources if r.get("connected"))
    stats = f"{len(resources)} free resources • {connected_count} connected"
    last = data.get("last_updated", "never")[:19].replace("T", " ")
    
    return render_template_string(
        HTML_TEMPLATE,
        resources=resources,
        stats=stats,
        last_updated=last,
        has_token=bool(GITHUB_TOKEN),
        owner=OWNER,
        repo=REPO
    )

@app.route("/mark/<int:rid>", methods=["POST"])
def mark_connected(rid):
    data, sha = fetch_data()
    updated = False
    for r in data["resources"]:
        if r.get("id") == rid:
            r["connected"] = True
            r["connected_at"] = datetime.datetime.utcnow().isoformat(timespec="seconds") + "Z"
            updated = True
            break
    if not updated:
        return jsonify({"error": "Resource not found"}), 404
    
    result = save_data(data, sha, f"Marked #{rid} as connected via FreeConnect dashboard")
    if "error" in result:
        return jsonify(result), 500
    return jsonify({"status": "ok", "id": rid})

@app.route("/scrape", methods=["POST"])
def do_scrape():
    data, sha = fetch_data()
    added, err = scrape_public_apis(data["resources"])
    if err:
        return jsonify({"error": err}), 500
    if added:
        data["last_updated"] = datetime.datetime.utcnow().isoformat(timespec="seconds") + "Z"
        result = save_data(data, sha, f"Scraped public-apis and added {len(added)} new items")
        return jsonify({"status": "ok", "added": added, "save_result": result})
    return jsonify({"status": "ok", "added": [], "msg": "No new items (duplicates or limit reached)"})

@app.route("/add", methods=["POST"])
def add_resource():
    if not GITHUB_TOKEN:
        return jsonify({"error": "GITHUB_TOKEN required to write"}), 403
    
    payload = request.get_json(silent=True) or {}
    name = (payload.get("name") or "").strip()
    url = (payload.get("url") or "").strip()
    desc = (payload.get("description") or "Added via FreeConnect demo").strip()
    cat = payload.get("category", "Other")

    if not name or not url:
        return jsonify({"error": "name and url are required"}), 400

    data, sha = fetch_data()
    next_id = max([r.get("id", 0) for r in data.get("resources", [])] or [0]) + 1
    
    data["resources"].append({
        "id": next_id,
        "name": name,
        "url": url,
        "description": desc,
        "category": cat,
        "connected": False,
        "connected_at": None
    })
    data["last_updated"] = datetime.datetime.utcnow().isoformat(timespec="seconds") + "Z"
    
    result = save_data(data, sha, f"Added custom resource: {name}")
    return jsonify(result)

if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    print(f"🚀 FreeConnect demo starting on http://0.0.0.0:{port}")
    print(f"   Set GITHUB_TOKEN=ghp_xxx for full write access")
    print(f"   Data repo: https://github.com/{OWNER}/{REPO}")
    app.run(host="0.0.0.0", port=port, debug=True)
