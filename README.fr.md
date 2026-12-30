# ytdl-mac-basic

[English](README.md) | **Français**

Un petit téléchargeur YouTube pour le terminal macOS, qui s'utilise entièrement au clavier.

![Interface de ytdl-mac-basic pendant un téléchargement](docs/screenshots/interface-fr.webp)

Il utilise [yt-dlp](https://github.com/yt-dlp/yt-dlp) avec quelques formats prédéfinis et n'a aucun réglage. Pour les playlists, les sous-titres, les cookies ou d'autres sites, utilisez directement yt-dlp.

## Fonctionnalités

- Interface entièrement au clavier, avec barre de progression (vitesse, temps restant)
- Six formats : meilleure qualité, 1080p, 720p ou 480p en MP4, ou audio seul en MP3 ou M4A
- Pour chaque format, la résolution, la taille par seconde et la taille totale de la vidéo (valeurs typiques tant qu'aucune URL n'est saisie)
- Titre, chaîne et durée de la vidéo, affichés une fois l'URL saisie
- URL préremplie si un lien YouTube est dans le presse-papiers
- Ctrl-O ouvre le dossier de destination dans le Finder
- Mode direct sans interface, pour les scripts
- Interface en français ou en anglais, selon la langue du système
- Vérification des dépendances au démarrage, avec la commande d'installation de ce qui manque

## Prérequis

- macOS
- [uv](https://docs.astral.sh/uv/), qui installe l'outil et ses dépendances Python
- [Homebrew](https://brew.sh), pour les dépendances système ci-dessous

### Dépendances système

L'outil ne les installe pas. Au démarrage, il vérifie que chacune se lance ; s'il en manque une, il s'arrête et affiche la commande pour l'installer.

| Outil | Rôle | Installation |
|---|---|---|
| `ffmpeg` + `ffprobe` | fusion audio/vidéo, conversion MP3/M4A | `brew install ffmpeg` |
| `deno` ≥ 2.3 ou `node` ≥ 22 | moteur JavaScript exigé par YouTube (l'un des deux suffit ; yt-dlp ignore les versions plus anciennes) | `brew install deno` |

Pour vérifier toutes les dépendances, y compris la version de yt-dlp :

```sh
ytdl-mac-basic --check
```

### Dépendances Python

Elles sont déclarées dans `pyproject.toml` et installées par uv dans un environnement isolé, sans toucher au Python du système.

| Paquet | Rôle |
|---|---|
| `yt-dlp[default]` | téléchargement YouTube (l'option `default` ajoute le solveur JavaScript `yt-dlp-ejs`) |

## Installation

```sh
brew install uv ffmpeg deno
uv tool install git+https://github.com/Owydoo/ytdl-mac-basic
```

La commande `ytdl-mac-basic` est alors disponible dans le terminal.

### Depuis les sources

```sh
git clone https://github.com/Owydoo/ytdl-mac-basic
cd ytdl-mac-basic
uv run ytdl-mac-basic          # pour l'essayer sans l'installer
uv tool install .              # ou pour installer la commande
```

## Utilisation

```sh
ytdl-mac-basic                                  # ouvre l'interface
ytdl-mac-basic <url>                            # l'ouvre et lance le téléchargement tout de suite
ytdl-mac-basic <url> -d -f audio-mp3 -o ~/Music # télécharge sans interface
```

| Option | Description |
|---|---|
| `-f`, `--format` | `best` (par défaut), `1080`, `720`, `480`, `audio-mp3`, `audio-m4a` |
| `-o`, `--output` | dossier de destination (par défaut : `~/Downloads`) |
| `-d`, `--direct` | télécharge sans interface |
| `--check` | vérifie les dépendances système puis quitte |
| `--lang` | force la langue de l'interface : `en` ou `fr` |

### Touches

| Touche | Action |
|---|---|
| ↑ ↓ / Tab | changer de champ |
| ← → | déplacer le curseur dans le texte, ou changer de format (1 à 6 aussi) |
| taper / Cmd+V | saisir l'URL ou le dossier |
| Ctrl-U | effacer le champ |
| Entrée | télécharger |
| Ctrl-O | ouvrir le dossier dans le Finder |
| Échap | annuler le téléchargement, ou quitter |

Les fichiers sont nommés `Titre [identifiant].ext`. Si l'URL pointe vers une vidéo d'une playlist, seule cette vidéo est téléchargée.

## En cas de problème

- `ytdl-mac-basic --check` liste les dépendances système, leurs versions et ce qu'il faut installer ou mettre à jour.
- Quand un téléchargement échoue, l'interface explique les causes connues (yt-dlp trop ancien, moteur JavaScript, vidéo privée, réseau…) et affiche l'erreur d'origine en dessous.
- Les erreurs complètes et les avertissements de yt-dlp sont écrits dans `~/Library/Logs/ytdl-mac-basic.log`, qu'on peut aussi ouvrir avec l'app Console.

## Mise à jour

yt-dlp doit être mis à jour souvent pour suivre les changements de YouTube. Si les téléchargements échouent, commencez par le mettre à jour :

```sh
uv tool upgrade ytdl-mac-basic
```

Quand un téléchargement échoue et que yt-dlp a plus de deux mois, l'outil propose cette commande.

## Désinstallation

```sh
uv tool uninstall ytdl-mac-basic
```

## Crédits

ytdl-mac-basic s'appuie sur :

- [yt-dlp](https://github.com/yt-dlp/yt-dlp) pour l'extraction et le téléchargement (Unlicense)
- [FFmpeg](https://ffmpeg.org) pour la fusion et la conversion audio
- [Deno](https://deno.com) ou [Node.js](https://nodejs.org), qui exécutent le JavaScript de YouTube pour yt-dlp
- [uv](https://github.com/astral-sh/uv) pour l'installation

## Avertissement

Cet outil est destiné à un usage personnel. Respectez les [conditions d'utilisation de YouTube](https://www.youtube.com/t/terms) et le droit d'auteur : ne téléchargez que des vidéos que vous avez le droit de télécharger.

## Licence

[MIT](LICENSE)
