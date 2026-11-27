#!/usr/bin/env python3
"""
Validator and linter for IINA input configuration (.conf) files.

Models IINA's exact parsing and normalization rules from:
  - iina/KeyMapping.swift (parseInputConf)
  - iina/KeyCodeHelper.swift (normalizeMpv, keyMap, isAllowedInConfFile)
  - iina/IINACommand.swift (IINACommand enum)
  - iina/MPVCommand.swift (MPVCommand constants)

Can be executed directly as a CLI tool or imported by unit tests.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
import re
import sys
import unicodedata
from typing import Dict, List, Optional, Tuple


IINA_PREFIX_IN_FILE = "#@iina"

# Canonical modifier order enforced by IINA KeyCodeHelper.modifiersInOrder
MODIFIER_ORDER = ("Ctrl", "Alt", "Shift", "Meta")

# Lowercase -> shifted symbol mapping from IINA KeyCodeHelper.keyMap
LOWER_TO_UPPER_KEY_MAP: Dict[str, str] = {
    **{c: c.upper() for c in "abcdefghijklmnopqrstuvwxyz"},
    "1": "!", "2": "@", "3": "SHARP", "4": "$", "5": "%", "6": "^",
    "7": "&", "8": "*", "9": "(", "0": ")",
    "=": "PLUS", "-": "_", "]": "}", "[": "{", "'": '"', ";": ":",
    "\\": "|", ",": "<", "/": "?", ".": ">", "`": "~",
}
UPPERCASE_MPV_KEY_SET = set(LOWER_TO_UPPER_KEY_MAP.values())

# Special key names recognized by IINA / mpv (beyond single NFKC printable chars)
KNOWN_SPECIAL_KEYS = {
    "SPACE", "IDEOGRAPHIC_SPACE", "SHARP", "PLUS", "ENTER", "ESC", "TAB",
    "BS", "DEL", "INS", "HOME", "END", "PGUP", "PGDWN",
    "LEFT", "RIGHT", "UP", "DOWN",
    "KP0", "KP1", "KP2", "KP3", "KP4", "KP5", "KP6", "KP7", "KP8", "KP9",
    "KP_DEC", "KP_ENTER", "KP_DEL", "KP_INS",
    "F1", "F2", "F3", "F4", "F5", "F6", "F7", "F8", "F9", "F10",
    "F11", "F12", "F13", "F14", "F15", "F16", "F17", "F18", "F19", "F20",
    "PRINT", "POWER", "PLAY", "PAUSE", "PLAYPAUSE", "PLAYONLY", "PAUSEONLY",
    "STOP", "FORWARD", "REWIND", "NEXT", "PREV", "VOLUME_UP", "VOLUME_DOWN",
    "MUTE", "CLOSE_WIN",
    "WHEEL_UP", "WHEEL_DOWN", "WHEEL_LEFT", "WHEEL_RIGHT",
    "MBTN_LEFT", "MBTN_LEFT_DBL", "MBTN_RIGHT", "MBTN_RIGHT_DBL",
    "MBTN_MID", "MBTN_BACK", "MBTN_FORWARD",
}

# Valid IINA commands from iina/IINACommand.swift
IINA_COMMANDS = {
    "toggle-pip", "open-file", "open-url",
    "audio-panel", "video-panel", "sub-panel", "playlist-panel", "chapter-panel",
    "toggle-music-mode", "live-text",
    "toggle-flip", "toggle-mirror",
    "bigger-window", "smaller-window", "fit-to-screen",
    "save-playlist", "show-current-file-in-finder",
    "delete-current-file", "delete-current-file-hard",
    "find-online-subs", "save-downloaded-sub",
}

# Valid mpv commands from iina/MPVCommand.swift
MPV_COMMANDS = {
    "seek", "revert-seek", "sub-seek", "frame-step", "frame-back-step", "stop",
    "set", "del", "add", "multiply", "cycle", "cycle-values", "change-list",
    "playlist-next", "playlist-prev", "playlist-next-playlist", "playlist-prev-playlist",
    "playlist-play-index", "loadfile", "loadlist", "playlist-clear",
    "playlist-remove", "playlist-move", "playlist-shuffle", "playlist-unshuffle",
    "sub-add", "sub-remove", "sub-reload", "sub-step",
    "audio-add", "audio-remove", "audio-reload",
    "video-add", "video-remove", "video-reload", "rescan-external-files",
    "print-text", "expand-text", "expand-path", "normalize-path", "escape-ass",
    "apply-profile", "load-config-file", "write-watch-later-config",
    "delete-watch-later-config", "show-text", "show-progress",
    "overlay-add", "overlay-remove", "osd-overlay",
    "mouse", "keypress", "keydown", "keyup", "keybind",
    "enable-section", "disable-section", "define-section", "load-input-conf",
    "run", "subprocess", "quit", "quit-watch-later",
    "script-message", "script-message-to", "script-binding", "load-script",
    "screenshot", "screenshot-to-file", "screenshot-raw",
    "af", "vf", "vf-command", "af-command",
    "ignore", "drop-buffers", "dump-cache",
    "ab-loop", "ab-loop-dump-cache", "ab-loop-align-cache",
    "begin-vo-dragging", "context-menu", "discnav", "update-clipboard",
}

MPV_CMD_PREFIXES = {
    "no-osd", "osd-auto", "osd-bar", "osd-msg-bar", "raw",
    "repeatable", "expand-properties", "async", "sync",
}

VALID_SEEK_FLAGS = {
    "relative", "absolute", "absolute-percent", "relative-percent",
    "keyframes", "exact",
}


@dataclass(frozen=True)
class KeyBinding:
    """Represents one parsed keybinding line from an IINA input.conf file."""
    line_number: int
    raw_key: str
    normalized_key: str
    raw_action: str
    action_tokens: Tuple[str, ...]
    is_iina_command: bool
    comment: Optional[str]


@dataclass
class ValidationReport:
    """Validation result containing parsed bindings, errors, and warnings."""
    bindings: List[KeyBinding]
    errors: List[str]
    warnings: List[str]

    @property
    def ok(self) -> bool:
        return not self.errors


def is_allowed_single_char(char: str) -> bool:
    """Mirror IINA's KeyCodeHelper.isAllowedInConfFile(_:) Unicode check."""
    if len(char) != 1:
        return False
    cat = unicodedata.category(char)
    # Disallow C* (control/format/surrogate/private/unassigned) and Z* (separators)
    return not (cat.startswith("C") or cat.startswith("Z"))


