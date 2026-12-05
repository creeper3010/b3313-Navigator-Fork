# b3313-Navigator-Fork
An overhauled, AI/vibecoded fork of the original navigator for the sm64 ROM hack b3313.

An interactive Python navigation engine and pathfinder designed to help players navigate the massive, interconnected map of the *Super Mario 64* creepypasta ROM hack, **B3313**. 

By parsing stage layouts and warp relationships, this script functions like a GPS, providing clear, chronological step-by-step instructions from your starting room to your destination.

---

## 📜 Project History & Credits

Since I had the original file from the wiki and archive sitting on my hard drive and it didn't work anymore, I figured I'd just make it work again. 


This repository is an updated and repaired continuation of the original B3313 navigator. 

* **The Original Work:** This tool was originally developed by an anonymous creator.
  👉 [Original Files](https://github.com/creeper3010/b3313-Navigator-Fork/tree/Original-Internet-Archive-files)
* **The Archive Source:** The original source script was preserved and can be referenced via the historical backup hosted on the Internet Archive:  
  👉 [Internet Archive - B3313 Navigator Item Record](https://archive.org/details/b3313-navigator)
* **Wiki Reference:** The script was historically recognized and linked directly under the official wiki's **Enhance Your Gameplay** section:  
  👉 [Official B3313 Wiki - Enhance Your Gameplay](https://b3313official.miraheze.org/wiki/B3313)

* **What's New in this Version:** 
  * Fixed a fundamental `dijkstar` math layout routing error that previously resulted in a permanent "Unable to find path".
  * Reversed the pathfinder algorithm logic so instructions are presented **forward/chronologically** (from the player's walking perspective) rather than backwards.
  * Implemented an inline, real-time terminal progress bar for the initial database building process.
  * **Version filtering:** pick a B3313 version (UA, 1.0.2, or legacy 1.0 / 0.9 / 0.7 / 0.6.3 / 0.4 / all) and route only through areas that exist in that version.
  * **UA-based routing:** `ua` uses the authoritative Unabandoned A2 Anniversary Edition area list; `1.0.2` additionally includes the cumulative v1.0/v1.0.1/v1.0.2 areas.
  * **Directed routing graph:** one-way warps are respected, so a path is never suggested through a warp that does not lead there.
  * **Circular map rendering:** the drawn map is a single circle layout that no longer requires `scipy` and no longer opens a duplicate window.
  * **Menu, version and stage abbreviations:** short aliases such as `u`, `1`, `o`, plus case-insensitive stage names.
  * **Legacy map rebuild prompt:** if only the old `map` file exists, you are asked to rebuild from the wiki (`Y/n`); answering `n` loads it in memory without overwriting `map_all`.

---

## 🛠️ Features

* 📍 **Chronological Tracking:** Gives clear directional descriptions moving forward from stage to stage.
* 🛑 **Custom Constraints:** Options to skip paths requiring RNG, item caps (Vanish/Metal/Wing), or mandatory game deaths.
* 📦 **Smart Cache System:** Downloads and maps the network configuration from the wiki once, saving it to a local `map_all` binary for instant subsequent launches.
* ⏳ **Visual Progress Bar:** Real-time feedback during the initial deep-scan map compilation.
* 🗺️ **Version-Aware Routing:** A cached `version_areas.json` page list filters the graph per version, printing the area/connection count for the selected version.
* 🧭 **Direction-Aware Warps:** Edges are recorded from the wiki `Warps`, `Leading here` and `Leading away` sections, so entrances that confirm a source exit are honoured.
* ⌨️ **Abbreviations & Aliases:** Version menus accept short aliases, `v` prefixes are ignored, and stages resolve case-insensitively with or without a version qualifier.
* ♻️ **Legacy Map Handling:** The map is built before the version prompt, and the old `map` file is never silently overwritten.

> [!NOTE]
> **The built-in `Draw map?` graph is only a raw node layout** — it is useful for seeing how the network connects, not for navigating. For a much better visual map to use alongside the navigator, see these community maps:
>
> * **v1.0.2 — Complete Map (B3313 v1.2), by lefilsalulu:** [Reddit post](https://www.reddit.com/r/sm64hacks/comments/1jdp0lk/complete_map_b3313_v12_just_finished/) · [PDF download](https://www.dropbox.com/scl/fi/y2hc7mxo85qr19ps0buh7/b3313-vector.pdf?rlkey=ifyr5ufxgyakh498nyeypupbo&st=p30t8por&e=1&dl=0)
> * **UA — Interactive Map for B3313 Unabandoned A2, by mr_2_cents:** [Reddit post](https://www.reddit.com/r/B3313SM64/comments/1y9u2j9/an_interactive_map_for_b3313_unabandoned_a2/) · [Direct link](https://b3313-unpacked.github.io/b3313-unpacked/)

---

## ⌨️ Available Abbreviations

A leading `v` is always ignored, so `vua`, `v1.0.2` and `v0.4` work as well.

### Main version menu

| Input | Result |
| --- | --- |
| `ua` · `u` · `ua2a` · `unabandoned` | UA (Unabandoned A2 Anniversary Edition) |
| `1.0.2` · `1` · `1.0` | 1.0.2 — typing `1.0` prints a note, legacy v1.0 lives in the submenu |
| `other-legacy` · `other` · `legacy` · `other/legacy` · `o` · `l` | opens the other/legacy submenu |

### Other/legacy submenu

| Input | Result |
| --- | --- |
| `1.0` · `1` | v1.0 |
| `0.9` · `0.7` · `0.6.3` · `0.4` | the matching legacy version |
| `all` | every area in the database |
| `b` · `back` · `main` · `return` · `menu` | return to the main menu |

### Stage names

Stages are resolved case-insensitively, both as the full node name and as the base name without its version qualifier, e.g. `castle grounds`, `Dark Lobby`, `vanilla lobby`.

### Yes/no prompts

`y` / `n` answers the map-draw prompt; the legacy map rebuild prompt defaults to `Y`.

---

## 🚀 Getting Started

### Prerequisites
You need Python 3.10+ and a few third-party libraries. Install the dependencies via your terminal:

```bash
pip install networkx matplotlib beautifulsoup4 requests dijkstar regex
```

### Running the Tool
Run the script from your project directory:

```bash
python nav.py
```
*Note: On the very first launch, the tool will automatically crawl the wiki to compile its local map database . This may take a minute or two. Subsequent boots are instant.*

---

## ⚖️ License & Disclaimer
This project is shared purely for educational, archival, and tool-preservation purposes within the custom gaming community. All data is scraped from the public community-driven B3313 Wiki.  
This is a fan-made project. Not affiliated with Nintendo or the developers of B3313.
