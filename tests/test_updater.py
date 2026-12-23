from pathlib import Path

from filebox import updater


def release_json(name="FileBox 2.3.0 - built 23-Dec-2026"):
    return {"name": name, "html_url": "https://github.com/MichaelGaga/File-Box/releases/tag/latest",
            "assets": [{"name": "FileBox-Setup.exe", "size": 10, "browser_download_url": "https://github.com/x/FileBox-Setup.exe"},
                       {"name": "FileBox-Portable.exe", "size": 20, "browser_download_url": "https://github.com/x/FileBox-Portable.exe"},
                       {"name": "FileBox-Portable.exe", "size": 1, "browser_download_url": "https://evil.example/x.exe"}]}


def test_versions():
    assert updater.is_newer("2.3.0", "2.2.0")
    assert updater.is_newer("2.10.0", "2.9.1")
    assert not updater.is_newer("2.2.0", "2.2.0")
    assert not updater.is_newer("", "2.2.0")


def test_read_release_picks_the_right_exe():
    rel = updater.read_release(release_json(), portable=False)
    assert rel.version == "2.3.0" and rel.url.endswith("FileBox-Setup.exe") and rel.size == 10
    rel = updater.read_release(release_json(), portable=True)
    assert rel.url == "https://github.com/x/FileBox-Portable.exe" and rel.size == 20
    assert updater.read_release(release_json("no version here")) is None


def test_scripts_wait_then_restart(tmp_path):
    s = updater.portable_script(Path("C:/a/FileBox-Portable.new.exe"), Path("C:/a/FileBox-Portable.exe"))
    assert "move /y" in s and 'start ""' in s
    s = updater.installer_script(Path("C:/t/setup.exe"), Path("C:/Users/m/AppData/Local/Programs/FileBox"), 1234)
    assert "PID eq 1234" in s and "/VERYSILENT" in s and "/CURRENTUSER" in s and "FileBox.exe" in s
