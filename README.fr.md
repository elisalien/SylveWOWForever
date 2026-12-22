<h1 align="center">Sylve</h1>

![Sylve](curseforge/images/banner.jpg)

[English version](README.md)

**Un thème de forêt enchantée pour World of Warcraft: Forever.** Fenêtres bleu nuit, fines bordures d'argent, petites arabesques où la lumière monte lentement, et une police plus facile à lire.

![L'interface seule, avec Sylve, FlareUI et HealKit](curseforge/images/interface.jpg)

*L'interface seule, avec FlareUI et HealKit. Assemblée à partir d'un écran réel ; les ornements sont les images de l'addon.*

## Installer

- **CurseForge** : [Sylve - Mystical theme](https://www.curseforge.com/wow/addons/sylve-mystical-theme) (projet récent : la page s'ouvre quand un modérateur l'a approuvée).
- **À la main** : prends le fichier `Sylve-…-forever.zip` de la dernière version dans les [releases](https://github.com/elisalien/SylveWOWForever/releases), et mets son dossier `Sylve` dans `World of Warcraft/_forever_/Interface/AddOns`. Le bouton vert « Code » donne les sources, pas l'addon prêt à installer.

## Comment ça marche

Sylve ajoute seulement des images par-dessus le métal du jeu. Il ne déplace, ne redimensionne et ne remplace aucun cadre.

![Comment ça marche : la fenêtre du jeu, le métal transparent, les images de Sylve](curseforge/images/how_fr.png)

## Ça bouge, lentement

De la fumée dérive dans les volutes, et la lumière monte dans les ornements. Enregistré dans le jeu :

![Fumée dans les volutes des barres d'action](curseforge/images/anim_bars.gif)

![Lumière dans les ornements du chat, avec FlareUI](curseforge/images/anim_ornaments.gif)

La barre d'incantation, et la liane autour d'un portrait. Dessinées avec les images de l'addon :

![La barre d'incantation : pierre de foyer, pêche, bandage](curseforge/images/cast_fr.gif)

![Lumière dans la liane autour d'un portrait](curseforge/images/anim_portrait.gif)

## Ce qui change

![Le jeu avec Sylve, FlareUI et HealKit](curseforge/images/overview_fr.jpg)

*Écran réel, avec FlareUI et HealKit. Les noms et les lieux sont masqués.*

![Fenêtres et infobulles](curseforge/images/windows_fr.jpg)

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

![Les six parties et leurs commandes](curseforge/images/parts_fr.png)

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
- Pour signaler un problème, donne le message d'erreur et la liste de tes addons.
- Le code et les images sont sous licence MIT. La police est une version modifiée et renommée d'Inter, sous licence SIL Open Font License 1.1.

## Dans ce dépôt

| Endroit | Contenu |
| --- | --- |
| `*.lua`, `Media`, `Fonts` | l'addon |
| `Aseprite` | les sources des images |
| `tools` | les scripts Python qui dessinent les images et fabriquent le zip : `python tools/build_zip.py` |
| `curseforge` | le texte et les images de la page du projet |
| `CHANGELOG.md` | ce qui change à chaque version |
