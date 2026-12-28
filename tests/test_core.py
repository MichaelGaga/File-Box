"""Checks every tool on real files in a temporary folder, including undo and chains."""
import threading
from pathlib import Path

import pytest

from filebox import core


def make(root: Path, *files):
    for f in files:
        p = root / f
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(f)


def names(root: Path):
    return sorted(str(p.relative_to(root)).replace("\\", "/") for p in root.rglob("*") if p.is_file())


def test_folder_name_appender_folder_and_custom(tmp_path):
    root = tmp_path / "Drums"
    make(root, "Kick.wav", "Drums Snare.wav", "sub/Hat.wav")
    res = core.process(core.FOLDER_NAME_APPENDER, root, {}, preview=False)
    assert res.summary == "1 renamed"
    assert names(root) == ["Drums Kick.wav", "Drums Snare.wav", "sub/Hat.wav"]
    res = core.process(core.FOLDER_NAME_APPENDER, root, {"prefix_mode": "custom", "custom_text": "Vox"}, preview=False)
    assert res.count == 2
    assert "Vox Drums Kick.wav" in names(root)
    with pytest.raises(ValueError):
        core.process(core.FOLDER_NAME_APPENDER, root, {"prefix_mode": "custom", "custom_text": " "}, preview=True)


def test_seger_numbers_clashes(tmp_path):
    make(tmp_path, "Vocal_seg1.wav", "Vocal_s1.wav", "Other.wav")
    res = core.process(core.SEGER, tmp_path, {}, preview=False)
    assert res.summary == "1 renamed"
    assert names(tmp_path) == ["Other.wav", "Vocal_s1.wav", "Vocal_s1_1.wav"]


def test_prepend_subfolders(tmp_path):
    (tmp_path / "Drum loops").mkdir()
    (tmp_path / "! FX").mkdir()
    make(tmp_path, "file.wav")
    core.process(core.PREPEND_SUBFOLDERS, tmp_path, {}, preview=False)
    assert sorted(p.name for p in tmp_path.iterdir()) == ["! Drum loops", "! FX", "file.wav"]


def test_merger_root_and_levels(tmp_path):
    files = ["Drums/Kicks/808/Kick.wav", "Drums/Kicks/808/Hard/Kick 2.wav", "Drums/Snares/Snare.wav", "FX/Kick.wav", "Top.wav"]
    a, b = tmp_path / "a", tmp_path / "b"
    make(a, *files)
    res = core.process(core.SUBFOLDER_MERGER, a, {"mode": "root"}, preview=False)
    assert res.skips == 1  # second Kick.wav stays put
    assert names(a) == ["FX/Kick.wav", "Kick 2.wav", "Kick.wav", "Snare.wav", "Top.wav"]
    assert not (a / "Drums").exists() and (a / "FX").exists()
    make(b, *files)
    core.process(core.SUBFOLDER_MERGER, b, {"mode": "level", "level": 1}, preview=False)
    assert names(b) == ["Drums/Kick 2.wav", "Drums/Kick.wav", "Drums/Snare.wav", "FX/Kick.wav", "Top.wav"]
    assert not (b / "Drums" / "Kicks").exists()


def test_merger_level_two_keeps_shallow_files(tmp_path):
    make(tmp_path, "Drums/Kicks/808/Kick.wav", "Drums/Snares/Snare.wav")
    res = core.process(core.SUBFOLDER_MERGER, tmp_path, {"mode": "level", "level": 2}, preview=True)
    assert res.count == 1


def test_duplicate_finder_name_and_content(tmp_path):
    make(tmp_path, "beats new/Trap beat.wav", "beats old/Trap beat.wav", "beats old/Loop 7.wav")
    (tmp_path / "beats old" / "copy.wav").write_text("beats new/Trap beat.wav")  # same content, other name
    res = core.process(core.DUPLICATE_FINDER, tmp_path, {"match": "name"}, preview=True)
    assert res.count == 3
    core.process(core.DUPLICATE_FINDER, tmp_path, {"match": "content"}, preview=False)
    got = names(tmp_path)
    assert "beats old/beats to delete/copy.wav" in got
    assert "beats old/beats to delete/Trap beat.wav" in got
    assert "beats new/recovered beats/Loop 7.wav" in got


def test_duplicate_finder_needs_both_folders(tmp_path):
    with pytest.raises(ValueError):
        core.process(core.DUPLICATE_FINDER, tmp_path, {}, preview=True)


def test_unified_renamer_rules(tmp_path):
    make(tmp_path, "Night-Drive_seg1_h264.mp4", "Clip-01.23.45.678-01.24.00.000.mp4",
         "Studio session 1703275200000.wav", "[merged] Hook--take2.wav")
    (tmp_path / "My_Folder").mkdir()
    opt = {"rules": dict(core.DEFAULT_RULES, rename_dirs=True)}
    res = core.process(core.UNIFIED_RENAMER, tmp_path, opt, preview=False)
    assert res.count == 5
    got = sorted(p.name for p in tmp_path.iterdir())
    # "--" and "[", "]", "merged", "seg1", "_h264" are in the default list. Since 2.2.4 no space is left before the file type.
    assert got == ["Clip.mp4", "Hooktake2.wav", "My Folder", "Night Drive.mp4", "Studio session.wav"]


