![ClipForge Studio — Oncilla Digital Archive, illustrative cover](docs/brand/cover.jpg)

# ClipForge Studio

**[Open the app online →](https://oncillaa.github.io/apps/clipforge-studio/)** · [Downloads](https://github.com/Oncillaa/clipforge-studio/releases) · [All 15 portable tools](https://github.com/Oncillaa/oncilla-offline-studio/releases/tag/v1.1.0)

**A subtitle editing desk, not a video upload form.** Open a local SRT or plain WebVTT track, scrub to the word you need, repair its timing, and download the result. The demo opens on a hand-drawn night tram with a six-cue script. It works without a video.

[Русский README](./README.ru.md) · [Run locally](#run-locally) · [Format boundaries](#format-boundaries)

![The subtitle desk showing the preview, inspector, playhead and cue list](./docs/desktop.png)

## One edit in a minute

1. Click **EN** in the top bar to switch the interface to English, then **Import** and choose an SRT or VTT file. To start directly in English, append `?lang=en` to the app URL. Changing the interface never translates your subtitle text.
2. Select a cue in the list or on the timeline. Edit **Start / End** or the text in the inspector. Click **Apply edit** to apply.
3. Scrub inside a cue and choose **Split**. Choose **Merge** to join it with the next chronological cue. **Shift** moves the whole track by a signed number of milliseconds.
4. **Export** downloads SRT or VTT. The original source file is never overwritten.

## Inside the desk

| Workspace | What it does |
| --- | --- |
| Monitor | Preview active text on the silent clock, or choose your own local video for playback. Overlapping cues appear together. |
| Timeline | Jump to a cue, drag the playhead, or click an empty part of the track. Overlapping blocks use up to three visual lanes; every cue remains available in the list. |
| Inspector | Set exact start/end times; edit multi-line text; split, merge, add or delete. A split snaps the *text* to a nearby word boundary, not the timestamp. |
| Checks | Flags intervals that overlap and reading speeds above 18 Unicode code points/s, including spaces. This is a review heuristic, not a publishing standard. Adjacent intervals that merely touch do not overlap. |
| Cue list | Search the track and show just the cues flagged by timing/reading checks. Filtering does not change the export. |
| History | Undo and redo up to 20 changes in this tab. The last export is a file, not a cloud project. |

**Keyboard:** Space plays/pauses outside text fields; left/right arrows nudge 100 ms; hold Shift for one second. Ctrl/⌘ + Enter applies the inspector.

<details><summary>Mobile layout · actual Chromium mobile viewport</summary>

<p><img src="./docs/mobile.png" width="300" alt="The same subtitle desk stacked for a phone, with the monitor above the timeline and inspector"></p>
</details>

## Run locally

Requires **Node.js 20+**. From the project directory:

```sh
npm start
```

Open **http://127.0.0.1:4173**. No packages to install, no build, no account, no API key. The server binds to loopback and serves only the application assets. The HTML uses ES modules; use a local server rather than opening it as a file.

**Static hosting:** publish `index.html`, `style.css`, `sw.js`, `src/` and `assets/` together. All runtime paths are relative, including the sprite and sample illustration, so subpaths work. No server API is needed. A hosted page still contacts its host for its static files.

## Format boundaries

- **Text tracks only:** UTF-8, max 1 MiB, 1,000 cues, 2,400 UTF-16 code units per cue and a 24-hour time range. Millisecond precision; LF or CRLF and optional UTF-8 BOM.
- **SRT:** timed blocks, optional numeric indices; output renumbers chronologically. Embedded SRT markup is displayed as literal text in this editor; other players can interpret markup differently.
- **WebVTT:** plain text with optional cue identifiers and NOTE blocks. Those identifiers and notes are counted on import but **not exported**. STYLE, REGION, cue position settings, markup and header metadata are rejected instead of quietly flattened. VTT export escapes literal angle brackets and ampersands.
- Multi-line text is preserved. Blank lines and the timing delimiter `-->` are not allowed inside a cue. Splitting requires at least 100 ms on either side. An invalid edit, file or whole-track shift has no partial effect.
- **Optional video:** local MP4, M4V, WebM, OGV or MOV, up to 512 MiB. Playback depends on your browser's codecs. The preview does not edit, embed or export video. There is no transcription, translation or audio generation.

## Offline after the first visit

Choose **Help → Save the app for offline use** and wait for confirmation. In browsers supporting service workers on HTTPS or localhost, you can reopen the same URL offline. This opt-in stores only the app shell and sample drawing, not your tracks, edits or video. Clearing site data removes the offline copy. A browser can evict cached data; exporting your work is still necessary.

## Privacy and persistence

The browser reads your chosen subtitle file. A selected video gets an in-memory object URL, revoked when detached/replaced. No content is sent to a service. No trackers, remote fonts, object storage, cookies, local storage or autosave. **Export before closing or reloading the tab.** The fixture and illustration are original synthetic material; no video or audio ships with the repository.

## Verification

```sh
npm test
```

Core tests use Node's built-in runner. Optional real-browser acceptance tests mount the app at a nested URL, import and download actual subtitle files, re-import, check unsafe input handling, keyboard/media controls and layout, and render the screenshots above. With Python Playwright and its Chromium installed:

```sh
python tests/browser_smoke.py --screenshots
```

Set `CHROMIUM_PATH` to use an already installed Chromium binary. Mobile screenshots use a 390 × 844 Chromium viewport, not a physical phone. OS codec support and playback of any particular user video are not guaranteed.

[MIT license](./LICENSE) · Oncilla Lab
