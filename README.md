# Aunori

*[Leer en español](README.es.md)* · [YouTube](https://www.youtube.com/@fb147-v) · [Ko-fi](https://ko-fi.com/fb147)

**Aunori** is a Linux desktop built on **Hyprland** (≥ 0.57, Lua config) and **Quickshell**. It organizes your work into dedicated **environments** (studying, working, relaxing, gaming), with translucent glass surfaces, living light, and five landscapes that follow the time of day and weather.

It ships as a *dotfile*: a single repository with an installer that detects your hardware (displays, GPU, laptop, keyboard) and contains zero personal data. Everything personal lives in `~/.config/aunori/`, outside the repository.

Aunori works completely offline and without any accounts. Accounts and sync are optional add-ons, never requirements.

---

## Languages

Aunori speaks **five languages** out of the box across the installer, desktop shell, `aunori` command, lock screen, login screen (SDDM), and boot screen (Plymouth):

- **English** (`en`)
- **Español** (`es`, base)
- **Português (Brasil)** (`pt`)
- **Italiano** (`it`)
- **Русский** (`ru`)

You can pick your language at the very start of the installer, on the first-boot Welcome screen (a greeting that cycles through the five languages), or live anytime in **Settings › Date & language › Language** (the desktop updates instantly without restarting; apps follow on the next login).

### Contributing a translation

Every language lives in a single gettext-style JSON file in [`idiomas/`](idiomas/) (for example, [`idiomas/en.json`](idiomas/en.json)), where keys are the original Spanish strings and plural entries are arrays of that language's plural forms. To add a new language:

1. Copy [`idiomas/en.json`](idiomas/en.json) to `idiomas/<code>.json` (e.g. `idiomas/fr.json`) and update `_meta` (`codigo`, `nombre`, `locale`, `language`, yes/no prompts, weekdays, months, and date format) plus every translation value, keeping `{variable}` placeholders intact.
2. Register the new code in `motor/aunori/idioma.py`, `shell/comun/Idioma.qml`, `plantillas/esquemas/ajustes.json`, and `instalar` (plus the short static strings for SDDM and Plymouth).
3. Run `bash pruebas/f17-idiomas/todo.sh` to verify 100% key coverage, matching `{variables}`, and plural counts.

---

## What's included

- **Environments.** `Personal` by default, plus templates you can add anytime: **School**, **Work**, **Media**, **Games**, and **Blank**. Each has its own Home with widgets, Dock, Sidebar of items (subjects, projects, collections, game stores), and rules. Every item opens its own workspace group, while **Libre** is shared across all environments.
- **Top bar with dynamic Island.** Shows the clock, workspace groups with icons, active environment, media playback, recordings, timers, and a **Performance** pill (CPU, memory, temperature, power profile, and top consumers). From the bar you open Control Center, Notification Center, Calendar, Clipboard, and Shortcuts.
- **Five living landscapes.** **Amber**, **Blossom**, **Forest**, **Sea**, and **Sky**. The GPU light background (orbs, silk ribbons, and sun/moon) shifts smoothly with the time of day (dawn, day, sunset, night) and weather, and its active palette drives every desktop color — including GTK, Qt/KDE, kitty, and the cursor. Landscapes can rotate daily or stay fixed.
- **Settings (18 pages).** A normal tiled or floating window with synonym search in all five languages, 15-second countdown undo on critical display/keyboard changes, and inline errors right on the affected row.
- **Edit mode (`Super + E`).** Add, move, resize, or remove widgets, Dock apps, Sidebar items, and landscapes — always undoable.
- **Optional Google integration (with your own OAuth client).** Two-way sync for Calendar (plus read-only iCal) and Tasks, important-mail notifications using metadata only (never reading message bodies), and per-item Drive folders via `rclone`.
- **Power & sleep.** Automatic power arbiter (`Battery Saver`, `Normal`, `Maximum Performance`, and `Gaming`), battery alerts, temporary Keep Awake mode, and real hibernation on supported laptops.
- **Lite mode.** The least work for the graphics card, for any modest PC, without losing Aunori's look: the frosted glass comes pre-drawn, panels open in just a few frames, and the wallpaper is still. It turns on by itself with a low battery, in Battery Saver, and on computers with less than 6 GB of memory or 4 threads or fewer.
- **Games first.** A fullscreen game goes straight to the screen without the desktop compositing it; anything that pops up over it appears instantly and without effects, and Aunori's heavy background work waits until you close the game.
- **Optional encrypted backups** with `restic`, versioned, to an external drive or Google Drive.
- **Optional AI assistant.** Only if you ask for it: the installer's default answer is no. It does two things. Quick requests about your computer, out loud (`Super + Space`) or in writing (`Super + Alt + Space`): change a setting; open, install, or remove an app (in a terminal, so you see everything); dictate; or be guided step by step to connect Google. And, in an environment with a folder, thinking that project through with you. It isn't for chatting: it can't yet hold a conversation about a game, a movie, or what's on your screen. Your voice is recognized on your computer and never leaves it; what you ask goes, as text, to the AI program you choose from the ones you already have (Claude Code, opencode, or Antigravity). It turns off or uninstalls completely from Settings. What it hears, keeps, and sends: [PRIVACY.md](PRIVACY.md#the-ai-assistant-optional).
- **First boot & tour.** A 7-step Welcome assistant (starting with the language picker) and a 10-step interactive Tour to get everything ready in two minutes.

---

## Requirements

- **Distribution:** **CachyOS** (tested and recommended). Vanilla **Arch Linux** is also supported (requires `paru` for AUR packages).
- **Desktop stack:** **Hyprland ≥ 0.57** (Lua configuration) and **Quickshell**. The installer checks versions and installs the base packages.
- **Regular user account with `sudo`:** never run the installer as `root`; it asks for `sudo` only during system steps and explains beforehand which files it will touch.

---

## Recommended installation

1. Install **CachyOS**. Aunori is tested on two of the desktops its installer offers, and ends up the same on both:
   - **Plasma Desktop:** the easiest start, because you can paste the line below into a terminal. Plasma stays installed and untouched, but Aunori doesn't need it.
   - **No Desktop:** just Aunori. You type the same line on the text console; if you use Wi-Fi, connect first with `nmtui`.
2. Log in, open a terminal (Konsole in Plasma), and paste this line:

```bash
git clone https://github.com/fb147/aunori.git ~/aunori && ~/aunori/instalar
```

3. Choose your language (the detected language is pre-selected — press Enter to accept), enter your password when prompted, and answer the prompts (Enter accepts the recommended choice). When finished, reboot: the login screen comes with **Aunori** already selected (without the `niri` module, that session is called **Hyprland**).

During installation, the script detects your hardware, generates the five system locales, and asks which **modules** and **optional programs** you want (Enter accepts the suggested answer: yes for all of them except the AI assistant and LibreOffice):

- **Steam and Epic** are offered as the `juegos` module.
- **Optional programs (`--programas`):**
  - **Zen** (`navegador`): Aunori's optional default browser (`zen-browser-bin`).
  - **KDE apps** (`kde`): Kate, Okular, Gwenview, and Ark.
  - **LibreOffice** (`oficina`, “no” by default): documents, spreadsheets, and presentations (`libreoffice-fresh` plus your chosen language pack).
  - **Tesseract** (`ocr`): screen-capture OCR with language data for your chosen language.
  - **Printers & scanners** (`impresion`): CUPS, SANE, and `sane-airscan`.
  - **Solaar** (`logitech`): offered automatically if a Logitech receiver or device is connected.
- **Useful flags:**
  - `./instalar --simular` previews every step without changing anything.
  - `./instalar --idioma en` skips the language prompt and installs directly in the chosen language (`es`, `en`, `pt`, `it`, `ru`).
  - `./instalar --modulos raiz,arranque` adds system modules later.
  - `./instalar --programas navegador,kde` installs optional program groups without prompting again.
- Everything replaced is backed up first in `~/.local/state/aunori/antes-de-aunori/` and the full log stays in `~/.local/state/aunori/instalar.log`.

The Welcome screen opens automatically on first login. Aunori only acts inside its own session: the fallback session, Plasma, or any other desktop you have keep their own look and services.

---

## Essential shortcuts

All shortcuts come from [`hypr/lua/07-atajos.lua`](hypr/lua/07-atajos.lua) and can be viewed or customized anytime with `Super + F8`.

| Shortcut | Action |
|---|---|
| `Super` (short tap) | All apps |
| `Super + Ctrl + ↑/↓` | Switch environment |
| `Super + Ctrl + ←/→` | Previous or next desktop |
| `Super + Alt + ←/→` | Cycle Home, open groups, and Libre |
| `Super + Alt + ↑/↓` | Browse Sidebar |
| `Super + 0` | Go to Home |
| `Super + Tab` / `Alt + Tab` | Group overview / Window switcher |
| `Super + T` | Control Center |
| `Super + N` | Notification Center |
| `Super + I` | Settings |
| `Super + Space` | Talk to the assistant, if you installed it (hold it, or tap it) |
| `Super + Alt + Space` | Type to the assistant |
| `Super + E` | Edit Home |
| `Super + L` | Lock screen |
| `Super + Ctrl + Z` | Undo last Aunori action |
| `Super + F8` | Full Shortcuts panel |
| `Super + Esc` | Power menu |

---

## Landscapes

Aunori includes five dynamic dark landscapes, each with two accent variants:

| Landscape | Palette and mood |
|---|---|
| **Amber** | Orange and gold over warm graphite |
| **Blossom** | Rose and peach over deep plum |
| **Forest** | Emerald and leaf sprout over deep green |
| **Sea** | Turquoise and foam over abyssal blue |
| **Sky** | Blue and lavender over night slate |

---

## System modules

Hardware- and system-level pieces live in `modulos/`:

| Module | Offered | What it does |
|---|---|---|
| `raiz` *(recommended)* | Always | Installs `aunori-raiz` and its `polkit` rule for passwordless power, lid, login theme, and snapshot actions in the local session |
| `arranque` | Always | Installs Aunori's Plymouth boot theme and SDDM login screen (with LUKS-encrypted root, auto-login straight into Hyprland) |
| `niri` *(recommended)* | Always | The fallback session: a simple, separate desktop with Wi-Fi, files, and “Repair Aunori”, which opens by itself if Aunori fails to open twice in a row (about 56 MB) |
| `juegos` | Always | Installs Steam (enables `multilib` if needed) and Epic Games Launcher (`epic-games-launcher-bin`) |
| `nvidia` | If NVIDIA GPU found | Hardware video acceleration, GLX in Hyprland, and NVIDIA suspend/resume services |
| `hibernacion` | On laptops with real swap | `platform` hibernation mode and suspend → hibernate transition |
| `reposo` | On laptops | Lid, power button, 5% battery protection, USB wake control, and idle timeouts |
| `guardian` | On laptops | Closed-sleeve thermal guardian and sleep journal in `/var/log/aunori/reposo.jsonl` |
| `asistente` | Always, with “no” as the default | The AI assistant, for quick requests and your projects: speech recognition on your computer and the service that listens for `Super + Space` (about 500 MB) |

---

## Updating and uninstalling

```bash
./actualizar                      # git pull, data backup, and ./instalar --actualizar
./desinstalar                     # removes links, services, and modules and restores the prior backup
```

- `desinstalar` keeps your personal data in `~/.config/aunori/` unless you pass `--borrar-datos`.
- Nothing is deleted irreversibly: removed files go to Trash (`gio trash`).
- Installed packages are not auto-removed; their lists live in `paquetes/`.

---

## Developing and modifying Aunori

- **Golden rule:** every state change goes through the Python engine (`motor/bin/aunori <area> <command>`), with validation, logging, and Undo.
- **Tests:**
  - `bash pruebas/todas.sh` runs the full test suite (inside a Hyprland session).
  - `bash pruebas/f17-idiomas/todo.sh` validates all five languages (keys, variables, plurals, QML coverage, and engine behavior).
  - `bash pruebas/portabilidad.sh` fails if any personal data leaks into the repository.
  - `bash pruebas/colores.sh` fails if any hardcoded color appears outside `Tema.qml`.
- **Full specification:** in `docs/` (written in Spanish; start with [`docs/00-LEEME.md`](docs/00-LEEME.md)).

---

## What's next

Aunori is at **0.1**: ready for daily driving, with more ideas on the way.

- **Seasonal themes.** Christmas, New Year, Día de Muertos, Halloween: the desktop dresses up automatically for the day, dismissible with one click until next year.

---

## Support the project

If Aunori is useful to you or inspires your Linux desktop setup, you can support its development or follow the project videos:

- **Ko-fi:** https://ko-fi.com/fb147
- **YouTube:** https://www.youtube.com/@fb147-v

---

## License

Distributed under **GPL-3.0-or-later**. See [`LICENSE`](LICENSE) for the full text.
