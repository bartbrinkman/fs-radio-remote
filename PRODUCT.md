# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack

Static HTML/CSS/JS, no build step. Deployed to GitHub Pages (public repo `fs-radio-remote`) and also served by a local Python bridge.

## Users

The owner and their household, at home, on their phones over home Wi-Fi. No login. Quick one-handed use: turn the radio on, find a station, change volume, play something of their own.

## Product Purpose

A better remote for a Frontier Silicon (FSAPI) network radio, here a Sangean WFR-27C. The radio's own menus and the UNDOK app make finding stations slow. Success: any station (internet radio, DAB, FM) is a few taps away, and favourites are one tap.

## Positioning

Works directly against the radio's local FSAPI and UPnP interfaces through a bridge on a home PC: no cloud. The bridge also lets the phone send its own audio files or stream URLs to the radio, and exposes the same controls to AI assistants through MCP.

## Operating Context

- Bridge runs on a Windows PC, starts at login, serves the app on the LAN.
- The radio sits on a second Wi-Fi network (192.168.2.x); the PC reaches it through the router.
- An HTTPS page (GitHub Pages) can only reach the bridge over HTTPS (e.g. Tailscale serve); on the LAN the bridge serves the app itself.
- The radio holds one navigation state at a time; browsing is stateful and can take seconds per level for internet radio.

## Capabilities and Constraints

- Power, volume (0-32), mute, sources: Internet radio, Spotify, Music player, DAB, FM.
- Browse station lists and folders, search internet radio, radio presets, app-side favourites and recents.
- FM tuning 87.5-108 MHz in 50 kHz steps.
- Own audio via UPnP AVTransport (DLNA renderer on port 8080).
- Radio PIN is the factory default 1234 (configurable).

## Product Principles

1. Find and play a station in as few taps as possible.
2. Always show what the radio is doing right now.
3. Never surprise the household: no actions without a tap.
4. Local first: nothing leaves the home network.
