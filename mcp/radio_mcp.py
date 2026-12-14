"""MCP server for fs-radio-remote (stdio, standard library only).

It talks to the bridge (bridge/server.py), which must be running.
Bridge address: env RADIO_BRIDGE, default http://127.0.0.1:8765

Claude Code:  claude mcp add radio -- python /path/to/mcp/radio_mcp.py
"""
from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request

BRIDGE = os.environ.get("RADIO_BRIDGE", "http://127.0.0.1:8765").rstrip("/")
PROTOCOL = "2025-06-18"


def call(path: str, body: dict | None = None, method: str | None = None):
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(BRIDGE + "/api/" + path, data=data, method=method or ("POST" if data is not None else "GET"),
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read() or b"null")
    except urllib.error.HTTPError as e:
        try:
            msg = json.loads(e.read()).get("error")
        except Exception:
            msg = str(e)
        raise RuntimeError(msg) from e
    except urllib.error.URLError as e:
        raise RuntimeError(f"the bridge at {BRIDGE} does not answer; start bridge/server.py") from e


def modes() -> dict:
    return {m["id"]: m["index"] for m in call("state")["info"]["modes"]}


def mode_index(source: str) -> int:
    s = source.strip().lower()
    alias = {"internet": "IR", "internet radio": "IR", "ir": "IR", "dab": "DAB", "fm": "FM", "spotify": "Spotify",
             "music": "MP", "music player": "MP", "mp": "MP"}
    ident = alias.get(s, source)
    m = modes()
    if ident not in m:
        raise RuntimeError(f"unknown source {source!r}; use one of: internet, dab, fm, spotify, music")
    return m[ident]


def summary(st: dict) -> dict:
    s, info = st["status"], st["info"]
    label = {m["index"]: m["label"] for m in info["modes"]}.get(s["mode"], s["mode"])
    out = {"power": "on" if s["power"] else "standby", "source": label, "station": s["name"], "text": s["text"],
           "volume": f'{s["volume"]}/{info["volumeSteps"] - 1}', "muted": s["mute"],
           "playing": s["playStatus"] == 2, "list_path": st["path"]}
    if label == "FM" and 0 < (s["frequency"] or 0) < 200000:
        out["frequency_mhz"] = s["frequency"] / 1000
    return out


def show_list(r: dict, limit: int = 300) -> dict:
    items = r.get("items") or []
    return {"source_index": r["mode"], "path": r["path"], "count": len(items),
            "items": [{"name": i["name"], "kind": i["kind"]} for i in items[:limit]],
            **({"note": f"showing the first {limit}"} if len(items) > limit else {}),
            **({"total": r.get("total"), "more": "the radio has more entries; search instead of listing"} if r.get("more") else {})}


def find(r: dict, name: str) -> dict:
    items = r.get("items") or []
    n = name.strip().lower()
    for test in (lambda i: i["name"].lower() == n, lambda i: i["name"].lower().startswith(n), lambda i: n in i["name"].lower()):
        hit = [i for i in items if test(i)]
        if hit:
            return hit[0]
    raise RuntimeError(f"no entry like {name!r} in this list")


# ---------------------------------------------------------------------- tools
def t_status(_):
    return summary(call("state"))


def t_power(a):
    call("power", {"on": bool(a["on"])})
    return summary(call("state"))


def t_volume(a):
    if "level" in a:
        call("volume", {"value": int(a["level"])})
    elif "change" in a:
        call("volume", {"delta": int(a["change"])})
    if "mute" in a:
        call("mute", {"on": bool(a["mute"])})
    return summary(call("state"))


def t_source(a):
    call("mode", {"index": mode_index(a["source"])})
    return summary(call("state"))


def t_control(a):
    call("control", {"action": a["action"]})
    return summary(call("state"))


def t_list(a):
    if a.get("source"):
        cur = call("state")["status"]["mode"]
        idx = mode_index(a["source"])
        if idx != cur:
            r = call(f"browse?mode={idx}")
            if r.get("items") is None:
                return {"note": "the radio is on another source and this list was not seen yet; use radio_set_source first"}
            return dict(show_list(r), note="last list seen; playing from it switches the radio")
    return show_list(call("browse"))


