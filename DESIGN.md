---
name: fs-radio-remote
description: Phone remote for a network radio, set in the Run8.js employee-timetable world
inherits: run8js/DESIGN.md (pinned by the owner, 2026-12-15)
colors:
  graphite-ground: "#101112"
  graphite-panel: "#161718"
  graphite-raised: "#1d1e20"
  field: "#121314"
  rule: "#3a3c40"
  rule-soft: "#2a2c2f"
  control-line: "#4a4c50"
  control-line-hover: "#77797d"
  timetable-ink: "#e9e6df"
  ink-dim: "#9c9a94"
  ink-faint: "#8a8983"
  ink-dimmer: "#66655f"
  signal-amber: "#e9a23b"
  remove-red: "#ff6b5e"
typography:
  title: {fontFamily: "Sofia Sans Condensed", fontSize: "22px", fontWeight: 800}
  station: {fontFamily: "Sofia Sans Condensed", fontSize: "30px", fontWeight: 800}
  section-head: {fontFamily: "Sofia Sans Condensed", fontSize: "13px", fontWeight: 800, letterSpacing: "0.08em"}
  row: {fontFamily: "Sofia Sans", fontSize: "17px", fontWeight: 600}
  body: {fontFamily: "Sofia Sans", fontSize: "16px", fontWeight: 400}
  figures: {fontFamily: "Sofia Sans Condensed", fontSize: "20px", fontWeight: 600}
rounded:
  none: "0px"
spacing:
  page: "16px"
  control: "44px"
  row: "52px"
---

# Design System: fs-radio-remote

The Run8.js windows (graphite, timetable ink, ruled rows, dotted leaders, one secondary colour) carried to a phone held
in one hand. Source: `web/app.css`. Contract: `.impeccable/surfaces/web-index-html.md`.

## Colours

Restrained, as Run8.js: graphite neutrals and timetable ink. **Signal amber means chosen, nothing else**: the station
on air (row tint `rgba(233,162,59,.15)`, its leader and "On air"), the open page's underscore, the source that is
playing (a small square in the page bar and the now-playing tag), a favourite's filled star, power when on.
**Red removes**: only the remove button of a sent file.

## Typography

Sofia Sans, self-hosted (`web/fonts`, variable). The condensed cut for the title, the station name, section heads
(capitals, tracked 0.08em, ruled once in ink) and figures (volume, frequency). Rows 17 px, body 16 px (no zoom on
iOS fields).

## Layout

One column. Sticky title bar ruled twice beneath (3 px double), the now-playing block, the sticky page bar of
sources, then the page. Touch targets 44 px; list rows 52 px. Above 720 px the column stays 680 px wide.

## Components

- **Rows:** name, dotted leader, value (channel, source, size or a folder chevron), then the star. Ruled soft.
- **Buttons:** square, a control line; the main action printed in reverse (ink fill). Icon buttons 44 px.
- **Page bar:** plain tabs, the open one underscored amber; never a boxed control.
- **A choice of one** (sound preset, language): a ruled group, the chosen part bold and underscored amber.
- **Loading:** dashed rules where rows will come, a quiet bar in each.
- **Messages:** square ruled slips at the bottom, kind as a coloured square.
- **Icons:** drawn SVG, 1.75 stroke, square caps, in `index.html`.

## Don'ts

No radius, no cards, no third colour, no glass. Don't use amber for decoration. Don't change the radio's station names.
