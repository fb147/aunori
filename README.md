# Aunori

*[Leer en español](README.es.md)* · [YouTube](https://www.youtube.com/@fb147-v) · [Ko-fi](https://ko-fi.com/fb147)

**Aunori** is a Linux desktop built on **Hyprland** (≥ 0.57, Lua config) and **Quickshell**. It organizes your work into dedicated **environments** (studying, working, relaxing, gaming), with translucent glass surfaces, living light, and four landscapes that follow the time of day and weather.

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
- **Four living landscapes.** **Amber**, **Blossom**, **Forest**, and **Sea**. The GPU light background (orbs, silk ribbons, and sun/moon) shifts smoothly with the time of day (dawn, day, sunset, night) and weather, and its active palette drives every desktop color — including GTK, Qt/KDE, kitty, and the cursor. Landscapes can rotate daily or stay fixed.
- **Settings (20 pages).** A normal tiled or floating window with synonym search in all five languages, 15-second countdown undo on critical display/keyboard changes, and inline errors right on the affected row.
- **Edit mode (`Super + E`).** Add, move, resize, or remove widgets, Dock apps, Sidebar items, and landscapes — always undoable.
- **Optional Google integration (with your own OAuth client).** Two-way sync for Calendar (plus read-only iCal) and Tasks, important-mail notifications using metadata only (never reading message bodies), and per-item Drive folders via `rclone`.
- **Power & sleep.** Automatic power arbiter (`Battery Saver`, `Normal`, `Maximum Performance`, and `Gaming`), battery alerts, temporary Keep Awake mode, and real hibernation on supported laptops.
- **Lite mode.** The least work for the graphics card, for any modest PC, without losing Aunori's look: the frosted glass comes pre-drawn, panels open in just a few frames, and the wallpaper is still. It turns on by itself with a low battery, in Battery Saver, and on computers with less than 6 GB of memory or 4 threads or fewer.
- **Games first.** When the hardware allows it, a fullscreen game goes straight to the screen without the desktop compositing it; anything that pops up over it appears instantly and without effects, and Aunori's heavy background work waits until you close the game.
- **Optional encrypted backups** with `restic`, versioned, to an external drive or Google Drive.
- **Nori, the assistant, is optional.** Only if you ask for it: the installer's default answer is no. It does two things. Quick requests about your computer, out loud (`Super + Space`) or in writing (`Super + Alt + Space`): change a setting; open, install, or remove an app (in a terminal, so you see everything); dictate; or be guided step by step to connect Google. And, in an environment with a folder, thinking that project through with you. It isn't for chatting.
  > **Nori doesn't come with its own AI or run one on your computer: it answers with the one you already use (Claude Code, Antigravity with Gemini, or opencode), with your account and over the internet. Your voice becomes text here. That AI gets text, and a picture of your screen only if you ask about something you see. Everyday things, like turning up the volume, work without AI.**

  It turns off or uninstalls completely from Settings. What it hears, keeps, and sends: [PRIVACY.md](PRIVACY.md#the-ai-assistant-optional).
- **First boot & tour.** A 7-step Welcome assistant (starting with the language picker) and a 10-step interactive Tour to get everything ready in two minutes.

---

## Installation

Aunori installs on **CachyOS** without any desktop. You don't need to have used Linux before.

1. **Install CachyOS.** When its installer asks which desktop you want, choose **“No Desktop”**. After restarting you get a black screen with text: type your username and your password (you won't see the password as you type; that's normal).
2. **Connect to the internet.** With a cable there's nothing to do. With Wi-Fi, type `nmtui`, choose “Activate a connection” and your network.
3. **Type these two lines**, pressing Enter after each one:

```bash
git clone https://github.com/fb147/aunori
aunori/instalar
```

4. **Answer five questions**, all of them at the start; Enter accepts what's suggested in each one:
   1. Your language.
   2. Your password, which is needed to install.
   3. What you'll use it for (see below).
   4. Whether to install what's recommended: the login screen, a fallback session, power settings, and whatever fits your computer (printers, NVIDIA card…).
   5. Whether you want Nori, the assistant.

   After that it asks nothing else: you can leave it alone.
5. **Accept the restart.** When it starts, type your password: Aunori opens by itself and welcomes you.

Already have another desktop? Open your terminal and paste the same lines; Aunori doesn't use your desktop or remove it.

### Which programs it comes with

Always, without asking, the everyday ones: files (Dolphin), internet (Zen), PDF (Okular), photos (Gwenview), video and music (Haruna), text (Kate), archives (Ark, including `.7z` and `.rar`), and a terminal (kitty). Each one already opens its own kind of file.

The rest depends on what you use it for. You can choose several (`1 4`) or none:

| | Use | What it installs | Download |
|---|---|---|---|
| 1 | Study | LibreOffice in your language, spell checker, and fonts compatible with Word's | about 180 MB |
| 2 | Office | The same as Study | about 180 MB |
| 3 | Programming | Visual Studio Code, Python, and Git | about 350 MB |
| 4 | Play | Steam and Epic Games, with the video driver for your graphics card | about 250 MB |
| 5 | Photo and video | GIMP, Kdenlive, and OBS Studio | about 260 MB |

You can add them later in **Settings › System › Programs by use**. For any other app, type its name in the launcher (`Super`): if you don't have it, “Install” shows up. And if you open a file no app knows, Aunori tells you what it is and what opens it.

### If you already know Linux

- **Distribution:** CachyOS (tested). **Arch Linux** works too; anything that's only in the AUR needs `paru`.
- **Base:** Hyprland ≥ 0.57 (Lua configuration) and Quickshell; the installer checks the versions.
- **Never as `root`:** the installer uses `sudo` only for system steps and says beforehand which files it touches.
- `aunori/instalar --simular` shows every step without changing anything.
- `--idioma en`, `--usos estudiar,jugar` (or `ninguno`), `--programas ocr,impresion` and `--modulos raiz,arranque` answer without prompting.
- Everything replaced is backed up first in `~/.local/state/aunori/antes-de-aunori/`, and the full log stays in `~/.local/state/aunori/instalar.log`.
- Aunori only acts inside its own session: the fallback session, or any other desktop you have, keep their own look and services.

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

Aunori includes four dynamic dark landscapes, each with two accent variants:

| Landscape | Palette and mood |
|---|---|
| **Amber** | Orange and gold over warm graphite |
| **Blossom** | Rose and peach over deep plum |
| **Forest** | Emerald and leaf sprout over deep green |
| **Sea** | Turquoise and foam over abyssal blue |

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
