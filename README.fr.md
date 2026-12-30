# ytdl-mac-basic

[English](README.md) | **Français**

Un téléchargeur YouTube minimaliste pour le terminal macOS, entièrement au clavier. On colle une URL, on choisit un format, on appuie sur Entrée.

![Interface de ytdl-mac-basic pendant un téléchargement](docs/screenshots/interface-fr.webp)

C'est volontairement une petite interface au-dessus de [yt-dlp](https://github.com/yt-dlp/yt-dlp) : quelques formats bien choisis et aucun réglage à apprendre. Pour tout usage avancé, comme les playlists, les sous-titres, les cookies ou d'autres sites, utilise directement yt-dlp.

## Fonctionnalités

- Interface dans le terminal entièrement au clavier, avec barre de progression en direct (vitesse, temps restant)
- Six formats : meilleure qualité, 1080p, 720p ou 480p en MP4, audio seul en MP3 ou M4A
- Aperçu de chaque format avant de télécharger : résolution, taille par seconde et taille totale, calculées sur la vidéo elle-même dès qu'une URL est saisie (valeurs typiques sinon)
- Titre, chaîne et durée de la vidéo affichés dès que l'URL est saisie, pour vérifier que c'est la bonne
- URL préremplie quand un lien YouTube est déjà dans le presse-papiers
- Ouverture du dossier de destination dans le Finder avec Ctrl-O
- Mode direct sans interface, pour les scripts
- Interface en français ou en anglais, selon la langue du système
- Vérification des dépendances système au démarrage, avec la commande pour installer ce qui manque

## Prérequis

- macOS
- [uv](https://docs.astral.sh/uv/), qui installe l'outil et ses dépendances Python
- [Homebrew](https://brew.sh), pour les dépendances système ci-dessous

### Dépendances système

L'outil ne les installe jamais. Il vérifie au démarrage qu'elles se lancent vraiment, et s'arrête en donnant la commande d'installation s'il en manque une.

| Outil | Rôle | Installation |
|---|---|---|
| `ffmpeg` + `ffprobe` | fusion audio/vidéo, conversion MP3/M4A | `brew install ffmpeg` |
| `deno` ≥ 2.3 ou `node` ≥ 22 | moteur JavaScript exigé par YouTube (l'un des deux suffit ; yt-dlp ignore les versions plus anciennes) | `brew install deno` |

Pour tout vérifier d'un coup, dépendances Python et âge de yt-dlp compris :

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

YouTube change souvent, et yt-dlp suit avec des versions fréquentes. Si les téléchargements échouent, commence par mettre à jour. L'outil te le rappelle quand son yt-dlp a plus de deux mois et qu'un téléchargement échoue :

```sh
uv tool upgrade ytdl-mac-basic
```

## Désinstallation

```sh
uv tool uninstall ytdl-mac-basic
```

## Crédits

ytdl-mac-basic est une fine couche au-dessus de ces projets, qui font le vrai travail :

- [yt-dlp](https://github.com/yt-dlp/yt-dlp) pour l'extraction et le téléchargement (Unlicense)
- [FFmpeg](https://ffmpeg.org) pour la fusion et la conversion audio
- [Deno](https://deno.com) ou [Node.js](https://nodejs.org), qui exécutent le JavaScript de YouTube pour yt-dlp
- [uv](https://github.com/astral-sh/uv) pour l'installation

## Avertissement

Cet outil est destiné à un usage personnel. Respecte les [conditions d'utilisation de YouTube](https://www.youtube.com/t/terms) et le droit d'auteur : ne télécharge que des vidéos que tu as le droit de télécharger.

## Licence

[MIT](LICENSE)
