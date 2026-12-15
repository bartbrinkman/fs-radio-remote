"""fs-radio-remote bridge.

Serves the web app, a JSON API over the radio's FSAPI, the household's shared
favourites and recents, and your own audio files for the radio to play over
UPnP. Standard library only (ffmpeg is used when present, to convert audio the
radio cannot play).

    python server.py                 # settings from config.json
    python server.py --radio 192.168.2.10 --port 8765
"""
from __future__ import annotations

import argparse
import json
import mimetypes
import os
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request
import uuid
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fsapi import NAV_UP, Radio, RadioError  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "web"
DATA = ROOT / "data"
MEDIA = DATA / "media"
MAX_UPLOAD = 400 * 1024 * 1024
RADIO_FORMATS = {".mp3": "audio/mpeg", ".aac": "audio/aac", ".m4a": "audio/mp4",
                 ".wav": "audio/wav", ".flac": "audio/flac", ".wma": "audio/x-ms-wma"}


def load_config(args) -> dict:
    cfg = {"radio": "", "pin": "1234", "port": 8765, "host": "0.0.0.0"}
    f = ROOT / "config.json"
    if f.exists():
        cfg.update(json.loads(f.read_text(encoding="utf-8")))
    for k in ("radio", "pin", "port", "host"):
        v = getattr(args, k, None)
        if v:
            cfg[k] = v
    if not cfg["radio"]:
        sys.exit("No radio address. Put it in config.json or pass --radio <ip>.")
    return cfg


class Store:
    """Small JSON file store for favourites and recents (shared by the household)."""

    def __init__(self, path: Path, default):
        self.path = path
        self.lock = threading.Lock()
        self.data = default
        if path.exists():
            try:
                self.data = json.loads(path.read_text(encoding="utf-8"))
            except ValueError:
                pass

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.data, ensure_ascii=False, indent=1), encoding="utf-8")
        tmp.replace(self.path)


