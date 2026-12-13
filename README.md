<div align="center">

# thumbcopy

**A free Claude skill that makes YouTube thumbnails exactly how you want them: copy any style you like, then make it for your own video.**

[![test](https://github.com/crazy-sp/thumbcopy/actions/workflows/ci.yml/badge.svg)](https://github.com/crazy-sp/thumbcopy/actions/workflows/ci.yml)
[![release](https://img.shields.io/github/v/release/crazy-sp/thumbcopy?label=download)](https://github.com/crazy-sp/thumbcopy/releases/latest)
[![license: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
![Windows | macOS | Linux](https://img.shields.io/badge/works%20on-Windows%20%7C%20macOS%20%7C%20Linux-blue)

**[Website](https://crazy-sp.github.io/thumbcopy/) · [Install](#install) · [Download .zip](https://github.com/crazy-sp/thumbcopy/releases/latest/download/thumbcopy.zip) · [Gallery](#gallery) · [Help](#troubleshooting)**

<img src="docs/gallery/banner.jpg" alt="Six thumbnails made with thumbcopy" width="820">

</div>

---

Show Claude a few thumbnails you like. thumbcopy measures every one of them: the layout, fonts, colours, faces,
cards and effects. It rebuilds each one as an editable design and checks the copy against the original with a
score. Then it makes the same style **for your video**, with your words and your pictures.

- **100% free:** no Photoshop, no Canva Pro, no paid AI image credits, no sign-ups. It runs on your computer.
- **Exact:** it measures text boxes and colours to the pixel, and matches fonts from all of Google Fonts.
- **Just talk to it:** "make the title yellow", "swap the photo for a rocket", "mix the first and third one".
- **Safe to publish:** free public-domain photos with credits, faces covered by default, no made-up numbers.

```text
/thumbcopy copy the thumbnails in ~/Desktop/refs for my video "Top 5 faceless niches"
/thumbcopy make a thumbnail for "I built a game with Claude", big-number style
/thumbcopy make the title bigger and swap the left photo for a rocket
```

## Contents
- [Gallery](#gallery)
- [What you need](#what-you-need)
- [Install](#install) ([Windows](#windows) · [macOS](#macos) · [Linux](#linux) · [Manual / zip](#manual-install-zip))
- [How to use it](#how-to-use-it)
- [What it can draw](#what-it-can-draw)
- [Update / uninstall](#update)
- [Troubleshooting](#troubleshooting)
- [FAQ](#faq)
- [Privacy](#privacy)
- [Contributing](#contributing) · [License](#license)

## Gallery
All made by thumbcopy for one test video, "Top 5 niches for faceless channels" (photos: [credits](docs/gallery/CREDITS.md)).

| | |
|---|---|
| ![three cards](docs/gallery/three_cards.jpg) **three_cards** | ![evidence board](docs/gallery/evidence_board.jpg) **evidence_board** |
| ![money reveal](docs/gallery/money_reveal.jpg) **money_reveal** | ![stick reveal](docs/gallery/stick_reveal.jpg) **stick_reveal** |
| ![map grid](docs/gallery/map_grid.jpg) **map_grid** | ![face reaction](docs/gallery/face_reaction.jpg) **face_reaction** |

## What you need
| | |
|---|---|
| **Claude Code** | Anthropic's coding agent: in the terminal, the Claude desktop app, VS Code or JetBrains. It comes with Claude plans that include Claude Code: see [claude.com/claude-code](https://claude.com/claude-code). |
| **Python 3.9 or newer** | Free. The Windows installer can install it for you. 3.12 is the most tested. |
| **Internet, once** | Setup downloads about 150 MB (Python libraries, free fonts, a face-finding model, a world map). After that, only new fonts and photos are downloaded, when you ask for them. |
| **Disk** | About 600 MB, in `~/.thumbcopy` (about 800 MB with background removal for people photos). |

Tested automatically on every change: Windows, macOS and Linux × Python 3.10, 3.12 and 3.13 ([test runs](https://github.com/crazy-sp/thumbcopy/actions/workflows/ci.yml)).

## Install
Each installer does four things:
1. downloads the latest release;
2. puts the skill in Claude's skills folder (`~/.claude/skills/thumbcopy`);
3. sets up its own private Python environment in `~/.thumbcopy`, which doesn't touch your system Python;
4. runs a self-test.

It takes about 2 minutes. Running it again updates the skill.

### Windows
Open **PowerShell** (Start menu → type "PowerShell" → Enter), paste this and press Enter:
```powershell
irm https://raw.githubusercontent.com/crazy-sp/thumbcopy/main/install.ps1 | iex
```
No Python? It offers to install it with `winget`. If it can't, install Python from
[python.org](https://www.python.org/downloads/) and tick **"Add python.exe to PATH"**. Then open a **new**
PowerShell window and run the line again.

### macOS
Open **Terminal** (Spotlight: ⌘ + Space → "Terminal"), paste this and press Enter:
```bash
curl -fsSL https://raw.githubusercontent.com/crazy-sp/thumbcopy/main/install.sh | bash
```
No Python 3? Install it from [python.org](https://www.python.org/downloads/) (or `brew install python`) and run the line again.

### Linux
```bash
curl -fsSL https://raw.githubusercontent.com/crazy-sp/thumbcopy/main/install.sh | bash
```
On Ubuntu/Debian, if setup says it can't create the Python environment: `sudo apt install python3-venv python3-pip`, then run the line again.

**Only for one project?** Add `--project` (macOS/Linux: `... | bash -s -- --project`; Windows: download
`install.ps1` and run `powershell -ExecutionPolicy Bypass -File install.ps1 -Project`). It installs into
`./.claude/skills` in the current folder.

### Manual install (zip)
1. Download **`thumbcopy.zip`** from the [latest release](https://github.com/crazy-sp/thumbcopy/releases/latest) and unzip it.
2. Move the `thumbcopy` folder into your skills folder:
   - Windows: `C:\Users\<you>\.claude\skills\thumbcopy`
   - macOS / Linux: `~/.claude/skills/thumbcopy`
3. Run setup once:
   - Windows: `py -3 "%USERPROFILE%\.claude\skills\thumbcopy\scripts\setup.py"`
   - macOS / Linux: `python3 ~/.claude/skills/thumbcopy/scripts/setup.py`

   (If you skip this, Claude runs it the first time you use `/thumbcopy`.)

Or with git: `git clone https://github.com/crazy-sp/thumbcopy` and copy (or link) its `thumbcopy` folder into the skills folder.

**Check it worked:** the installer ends with `all good`. Then open Claude Code and type `/thumbcopy`: it should be in the list.

## How to use it
Open Claude Code in the folder of the video you're working on, then type `/thumbcopy` and say what you want.

**1. Copy thumbnails you like, for your video**
```text
/thumbcopy copy the thumbnails in ~/Desktop/refs for my video "How I edit 10x faster"
```
Claude studies each reference and rebuilds it as a design file. It improves the copy until it scores 85+ out
of 100 against the original, then makes your version with your title. You get every thumbnail plus a
phone-size preview, in `thumbs/out/` next to your video.

**2. No references: describe it**
```text
/thumbcopy a big-number thumbnail for "7 free AI tools", dark blue, with a shocked emoji
```
It picks from 10 built-in styles (below) and fills in your words and free photos.

**3. Change anything**
```text
/thumbcopy make the title bigger and yellow
/thumbcopy use my photo me.jpg instead of the stock person, don't cover my face
/thumbcopy put the map from the second one into the first one
```
Every change is saved as a new version, so the versions you liked are never lost.

**Tips**
- Your own pictures (screenshots, renders, photos) look best: put them in a folder and say "use the images in ./shots".
- Your own face: give it 5–10 phone photos in the poses the references use, and say "it's me, don't cover the face".
- Another brand than Claude: "brand is Blender, colour #ea7600, logo logo.png".

## What it can draw
- **Text:** any Google Font (1,800+ families, downloaded when needed). Paid fonts (Impact, Gotham…) get a free look-alike. Multi-colour words, auto-fit, outlines, 3D, gradients, glow, pills, hand-made bouncy titles.
- **Pictures:** cards, rounded or circle shapes, borders, old-paper and polaroid frames, 3D tilt, filters (sepia, duotone, tint…), background removal.
- **People:** free photos or yours, cut out automatically. Faces are found automatically and covered by a glossy app icon unless you say otherwise.
- **Graphics:** arrows (curved, hand-drawn), circles, comic bursts, sun rays, 30+ icons, colour emoji, phones, laptops, monitors, browser windows, charts, world maps (any country, labels, coloured regions), stick figures, money bags and piles of cash.

**10 built-in styles:**

| Style | Good for |
|---|---|
| `three_cards` | listicles: three tall photo cards with labels |
| `evidence_board` | history, true crime: map, aged photos, red string |
| `money_reveal` | making money, tools: app icons → a big reveal, cash |
| `stick_reveal` | animation and faceless channels: stick figure, bags of money, stat cards |
| `map_grid` | geography, travel: a map with 3 photo cards |
| `face_reaction` | a person reacting to a glowing result card |
| `before_after` | transformations: dull before → vivid after |
| `versus` | X vs Y with a VS burst |
| `big_number` | "7 tools…": a giant 3D number and stacked items |
| `tutorial_device` | tutorials: your result on a laptop screen |

The full design format is in [`thumbcopy/reference/spec-format.md`](thumbcopy/reference/spec-format.md), if you want to edit designs by hand.

## Update
Run the same install line again. Your old copy is kept in `~/.thumbcopy/backups/`, and your projects aren't touched.

## Uninstall
Delete these two folders:
- Windows: `%USERPROFILE%\.claude\skills\thumbcopy` and `%USERPROFILE%\.thumbcopy`
- macOS / Linux: `~/.claude/skills/thumbcopy` and `~/.thumbcopy`

## Troubleshooting
First, run the self-test. It checks everything and says how to fix what's wrong:
- Windows: `& "$HOME\.thumbcopy\venv\Scripts\python.exe" "$HOME\.claude\skills\thumbcopy\scripts\doctor.py"`
- macOS / Linux: `~/.thumbcopy/venv/bin/python ~/.claude/skills/thumbcopy/scripts/doctor.py`

| Problem | Fix |
|---|---|
| `/thumbcopy` isn't in Claude Code's list | Restart Claude Code. Check the folder is exactly `~/.claude/skills/thumbcopy/SKILL.md` (not `thumbcopy/thumbcopy/SKILL.md` after unzipping). |
| Windows: "python is not recognized" or the Microsoft Store opens | Install Python from python.org with "Add python.exe to PATH" ticked, then open a **new** PowerShell window. |
| Windows: "running scripts is disabled" | Use the `irm … \| iex` line, or `powershell -ExecutionPolicy Bypass -File install.ps1`. |
| Linux: "could not create the Python environment" | `sudo apt install python3-venv python3-pip`, then install again. |
| macOS: SSL / certificate errors | Run "Install Certificates.command" in the Python folder in Applications, then install again. |
| `background removal: WARN` | Only needed to cut people out of photos; everything else works. Fix: the command the self-test prints, or install Python 3.12 and run setup again. |
| A font looks wrong or warns "using Inter" | Tell Claude the exact Google Fonts name, or ask it to find a free look-alike. |
| A striped box that says "missing" | A picture file wasn't found: tell Claude where the picture is. |
| Behind a company proxy or firewall | Setup needs `github.com`, `raw.githubusercontent.com` and `pypi.org`. |
| Anything else | [Open an issue](https://github.com/crazy-sp/thumbcopy/issues/new/choose) with the self-test output. |

## FAQ
**Is it really free?** Yes. The skill is MIT-licensed. Everything it uses is free and open: Pillow, OpenCV, rembg, Google
Fonts, Noto Emoji, Natural Earth maps, and public-domain photos. You only need your Claude plan.

**Does it work in Claude.ai (the website or chat app)?** Claude Code is what it's built and tested for. You can
upload `thumbcopy.zip` under Settings → Capabilities → Skills, but that only works if your code execution
environment can download from the internet (fonts, Python libraries). It isn't tested automatically there.

**Can I copy any creator's thumbnail?** It copies the **design** (layout, fonts, colours, effects), which is how
designers learn. It doesn't paste other creators' photos, characters or logos into yours: it rebuilds them with
free photos and drawings. If the references are your own old thumbnails, tell it, and it reuses their pictures.

**Why is the face covered?** A stranger's face selling your video is misleading, so stock photos get the icon
over the face. Your own face is shown when you say it's you.

**Will it make up view counts or earnings?** No. Numbers on a thumbnail have to be true. Copies of a reference
keep its numbers only for comparison, and your version replaces them.

**Is it affiliated with Anthropic?** No. It's an independent, free community skill. The default brand icon is a
generic drawn starburst in an orange colour, used as a "made with Claude" reference. Change it with any brand
name, colour or logo.

## Privacy
No accounts, no tracking, no analytics. Your references, pictures and thumbnails stay on your computer.
The skill only connects to the internet to download:
- free fonts (from Google Fonts on GitHub);
- emoji images (Noto);
- the face model (OpenCV);
- map data (Natural Earth);
- Python libraries (PyPI);
- free photos, when you ask for them (Openverse, Wikimedia Commons, NASA). Only your search words are sent.

## Feedback & help
Every message is read:
- 🐞 **Bug:** [report it](https://github.com/crazy-sp/thumbcopy/issues/new?template=bug_report.yml) (paste the self-test output).
- 💡 **Idea or new style:** [suggest it](https://github.com/crazy-sp/thumbcopy/issues/new?template=feature_request.yml).
- 💬 **Feedback:** [tell us](https://github.com/crazy-sp/thumbcopy/issues/new?template=feedback.yml) what worked and what didn't.
- 🙋 **Question:** ask in [Discussions](https://github.com/crazy-sp/thumbcopy/discussions/categories/q-a).
- 🖼️ **Made something?** Share it in [Show and tell](https://github.com/crazy-sp/thumbcopy/discussions/categories/show-and-tell).
- ▶️ **YouTube:** tutorials at [@CreatorPromptAI](https://www.youtube.com/@CreatorPromptAI).

If thumbcopy helped you, a ⭐ on GitHub really helps.

## Contributing
Bug reports, new styles and fixes are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md). Run the tests with
`~/.thumbcopy/venv/bin/python tests/smoke_test.py`.

## License
MIT: see [LICENSE](LICENSE). Fonts, emoji, models, maps and photos keep their own free licences (listed in
[`thumbcopy/README.md`](thumbcopy/README.md#licences)).
