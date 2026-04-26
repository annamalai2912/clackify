"""
Freesound API client
Docs: https://freesound.org/docs/api/
Register for a free API key at: https://freesound.org/apiv2/apply/
"""
import urllib.request
import urllib.parse
import json
import threading
from pathlib import Path
from app.state import AppState, PACKS_PATH

FREESOUND_BASE = "https://freesound.org/apiv2"

# CC licenses safe for free/shareware apps
SAFE_LICENSES = [
    "Creative Commons 0",        # public domain
    "Attribution",               # CC BY — credit required (auto-saved)
    "Attribution NonCommercial", # CC BY-NC — fine for free app
]


class FreesoundClient:
    def __init__(self, api_key: str = ""):
        self.api_key = api_key

    def set_key(self, key: str):
        self.api_key = key.strip()

    def is_configured(self) -> bool:
        return bool(self.api_key)

    def search(self, query: str, page: int = 1, page_size: int = 15,
               callback=None, error_cb=None):
        """Async search — calls callback(results_list) on completion."""
        def _run():
            try:
                results = self._search_sync(query, page, page_size)
                if callback:
                    callback(results)
            except Exception as e:
                if error_cb:
                    error_cb(str(e))
        threading.Thread(target=_run, daemon=True).start()

    def _search_sync(self, query: str, page: int, page_size: int) -> list[dict]:
        params = urllib.parse.urlencode({
            "query": query,
            "token": self.api_key,
            "fields": "id,name,username,license,duration,previews,description,tags",
            "filter": "duration:[0 TO 3]",   # short sounds only
            "page": page,
            "page_size": page_size,
            "sort": "rating_desc",
        })
        url = f"{FREESOUND_BASE}/search/text/?{params}"
        with urllib.request.urlopen(url, timeout=10) as resp:
            data = json.loads(resp.read())
        results = []
        for item in data.get("results", []):
            results.append({
                "id": str(item["id"]),
                "name": item["name"],
                "author": item.get("username", "unknown"),
                "license": item.get("license", ""),
                "license_short": self._shorten_license(item.get("license", "")),
                "duration": round(item.get("duration", 0), 2),
                "preview_url": item.get("previews", {}).get("preview-lq-mp3", ""),
                "hq_preview": item.get("previews", {}).get("preview-hq-mp3", ""),
                "tags": item.get("tags", []),
            })
        return results

    def download_to_pack(self, sound: dict, pack_name: str,
                         state: AppState, progress_cb=None, done_cb=None, error_cb=None):
        """Download preview MP3 into a named pack folder."""
        def _run():
            try:
                pack_dir = PACKS_PATH / pack_name
                pack_dir.mkdir(parents=True, exist_ok=True)
                url = sound["hq_preview"] or sound["preview_url"]
                if not url:
                    raise ValueError("No preview URL available")

                fname = f"{sound['id']}_{sound['name'][:40]}.mp3"
                fname = "".join(c if c.isalnum() or c in "-_. " else "_" for c in fname)
                dest = pack_dir / fname

                req = urllib.request.Request(url, headers={"User-Agent": "Clackify/1.0"})
                with urllib.request.urlopen(req, timeout=15) as resp:
                    total = int(resp.headers.get("Content-Length", 0))
                    downloaded = 0
                    chunk_size = 8192
                    data = b""
                    while True:
                        chunk = resp.read(chunk_size)
                        if not chunk:
                            break
                        data += chunk
                        downloaded += len(chunk)
                        if progress_cb and total:
                            progress_cb(downloaded / total)
                dest.write_bytes(data)

                # Save attribution
                state.save_credit(sound["id"], {
                    "name": sound["name"],
                    "author": sound["author"],
                    "license": sound["license"],
                    "file": str(dest),
                    "freesound_id": sound["id"],
                })

                if done_cb:
                    done_cb(str(dest))
            except Exception as e:
                if error_cb:
                    error_cb(str(e))

        threading.Thread(target=_run, daemon=True).start()

    @staticmethod
    def _shorten_license(url: str) -> str:
        if "zero" in url or "CC0" in url:
            return "CC0"
        if "by-nc" in url:
            return "CC BY-NC"
        if "by" in url:
            return "CC BY"
        if "Attribution NonCommercial" in url:
            return "CC BY-NC"
        if "Attribution" in url:
            return "CC BY"
        return "CC"