class App:
    def __init__(self, cfg: dict):
        self.cfg = cfg
        self.radio = Radio(cfg["radio"], str(cfg["pin"]))
        self.info: dict | None = None
        self.path: list[dict] = []          # where the radio's list is: [{key, name}]
        self.path_mode: int | None = None
        self.cache: dict[str, dict] = {}    # "mode|a/b" -> {items, at}
        self.status_cache = (0.0, None)
        self.lock = threading.RLock()
        self.favs = Store(DATA / "favourites.json", [])
        self.recents = Store(DATA / "recents.json", [])
        self.media = Store(DATA / "media.json", [])
        MEDIA.mkdir(parents=True, exist_ok=True)

    # ---------------------------------------------------------------- state
    def get_info(self) -> dict:
        if not self.info:
            self.info = self.radio.info()
        return self.info

    def status(self, fresh=False) -> dict:
        at, st = self.status_cache
        if fresh or not st or time.time() - at > 1.0:
            st = self.radio.status()
            self.status_cache = (time.time(), st)
        return st

    def state(self) -> dict:
        st = self.status()
        if self.path_mode is not None and st["mode"] != self.path_mode:
            self.path, self.path_mode = [], st["mode"]   # changed on the radio itself
        return {"status": st, "info": self.get_info(), "path": [p["name"] for p in self.path],
                "mediaPlaying": st["mode"] == self._mode_index("DMR")}

    def _mode_index(self, ident: str) -> int | None:
        for m in self.get_info()["modes"]:
            if m["id"] == ident:
                return m["index"]
        return None

    def _key(self, mode, names) -> str:
        return f"{mode}|" + "/".join(names)

    def _remember(self, items: list[dict], append: bool = False) -> dict:
        names = [p["name"] for p in self.path]
        mode = self.status()["mode"]
        self.path_mode = mode
        key = self._key(mode, names)
        if append and key in self.cache:
            items = self.cache[key]["items"] + items
        total = self.radio.nav_count()
        more = total is not None and total > len(items)
        self.cache[key] = {"items": items, "at": time.time(), "total": total, "more": more}
        return {"mode": mode, "path": names, "items": items, "live": True, "total": total, "more": more}

    def more(self) -> dict:
        with self.lock:
            names = [p["name"] for p in self.path]
            hit = self.cache.get(self._key(self.status()["mode"], names))
            if not hit or not hit["items"]:
                return self._remember(self.radio.nav_list())
            return self._remember(self.radio.nav_list(start=hit["items"][-1]["key"]), append=True)

    # ---------------------------------------------------------------- browse
    def browse(self, mode: int | None) -> dict:
        with self.lock:
            cur = self.status(fresh=True)["mode"]
            if mode is None or mode == cur:
                if self.path_mode != cur:
                    # Unknown place (bridge just started, or the source changed): start at the top.
                    return self.top()
                try:
                    return self._remember(self.radio.nav_list())
                except RadioError:
                    return self.top()   # the radio lost its place (woke up, used by hand)
            hit = self.cache.get(self._key(mode, []))
            return {"mode": mode, "path": [], "items": hit["items"] if hit else None,
                    "live": False, "total": hit and hit["total"], "more": False}

    def open(self, key: int, name: str) -> dict:
        with self.lock:
            # Keep our path in step with the radio even when the list then fails to load.
            self.radio.nav_enable()
            self.radio.set("nav.action.navigate", key)
            self.path.append({"key": key, "name": name})
            return self._remember(self.radio.nav_list())

    def up(self) -> dict:
        with self.lock:
            if not self.path:
                return self._remember(self.radio.nav_list())
            self.radio.nav_enable()
            self.radio.set("nav.action.navigate", NAV_UP)
            self.path.pop()
            return self._remember(self.radio.nav_list())

    def top(self) -> dict:
        with self.lock:
            self.path = []
            try:
                return self._remember(self.radio.nav_root())
            except RadioError:
                # Right after waking up the radio can refuse its list for a moment.
                time.sleep(1.5)
                return self._remember(self.radio.nav_root())

    def search(self, key: int, name: str, term: str) -> dict:
        with self.lock:
            # The radio searches when it opens the search item, with the term set beforehand.
            self.radio.nav_enable()
            self.radio.set("nav.searchTerm", term)
            self.radio.set("nav.action.navigate", key)
            self.path.append({"key": key, "name": f"{name}: {term}"})
            return self._remember(self.radio.nav_list())

    def search_internet(self, term: str) -> dict:
        """Find the internet radio's own search item and run it."""
        with self.lock:
            ir = self._mode_index("IR")
            if self.status(fresh=True)["mode"] != ir:
                self.set_mode(ir)
            items = self.top()["items"]
            target = next((i for i in items if i["kind"] == "search"), None)
            if not target:
                for folder in [i for i in items if i["kind"] == "dir"
                               and re.search(r"station|zender", i["name"], re.I)]:
                    sub = self.open(folder["key"], folder["name"])["items"]
                    target = next((i for i in sub if i["kind"] == "search"), None)
                    if target:
                        break
                    self.up()
            if not target:
                raise RadioError("this radio's internet list has no search")
            return self.search(target["key"], target["name"], term)

    def play(self, body: dict) -> dict:
        """Play an item. With a key and matching place: select directly.
        Otherwise walk the path by names (favourites, recents, other sources)."""
        with self.lock:
            mode = int(body["mode"])
            path = list(body.get("path") or [])
            name = body["name"]
            st = self.status(fresh=True)
            here = [p["name"] for p in self.path]
            if body.get("key") is not None and st["mode"] == mode and here == path:
                self.radio.nav_select(int(body["key"]))
            else:
                if st["mode"] != mode:
                    self.set_mode(mode)
                self.top()
                for step in path:
                    m = re.match(r"^(.*): (.*)$", step)
                    if m:
                        it = self._find(m.group(1), kind="search")
                        if it:
                            self.search(it["key"], it["name"], m.group(2))
                            continue
                    it = self._find(step)
                    if not it:
                        raise RadioError(f"could not find “{step}” on the radio any more")
                    self.open(it["key"], it["name"])
                it = self._find(name)
                if not it:
                    raise RadioError(f"could not find “{name}” on the radio any more")
                self.radio.nav_select(it["key"])
            self._add_recent({"mode": mode, "path": path, "name": name})
            self.status_cache = (0.0, None)
            return {"ok": True}

    def _find(self, name: str, kind: str | None = None, pages: int = 10):
        """An entry of the current list by name, loading more pages when needed."""
        hit = self.cache[self._key(self.status()["mode"], [p["name"] for p in self.path])]
        for _ in range(pages):
            it = next((i for i in hit["items"] if i["name"] == name and (not kind or i["kind"] == kind)), None)
            if it or not hit.get("more"):
                return it
            hit = self.more()
        return None

    def switch(self, index: int) -> dict:
        """Change source, then give its list (sources with a list only)."""
        self.set_mode(index)
        ident = next((m["id"] for m in self.get_info()["modes"] if m["index"] == index), "")
        if ident not in ("IR", "MP", "DAB"):
            return {"mode": index, "path": [], "items": None, "live": True, "total": None, "more": False}
        # The radio can stop answering for a few seconds while it changes source.
        for wait in (0, 1.5, 3):
            time.sleep(wait)
            try:
                return self.browse(None)
            except RadioError:
                if wait == 3:
                    raise
        return {}

    def set_mode(self, index: int) -> None:
        with self.lock:
            self.radio.set_mode(int(index))
            self.path, self.path_mode = [], int(index)
            self.status_cache = (0.0, None)

    def _add_recent(self, item: dict) -> None:
        with self.recents.lock:
            r = [x for x in self.recents.data
                 if not (x["mode"] == item["mode"] and x["name"] == item["name"] and x["path"] == item["path"])]
            r.insert(0, dict(item, at=int(time.time())))
            self.recents.data = r[:30]
            self.recents.save()

    # ---------------------------------------------------------------- media
    def lan_url(self) -> str:
        """The address the radio can reach this PC on."""
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            s.connect((self.cfg["radio"], 80))
            ip = s.getsockname()[0]
        finally:
            s.close()
        return f"http://{ip}:{self.cfg['port']}"

    def add_media(self, src: Path, filename: str) -> dict:
        ext = Path(filename).suffix.lower()
        mid = uuid.uuid4().hex[:12]
        title = Path(filename).stem[:120] or "Audio"
        if ext in RADIO_FORMATS:
            dest = MEDIA / f"{mid}{ext}"
            shutil.move(str(src), dest)
        else:
            ff = shutil.which("ffmpeg")
            if not ff:
                src.unlink(missing_ok=True)
                raise RadioError(f"the radio cannot play {ext or 'this'} files and ffmpeg is not installed")
            dest = MEDIA / f"{mid}.mp3"
            r = subprocess.run([ff, "-y", "-loglevel", "error", "-i", str(src), "-vn",
                                "-ac", "2", "-ar", "44100", "-b:a", "192k", str(dest)],
                               capture_output=True, timeout=600)
            src.unlink(missing_ok=True)
            if r.returncode != 0:
                dest.unlink(missing_ok=True)
                raise RadioError("could not convert this file: " + r.stderr.decode(errors="replace")[-200:])
        entry = {"id": mid, "title": title, "file": dest.name, "size": dest.stat().st_size,
                 "added": int(time.time())}
        with self.media.lock:
            self.media.data.insert(0, entry)
            self.media.save()
        return entry

    def play_media(self, mid: str) -> dict:
        e = next((m for m in self.media.data if m["id"] == mid), None)
        if not e:
            raise RadioError("that file is gone")
        url = f"{self.lan_url()}/media/{urllib.parse.quote(e['file'])}"
        mime = RADIO_FORMATS.get(Path(e["file"]).suffix.lower(), "audio/mpeg")
        self.radio.play_uri(url, e["title"], mime)
        self.status_cache = (0.0, None)
        return {"ok": True, "url": url}

    def play_url(self, url: str, title: str) -> dict:
        if not re.match(r"^https?://", url):
            raise RadioError("give a http:// or https:// address")
        if url.startswith("https://"):
            # The radio does not do https: relay the stream through the bridge.
            url = f"{self.lan_url()}/relay?u={urllib.parse.quote(url, safe='')}"
        self.radio.play_uri(url, title or "Stream", "audio/mpeg")
        self.status_cache = (0.0, None)
        return {"ok": True}

    def delete_media(self, mid: str) -> None:
        with self.media.lock:
            e = next((m for m in self.media.data if m["id"] == mid), None)
            if e:
                (MEDIA / e["file"]).unlink(missing_ok=True)
                self.media.data = [m for m in self.media.data if m["id"] != mid]
                self.media.save()


