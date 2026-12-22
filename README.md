<h1 align="center">Sylve</h1>

![Sylve](curseforge/images/banner.jpg)

[Version française](README.fr.md)

**An enchanted forest theme for World of Warcraft: Forever.** Night blue windows, thin silver borders, small arabesques where light climbs slowly, and a font that is easier to read.

![The interface alone, with Sylve, FlareUI and HealKit](curseforge/images/interface.jpg)

*The interface alone, with FlareUI and HealKit. Assembled from a real screen; the ornaments are the pictures of the addon.*

## Install

- **CurseForge**: [Sylve - Mystical theme](https://www.curseforge.com/wow/addons/sylve-mystical-theme) (new project: the page opens once a moderator has approved it).
- **By hand**: take the `Sylve-…-forever.zip` file of the last version in the [releases](https://github.com/elisalien/SylveWOWForever/releases), and put its `Sylve` folder in `World of Warcraft/_forever_/Interface/AddOns`. The green "Code" button gives the sources, not the addon ready to install.

## How it works

Sylve only adds pictures over the game's metal. It does not move, resize or replace your frames.

![How it works: the window of the game, the metal made transparent, the pictures of Sylve](curseforge/images/how_en.png)

## It moves, slowly

Smoke drifts in the volutes, and light climbs in the ornaments. Recorded in the game:

![Smoke in the volutes of the action bars](curseforge/images/anim_bars.gif)

![Light in the ornaments of the chat, with FlareUI](curseforge/images/anim_ornaments.gif)

The cast bar, and the vine round a portrait. Drawn with the pictures of the addon:

![The cast bar: hearthstone, fishing, bandage](curseforge/images/cast_en.gif)

![Light in the vine round a portrait](curseforge/images/anim_portrait.gif)

## What it changes

![The game with Sylve, FlareUI and HealKit](curseforge/images/overview_en.jpg)

*Real screen, with FlareUI and HealKit. Names and places are hidden.*

![Windows and tooltips](curseforge/images/windows_en.jpg)

*Drawing made with the pictures of the addon.*

- **Windows**: silver border, night sky title and a forest in the background. The parchment of quests and letters stays light, so dark text stays readable.
- **Tooltips**: night blue, with a border that takes the color of the item's rarity.
- **Action bars**: silver volutes in place of the gryphons, and a silver frame on each button.
- **Cast bar**: moonlit filling with drifting smoke, for spells, the hearthstone and crafting. On the game's own bar and on FlareUI's.
- **Font**: based on Inter, larger, with I, l and 1 that look different. Latin and Cyrillic alphabets.
- **Text colors**: yellow, orange and copper become blues. Class colors, red and item rarity colors stay.
- **Low mana glow**: if you use HealKit, its blue screen edges become moonlit magic.

## Compatible addons

None is required. The files that dress them are already inside Sylve: install Sylve, and the addons you have take the theme by themselves. Sylve does not contain these addons, and does not touch their files or settings.

| Addon | What Sylve changes | Files in Sylve |
| --- | --- | --- |
| **FlareUI** | action bars, chat, minimap, quest list, unit frames | `Bars.lua`, `Addons.lua`, `Media/Edge-FlareUI-*`, `Media/Decor*` |
| **HealKit** | party and raid frames, low mana glow | `Addons.lua`, `ManaGlow.lua`, `Media/DecorTwig*`, `Media/Mana*` |
| **Bartender4** | a silver frame on each button | `Bars.lua`, `Media/Slot_*` |
| **Baganator** | bags in night blue, ornaments in the corners | `Windows.lua` |
| **Mastercraft** | its frames and buttons take a silver light | `Addons.lua` |

FlareUI and HealKit are the two on the pictures above, and the most tested.

**Addons with the game's standard borders** follow too, more or less depending on how they are drawn: Auctionator, AzerothGPS, Better Fishing Forever, DynamicCam, FrameWorks, Immersion, ItemQuester Forever, Lueur, OpenMap, Panorama.

**One step by hand, the font:** FlareUI, HealKit and Bartender4 keep the font you chose in them. To use the one of Sylve, pick "Sylve" in their font menus (HealKit: Frames > Text; FlareUI: the Fonts tabs).

**Not together:** MochiKawaii dresses the same windows and tooltips. If it is on, Sylve leaves them to it.

## Commands

![The six parts and their commands](curseforge/images/parts_en.png)

Everything is on by default. Messages are in English and French.

| Command | Effect |
| --- | --- |
| `/sylve` | shows the help |
| `/sylve size 0` to `6` | makes the text larger |
| `/sylve font` | turns the font on or off |
| `/sylve windows`, `tooltips`, `bar`, `addons`, `colors` | turns one part on or off, then type `/reload` |
| `/sylve mana` | shows the low mana glow (needs HealKit) |

## Good to know

- This is a beta, for World of Warcraft: Forever only (1.60.1).
- To report a problem, give the error message and the list of your addons.
- Code and pictures are under the MIT License. The font is a modified and renamed Inter, under the SIL Open Font License 1.1.

## In this repository

| Place | Content |
| --- | --- |
| `*.lua`, `Media`, `Fonts` | the addon |
| `Aseprite` | the sources of the pictures |
| `tools` | the Python scripts that draw the pictures and build the zip: `python tools/build_zip.py` |
| `curseforge` | the text and the pictures of the project page |
| `CHANGELOG.md` | what changes in each version |
