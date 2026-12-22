# FileBox

FileBox is a Windows launcher for six small file and folder tools, by Mike's Modding Workshop.

## Download

Get it from the [Latest release](https://github.com/MichaelGaga/File-Box/releases/tag/latest):

- **FileBox-Setup.exe** installs FileBox with a Start menu shortcut, an optional desktop icon and an uninstaller.
- **FileBox-Portable.exe** is one file that runs from anywhere, USB stick included. Its settings go in a
  `FileBox data` folder next to it.

GitHub builds both on every push to `main`, after the tests and a self-test of the built app pass.

## The tools

| Tool | What it does |
| --- | --- |
| Folder Name Appender | Puts the folder's name, or your own text, at the start of each file name in the folder. |
| Duplicate Finder | Sorts "beats old" against "beats new" by name, or by name or content. |
| Unified Renamer | Cleans up names with rules and a list of text to remove, in a folder and its subfolders. |
| Prepend Subfolders | Puts "! " at the start of each subfolder's name. |
| SEGER | Replaces "seg" with "s" in file names. |
| Subfolder Merger | Moves files out of subfolders, into the root folder or up to a chosen level. |

Every tool has Preview (changes nothing) and **Undo last run**, which puts back what the last run changed.
**Chains** run several tools in a row on one folder, with one undo for the whole chain.

## Build it yourself

Run `Build EXE.bat` (needs Python 3.12). `Start FileBox.bat` runs it from source.
`FileBox.exe --selftest <folder>` runs every tool on sample files and saves a picture of every screen.

## Fonts

FileBox ships with Inter and Barlow Condensed, both under the SIL Open Font License (see `assets/fonts`).