# ==================================================================== HTTP
class Handler(BaseHTTPRequestHandler):
    server_version = "fs-radio-remote"
    app: App

    def log_message(self, fmt, *args):
        if os.environ.get("RADIO_LOG"):
            super().log_message(fmt, *args)

    # ------------------------------------------------------------ helpers
    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Filename")
        self.send_header("Access-Control-Allow-Private-Network", "true")

    def _json(self, obj, code=200):
        body = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self._cors()
        self.end_headers()
        self.wfile.write(body)

    def _body(self) -> dict:
        n = int(self.headers.get("Content-Length") or 0)
        if not n:
            return {}
        return json.loads(self.rfile.read(n) or b"{}")

    def _local(self) -> bool:
        return self.client_address[0] in ("127.0.0.1", "::1")

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.end_headers()

    # ------------------------------------------------------------ routing
    def do_GET(self):
        self._route("GET")

    def do_HEAD(self):
        self._route("HEAD")

    def do_POST(self):
        self._route("POST")

    def do_DELETE(self):
        self._route("DELETE")

    def _route(self, method):
        u = urllib.parse.urlsplit(self.path)
        p, q = u.path, urllib.parse.parse_qs(u.query)
        try:
            if p.startswith("/api/"):
                return self._api(method, p[5:], q)
            if p.startswith("/media/"):
                return self._file(MEDIA / Path(urllib.parse.unquote(p[7:])).name, method)
            if p == "/relay":
                return self._relay(q.get("u", [""])[0])
            rel = p.lstrip("/") or "index.html"
            f = (WEB / rel).resolve()
            if WEB.resolve() not in f.parents and f != WEB.resolve():
                return self._json({"error": "not found"}, 404)
            if f.is_dir():
                f = f / "index.html"
            return self._file(f, method, cache=False)
        except RadioError as e:
            self._json({"error": str(e)}, 502)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass
        except Exception as e:  # keep the bridge alive whatever happens
            self._json({"error": f"{type(e).__name__}: {e}"}, 500)

    def _api(self, method, route, q):
        a = self.app
        r = a.radio
        b = self._body() if method == "POST" else {}
        ok = {"ok": True}
        if method == "GET" and route == "state":
            return self._json(a.state())
        if method == "GET" and route == "browse":
            m = q.get("mode", [None])[0]
            return self._json(a.browse(int(m) if m not in (None, "") else None))
        if method == "GET" and route == "favourites":
            return self._json(a.favs.data)
        if method == "GET" and route == "recents":
            return self._json(a.recents.data)
        if method == "GET" and route == "presets":
            with a.lock:
                return self._json(r.presets())
        if method == "GET" and route == "media":
            return self._json(a.media.data)
        if method == "POST":
            if route == "power":
                r.set("sys.power", 1 if b.get("on") else 0)
            elif route == "volume":
                steps = a.get_info()["volumeSteps"] - 1
                v = b["value"] if "value" in b else a.status(fresh=True)["volume"] + int(b.get("delta", 0))
                r.set("sys.audio.volume", max(0, min(steps, int(v))))
            elif route == "mute":
                r.set("sys.audio.mute", 1 if b.get("on") else 0)
            elif route == "control":
                codes = {"stop": 0, "play": 1, "pause": 2, "next": 3, "prev": 4}
                r.set("play.control", codes[b["action"]])
            elif route == "mode":
                return self._json(a.switch(int(b["index"])))
            elif route == "eq":
                r.set("sys.audio.eqPreset", int(b["index"]))
            elif route == "fm":
                r.set("play.frequency", int(b["frequency"]))
            elif route == "browse/open":
                return self._json(a.open(int(b["key"]), b.get("name", "")))
            elif route == "browse/more":
                return self._json(a.more())
            elif route == "browse/up":
                return self._json(a.up())
            elif route == "browse/top":
                return self._json(a.top())
            elif route == "browse/search":
                if b.get("key") is None:
                    return self._json(a.search_internet(b["term"]))
                return self._json(a.search(int(b["key"]), b.get("name", "Search"), b["term"]))
            elif route == "play":
                return self._json(a.play(b))
            elif route == "presets/play":
                with a.lock:
                    r.select_preset(int(b["key"]))
            elif route == "favourites":
                fav = {k: b[k] for k in ("mode", "path", "name")}
                with a.favs.lock:
                    if not any(f["mode"] == fav["mode"] and f["name"] == fav["name"] and f["path"] == fav["path"]
                               for f in a.favs.data):
                        a.favs.data.append(fav)
                        a.favs.save()
                return self._json(a.favs.data)
            elif route == "favourites/remove":
                with a.favs.lock:
                    a.favs.data = [f for f in a.favs.data if not (
                        f["mode"] == b["mode"] and f["name"] == b["name"] and f["path"] == b.get("path", []))]
                    a.favs.save()
                return self._json(a.favs.data)
            elif route == "favourites/order":
                with a.favs.lock:
                    a.favs.data = b["items"]
                    a.favs.save()
                return self._json(a.favs.data)
            elif route == "media/upload":
                return self._upload()
            elif route == "media/add-path":
                if not self._local():
                    return self._json({"error": "only from this PC"}, 403)
                src = Path(b["path"])
                if not src.is_file():
                    return self._json({"error": "no such file"}, 404)
                tmp = MEDIA / f"in-{uuid.uuid4().hex}{src.suffix}"
                shutil.copyfile(src, tmp)
                e = a.add_media(tmp, src.name)
                if b.get("play", True):
                    a.play_media(e["id"])
                return self._json(e)
            elif route == "media/play":
                if b.get("id"):
                    return self._json(a.play_media(b["id"]))
                return self._json(a.play_url(b["url"], b.get("title", "")))
            elif route == "media/stop":
                r.upnp_stop()
            else:
                return self._json({"error": "unknown"}, 404)
            a.status_cache = (0.0, None)
            return self._json(ok)
        if method == "DELETE" and route.startswith("media/"):
            a.delete_media(route[6:])
            return self._json(ok)
        return self._json({"error": "unknown"}, 404)

    def _upload(self):
        n = int(self.headers.get("Content-Length") or 0)
        if n <= 0 or n > MAX_UPLOAD:
            return self._json({"error": "file is empty or too big (400 MB max)"}, 413)
        name = urllib.parse.unquote(self.headers.get("X-Filename") or "audio.mp3")
        name = re.sub(r"[^\w .()-]", "_", Path(name).name) or "audio.mp3"
        tmp = MEDIA / f"in-{uuid.uuid4().hex}{Path(name).suffix.lower()}"
        left = n
        with open(tmp, "wb") as f:
            while left:
                chunk = self.rfile.read(min(1 << 20, left))
                if not chunk:
                    break
                f.write(chunk)
                left -= len(chunk)
        e = self.app.add_media(tmp, name)
        if self.headers.get("X-Play", "1") == "1":
            self.app.play_media(e["id"])
        return self._json(e)

    def _file(self, f: Path, method, cache=True):
        if not f.is_file():
            return self._json({"error": "not found"}, 404)
        size = f.stat().st_size
        ctype = RADIO_FORMATS.get(f.suffix.lower()) or mimetypes.guess_type(f.name)[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype in ("application/javascript", "application/json"):
            ctype += "; charset=utf-8"
        start, end = 0, size - 1
        rng = self.headers.get("Range")
        m = re.match(r"bytes=(\d*)-(\d*)", rng or "")
        if m and (m.group(1) or m.group(2)):
            if m.group(1):
                start = int(m.group(1))
                end = int(m.group(2)) if m.group(2) else end
            else:
                start = max(0, size - int(m.group(2)))
            end = min(end, size - 1)
            self.send_response(HTTPStatus.PARTIAL_CONTENT)
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        else:
            self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(end - start + 1))
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Cache-Control", "max-age=3600" if cache else "no-cache")
        if f.parent == MEDIA:
            self.send_header("transferMode.dlna.org", "Streaming")
            self.send_header("contentFeatures.dlna.org", "DLNA.ORG_OP=01;DLNA.ORG_FLAGS=01700000000000000000000000000000")
        self._cors()
        self.end_headers()
        if method == "HEAD":
            return
        with open(f, "rb") as fh:
            fh.seek(start)
            left = end - start + 1
            while left:
                chunk = fh.read(min(1 << 16, left))
                if not chunk:
                    break
                self.wfile.write(chunk)
                left -= len(chunk)

    def _relay(self, url: str):
        if not url.startswith(("http://", "https://")):
            return self._json({"error": "bad url"}, 400)
        req = urllib.request.Request(url, headers={"User-Agent": "fs-radio-remote", "Icy-MetaData": "0"})
        with urllib.request.urlopen(req, timeout=15) as up:
            self.send_response(200)
            self.send_header("Content-Type", up.headers.get("Content-Type", "audio/mpeg"))
            self.end_headers()
            while True:
                chunk = up.read(1 << 14)
                if not chunk:
                    break
                self.wfile.write(chunk)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--radio")
    ap.add_argument("--pin")
    ap.add_argument("--port", type=int)
    ap.add_argument("--host")
    cfg = load_config(ap.parse_args())
    Handler.app = App(cfg)
    srv = ThreadingHTTPServer((cfg["host"], int(cfg["port"])), Handler)
    srv.daemon_threads = True
    try:
        lan = Handler.app.lan_url()
    except OSError:
        lan = f"http://localhost:{cfg['port']}"
    print(f"fs-radio-remote: radio {cfg['radio']}, app at {lan}/", flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
