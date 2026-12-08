# SpaceObservatory

[简体中文](README.md)

SpaceObservatory is a free, ad-free desktop tool for analyzing and cleaning your C drive on Windows x64. It runs offline from a writable folder and starts with standard user privileges.

## Get started

1. Extract the release into a writable folder and double-click `SpaceObservatory.exe`.
2. Pick **English** or **简体中文** in the **Language** menu in the header. Close and reopen the app to apply the selection. The same control is available in **Appearance**.
3. Select **Scan caches** to see each cleanup category, its size, and where the files are stored. Review the selection before proceeding.

The character menu switches skins immediately. The app stores your language, skin, cleanup history, and affinity in the `data` folder next to the executable.

## Features

- **Safe Cleanup** previews known caches before taking action. The default moves selected files to the Recycle Bin. Emptying the bin or deleting files permanently requires additional confirmation. The cleanup report shows both the amount processed and the change in free space.
- **Disk Analysis** ranks top-level directories and lists the 100 largest files. Filter by name, path, extension, or minimum size. The scanner skips directory junctions and paths it cannot read. The deletion feature only accepts eligible personal files belonging to the current user.
- **Folder Migration** copies a supported downloads or messaging folder to a local NTFS destination on D:, verifies it, and links the original path to the new location. The C: backup remains available until you verify your apps can access the files and confirm its removal.
- **Advanced Cleanup** uses Windows tools for hibernation settings and component store cleanup. These actions require administrator privileges and a second confirmation.
- **Appearance** includes themed characters with Simplified Chinese and English dialogue. Each skin has five poses and supports custom artwork.

## Create a skin

In **Appearance**, open **Customize character / Replace artwork**. Pick a template or create a new skin, enter a name and accent color, and select or drop a PNG or GIF onto each state. **Save and switch** copies the files to the `assets\skins` folder beside the EXE and activates the skin.

For manual installation, place the skin folder under `assets\skins` and click **Reload skins**. A UTF-8 `skin.json` needs `name`, `author`, a six-digit hexadecimal `accent`, and a `states` object with `idle`, `scanning`, `surprised`, `happy`, and `warning` entries. Paths are relative to the skin folder and use forward slashes.

| State field | Value |
| --- | --- |
| `image` | Relative path to an SVG, PNG, GIF, APNG, or WebP file |
| `lines` | Array of dialogue strings |
| `lines_en` | Optional English dialogue array. Custom skins fall back to their original dialogue when omitted |
| `blink` | Optional closed-eye image for a static idle pose |

## Develop and build

Run these commands from the project root in Windows PowerShell with 64-bit Python 3.12.

~~~powershell
python -m venv venv
.\venv\Scripts\python.exe -m pip install --require-hashes -r requirements.txt
.\venv\Scripts\python.exe -m pip install -r requirements-build.txt
.\venv\Scripts\python.exe -B scripts\generate_default_skin.py
.\venv\Scripts\python.exe -B -X utf8 -m unittest discover -s tests -t . -v
.\build.bat
~~~

To run from source, use `.\venv\Scripts\python.exe main.py`. The hard-link and junction tests require a Windows filesystem that supports those operations.

`build.bat` builds a single EXE and checks startup in both languages. The default release directory is `outputs\SpaceObservatory`. To build alongside an existing release, run `.\build.bat SpaceObservatory-Bilingual`. Use the fresh EXE and its included `assets\skins` folder for public releases. Keep personal data and imported media in your own installation.

## License

SpaceObservatory is licensed under [GPL-3.0-only](LICENSE). See [third-party notices](THIRD_PARTY_NOTICES.md) for bundled dependencies.

## Support

Sponsorship is voluntary. SpaceObservatory is free for everyone. Afdian offers a ¥5 monthly option and a custom amount. [Support the project on Afdian](https://afdian.com/a/Jane478).
