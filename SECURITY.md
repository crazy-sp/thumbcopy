# Security

thumbcopy runs on your own computer. It has no server, no accounts and no tracking.

## Reporting a problem
Please report security problems **privately**: on this repository, go to **Security → Report a vulnerability**.
Don't open a public issue for it. You'll get an answer within a few days, and a fix in a new release.

## What thumbcopy does to keep you safe
- **No code in designs by default.** A design file (spec) can't run code. The `custom` layer is skipped unless *you*
  turn it on in your own project (`"allow_custom_code": true`), and even then it only runs files inside that project.
- **Files stay where they belong.** Output names and picked photo names are cleaned, so a spec can't write outside
  your project's `out/` and `assets/` folders.
- **Web downloads only.** Downloads must be `https://` or `http://`. Local-file and other address types are refused.
- **Verified installs.** Every release publishes `SHA256SUMS.txt`, and both installers check the zip against it
  before installing anything.
- **Its own sandboxed Python.** Libraries go into `~/.thumbcopy/venv`, never your system Python, and installing
  doesn't need admin rights.
- **Locked-down automation.** GitHub Actions run with read-only permissions and are pinned to exact commit SHAs.

## Verify a download yourself
```
# macOS / Linux
shasum -a 256 thumbcopy.zip        # compare with SHA256SUMS.txt on the release page
# Windows (PowerShell)
Get-FileHash thumbcopy.zip -Algorithm SHA256
```

## Supported versions
Only the latest release gets fixes. Update by running the install line again.
