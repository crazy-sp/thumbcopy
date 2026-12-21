# Changelog

## [1.0.2] - 2026-12-21
A fix for JPG cards, plus steadier tests.

- Fix: JPG images with rounded corners, a circle mask or a border no longer turn see-through in dark areas (the blue channel was read as transparency).
- Tests: every job now has a time limit, so a stuck run stops instead of waiting for hours.

## [1.0.1] - 2026-12-13
Security hardening and a Windows fix.

- Design files can no longer run code by default: the `custom` layer needs `"allow_custom_code": true` in your own project, and only runs files inside it.
- Output and photo names are cleaned, so nothing is ever written outside the project folders.
- Downloads accept only web addresses (`https://`, `http://`), and Wikimedia links are checked by their real host name (CodeQL finding).
- Releases publish `SHA256SUMS.txt`, and both installers verify the zip before installing.
- Windows: all script output is UTF-8, so names with accents or emoji reach Claude correctly.
- GitHub Actions pinned to exact versions, with read-only permissions.

## [1.0.0] - 2026-12-13
First public release.

- `/thumbcopy` copies reference thumbnails, scores each copy against its original, and remakes them for your video.
- A design-file (spec) system with 15+ layer types: text, images, people, icons, emoji, devices, maps, charts, drawings, effects.
- 10 built-in styles: three_cards, evidence_board, money_reveal, stick_reveal, map_grid, face_reaction, before_after, versus, big_number, tutorial_device.
- Study and measuring tools: automatic face, card and text detection, exact boxes and colours, font matching across Google Fonts.
- Free photos from Openverse, Wikimedia Commons and NASA, with credits. Automatic person cut-out and face measuring.
- One-line installers for Windows, macOS and Linux, a self-test (`doctor.py`), and automatic tests on all three.