def normalize_mpv_key(raw_key: str) -> str:
    """
    Mirror IINA's KeyCodeHelper.normalizeMpv(_:) for single keystrokes.

    Examples:
      "Shift+j"              -> "J"
      "Shift+Alt+Meta+LEFT"  -> "Alt+Shift+Meta+LEFT"
      "Shift+-"              -> "_"
      "Shift+="              -> "PLUS"
      "+"                    -> "PLUS"
      "#"                    -> "SHARP"
    """
    if raw_key == "default-bindings":
        return raw_key
    # IINA skips multi-stroke sequences containing more than one '-'
    if raw_key.count("-") > 1:
        return raw_key
    if raw_key == "+":
        return "PLUS"

    parts = raw_key.replace("++", "+PLUS").split("+")
    key = parts[-1]
    if key == "#":
        key = "SHARP"
    elif key == "+":
        key = "PLUS"
    elif len(key) > 1:
        key = key.upper()

    modifiers = set()
    for mod in parts[:-1]:
        mod_lower = mod.lower()
        if mod_lower == "shift":
            if key in LOWER_TO_UPPER_KEY_MAP:
                key = LOWER_TO_UPPER_KEY_MAP[key]
            elif key not in UPPERCASE_MPV_KEY_SET:
                modifiers.add("Shift")
        elif mod_lower == "meta":
            modifiers.add("Meta")
        elif mod_lower == "ctrl":
            modifiers.add("Ctrl")
        elif mod_lower == "alt":
            modifiers.add("Alt")
        else:
            modifiers.add(mod.upper())

    ordered = [m for m in MODIFIER_ORDER if m in modifiers]
    ordered.append(key)
    return "+".join(ordered)


