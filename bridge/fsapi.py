"""Small client for Frontier Silicon (FSAPI) radios plus UPnP AVTransport.

Standard library only. One lock serialises all radio calls, because these
radios handle one request at a time and keep one navigation state.
"""
from __future__ import annotations

import html
import threading
import re
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

NAV_UP = 0xFFFFFFFF

# Nodes the bridge reads for the status card.
STATUS_NODES = [
    "sys.power", "sys.mode", "sys.audio.volume", "sys.audio.mute",
    "play.status", "play.info.name", "play.info.text", "play.info.artist",
    "play.info.album", "play.info.graphicUri", "play.frequency",
    "play.caps", "play.repeat", "play.shuffle", "sys.audio.eqPreset",
]

ITEM_TYPES = {0: "dir", 1: "item", 2: "search", 3: "unknown", 4: "form",
              5: "message", 6: "login", 7: "error"}


class RadioError(Exception):
    pass


_BAD_XML = re.compile(rb"[\x00-\x08\x0b\x0c\x0e-\x1f]")


def _parse(body: bytes) -> ET.Element:
    """Parse the radio's XML. Some station names carry bytes that are not valid
    XML (control characters, a bare &): clean them up instead of failing."""
    try:
        return ET.fromstring(body)
    except ET.ParseError:
        # The radio sends at most about 6 kB and simply cuts a long list reply off.
        # Keep the items that came through whole; the caller asks for the rest.
        if body.startswith(b"<fsapiResponse>") and b"</fsapiResponse>" not in body:
            cut = body.rfind(b"</item>")
            if cut > 0:
                try:
                    return ET.fromstring(body[:cut + 7] + b"</fsapiResponse>")
                except ET.ParseError:
                    pass
        clean = _BAD_XML.sub(b" ", body)
        clean = re.sub(rb"&(?!(?:amp|lt|gt|quot|apos|#\d+|#x[0-9a-fA-F]+);)", b"&amp;", clean)
        try:
            return ET.fromstring(clean)
        except ET.ParseError as e:
            raise RadioError(f"the radio sent a reply that could not be read ({e})") from e


def _value(el: ET.Element | None):
    if el is None:
        return None
    child = list(el)[0] if len(el) else None
    if child is None:
        return el.text
    text = child.text or ""
    if child.tag in ("c8_array",):
        return text.strip()
    try:
        return int(text)
    except ValueError:
        return text


