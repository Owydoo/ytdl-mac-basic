# ytdl-mac-basic — téléchargeur YouTube au clavier

Petit outil terminal (curses) basé sur [yt-dlp](https://github.com/yt-dlp/yt-dlp). Usage personnel.

## Dépendances

### Système : à installer soi-même

Le script ne les installe jamais. Au démarrage, il vérifie qu'elles **se lancent** vraiment, pas seulement qu'elles sont présentes. S'il en manque une, il s'arrête et affiche la commande d'installation.

| Outil | Rôle | macOS | Linux (Debian/Ubuntu) |
|---|---|---|---|
| `uv` | exécute le script et installe les paquets Python | `brew install uv` | `curl -LsSf https://astral.sh/uv/install.sh \| sh` |
| `ffmpeg` + `ffprobe` | fusion audio/vidéo, conversion MP3/M4A | `brew install ffmpeg` | `sudo apt install ffmpeg` |
| `deno` ou `node` | moteur JavaScript exigé par YouTube | `brew install deno` | `curl -fsSL https://deno.land/install.sh \| sh` |

Pour tout vérifier d'un coup :

```sh
ytdl-mac-basic --check
```

### Python : gérées automatiquement

Elles sont déclarées dans `pyproject.toml`. `uv tool install` les installe dans un environnement isolé, sans toucher au Python du système.

| Paquet | Rôle |
|---|---|
| `yt-dlp[default]` | téléchargement YouTube (l'option `default` ajoute le solveur JavaScript `yt-dlp-ejs`) |

Installation depuis le dossier du projet : `uv tool install .` (ou `uv run ytdl-mac-basic` pour l'essayer sans l'installer).

## Utilisation

```sh
ytdl-mac-basic                      # interface (l'URL est préremplie si elle est dans le presse-papiers)
ytdl-mac-basic <url>                # interface, téléchargement lancé tout de suite
ytdl-mac-basic <url> -d -f audio-mp3 -o ~/Music   # sans interface
```

Formats : `best`, `1080`, `720`, `480`, `audio-mp3`, `audio-m4a`. Par défaut, les fichiers vont dans `~/Downloads`.

| Touche | Action |
|---|---|
| ↑ ↓ / Tab | changer de champ |
| ← → | curseur dans le texte, ou changer de format (1 à 6 aussi) |
| taper / Cmd+V | saisir l'URL ou le dossier |
| Ctrl-U | effacer le champ |
| Entrée | télécharger |
| Ctrl-O | ouvrir le dossier dans le Finder |
| Échap | annuler le téléchargement, ou quitter |

## Quand YouTube casse le téléchargement

yt-dlp doit souvent être mis à jour : `uv tool upgrade ytdl-mac-basic`.
