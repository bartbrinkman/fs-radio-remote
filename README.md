# fs-radio-remote

A phone remote for network radios with a Frontier Silicon chip (Sangean, Roberts, Hama, Medion, Revo, Ruark and
many others; the ones that work with the UNDOK app). Built for a Sangean WFR-27C.

- **Find stations fast:** browse internet radio, DAB, FM and the music player as ruled lists, filter any list,
  search internet radio, go back with one tap.
- **Favourites and recents**, shared by everyone in the house. A favourite remembers where the station lives, so one
  tap switches source and plays it, even from deep inside the internet radio folders.
- **Now playing:** station, song text, logo, volume, mute, power, play / pause / skip, FM tuning and seek.
- **Your own audio:** send a file from your phone (MP3, AAC, M4A, WAV, FLAC as they are; anything else is converted
  with ffmpeg) or play any stream address.
- **MCP server:** let Claude or another AI assistant control the radio.
- English and Dutch.

Nothing goes through the cloud: a small **bridge** on a PC at home talks to the radio over its local FSAPI and UPnP
interfaces, and serves the app.

```
phone ──http──> bridge (PC, port 8765) ──FSAPI / UPnP──> radio
                    ^
AI assistant ──MCP──┘
```

## Run it

Needs Python 3.10 or newer. No packages. ffmpeg is optional (for converting audio).

1. Copy `config.example.json` to `config.json` and put in your radio's IP address (see the radio's
   *Settings > Network > View settings*) and PIN (the factory default is `1234`).
2. Start the bridge:
   ```
   python bridge/server.py
   ```
   It prints the app's address, for example `http://192.168.1.20:8765/`.
3. Open that address on your phone and add it to the home screen.

Start the bridge when Windows starts: `powershell -ExecutionPolicy Bypass -File tools/install-autostart.ps1`
(it puts a shortcut in your Startup folder that runs the bridge without a window; `-Remove` takes it away).

### The GitHub Pages version

### Away from home: Tailscale

Give the bridge its own https address in your tailnet, on a free port:

```
tailscale serve --bg --https=8443 http://127.0.0.1:8765
```

Then open `https://<your-pc>.<tailnet>.ts.net:8443/` on your phone, with Tailscale on. The bridge serves the
app there itself, so it works at home and away. Add it to your home screen.

The copy at **https://bartbrinkman.github.io/fs-radio-remote/** can also connect to that address, but Chrome
asks for "local network access" permission first and may block it. Opening the Tailscale address directly is
simpler.

### Your own audio and separate Wi-Fi networks

The radio fetches your file from the bridge. If the radio is on a guest or IoT network that may not connect to your
main network, stream addresses on the internet still play, but your own files do not. Fix: put the radio on the same
network as the PC, or allow the radio's network to reach the PC on TCP port 8765 in your router.

## MCP server

`mcp/radio_mcp.py` (standard library only) talks to the running bridge. Claude Code:

```
claude mcp add radio -s user -- python /path/to/fs-radio-remote/mcp/radio_mcp.py
```

Other clients: run `python mcp/radio_mcp.py` as a stdio server. Set `RADIO_BRIDGE` when the bridge is not on
`http://127.0.0.1:8765`.

Tools: `radio_status`, `radio_power`, `radio_volume`, `radio_set_source`, `radio_control`, `radio_list`,
`radio_open`, `radio_search`, `radio_play`, `radio_favourites`, `radio_play_favourite`, `radio_add_favourite`,
`radio_tune_fm`, `radio_play_file`, `radio_play_url`, `radio_media`, `radio_eq`.

## Bridge API

JSON over http on the bridge, CORS open. `GET /api/state`, `GET /api/browse?mode=n`, `POST /api/browse/open|up|top|more|search`,
`POST /api/play {mode, path, name, key?}`, `POST /api/power|volume|mute|control|mode|eq|fm`,
`GET|POST /api/favourites`, `POST /api/favourites/remove`, `GET /api/recents`, `GET /api/presets`,
`POST /api/media/upload` (raw body, `X-Filename` header), `POST /api/media/play {id | url}`, `GET /api/media`.
Favourites, recents and sent files live in `data/`.

## Notes

- FSAPI is the radio's own remote-control interface (the one UNDOK uses). The radio keeps one browsing position, so
  two people browsing at the same time move each other's place.
- Big lists (internet radio's *All Stations* has tens of thousands) load 400 entries at a time; search is faster.

MIT licence.
