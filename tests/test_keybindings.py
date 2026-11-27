"""Unit tests for VLCPref.conf, validate_conf.py, and README.md consistency."""

from contextlib import redirect_stderr, redirect_stdout
import io
from pathlib import Path
import subprocess
import sys
import unittest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import validate_conf as vc  # noqa: E402


CONF_PATH = REPO_ROOT / "VLCPref.conf"
README_PATH = REPO_ROOT / "README.md"


class TestKeyNormalizationAndParser(unittest.TestCase):
    """Unit tests for the IINA key normalizer and .conf parser."""

    def test_normalize_mpv_key_rules(self):
        self.assertEqual(vc.normalize_mpv_key("Shift+j"), "J")
        self.assertEqual(vc.normalize_mpv_key("Shift+J"), "J")
        self.assertEqual(vc.normalize_mpv_key("Shift+Alt+Meta+LEFT"), "Alt+Shift+Meta+LEFT")
        self.assertEqual(vc.normalize_mpv_key("Meta+Alt+x"), "Alt+Meta+x")
        self.assertEqual(vc.normalize_mpv_key("esc"), "ESC")
        self.assertEqual(vc.normalize_mpv_key("Shift+-"), "_")
        self.assertEqual(vc.normalize_mpv_key("Shift+="), "PLUS")
        self.assertEqual(vc.normalize_mpv_key("+"), "PLUS")
        self.assertEqual(vc.normalize_mpv_key("#"), "SHARP")
        self.assertEqual(vc.normalize_mpv_key("Meta+-"), "Meta+-")
        self.assertEqual(vc.normalize_mpv_key("Meta+="), "Meta+=")

    def test_rejects_duplicate_normalized_keys(self):
        sample = "J add sub-delay 0.1\nShift+j add sub-delay -0.1\n"
        report = vc.validate_conf_text(sample)
        self.assertFalse(report.ok)
        self.assertTrue(any("duplicate key 'J'" in err for err in report.errors))

    def test_rejects_unknown_iina_command(self):
        sample = "#@iina Ctrl+p nonexistent-iina-cmd\n"
        report = vc.validate_conf_text(sample)
        self.assertFalse(report.ok)
        self.assertTrue(any("unknown #@iina command" in err for err in report.errors))

    def test_rejects_indented_comment(self):
        sample = "  # indented comment\nSPACE cycle pause\n"
        report = vc.validate_conf_text(sample)
        self.assertFalse(report.ok)
        self.assertTrue(any("leading whitespace" in err for err in report.errors))

    def test_warns_on_verbose_sub_visibility(self):
        sample = "c cycle-values sub-visibility yes no\n"
        report = vc.validate_conf_text(sample)
        self.assertTrue(report.ok)
        self.assertEqual(len(report.warnings), 1)


    def test_accepts_fraction_multiply_factor(self):
        sample = "Alt+Meta+[ multiply speed 1/1.1\n"
        report = vc.validate_conf_text(sample)
        self.assertTrue(report.ok, report.errors)

    def test_cli_exit_codes(self):
        buf = io.StringIO()
        with redirect_stdout(buf), redirect_stderr(buf):
            res_ok = vc.main([str(CONF_PATH)])
            res_missing = vc.main([str(REPO_ROOT / "does-not-exist.conf")])
        self.assertEqual(res_ok, 0)
        self.assertEqual(res_missing, 2)