def t_open(a):
    if a.get("up"):
        return show_list(call("browse/up", {}))
    if a.get("top"):
        return show_list(call("browse/top", {}))
    cur = call("browse")
    it = find(cur, a["name"])
    if it["kind"] != "dir":
        raise RuntimeError(f"{it['name']!r} is not a folder; use radio_play")
    return show_list(call("browse/open", {"key": it["key"], "name": it["name"]}))


def t_search(a):
    return show_list(call("browse/search", {"term": a["query"]}))


def t_play(a):
    if a.get("source"):
        idx = mode_index(a["source"])
        cur = call("state")["status"]["mode"]
        r = call(f"browse?mode={idx}") if idx != cur else call("browse")
        if r.get("items") is None:
            call("mode", {"index": idx})
            r = call("browse")
    else:
        r = call("browse")
    it = find(r, a["name"])
    live = r.get("live")
    call("play", {"mode": r["mode"], "path": r["path"], "name": it["name"], "key": it["key"] if live else None})
    return summary(call("state"))


def t_favourites(_):
    favs = call("favourites")
    return [{"name": f["name"], "source_index": f["mode"], **({"frequency_mhz": f["freq"] / 1000} if f.get("freq") else {})} for f in favs]


def t_play_favourite(a):
    favs = call("favourites")
    n = a["name"].strip().lower()
    f = next((x for x in favs if x["name"].lower() == n), None) or next((x for x in favs if n in x["name"].lower()), None)
    if not f:
        raise RuntimeError(f"no favourite like {a['name']!r}")
    if f.get("freq"):
        if call("state")["status"]["mode"] != f["mode"]:
            call("mode", {"index": f["mode"]})
        call("fm", {"frequency": f["freq"]})
    else:
        call("play", {"mode": f["mode"], "path": f.get("path", []), "name": f["name"]})
    return summary(call("state"))


def t_add_favourite(a):
    st = call("state")
    s = st["status"]
    if a.get("name"):
        r = call("browse")
        it = find(r, a["name"])
        fav = {"mode": r["mode"], "path": r["path"], "name": it["name"]}
    else:
        rec = (call("recents") or [None])[0]
        if rec and rec["mode"] == s["mode"] and rec["name"].lower() in s["name"].lower():
            fav = {"mode": rec["mode"], "path": rec["path"], "name": rec["name"]}
        else:
            raise RuntimeError("name the entry in the current list to add")
    return [f["name"] for f in call("favourites", fav)]


def t_tune_fm(a):
    fm = mode_index("fm")
    if call("state")["status"]["mode"] != fm:
        call("mode", {"index": fm})
    call("fm", {"frequency": round(float(a["mhz"]) * 1000 / 50) * 50})
    return summary(call("state"))


def t_play_file(a):
    r = call("media/add-path", {"path": os.path.abspath(a["path"]), "play": True})
    return {"playing": r["title"], "id": r["id"]}


def t_play_url(a):
    call("media/play", {"url": a["url"], "title": a.get("title", "")})
    return summary(call("state"))


def t_media(a):
    if a.get("play"):
        lst = call("media")
        n = a["play"].lower()
        m = next((x for x in lst if x["id"] == a["play"] or n in x["title"].lower()), None)
        if not m:
            raise RuntimeError(f"no sent file like {a['play']!r}")
        call("media/play", {"id": m["id"]})
        return {"playing": m["title"]}
    return [{"id": m["id"], "title": m["title"], "mb": round(m["size"] / 1048576, 1)} for m in call("media")]


def t_eq(a):
    info = call("state")["info"]
    n = a["preset"].strip().lower()
    e = next((x for x in info["eqPresets"] if x["label"].lower() == n), None)
    if not e:
        raise RuntimeError("presets: " + ", ".join(x["label"] for x in info["eqPresets"]))
    call("eq", {"index": e["index"]})
    return {"eq": e["label"]}


