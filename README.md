# ytdl-mac-basic

**English** | [Français](README.fr.md)

A minimal, keyboard-driven YouTube downloader for the macOS terminal. Paste a URL, pick a format, press Enter.

![ytdl-mac-basic interface during a download](docs/screenshots/interface-en.webp)

It is a deliberately small front end to [yt-dlp](https://github.com/yt-dlp/yt-dlp): a few sensible formats and no settings to learn. For anything more advanced, such as playlists, subtitles, cookies or other sites, use yt-dlp directly.

## Features

- Terminal interface you drive entirely from the keyboard, with a live progress bar (speed, ETA)
- Six formats: best quality, 1080p, 720p or 480p as MP4, audio only as MP3 or M4A
- Shows what each format gives before you download: resolution, size per second and total size, measured on the video itself once a URL is entered (typical values otherwise)
- Shows the video's title, channel and duration as soon as the URL is entered, to check it is the right one
- Prefills the URL when a YouTube link is already in the clipboard
- Opens the destination folder in Finder with Ctrl-O
- Direct mode without the interface, for scripts
- English or French interface, following the system language
- Checks its system dependencies at startup and tells you how to install what is missing

## Requirements

- macOS
- [uv](https://docs.astral.sh/uv/), which installs the tool and its Python dependencies
- [Homebrew](https://brew.sh), for the system dependencies below

### System dependencies

The tool never installs these. It checks that they actually run at startup, and stops with the install command if one is missing.

| Tool | Role | Install |
|---|---|---|
| `ffmpeg` + `ffprobe` | merges audio and video, converts to MP3/M4A | `brew install ffmpeg` |
| `deno` ≥ 2.3 or `node` ≥ 22 | JavaScript runtime YouTube requires (any one of them; older versions are ignored by yt-dlp) | `brew install deno` |

Check everything at once, Python dependencies and yt-dlp's age included:

```sh
ytdl-mac-basic --check
```

### Python dependencies

They are declared in `pyproject.toml` and installed by uv in an isolated environment, without touching the system Python.

| Package | Role |
|---|---|
| `yt-dlp[default]` | downloads from YouTube (the `default` extra adds the `yt-dlp-ejs` JavaScript solver) |

## Installation

```sh
brew install uv ffmpeg deno
uv tool install git+https://github.com/Owydoo/ytdl-mac-basic
```

This adds a `ytdl-mac-basic` command to your shell.

### From source

```sh
git clone https://github.com/Owydoo/ytdl-mac-basic
cd ytdl-mac-basic
uv run ytdl-mac-basic          # try it without installing
uv tool install .              # or install the command
```

## Usage

```sh
ytdl-mac-basic                                  # open the interface
ytdl-mac-basic <url>                            # open it and start downloading right away
ytdl-mac-basic <url> -d -f audio-mp3 -o ~/Music # download without the interface
```

| Option | Description |
|---|---|
| `-f`, `--format` | `best` (default), `1080`, `720`, `480`, `audio-mp3`, `audio-m4a` |
| `-o`, `--output` | destination folder (default: `~/Downloads`) |
| `-d`, `--direct` | download without the interface |
| `--check` | check system dependencies and exit |
| `--lang` | force the interface language: `en` or `fr` |

### Keys

| Key | Action |
|---|---|
| ↑ ↓ / Tab | move between fields |
| ← → | move the cursor in text, or change the format (1 to 6 also work) |
| type / Cmd+V | enter the URL or the folder |
| Ctrl-U | clear the field |
| Enter | download |
| Ctrl-O | open the folder in Finder |
| Esc | cancel the download, or quit |

Files are named `Title [video id].ext`. When a URL points to a video inside a playlist, only that video is downloaded.

## Troubleshooting

- `ytdl-mac-basic --check` lists the system dependencies, their versions and what to install or update.
- When a download fails, the interface explains known causes (outdated yt-dlp, JavaScript runtime, private video, network…) and shows the original error below.
- Full errors and yt-dlp warnings are written to `~/Library/Logs/ytdl-mac-basic.log`, which you can also open with the Console app.

## Updating

YouTube changes often, and yt-dlp follows with frequent releases. If downloads start failing, update first. The tool reminds you when its yt-dlp is more than two months old and something fails:

```sh
uv tool upgrade ytdl-mac-basic
```

## Uninstall

```sh
uv tool uninstall ytdl-mac-basic
```

## Credits

ytdl-mac-basic is a thin layer over these projects, which do the actual work:

- [yt-dlp](https://github.com/yt-dlp/yt-dlp) for extraction and download (Unlicense)
- [FFmpeg](https://ffmpeg.org) for merging and audio conversion
- [Deno](https://deno.com) or [Node.js](https://nodejs.org), which run YouTube's JavaScript for yt-dlp
- [uv](https://github.com/astral-sh/uv) for installation

## Disclaimer

This tool is meant for personal use. Respect [YouTube's Terms of Service](https://www.youtube.com/t/terms) and copyright: only download videos you have the right to download.

## License

[MIT](LICENSE)
