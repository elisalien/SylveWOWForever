<!-- Name: Sylve -->
<!-- Summary: Enchanted forest theme for windows, tooltips and action bars in moonlit silver, with an easier font. -->

# Sylve

**An enchanted forest theme for World of Warcraft: Forever.** Night blue windows, thin silver borders, small arabesques where light climbs slowly, and a font that is easier to read.

![Sylve, interface theme for World of Warcraft: Forever](https://raw.githubusercontent.com/elisalien/SylveWOWForever/main/curseforge/images/banner.jpg)

![The interface alone, with Sylve, FlareUI and HealKit](https://raw.githubusercontent.com/elisalien/SylveWOWForever/main/curseforge/images/interface.jpg)

*The interface alone, with FlareUI and HealKit. Assembled from a real screen; the ornaments are the pictures of the addon.*

## How it works

Sylve only adds pictures over the game's metal. It does not move, resize or replace your frames.

![How it works: the window of the game, the metal made transparent, the pictures of Sylve](https://raw.githubusercontent.com/elisalien/SylveWOWForever/main/curseforge/images/how_en.png)

## It moves, slowly

Smoke drifts in the volutes, and light climbs in the ornaments. Recorded in the game:

![Smoke in the volutes of the action bars](https://raw.githubusercontent.com/elisalien/SylveWOWForever/main/curseforge/images/anim_bars.gif)

![Light in the ornaments of the chat, with FlareUI](https://raw.githubusercontent.com/elisalien/SylveWOWForever/main/curseforge/images/anim_ornaments.gif)

The cast bar, and the vine round a portrait. Drawn with the pictures of the addon:

![The cast bar: hearthstone, fishing, bandage](https://raw.githubusercontent.com/elisalien/SylveWOWForever/main/curseforge/images/cast_en.gif)

![Light in the vine round a portrait](https://raw.githubusercontent.com/elisalien/SylveWOWForever/main/curseforge/images/anim_portrait.gif)

## What it changes

![The game with Sylve, FlareUI and HealKit](https://raw.githubusercontent.com/elisalien/SylveWOWForever/main/curseforge/images/overview_en.jpg)

*Real screen, with FlareUI and HealKit. Names and places are hidden.*

![Windows and tooltips](https://raw.githubusercontent.com/elisalien/SylveWOWForever/main/curseforge/images/windows_en.jpg)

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

![The six parts and their commands](https://raw.githubusercontent.com/elisalien/SylveWOWForever/main/curseforge/images/parts_en.png)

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
- Source code: [github.com/elisalien/SylveWOWForever](https://github.com/elisalien/SylveWOWForever).
- To report a problem, give the error message and the list of your addons.
- Code and pictures are under the MIT License. The font is a modified and renamed Inter, under the SIL Open Font License 1.1.

---

# Sylve (français)

**Un thème de forêt enchantée pour World of Warcraft: Forever.** Fenêtres bleu nuit, fines bordures d'argent, petites arabesques où la lumière monte lentement, et une police plus facile à lire.

![L'interface seule, avec Sylve, FlareUI et HealKit](https://raw.githubusercontent.com/elisalien/SylveWOWForever/main/curseforge/images/interface.jpg)

*L'interface seule, avec FlareUI et HealKit. Assemblée à partir d'un écran réel ; les ornements sont les images de l'addon.*

## Comment ça marche

Sylve ajoute seulement des images par-dessus le métal du jeu. Il ne déplace, ne redimensionne et ne remplace aucun cadre. Les animations sont montrées plus haut, dans la partie en anglais.

![Comment ça marche : la fenêtre du jeu, le métal transparent, les images de Sylve](https://raw.githubusercontent.com/elisalien/SylveWOWForever/main/curseforge/images/how_fr.png)

## Ce qui change

![Le jeu avec Sylve, FlareUI et HealKit](https://raw.githubusercontent.com/elisalien/SylveWOWForever/main/curseforge/images/overview_fr.jpg)

*Écran réel, avec FlareUI et HealKit. Les noms et les lieux sont masqués.*

![Fenêtres et infobulles](https://raw.githubusercontent.com/elisalien/SylveWOWForever/main/curseforge/images/windows_fr.jpg)

*Dessin fait avec les images de l'addon.*

- **Fenêtres** : bordure d'argent, titre en ciel de nuit et forêt en arrière-plan. Le parchemin des quêtes et des lettres reste clair, pour que le texte foncé reste lisible.
- **Infobulles** : bleu nuit, avec une bordure à la couleur de rareté de l'objet.
- **Barres d'action** : volutes d'argent à la place des griffons, et un cadre d'argent sur chaque bouton.
- **Barre d'incantation** : remplissage clair de lune et fumée qui dérive, pour les sorts, la pierre de foyer et l'artisanat. Sur la barre du jeu et sur celle de FlareUI.
- **Police** : tirée d'Inter, plus grande, avec I, l et 1 bien différents. Alphabets latin et cyrillique.
- **Couleurs du texte** : le jaune, l'orange et le cuivre deviennent des bleus. Les couleurs de classe, le rouge et les couleurs de rareté des objets restent.
- **Halo de mana basse** : si tu utilises HealKit, ses bords d'écran bleus deviennent une magie lunaire.

## Addons compatibles

Aucun n'est obligatoire. Les fichiers qui les habillent sont déjà dans Sylve : installe Sylve, et les addons que tu as prennent le thème tout seuls. Sylve ne contient pas ces addons, et ne touche ni à leurs fichiers ni à leurs réglages.

| Addon | Ce que Sylve change | Fichiers dans Sylve |
| --- | --- | --- |
| **FlareUI** | barres d'action, chat, minicarte, liste des quêtes, cadres d'unité | `Bars.lua`, `Addons.lua`, `Media/Edge-FlareUI-*`, `Media/Decor*` |
| **HealKit** | cadres de groupe et de raid, halo de mana basse | `Addons.lua`, `ManaGlow.lua`, `Media/DecorTwig*`, `Media/Mana*` |
| **Bartender4** | un cadre d'argent sur chaque bouton | `Bars.lua`, `Media/Slot_*` |
| **Baganator** | sacs bleu nuit, ornements dans les coins | `Windows.lua` |
| **Mastercraft** | ses cadres et boutons prennent une lumière d'argent | `Addons.lua` |

FlareUI et HealKit sont les deux des images plus haut, et les plus testés.

**Les addons aux bordures standard du jeu** suivent aussi, plus ou moins selon leur dessin : Auctionator, AzerothGPS, Better Fishing Forever, DynamicCam, FrameWorks, Immersion, ItemQuester Forever, Lueur, OpenMap, Panorama.

**Une étape à la main, la police :** FlareUI, HealKit et Bartender4 gardent la police que tu y as choisie. Pour prendre celle de Sylve, choisis « Sylve » dans leurs menus de police (HealKit : Frames > Text ; FlareUI : les onglets Fonts).

**Pas ensemble :** MochiKawaii habille les mêmes fenêtres et infobulles. S'il est activé, Sylve les lui laisse.

## Commandes

![Les six parties et leurs commandes](https://raw.githubusercontent.com/elisalien/SylveWOWForever/main/curseforge/images/parts_fr.png)

Tout est activé par défaut. Les messages sont en anglais et en français.

| Commande | Effet |
| --- | --- |
| `/sylve` | affiche l'aide |
| `/sylve taille 0` à `6` | agrandit le texte |
| `/sylve police` | active ou coupe la police |
| `/sylve fenetres`, `infobulles`, `barre`, `addons`, `couleurs` | active ou coupe une partie, puis tape `/reload` |
| `/sylve mana` | montre le halo de mana basse (avec HealKit) |

## Bon à savoir

- C'est une bêta, seulement pour World of Warcraft: Forever (1.60.1).
- Code source : [github.com/elisalien/SylveWOWForever](https://github.com/elisalien/SylveWOWForever).
- Pour signaler un problème, donne le message d'erreur et la liste de tes addons.
- Le code et les images sont sous licence MIT. La police est une version modifiée et renommée d'Inter, sous licence SIL Open Font License 1.1.