class TestVLCPrefConfig(unittest.TestCase):
    """Validation and functional symmetry tests for VLCPref.conf."""

    @classmethod
    def setUpClass(cls):
        cls.report = vc.validate_conf_file(CONF_PATH)
        cls.by_key = {b.normalized_key: b for b in cls.report.bindings}

    def test_conf_has_zero_errors_and_zero_warnings(self):
        self.assertTrue(self.report.ok, f"Validation errors: {self.report.errors}")
        self.assertEqual(self.report.warnings, [], f"Unexpected warnings: {self.report.warnings}")
        self.assertEqual(len(self.report.bindings), 91)

    def test_iina_commands_present(self):
        expected = {
            "Ctrl+p": "toggle-pip",
            "r": "show-current-file-in-finder",
            "i": "toggle-music-mode",
            "BS": "delete-current-file",
        }
        for key, cmd in expected.items():
            binding = self.by_key.get(key)
            self.assertIsNotNone(binding, f"Missing IINA binding for {key}")
            self.assertTrue(binding.is_iina_command)
            self.assertEqual(binding.raw_action, cmd)

    def test_playback_controls(self):
        self.assertEqual(self.by_key["SPACE"].raw_action, "cycle pause")
        self.assertEqual(self.by_key["k"].raw_action, "cycle pause")
        self.assertEqual(self.by_key["f"].raw_action, "cycle fullscreen")
        self.assertEqual(self.by_key["ESC"].raw_action, "set fullscreen no")
        self.assertEqual(self.by_key["s"].raw_action, "stop")

    def test_seeking_symmetry_and_percent_keys(self):
        seek_pairs = [
            ("LEFT", "RIGHT", 5),
            ("j", "l", 10),
            ("Shift+LEFT", "Shift+RIGHT", 3),
            ("Alt+LEFT", "Alt+RIGHT", 10),
            ("Ctrl+LEFT", "Ctrl+RIGHT", 60),
            ("Ctrl+Alt+LEFT", "Ctrl+Alt+RIGHT", 300),
            ("Alt+Meta+LEFT", "Alt+Meta+RIGHT", 10),
            ("Shift+Meta+LEFT", "Shift+Meta+RIGHT", 60),
            ("Alt+Shift+Meta+LEFT", "Alt+Shift+Meta+RIGHT", 300),
            ("REWIND", "FORWARD", 60),
        ]
        for back_key, fwd_key, secs in seek_pairs:
            self.assertEqual(self.by_key[back_key].raw_action, f"seek -{secs}")
            self.assertEqual(self.by_key[fwd_key].raw_action, f"seek {secs}")

        for digit in range(10):
            self.assertEqual(
                self.by_key[str(digit)].raw_action,
                f"seek {digit * 10} absolute-percent",
            )

    def test_volume_and_mute(self):
        self.assertEqual(self.by_key["UP"].raw_action, "add volume 5")
        self.assertEqual(self.by_key["DOWN"].raw_action, "add volume -5")
        self.assertEqual(self.by_key["VOLUME_UP"].raw_action, "add volume 2")
        self.assertEqual(self.by_key["VOLUME_DOWN"].raw_action, "add volume -2")
        for key in ("m", "MUTE", "Alt+Meta+DOWN"):
            self.assertEqual(self.by_key[key].raw_action, "cycle mute")

    def test_playlist_chapters_and_frames(self):
        for nxt, prv in (("n", "p"), ("Meta+RIGHT", "Meta+LEFT"), ("NEXT", "PREV")):
            self.assertEqual(self.by_key[nxt].raw_action, "playlist-next")
            self.assertEqual(self.by_key[prv].raw_action, "playlist-prev")
        self.assertEqual(self.by_key["Meta+z"].raw_action, "playlist-shuffle")
        self.assertEqual(self.by_key["Ctrl+d"].raw_action, "add chapter 1")
        self.assertEqual(self.by_key["Ctrl+u"].raw_action, "add chapter -1")
        self.assertEqual(self.by_key[","].raw_action, "frame-back-step")
        self.assertEqual(self.by_key["."].raw_action, "frame-step")
        self.assertEqual(self.by_key["e"].raw_action, "frame-step")

    def test_speed_controls(self):
        self.assertEqual(self.by_key["["].raw_action, "add speed -0.1")
        self.assertEqual(self.by_key["]"].raw_action, "add speed 0.1")
        self.assertEqual(self.by_key["<"].raw_action, "add speed -0.25")
        self.assertEqual(self.by_key[">"].raw_action, "add speed 0.25")
        self.assertEqual(self.by_key["="].raw_action, "set speed 1.0")
        self.assertEqual(self.by_key["Meta+="].raw_action, "multiply speed 1.5")
        self.assertEqual(self.by_key["Meta+-"].raw_action, "multiply speed 0.5")

    def test_subtitles_audio_and_loops(self):
        self.assertEqual(self.by_key["v"].raw_action, "cycle sub")
        self.assertEqual(self.by_key["b"].raw_action, "cycle audio")
        self.assertEqual(self.by_key["c"].raw_action, "cycle sub-visibility")
        self.assertEqual(self.by_key["S"].raw_action, "cycle sub-visibility")
        self.assertEqual(self.by_key["J"].raw_action, "add sub-delay 0.1")
        self.assertEqual(self.by_key["H"].raw_action, "add sub-delay -0.1")
        self.assertEqual(self.by_key["G"].raw_action, "add audio-delay 0.1")
        self.assertEqual(self.by_key["F"].raw_action, "add audio-delay -0.1")
        self.assertEqual(self.by_key["d"].raw_action, "cycle deinterlace")
        self.assertEqual(self.by_key["Meta+L"].raw_action, "ab-loop")
        self.assertEqual(self.by_key["Meta+l"].raw_action, 'cycle-values loop "inf" "no"')

    def test_video_window_and_media_keys(self):
        self.assertEqual(self.by_key["Meta+0"].raw_action, "set window-scale 0.5")
        self.assertEqual(self.by_key["Meta+1"].raw_action, "set window-scale 1")
        self.assertEqual(self.by_key["Meta+2"].raw_action, "set window-scale 2")

        fwd_scales = self.by_key["z"].action_tokens[2:]
        rev_scales = self.by_key["Z"].action_tokens[2:]
        self.assertEqual(fwd_scales, ("0.25", "0.5", "1", "2"))
        self.assertEqual(rev_scales, tuple(reversed(fwd_scales)))

        self.assertEqual(self.by_key["Alt+Meta+s"].raw_action, "screenshot")
        self.assertEqual(self.by_key["POWER"].raw_action, "quit")
        self.assertEqual(self.by_key["CLOSE_WIN"].raw_action, "quit")
        self.assertEqual(self.by_key["PLAYONLY"].raw_action, "set pause no")
        self.assertEqual(self.by_key["PAUSEONLY"].raw_action, "set pause yes")
        self.assertEqual(self.by_key["STOP"].raw_action, "stop")