class Radio:
    def __init__(self, host: str, pin: str = "1234", timeout: float = 8.0):
        self.host = host
        self.pin = pin
        self.timeout = timeout
        self.lock = threading.RLock()
        self._av_url: str | None = None

    # ---------------------------------------------------------------- FSAPI
    def _call(self, op: str, node: str, extra: dict | None = None,
              suffix: str = "") -> ET.Element:
        q = {"pin": self.pin}
        if extra:
            q.update(extra)
        url = (f"http://{self.host}/fsapi/{op}/netRemote.{node}{suffix}?"
               + urllib.parse.urlencode(q))
        end = time.time() + 12
        while True:
            with self.lock:
                try:
                    with urllib.request.urlopen(url, timeout=self.timeout) as r:
                        body = r.read()
                except Exception as e:  # network or HTTP error
                    raise RadioError(f"radio not reachable: {e}") from e
            root = _parse(body)
            status = root.findtext("status")
            # The radio blocks a list while it is still loading it: wait and ask again.
            if status == "FS_NODE_BLOCKED" and op == "LIST_GET_NEXT" and time.time() < end:
                time.sleep(0.4)
                continue
            break
        if status != "FS_OK" and not (op == "LIST_GET_NEXT" and status == "FS_LIST_END"):
            raise RadioError(f"{op} {node}: {status}")
        return root

    def get(self, node: str):
        return _value(self._call("GET", node).find("value"))

    def set(self, node: str, value) -> None:
        self._call("SET", node, {"value": str(value)})

    def get_multiple(self, nodes: list[str]) -> dict:
        """GET_MULTIPLE is faster, but falls back to single GETs."""
        out = {}
        try:
            q = "&".join(f"node=netRemote.{n}" for n in nodes)
            url = f"http://{self.host}/fsapi/GET_MULTIPLE?pin={self.pin}&{q}"
            with self.lock, urllib.request.urlopen(url, timeout=self.timeout) as r:
                root = _parse(r.read())
            for resp in root.findall("fsapiResponse"):
                n = (resp.findtext("node") or "").replace("netRemote.", "")
                if resp.findtext("status") == "FS_OK":
                    out[n] = _value(resp.find("value"))
            if out:
                return out
        except Exception:
            pass
        for n in nodes:
            try:
                out[n] = self.get(n)
            except RadioError:
                pass
        return out

    def list(self, node: str, max_items: int = 500, start: int = -1) -> list[dict]:
        """Items after key `start` (-1: from the top), at most max_items."""
        items: list[dict] = []
        while True:
            try:
                root = self._call("LIST_GET_NEXT", node, {"maxItems": str(min(100, max_items - len(items)))},
                                  suffix=f"/{start}")
            except RadioError:
                if not items:
                    raise
                # Mid-list FS_FAIL: the radio is still fetching. Ask again a few times;
                # some firmware also ends a list this way instead of FS_LIST_END.
                tries = getattr(self, "_mid_tries", 0)
                if tries < 8:
                    self._mid_tries = tries + 1
                    time.sleep(0.5)
                    continue
                break
            self._mid_tries = 0
            batch = root.findall("item")
            for it in batch:
                d = {"key": int(it.get("key"))}
                for f in it.findall("field"):
                    d[f.get("name")] = _value(f)
                items.append(d)
            if root.findtext("listend") is not None or not batch \
                    or len(items) >= max_items or root.findtext("status") == "FS_LIST_END":
                break
            start = items[-1]["key"]
        return items

    # ------------------------------------------------------------ helpers
    def status(self) -> dict:
        s = self.get_multiple(STATUS_NODES)
        return {
            "power": bool(s.get("sys.power")),
            "mode": s.get("sys.mode"),
            "volume": s.get("sys.audio.volume"),
            "mute": bool(s.get("sys.audio.mute")),
            "playStatus": s.get("play.status"),
            "name": s.get("play.info.name") or "",
            "text": s.get("play.info.text") or "",
            "artist": s.get("play.info.artist") or "",
            "album": s.get("play.info.album") or "",
            "art": s.get("play.info.graphicUri") or "",
            "frequency": s.get("play.frequency"),
            "caps": s.get("play.caps"),
            "eq": s.get("sys.audio.eqPreset"),
        }

    def info(self) -> dict:
        modes = [
            {"index": m["key"], "id": m.get("id"), "label": m.get("label"),
             "selectable": bool(m.get("selectable"))}
            for m in self.list("sys.caps.validModes")
        ]
        eqs = [{"index": e["key"], "label": e.get("label")}
               for e in self.list("sys.caps.eqPresets")]
        info = self.get_multiple(["sys.info.friendlyName", "sys.caps.volumeSteps",
                                  "sys.caps.fmFreqRange.lower",
                                  "sys.caps.fmFreqRange.upper",
                                  "sys.caps.fmFreqRange.stepSize",
                                  "sys.info.version"])
        return {
            "name": info.get("sys.info.friendlyName"),
            "volumeSteps": info.get("sys.caps.volumeSteps", 33),
            "fm": {"lower": info.get("sys.caps.fmFreqRange.lower"),
                   "upper": info.get("sys.caps.fmFreqRange.upper"),
                   "step": info.get("sys.caps.fmFreqRange.stepSize")},
            "version": info.get("sys.info.version"),
            "modes": modes,
            "eqPresets": eqs,
        }

    # ------------------------------------------------------------ navigation
    def nav_enable(self) -> None:
        if self.get("nav.state") != 1:
            self.set("nav.state", 1)

    def nav_wait(self, timeout: float = 20.0) -> None:
        """nav.status: 0 busy, 1 ready, 2 failed, 3 ready (some firmware)."""
        t0 = time.time()
        while time.time() < t0 + timeout:
            st = self.get("nav.status")
            if st in (1, 3):
                return
            # Right after a navigation the radio can say "failed" for a moment.
            if st == 2 and time.time() > t0 + 4:
                raise RadioError("the radio could not open this list")
            time.sleep(0.25)
        raise RadioError("the radio took too long to load this list")

    def nav_list(self, start: int = -1, max_items: int = 400) -> list[dict]:
        self.nav_enable()
        self.nav_wait()
        try:
            items = self.list("nav.list", max_items=max_items, start=start)
        except RadioError:
            # An empty folder answers FS_FAIL instead of an empty list.
            if self.nav_count() == 0 or start != -1:
                return []
            raise
        for it in items:
            it["kind"] = ITEM_TYPES.get(it.get("type"), "unknown")
            it["name"] = (it.get("name") or "").strip()
        return items

    def nav_count(self) -> int | None:
        try:
            n = self.get("nav.numItems")
            return n if isinstance(n, int) and n >= 0 else None
        except RadioError:
            return None

    def nav_open(self, key: int) -> list[dict]:
        self.nav_enable()
        self.set("nav.action.navigate", key)
        return self.nav_list()

    def nav_up(self) -> list[dict]:
        self.nav_enable()
        self.set("nav.action.navigate", NAV_UP)
        return self.nav_list()

    def nav_select(self, key: int) -> None:
        self.nav_enable()
        self.set("nav.action.selectItem", key)

    def nav_search(self, key: int, term: str) -> list[dict]:
        self.nav_enable()
        self.set("nav.searchTerm", term)       # must come before opening the search item
        self.set("nav.action.navigate", key)
        return self.nav_list()

    def nav_root(self) -> list[dict]:
        """Back to the top of the current source's list."""
        self.set("nav.state", 0)
        time.sleep(0.3)
        self.set("nav.state", 1)
        time.sleep(0.3)
        return self.nav_list()

    def presets(self) -> list[dict]:
        self.nav_enable()
        out = []
        for p in self.list("nav.presets", max_items=40):
            name = (p.get("name") or "").strip()
            if name:
                out.append({"key": p["key"], "name": name})
        return out

    def select_preset(self, key: int) -> None:
        self.nav_enable()
        self.set("nav.action.selectPreset", key)

    def set_mode(self, index: int) -> None:
        self.set("sys.mode", index)
        # A mode change resets navigation on the radio.
        time.sleep(0.6)
        try:
            self.set("nav.state", 1)
        except RadioError:
            pass

    # ------------------------------------------------------------ UPnP
    def _avtransport(self) -> str:
        if self._av_url:
            return self._av_url
        with urllib.request.urlopen(f"http://{self.host}:8080/dd.xml",
                                    timeout=self.timeout) as r:
            root = ET.fromstring(r.read())
        ns = {"u": "urn:schemas-upnp-org:device-1-0"}
        for svc in root.iter("{urn:schemas-upnp-org:device-1-0}service"):
            if "AVTransport" in (svc.findtext("u:serviceType", namespaces=ns) or ""):
                ctrl = svc.findtext("u:controlURL", namespaces=ns)
                self._av_url = urllib.parse.urljoin(f"http://{self.host}:8080/", ctrl)
                return self._av_url
        raise RadioError("radio has no UPnP AVTransport service")

    def _soap(self, action: str, args: str) -> str:
        body = ('<?xml version="1.0" encoding="utf-8"?>'
                '<s:Envelope xmlns:s="http://schemas.xmlsoap.org/soap/envelope/" '
                's:encodingStyle="http://schemas.xmlsoap.org/soap/encoding/"><s:Body>'
                f'<u:{action} xmlns:u="urn:schemas-upnp-org:service:AVTransport:1">'
                f'<InstanceID>0</InstanceID>{args}</u:{action}></s:Body></s:Envelope>')
        req = urllib.request.Request(
            self._avtransport(), data=body.encode(), method="POST",
            headers={"Content-Type": 'text/xml; charset="utf-8"',
                     "SOAPAction": f'"urn:schemas-upnp-org:service:AVTransport:1#{action}"'})
        with self.lock:
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as r:
                    return r.read().decode(errors="replace")
            except urllib.error.HTTPError as e:
                raise RadioError(f"UPnP {action} failed: {e.read()[:300]!r}") from e
            except Exception as e:
                raise RadioError(f"UPnP {action} failed: {e}") from e

    def play_uri(self, uri: str, title: str = "Audio", mime: str = "audio/mpeg") -> None:
        didl = (
            '<DIDL-Lite xmlns="urn:schemas-upnp-org:metadata-1-0/DIDL-Lite/" '
            'xmlns:dc="http://purl.org/dc/elements/1.1/" '
            'xmlns:upnp="urn:schemas-upnp-org:metadata-1-0/upnp/">'
            f'<item id="1" parentID="0" restricted="1"><dc:title>{html.escape(title)}</dc:title>'
            '<upnp:class>object.item.audioItem.musicTrack</upnp:class>'
            f'<res protocolInfo="http-get:*:{mime}:*">{html.escape(uri)}</res></item></DIDL-Lite>')
        self._soap("SetAVTransportURI",
                   f"<CurrentURI>{html.escape(uri)}</CurrentURI>"
                   f"<CurrentURIMetaData>{html.escape(didl)}</CurrentURIMetaData>")
        self._soap("Play", "<Speed>1</Speed>")

    def upnp_stop(self) -> None:
        self._soap("Stop", "")
