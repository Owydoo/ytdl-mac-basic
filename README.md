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
./ytdl-mac-basic.py --check
```

### Python : gérées automatiquement

Elles sont déclarées dans le bloc `# /// script` en tête de `ytdl-mac-basic.py` (format PEP 723). Au premier lancement, `uv` les installe dans un environnement isolé, sans toucher au Python du système.

| Paquet | Rôle |
|---|---|
| `yt-dlp[default]` | téléchargement YouTube (l'option `default` ajoute le solveur JavaScript `yt-dlp-ejs`) |

Il faut lancer le script avec `./ytdl-mac-basic.py` ou `uv run --script ytdl-mac-basic.py`. Avec `python3 ytdl.py`, il ne trouvera pas yt-dlp et le dira.

## Utilisation

```sh
./ytdl-mac-basic.py                      # interface (l'URL est préremplie si elle est dans le presse-papiers)
./ytdl-mac-basic.py <url>                # interface, téléchargement lancé tout de suite
./ytdl-mac-basic.py <url> -d -f audio-mp3 -o ~/Music   # sans interface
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

yt-dlp doit souvent être mis à jour : `uv run --upgrade --script ytdl-mac-basic.py`.