class TestReadmeSync(unittest.TestCase):
    """Ensure README.md accurately matches VLCPref.conf and repo tooling."""

    @classmethod
    def setUpClass(cls):
        cls.readme = README_PATH.read_text(encoding="utf-8")

    def test_readme_references_correct_config_filename(self):
        self.assertIn("VLCPref.conf", self.readme)
        self.assertNotIn("The main configuration file is:\n\n```text\ninput.conf", self.readme)

    def test_readme_documents_iina_and_loop_shortcuts_accurately(self):
        for expected_snippet in (
            "toggle-pip",
            "Ctrl + P",
            "Reveal current file in Finder",
            "Toggle Music Mode",
            "Move current file to Trash",
            "Shift + ⌘ + L",
            "⌘ + L",
            "Next chapter",
            "Previous chapter",
            "Play Only",
            "Pause Only",
            "./install.sh",
            "validate_conf.py",
        ):
            # Case-insensitive check for descriptions, exact for key labels
            if expected_snippet == "toggle-pip":
                self.assertIn("Picture-in-Picture", self.readme)
            else:
                self.assertIn(expected_snippet, self.readme)

        self.assertNotIn("Add chapter +1", self.readme)
        self.assertNotIn("Add chapter -1", self.readme)



class TestInstallerScript(unittest.TestCase):
    """Smoke tests for install.sh dry-run and help output."""

    def test_install_dry_run(self):
        proc = subprocess.run(
            ["bash", str(REPO_ROOT / "install.sh"), "--dry-run", "--activate"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("[dry-run]", proc.stdout)
        self.assertIn("VLCPref.conf", proc.stdout)


if __name__ == "__main__":
    unittest.main()
