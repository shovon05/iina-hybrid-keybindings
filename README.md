# IINA Hybrid Keybindings

A custom **[IINA](https://iina.io/) input configuration** (`VLCPref.conf`) that blends **YouTube web-player controls, VLC shortcuts (Windows & macOS), and native macOS / IINA conventions** into one fast, consistent, keyboard-first preset.

> **Note:** This is an IINA / mpv-style input configuration (`VLCPref.conf`), **not** a VLC keymap file. VLC does not use this text-based configuration format.

---

## Keybindings Reference

### Native IINA Features (`#@iina`)

| Key               | Action                             | Notes                                    |
| ----------------- | ---------------------------------- | ---------------------------------------- |
| `Ctrl + P`        | Toggle Picture-in-Picture          |                                          |
| `R`               | Reveal current file in Finder      |                                          |
| `I`               | Toggle Music Mode                  | Inspired by YouTube's `i` miniplayer     |
| `Backspace` (`⌫`) | Move current file to Trash         | Unmodified `BS` — deletes playing media! |

---

### Playback

| Key     | Action            |
| ------- | ----------------- |
| `Space` | Play / Pause      |
| `K`     | Play / Pause      |
| `F`     | Toggle fullscreen |
| `Esc`   | Exit fullscreen   |
| `S`     | Stop              |

---

### Seeking

#### YouTube-Style & Fine Seeking

| Key         |    Seek |
| ----------- | ------: |
| `←`         |  -5 sec |
| `→`         |  +5 sec |
| `J`         | -10 sec |
| `L`         | +10 sec |
| `Shift + ←` |  -3 sec |
| `Shift + →` |  +3 sec |

#### VLC-Style Jump Tiers

Both **Windows/Linux VLC shortcuts** and **macOS Command (`⌘`) equivalents** are active side by side:

| Windows / Linux (`Ctrl`/`Alt`) | macOS Equivalent (`⌘`) |    Seek |
| ------------------------------ | ---------------------- | ------: |
| `Alt + ←/→`                    | `⌥⌘ + ←/→`             | ±10 sec |
| `Ctrl + ←/→`                   | `⇧⌘ + ←/→`             | ±60 sec |
| `Ctrl + Alt + ←/→`             | `⌥⇧⌘ + ←/→`            |  ±5 min |

> **macOS Tip:** By default, macOS Mission Control captures `Ctrl + ←` and `Ctrl + →` to switch Spaces. Use `⇧⌘ + ←/→` out of the box, or disable Mission Control's space-switching shortcuts in **System Settings → Keyboard → Keyboard Shortcuts → Mission Control**.

#### YouTube Percent Seeking

The number row jumps directly to playback percentages:

```text
0 → 0%    1 → 10%   2 → 20%   3 → 30%   4 → 40%
5 → 50%   6 → 60%   7 → 70%   8 → 80%   9 → 90%
```

---

### Volume Controls

| Key           | Action      |
| ------------- | ----------- |
| `↑`           | Volume +5%  |
| `↓`           | Volume -5%  |
| `Volume Up`   | Volume +2%  |
| `Volume Down` | Volume -2%  |
| `M`           | Toggle mute |
| `Mute`        | Toggle mute |
| `⌥⌘ + ↓`      | Toggle mute |

---

### Playlist & Chapter Controls

| Key        | Action                 |
| ---------- | ---------------------- |
| `N`        | Next playlist item     |
| `P`        | Previous playlist item |
| `⌘ + →`    | Next playlist item     |
| `⌘ + ←`    | Previous playlist item |
| `⌘ + Z`    | Shuffle playlist       |
| `Ctrl + D` | Next chapter           |
| `Ctrl + U` | Previous chapter       |

---

### Frame-by-Frame Playback

| Key | Action         |
| --- | -------------- |
| `,` | Previous frame |
| `.` | Next frame     |
| `E` | Next frame     |

---

### Playback Speed

| Key     | Action                |
| ------- | --------------------- |
| `[`     | -0.1×                 |
| `]`     | +0.1×                 |
| `<`     | -0.25×                |
| `>`     | +0.25×                |
| `=`     | Reset to 1.0×         |
| `⌘ + =` | Multiply speed by 1.5 |
| `⌘ + -` | Multiply speed by 0.5 |

---

### Subtitle & Audio Controls

| Key         | Action                     |
| ----------- | -------------------------- |
| `V`         | Cycle subtitle tracks      |
| `B`         | Cycle audio tracks         |
| `C`         | Toggle subtitle visibility |
| `Shift + S` | Toggle subtitle visibility |
| `Shift + J` | Subtitle delay +0.1s       |
| `Shift + H` | Subtitle delay -0.1s       |
| `Shift + G` | Audio delay +0.1s          |
| `Shift + F` | Audio delay -0.1s          |
| `D`         | Toggle deinterlacing       |
| `Shift + ⌘ + L` | Set / clear A-B loop   |
| `⌘ + L`     | Toggle infinite file loop  |

---

### Video & Window Controls

#### Window Scaling

| Key         | Action                                  |
| ----------- | --------------------------------------- |
| `⌘ + 0`     | Set window scale to 0.5×                |
| `⌘ + 1`     | Set window scale to 1×                  |
| `⌘ + 2`     | Set window scale to 2×                  |
| `Z`         | Cycle scale up (`0.25× → 0.5× → 1× → 2×`)   |
| `Shift + Z` | Cycle scale down (`2× → 1× → 0.5× → 0.25×`) |

#### Aspect Ratio

`A` cycles through:

```text
Auto (-1) → 16:9 → 4:3 → 1:1 → 16:10 → 2.21:1 → 2.35:1 → 2.39:1 → 5:4
```

#### Screenshot

| Key      | Action          |
| -------- | --------------- |
| `⌥⌘ + S` | Take screenshot |

---

### Hardware Media Keys

| Key           | Action                 |
| ------------- | ---------------------- |
| `Play`        | Play / Pause           |
| `Pause`       | Play / Pause           |
| `Play/Pause`  | Play / Pause           |
| `Play Only`   | Unpause                |
| `Pause Only`  | Pause                  |
| `Stop`        | Stop playback          |
| `Forward`     | Seek +60 sec           |
| `Rewind`      | Seek -60 sec           |
| `Next`        | Next playlist item     |
| `Previous`    | Previous playlist item |
| `Volume Up`   | Volume +2%             |
| `Volume Down` | Volume -2%             |
| `Mute`        | Toggle mute            |
| `Close`       | Quit IINA              |
| `Power`       | Quit IINA              |

---

## Why This Preset?

Most media players force you to choose between different shortcut philosophies:

* **YouTube** has intuitive `←`/`→` (±5s), `J`/`L` (±10s), and `0–9` percentage seeking
* **VLC** has multi-tier jump intervals (`±3s`, `±10s`, `±60s`, `±5m`) and `V`/`B`/`S`/`A`/`Z` controls
* **macOS & IINA** add Command (`⌘`) shortcuts and native features like PiP, Music Mode, and Finder integration

```text
                  IINA
                   │
       ┌───────────┼───────────┐
       │           │           │
    YouTube       VLC        macOS
       │           │           │
    ±5 / ±10    ±60 / ±300   ⌘ + #@iina
       │           │           │
       └───────────┼───────────┘
                   │
       Hybrid Keybindings (VLCPref.conf)
```

---

## Installation

### Option 1: Automated Install Script (Recommended)

Run the included installer from the repository root. It validates `VLCPref.conf`, backs up any existing differing config, and copies it into IINA's `input_conf` folder:

```bash
./install.sh --activate
```

Useful flags:

* `./install.sh --dry-run --activate` — preview changes without writing files
* `./install.sh --link --activate` — symlink `VLCPref.conf` instead of copying (repo edits apply immediately)
* `./install.sh --status` — check installation status and currently active IINA preset
* `./install.sh --uninstall` — remove `VLCPref.conf` from IINA's `input_conf` directory

Restart IINA after installing or activating the preset.

### Option 2: Manual Installation

1. Copy `VLCPref.conf` into IINA's user configuration directory:
   ```text
   ~/Library/Application Support/com.colliderli.iina/input_conf/VLCPref.conf
   ```
2. Open **IINA → Settings → Key Bindings**.
3. Select **VLCPref** from the key-binding configuration dropdown.
4. Restart IINA if necessary.

---

## Validation & Unit Tests

This repository includes a parser/normalizer validator (`scripts/validate_conf.py`) modeled after IINA's `KeyMapping.swift`, `KeyCodeHelper.swift`, `IINACommand.swift`, and `MPVCommand.swift`, plus a unit test suite (`tests/test_keybindings.py`).

Run the validator and unit tests with Python 3 (stdlib only, no third-party dependencies):

```bash
python3 scripts/validate_conf.py --summary VLCPref.conf
python3 -m unittest discover -s tests -v
```

---

## Philosophy

The goal isn't to create the largest possible keymap — it's to make everyday media controls **fast, predictable, memorable, and consistent** across YouTube, VLC, and macOS.

## License

Use, modify, and adapt `VLCPref.conf` for your own workflow.