def test_unified_renamer_keeps_a_name_and_the_file_type(tmp_path):
    make(tmp_path, "1703275200000.wav", "seg1.mp4", "Song.take-2")
    core.process(core.UNIFIED_RENAMER, tmp_path, {}, preview=False)
    assert names(tmp_path) == ["Song.take 2", "unnamed.mp4", "unnamed.wav"]


def test_unified_renamer_clash_adds_number(tmp_path):
    make(tmp_path, "a_b.wav", "a b.wav")
    core.process(core.UNIFIED_RENAMER, tmp_path, {}, preview=False)
    assert names(tmp_path) == ["a b (1).wav", "a b.wav"]


def test_preview_changes_nothing(tmp_path):
    make(tmp_path, "x/seg.wav", "y/a.wav")
    before = names(tmp_path)
    for kind in (core.FOLDER_NAME_APPENDER, core.SEGER, core.PREPEND_SUBFOLDERS, core.SUBFOLDER_MERGER, core.UNIFIED_RENAMER):
        core.process(kind, tmp_path, {}, preview=True)
    assert names(tmp_path) == before


def test_undo_puts_everything_back(tmp_path):
    root = tmp_path / "Pack"
    files = ["Drums/Kicks/Kick.wav", "Bass/Sub.wav", "seg.wav"]
    make(root, *files)
    res = core.process(core.SUBFOLDER_MERGER, root, {"mode": "root", "clean": True}, preview=False)
    assert res.removed == 3
    jp = tmp_path / "undo.json"
    core.save_journal(jp, "Subfolder Merger", root, res.journal)
    summary = core.undo(jp)
    assert summary.startswith("2 put back")
    assert names(root) == sorted(files)
    assert not jp.exists()


def test_undo_duplicate_finder_removes_made_folders(tmp_path):
    make(tmp_path, "beats new/a.wav", "beats old/a.wav")
    res = core.process(core.DUPLICATE_FINDER, tmp_path, {}, preview=False)
    jp = tmp_path / "u.json"
    core.save_journal(jp, "x", tmp_path, res.journal)
    core.undo(jp)
    assert names(tmp_path) == ["beats new/a.wav", "beats old/a.wav"]
    assert not (tmp_path / "beats new" / "recovered beats").exists()


def test_chain_runs_in_order_and_undoes(tmp_path):
    make(tmp_path, "A_Drums/Kicks/Kick_seg1_h264.wav", "A_Drums/Snare.wav")
    steps = [{"tool": core.SUBFOLDER_MERGER, "options": {"mode": "level", "level": 1}},
             {"tool": core.UNIFIED_RENAMER, "options": {}},
             {"tool": core.PREPEND_SUBFOLDERS, "options": {}}]
    before = names(tmp_path)
    res = core.run_chain(steps, tmp_path, preview=False)
    assert names(tmp_path) == ["! A_Drums/Kick.wav", "! A_Drums/Snare.wav"]
    jp = tmp_path.parent / "chain.json"
    core.save_journal(jp, "chain", tmp_path, res.journal)
    core.undo(jp)
    assert names(tmp_path) == before


def test_stop_ends_early(tmp_path):
    make(tmp_path, *[f"s/seg{i}.wav" for i in range(30)])
    stop = threading.Event()
    stop.set()
    res = core.process(core.SUBFOLDER_MERGER, tmp_path, {}, preview=False, stop=stop)
    assert res.summary.startswith("Stopped")


def test_seger_custom_text(tmp_path):
    make(tmp_path, "Vocal_take1.wav", "Vocal_take2.wav", "Other.wav", "Vocal_seg1.wav")
    res = core.process(core.SEGER, tmp_path, {"find": "_take", "replace": " T"}, preview=False)
    assert sorted(p.name for p in tmp_path.iterdir()) == ["Other.wav", "Vocal T1.wav", "Vocal T2.wav", "Vocal_seg1.wav"]
    assert res.count == 2


def test_seger_blank_replacement_leaves_clean_names(tmp_path):
    make(tmp_path, "Vocal seg.wav", "seg.wav")
    core.process(core.SEGER, tmp_path, {"find": "seg", "replace": ""}, preview=False)
    assert names(tmp_path) == ["Vocal.wav", "unnamed.wav"]


def test_folder_name_appender_skips_bad_characters(tmp_path):
    make(tmp_path, "Kick.wav")
    res = core.process(core.FOLDER_NAME_APPENDER, tmp_path, {"prefix_mode": "custom", "custom_text": "AC/DC: live"}, preview=False)
    assert res.summary == "1 renamed" and names(tmp_path) == ["ACDC live Kick.wav"]
    with pytest.raises(ValueError):
        core.process(core.FOLDER_NAME_APPENDER, tmp_path, {"prefix_mode": "custom", "custom_text": "//"}, preview=True)


def test_seger_default_still_seg(tmp_path):
    make(tmp_path, "Vocal_seg1.wav")
    core.process(core.SEGER, tmp_path, {"find": "", "replace": "s"}, preview=False)
    assert [p.name for p in tmp_path.iterdir()] == ["Vocal_s1.wav"]


def test_guides_off(tmp_path, monkeypatch):
    monkeypatch.setenv("FILEBOX_DATA_DIR", str(tmp_path))
    from filebox.settings import Settings
    s = Settings()
    assert not s.guide_seen("launcher")
    s.turn_guides_off()
    assert Settings().guide_seen("seger")