def is_valid_base_key(base_key: str) -> bool:
    """Return True if the non-modifier base key is recognized by IINA/mpv."""
    return base_key in KNOWN_SPECIAL_KEYS or is_allowed_single_char(base_key)


def _split_action_tokens(action: str) -> List[str]:
    """Split an mpv action string matching IINA KeyMapping.rawAction whitespace splitting."""
    return [tok for tok in re.split(r"\s+", action.strip()) if tok]


def validate_conf_text(text: str) -> ValidationReport:
    """Parse and validate the contents of an IINA input.conf file."""
    bindings: List[KeyBinding] = []
    errors: List[str] = []
    warnings: List[str] = []
    seen_keys: Dict[str, KeyBinding] = {}

    for idx, raw_line in enumerate(text.splitlines(), start=1):
        # IINA KeyMapping.parseInputConf checks empty lines using whitespace trim
        if not raw_line.strip():
            continue

        # Leading whitespace before '#' is NOT ignored by IINA's line.hasPrefix("#")
        if raw_line[0].isspace() and raw_line.lstrip().startswith("#"):
            errors.append(
                f"Line {idx}: comment has leading whitespace; IINA requires '#' at column 0."
            )
            continue

        line = raw_line
        is_iina = False
        if line.startswith("#"):
            if line.startswith(IINA_PREFIX_IN_FILE):
                is_iina = True
                line = line[len(IINA_PREFIX_IN_FILE):]
            else:
                continue

        comment: Optional[str] = None
        if "#" in line:
            sharp_idx = line.index("#")
            comment = line[sharp_idx + 1:].strip()
            line = line[:sharp_idx]

        # IINA splits on the first space or tab (omitting leading empty subsequences)
        stripped_leading = line.lstrip(" \t")
        parts = re.split(r"[ \t]+", stripped_leading, maxsplit=1)
        if len(parts) < 2 or not parts[0] or not parts[1].strip():
            errors.append(f"Line {idx}: malformed binding line {raw_line!r}.")
            continue

        raw_key = parts[0].strip()
        raw_action = parts[1].strip()
        norm_key = normalize_mpv_key(raw_key)

        if raw_key != norm_key:
            errors.append(
                f"Line {idx}: key {raw_key!r} is not in IINA canonical form {norm_key!r}."
            )

        base_key = norm_key.split("+")[-1]
        if not is_valid_base_key(base_key):
            errors.append(f"Line {idx}: unrecognized base key {base_key!r} in {raw_key!r}.")

        tokens = tuple(_split_action_tokens(raw_action))
        if not tokens:
            errors.append(f"Line {idx}: missing command for key {raw_key!r}.")
            continue

        # Validate command semantics
        if is_iina:
            if raw_action not in IINA_COMMANDS:
                errors.append(
                    f"Line {idx}: unknown #@iina command {raw_action!r}."
                )
        else:
            cmd_idx = 0
            while cmd_idx < len(tokens) and tokens[cmd_idx] in MPV_CMD_PREFIXES:
                cmd_idx += 1
            if cmd_idx >= len(tokens):
                errors.append(f"Line {idx}: prefix without mpv command in {raw_action!r}.")
            else:
                cmd = tokens[cmd_idx]
                args = tokens[cmd_idx + 1:]
                if cmd not in MPV_COMMANDS:
                    errors.append(f"Line {idx}: unknown mpv command {cmd!r}.")
                else:
                    _validate_mpv_args(idx, cmd, args, errors, warnings)

        if norm_key in seen_keys:
            prev = seen_keys[norm_key]
            errors.append(
                f"Line {idx}: duplicate key {norm_key!r} shadows line {prev.line_number} "
                f"({prev.raw_action!r})."
            )

        kb = KeyBinding(
            line_number=idx,
            raw_key=raw_key,
            normalized_key=norm_key,
            raw_action=raw_action,
            action_tokens=tokens,
            is_iina_command=is_iina,
            comment=comment,
        )
        seen_keys[norm_key] = kb
        bindings.append(kb)

    return ValidationReport(bindings=bindings, errors=errors, warnings=warnings)


