# Contributing to thumbcopy

Thanks for helping! Bug reports, new styles, icons and fixes are all welcome.

## Report a bug
[Open an issue](https://github.com/crazy-sp/thumbcopy/issues/new/choose) and paste the output of the self-test:
```
~/.thumbcopy/venv/bin/python ~/.claude/skills/thumbcopy/scripts/doctor.py          # macOS / Linux
& "$HOME\.thumbcopy\venv\Scripts\python.exe" "$HOME\.claude\skills\thumbcopy\scripts\doctor.py"   # Windows
```
Please don't attach other creators' thumbnails. Describe them, or link to them.

## Develop
```
git clone https://github.com/crazy-sp/thumbcopy && cd thumbcopy
python3 thumbcopy/scripts/setup.py                 # once
~/.thumbcopy/venv/bin/python tests/smoke_test.py   # add --people to test the photo + cut-out flow
```
To try your changes in Claude Code, link the folder: `ln -s "$PWD/thumbcopy" ~/.claude/skills/thumbcopy`.

## Rules for changes
- **Free only:** no paid APIs, no keys, no sign-ups. New downloads must be free to use and redistribute; add their licence to `thumbcopy/README.md`.
- **Works on Windows, macOS and Linux:** use `os.path.join`, open text files with `encoding="utf-8"`, and don't call shell tools.
- **Never crash on a bad spec:** warn and keep rendering.
- **New style:** add `thumbcopy/styles/<name>.json` with an `about` line and default `vars`, so it renders with no pictures. Then regenerate the table in `reference/styles.md`, and run doctor and the smoke test.
- Keep `SKILL.md` short. Put details in `reference/`.

Every pull request is tested automatically on Windows, macOS and Linux.

## Release (maintainer)
1. Update `CHANGELOG.md` (`## [x.y.z] - date`).
2. `git tag vx.y.z && git push --tags`. The release workflow builds `thumbcopy.zip` and publishes the release.
