# ytdl-mac-basic

**English** | [Français](README.fr.md)

A small YouTube downloader for the macOS terminal, used entirely from the keyboard.

![ytdl-mac-basic interface during a download](docs/screenshots/interface-en.webp)

It runs [yt-dlp](https://github.com/yt-dlp/yt-dlp) with a few preset formats and has no settings. For playlists, subtitles, cookies or other sites, use yt-dlp directly.

## Features

- Keyboard-only interface with a progress bar (speed, time left)
- Six formats: best quality, 1080p, 720p or 480p in MP4, or audio only in MP3 or M4A
- For each format, the resolution, size per second and total size of the video (typical values until a URL is entered)
- Title, channel and duration of the video, shown once the URL is entered
- URL prefilled when a YouTube link is in the clipboard
- Ctrl-O opens the destination folder in Finder
- Direct mode without the interface, for scripts
- English or French interface, depending on the system language
- Dependency check at startup, with the install command for anything missing

## Requirements

- macOS
- [uv](https://docs.astral.sh/uv/), which installs the tool and its Python dependencies
- [Homebrew](https://brew.sh), for the system dependencies below

### System dependencies

The tool does not install them. At startup it checks that each one runs; if one is missing, it stops and prints the command to install it.

| Tool | Role | Install |
|---|---|---|
| `ffmpeg` + `ffprobe` | merges audio and video, converts to MP3/M4A | `brew install ffmpeg` |
| `deno` ≥ 2.3 or `node` ≥ 22 | JavaScript runtime YouTube requires (any one of them; older versions are ignored by yt-dlp) | `brew install deno` |

To check all dependencies, including the yt-dlp version:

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

yt-dlp needs frequent updates to keep up with changes on YouTube's side. If downloads fail, update it first:

```sh
uv tool upgrade ytdl-mac-basic
```

When a download fails and yt-dlp is more than two months old, the tool suggests this command.

## Uninstall

```sh
uv tool uninstall ytdl-mac-basic
```

## Credits

ytdl-mac-basic relies on:

- [yt-dlp](https://github.com/yt-dlp/yt-dlp) for extraction and download (Unlicense)
- [FFmpeg](https://ffmpeg.org) for merging and audio conversion
- [Deno](https://deno.com) or [Node.js](https://nodejs.org), which run YouTube's JavaScript for yt-dlp
- [uv](https://github.com/astral-sh/uv) for installation

## Disclaimer

This tool is meant for personal use. Respect [YouTube's Terms of Service](https://www.youtube.com/t/terms) and copyright: only download videos you have the right to download.

## License

[MIT](LICENSE)