def _validate_mpv_args(
    line_num: int,
    cmd: str,
    args: Tuple[str, ...],
    errors: List[str],
    warnings: List[str],
) -> None:
    """Validate arguments for common mpv commands used in input configs."""
    if cmd == "seek":
        if not args:
            errors.append(f"Line {line_num}: 'seek' requires a numeric target.")
            return
        try:
            target = float(args[0])
        except ValueError:
            errors.append(f"Line {line_num}: 'seek' target {args[0]!r} must be numeric.")
            return
        if len(args) >= 2:
            for flag in args[1].split("+"):
                if flag not in VALID_SEEK_FLAGS:
                    errors.append(f"Line {line_num}: invalid seek flag {flag!r}.")
            if "absolute-percent" in args[1] and not (0.0 <= target <= 100.0):
                errors.append(
                    f"Line {line_num}: absolute-percent seek {target} out of 0..100."
                )
    elif cmd == "add":
        if not args:
            errors.append(f"Line {line_num}: 'add' requires a property name.")
        elif len(args) >= 2:
            try:
                float(args[1])
            except ValueError:
                errors.append(f"Line {line_num}: 'add' delta {args[1]!r} must be numeric.")
    elif cmd == "multiply":
        if len(args) < 2:
            errors.append(f"Line {line_num}: 'multiply' requires <property> <factor>.")
        else:
            try:
                # mpv accepts both decimals (0.5) and fractions (1/1.1)
                if "/" in args[1]:
                    num, den = args[1].split("/", 1)
                    factor = float(num) / float(den)
                else:
                    factor = float(args[1])
                if factor <= 0:
                    errors.append(f"Line {line_num}: 'multiply' factor must be > 0.")
            except (ValueError, ZeroDivisionError):
                errors.append(f"Line {line_num}: 'multiply' factor {args[1]!r} must be numeric.")
    elif cmd == "set":
        if len(args) < 2:
            errors.append(f"Line {line_num}: 'set' requires <property> <value>.")
    elif cmd == "cycle":
        if not args:
            errors.append(f"Line {line_num}: 'cycle' requires a property name.")
    elif cmd == "cycle-values":
        if len(args) < 3:
            errors.append(
                f"Line {line_num}: 'cycle-values' requires <property> and at least 2 values."
            )
        elif args[0] == "sub-visibility" and list(args[1:]) in (["yes", "no"], ["no", "yes"]):
            warnings.append(
                f"Line {line_num}: prefer 'cycle sub-visibility' over 'cycle-values' "
                "for IINA menu integration."
            )


def validate_conf_file(path: Path) -> ValidationReport:
    """Read and validate an IINA .conf file from disk."""
    return validate_conf_text(path.read_text(encoding="utf-8"))


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Validate an IINA input.conf preset.")
    parser.add_argument(
        "conf_path",
        nargs="?",
        default="VLCPref.conf",
        help="Path to the .conf file (default: VLCPref.conf)",
    )
    parser.add_argument(
        "--summary",
        action="store_true",
        help="Print binding counts by category after validation.",
    )
    args = parser.parse_args(argv)

    path = Path(args.conf_path)
    if not path.is_file():
        print(f"ERROR: File not found: {path}", file=sys.stderr)
        return 2

    report = validate_conf_file(path)

    for warn in report.warnings:
        print(f"WARNING: {warn}", file=sys.stderr)
    for err in report.errors:
        print(f"ERROR: {err}", file=sys.stderr)

    if args.summary:
        iina_count = sum(1 for b in report.bindings if b.is_iina_command)
        mpv_count = len(report.bindings) - iina_count
        print(
            f"Validated {path}: {len(report.bindings)} bindings "
            f"({iina_count} #@iina, {mpv_count} mpv), "
            f"{len(report.warnings)} warning(s), {len(report.errors)} error(s)."
        )
    elif report.ok:
        print(f"OK: {path} ({len(report.bindings)} valid bindings)")

    return 0 if report.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