S = {"type": "string"}
TOOLS = [
    ("radio_status", "What the radio is doing: power, source, station, song text, volume.", {}, [], t_status),
    ("radio_power", "Turn the radio on or put it in standby.", {"on": {"type": "boolean"}}, ["on"], t_power),
    ("radio_volume", "Set the volume (0-32), change it by steps, and/or mute.",
     {"level": {"type": "integer", "minimum": 0, "maximum": 32}, "change": {"type": "integer"}, "mute": {"type": "boolean"}}, [], t_volume),
    ("radio_set_source", "Switch source: internet, dab, fm, spotify or music.", {"source": S}, ["source"], t_source),
    ("radio_control", "Transport: play, pause, stop, next, prev (on FM next/prev seek).",
     {"action": {"type": "string", "enum": ["play", "pause", "stop", "next", "prev"]}}, ["action"], t_control),
    ("radio_list", "Show the radio's current station or folder list (optionally the last list of another source).",
     {"source": S}, [], t_list),
    ("radio_open", "Open a folder in the current list by name, or go up one level, or back to the top.",
     {"name": S, "up": {"type": "boolean"}, "top": {"type": "boolean"}}, [], t_open),
    ("radio_search", "Search internet radio stations by name (switches to internet radio).", {"query": S}, ["query"], t_search),
    ("radio_play", "Play an entry from the current list by (part of) its name; with source, from that source's list.",
     {"name": S, "source": S}, ["name"], t_play),
    ("radio_favourites", "List the household's favourites (shared with the phone app).", {}, [], t_favourites),
    ("radio_play_favourite", "Play a favourite by (part of) its name.", {"name": S}, ["name"], t_play_favourite),
    ("radio_add_favourite", "Add an entry of the current list (or what is playing) to the favourites.", {"name": S}, [], t_add_favourite),
    ("radio_tune_fm", "Tune FM to a frequency in MHz (switches to FM).", {"mhz": {"type": "number"}}, ["mhz"], t_tune_fm),
    ("radio_play_file", "Send an audio file from this computer to the radio and play it.", {"path": S}, ["path"], t_play_file),
    ("radio_play_url", "Play an audio stream or file URL on the radio.", {"url": S, "title": S}, ["url"], t_play_url),
    ("radio_media", "List the audio files sent earlier, or play one again (play = id or part of the title).", {"play": S}, [], t_media),
    ("radio_eq", "Set the sound preset (e.g. Flat, Rock, Pop, Jazz, Classic, News, Movie, My EQ).", {"preset": S}, ["preset"], t_eq),
]
BY_NAME = {t[0]: t for t in TOOLS}


def send(msg):
    sys.stdout.write(json.dumps(msg, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def handle(req):
    m, rid = req.get("method"), req.get("id")
    if m == "initialize":
        v = req.get("params", {}).get("protocolVersion") or PROTOCOL
        return {"protocolVersion": v, "capabilities": {"tools": {}},
                "serverInfo": {"name": "fs-radio-remote", "version": "1.0.0"},
                "instructions": "Controls a Frontier Silicon network radio through the fs-radio-remote bridge."}
    if m == "ping":
        return {}
    if m == "tools/list":
        return {"tools": [{"name": n, "description": d,
                           "inputSchema": {"type": "object", "properties": p, "required": r}}
                          for n, d, p, r, _ in TOOLS]}
    if m == "tools/call":
        p = req.get("params", {})
        t = BY_NAME.get(p.get("name"))
        if not t:
            raise KeyError(f"unknown tool {p.get('name')}")
        try:
            res = t[4](p.get("arguments") or {})
            return {"content": [{"type": "text", "text": json.dumps(res, ensure_ascii=False, indent=1)}]}
        except Exception as e:
            return {"content": [{"type": "text", "text": f"Error: {e}"}], "isError": True}
    if rid is None:
        return None  # a notification
    raise KeyError(f"method not found: {m}")


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except ValueError:
            continue
        try:
            res = handle(req)
            if req.get("id") is not None and res is not None:
                send({"jsonrpc": "2.0", "id": req["id"], "result": res})
        except Exception as e:
            if req.get("id") is not None:
                send({"jsonrpc": "2.0", "id": req["id"], "error": {"code": -32601 if isinstance(e, KeyError) else -32603, "message": str(e)}})


if __name__ == "__main__":
    main()
