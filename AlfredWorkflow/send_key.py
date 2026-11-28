#!/usr/bin/env python3
"""
Synthesize a Renoise keystroke combo on macOS using CoreGraphics (CGEvent).

Zero third-party dependencies — uses macOS system frameworks via ctypes.
Usage:
    python3 send_key.py "Command + I" [--delay 0.15] [--no-activate] [--dry-run]
    python3 send_key.py --check-accessibility [--prompt]
"""

import argparse
import ctypes
import os
import subprocess
import sys
import time

# macOS virtual keycodes (HIToolbox/Events.h)
KEYCODES = {
    # Letters (US ANSI layout)
    "a": 0x00, "s": 0x01, "d": 0x02, "f": 0x03, "h": 0x04, "g": 0x05,
    "z": 0x06, "x": 0x07, "c": 0x08, "v": 0x09, "b": 0x0B, "q": 0x0C,
    "w": 0x0D, "e": 0x0E, "r": 0x0F, "y": 0x10, "t": 0x11, "o": 0x1F,
    "u": 0x20, "i": 0x22, "p": 0x23, "l": 0x25, "j": 0x26, "k": 0x28,
    "n": 0x2D, "m": 0x2E,
    # Top-row digits
    "1": 0x12, "2": 0x13, "3": 0x14, "4": 0x15, "6": 0x16, "5": 0x17,
    "9": 0x19, "7": 0x1A, "8": 0x1C, "0": 0x1D,
    # Punctuation / symbols (Renoise XML names)
    "equals": 0x18,
    "minus": 0x1B,
    "rbracket": 0x1E,
    "lbracket": 0x21,
    "apostrophe": 0x27,
    "semicolon": 0x29,
    "backslash": 0x2A,
    "comma": 0x2B,
    "slash": 0x2C,
    "period": 0x2F,
    "grave": 0x32,
    "peakedbracket": 0x0A,  # ISO Section (< / >)
    # Whitespace & editing
    "return": 0x24,
    "enter": 0x24,
    "tab": 0x30,
    "space": 0x31,
    "back": 0x33,
    "backspace": 0x33,
    "escape": 0x35,
    "esc": 0x35,
    "delete": 0x75,
    "helpkey(insert)": 0x72,
    "insert": 0x72,
    # Navigation
    "home": 0x73,
    "prior": 0x74,   # Page Up
    "pageup": 0x74,
    "end": 0x77,
    "next": 0x79,    # Page Down
    "pagedown": 0x79,
    "left": 0x7B,
    "right": 0x7C,
    "down": 0x7D,
    "up": 0x7E,
    # Function keys
    "f1": 0x7A, "f2": 0x78, "f3": 0x63, "f4": 0x76, "f5": 0x60,
    "f6": 0x61, "f7": 0x62, "f8": 0x64, "f9": 0x65, "f10": 0x6D,
    "f11": 0x67, "f12": 0x6F, "f13": 0x69, "f14": 0x6B, "f15": 0x71,
    "f16": 0x6A, "f17": 0x40, "f18": 0x4F, "f19": 0x50, "f20": 0x5A,
    # Numpad
    "numpad0": 0x52, "numpad1": 0x53, "numpad2": 0x54, "numpad3": 0x55,
    "numpad4": 0x56, "numpad5": 0x57, "numpad6": 0x58, "numpad7": 0x59,
    "numpad8": 0x5B, "numpad9": 0x5C,
    "numpaddecimal": 0x41,
    "numpadmultiply": 0x43,
    "numpadplus": 0x45,
    "numpadclear": 0x47,
    "numpaddivide": 0x4B,
    "numpadenter": 0x4C,
    "numpadminus": 0x4E,
    "numpadequals": 0x51,
}

# Standalone modifier-as-trigger keys used by Renoise (sent via flagsChanged)
STANDALONE_MODIFIER_KEYS = {
    "capital": (0x39, 1 << 16),   # Caps Lock
    "rshift": (0x3C, 1 << 17),    # Right Shift
    "ralt": (0x3D, 1 << 19),      # Right Option
    "roption": (0x3D, 1 << 19),
    "rcontrol": (0x3E, 1 << 18),  # Right Control
    "rmeta": (0x36, 1 << 20),     # Right Command
    "rcommand": (0x36, 1 << 20),
}

MODIFIER_FLAGS = {
    "shift": 1 << 17,
    "lshift": 1 << 17,
    "control": 1 << 18,
    "ctrl": 1 << 18,
    "lcontrol": 1 << 18,
    "option": 1 << 19,
    "alt": 1 << 19,
    "lalt": 1 << 19,
    "loption": 1 << 19,
    "command": 1 << 20,
    "cmd": 1 << 20,
    "meta": 1 << 20,
    "lmeta": 1 << 20,
}

FLAG_NUMERIC_PAD = 1 << 21
FLAG_SECONDARY_FN = 1 << 23

FN_KEYS = {
    "f1", "f2", "f3", "f4", "f5", "f6", "f7", "f8", "f9", "f10",
    "f11", "f12", "f13", "f14", "f15", "f16", "f17", "f18", "f19", "f20",
    "home", "end", "prior", "next", "pageup", "pagedown",
    "left", "right", "up", "down", "delete", "helpkey(insert)", "insert",
}


def parse_combo(combo_str):
    """Parse a Renoise combo like 'Shift + Command + F2' into (keycode, flags, is_mod_trigger)."""
    parts = [p.strip() for p in combo_str.split("+") if p.strip()]
    if not parts:
        raise ValueError("Empty key combination.")

    flags = 0
    for mod in parts[:-1]:
        mod_l = mod.lower()
        if mod_l not in MODIFIER_FLAGS:
            raise ValueError(f"Unknown modifier '{mod}' in '{combo_str}'.")
        flags |= MODIFIER_FLAGS[mod_l]

    key_part = parts[-1]
    key_l = key_part.lower()

    if key_l in KEYCODES:
        keycode = KEYCODES[key_l]
        if key_l.startswith("numpad"):
            flags |= FLAG_NUMERIC_PAD
        elif key_l in FN_KEYS:
            flags |= FLAG_SECONDARY_FN
        return keycode, flags, False

    if key_l in STANDALONE_MODIFIER_KEYS:
        keycode, trigger_flag = STANDALONE_MODIFIER_KEYS[key_l]
        return keycode, flags | trigger_flag, True

    raise ValueError(f"Unsupported key '{key_part}' in '{combo_str}'.")


def is_accessibility_trusted(prompt=False):
    try:
        app_services = ctypes.CDLL(
            "/System/Library/Frameworks/ApplicationServices.framework/ApplicationServices"
        )
        if not prompt:
            app_services.AXIsProcessTrusted.restype = ctypes.c_bool
            return bool(app_services.AXIsProcessTrusted())

        cf = ctypes.CDLL(
            "/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation"
        )
        app_services.AXIsProcessTrustedWithOptions.argtypes = [ctypes.c_void_p]
        app_services.AXIsProcessTrustedWithOptions.restype = ctypes.c_bool

        cf.CFDictionaryCreate.argtypes = [
            ctypes.c_void_p,
            ctypes.c_void_p,
            ctypes.c_void_p,
            ctypes.c_long,
            ctypes.c_void_p,
            ctypes.c_void_p,
        ]
        cf.CFDictionaryCreate.restype = ctypes.c_void_p
        cf.CFRelease.argtypes = [ctypes.c_void_p]

        prompt_key = ctypes.c_void_p.in_dll(app_services, "kAXTrustedCheckOptionPrompt")
        cf_true = ctypes.c_void_p.in_dll(cf, "kCFBooleanTrue")

        keys = (ctypes.c_void_p * 1)(prompt_key.value)
        vals = (ctypes.c_void_p * 1)(cf_true.value)
        opts = cf.CFDictionaryCreate(None, keys, vals, 1, None, None)
        try:
            return bool(app_services.AXIsProcessTrustedWithOptions(opts))
        finally:
            if opts:
                cf.CFRelease(opts)
    except (OSError, ValueError):
        return True


def is_renoise_running():
    proc = subprocess.run(["pgrep", "-x", "Renoise"], capture_output=True, text=True)
    return proc.returncode == 0 and bool(proc.stdout.strip())


def activate_renoise():
    subprocess.run(
        ["osascript", "-e", 'tell application "Renoise" to activate'],
        capture_output=True,
        text=True,
    )


def post_keystroke(keycode, flags, is_mod_trigger=False):
    cg = ctypes.CDLL("/System/Library/Frameworks/CoreGraphics.framework/CoreGraphics")
    cf = ctypes.CDLL("/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation")

    cg.CGEventSourceCreate.argtypes = [ctypes.c_int32]
    cg.CGEventSourceCreate.restype = ctypes.c_void_p

    cg.CGEventCreateKeyboardEvent.argtypes = [
        ctypes.c_void_p,
        ctypes.c_uint16,
        ctypes.c_bool,
    ]
    cg.CGEventCreateKeyboardEvent.restype = ctypes.c_void_p

    cg.CGEventSetType.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
    cg.CGEventSetFlags.argtypes = [ctypes.c_void_p, ctypes.c_uint64]
    cg.CGEventPost.argtypes = [ctypes.c_uint32, ctypes.c_void_p]
    cf.CFRelease.argtypes = [ctypes.c_void_p]

    # Private source isolates synthetic flags from physical keys the user may still be releasing.
    # Session tap (1) routes cleanly to the active app window and avoids hardware HID traps.
    kCGEventSourceStatePrivate = -1
    kCGSessionEventTap = 1
    kCGEventFlagsChanged = 12

    source = cg.CGEventSourceCreate(kCGEventSourceStatePrivate)
    try:
        if is_mod_trigger:
            ev_down = cg.CGEventCreateKeyboardEvent(source, keycode, True)
            cg.CGEventSetType(ev_down, kCGEventFlagsChanged)
            cg.CGEventSetFlags(ev_down, flags)
            cg.CGEventPost(kCGSessionEventTap, ev_down)
            cf.CFRelease(ev_down)

            time.sleep(0.025)

            ev_up = cg.CGEventCreateKeyboardEvent(source, keycode, False)
            cg.CGEventSetType(ev_up, kCGEventFlagsChanged)
            cg.CGEventSetFlags(ev_up, 0)
            cg.CGEventPost(kCGSessionEventTap, ev_up)
            cf.CFRelease(ev_up)
        else:
            ev_down = cg.CGEventCreateKeyboardEvent(source, keycode, True)
            cg.CGEventSetFlags(ev_down, flags)
            cg.CGEventPost(kCGSessionEventTap, ev_down)
            cf.CFRelease(ev_down)

            time.sleep(0.02)

            ev_up = cg.CGEventCreateKeyboardEvent(source, keycode, False)
            cg.CGEventSetFlags(ev_up, flags)
            cg.CGEventPost(kCGSessionEventTap, ev_up)
            cf.CFRelease(ev_up)
    finally:
        if source:
            cf.CFRelease(source)


def write_status(path, text):
    if not path:
        return
    try:
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
    except OSError:
        pass


def main():
    parser = argparse.ArgumentParser(description="Send a Renoise keystroke on macOS.")
    parser.add_argument("combo", nargs="?", help='Renoise key combo, e.g. "Shift + Command + R"')
    parser.add_argument(
        "--delay",
        type=float,
        default=0.14,
        help="Delay in seconds before posting the keystroke (default: 0.14)",
    )
    parser.add_argument(
        "--no-activate",
        action="store_true",
        help="Do not check/activate Renoise before sending (used when invoked from inside Renoise)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Parse and validate the key combo without posting OS events",
    )
    parser.add_argument(
        "--check-accessibility",
        action="store_true",
        help="Check macOS Accessibility permission and exit 0 if trusted, 1 otherwise",
    )
    parser.add_argument(
        "--prompt",
        action="store_true",
        help="Trigger the macOS Accessibility prompt if not trusted",
    )
    parser.add_argument(
        "--status-file",
        default="",
        help="Optional path to write OK or ERROR:<message> for caller diagnostics",
    )
    args = parser.parse_args()

    if args.check_accessibility:
        trusted = is_accessibility_trusted(prompt=args.prompt)
        msg = "TRUSTED" if trusted else "NOT_TRUSTED"
        print(msg)
        write_status(args.status_file, msg)
        return 0 if trusted else 1

    if not args.combo:
        parser.error("combo is required unless --check-accessibility is set")

    try:
        keycode, flags, is_mod_trigger = parse_combo(args.combo)
    except ValueError as exc:
        msg = f"Cannot run shortcut: {exc}"
        print(msg)
        write_status(args.status_file, f"ERROR:{msg}")
        return 1

    if args.dry_run:
        msg = (
            f"OK combo={args.combo!r} keycode=0x{keycode:02X} "
            f"flags=0x{flags:X} mod_trigger={is_mod_trigger}"
        )
        print(msg)
        write_status(args.status_file, msg)
        return 0

    if not is_accessibility_trusted(prompt=args.prompt):
        msg = (
            "Accessibility permission required: enable Renoise (or Alfred) in "
            "System Settings → Privacy & Security → Accessibility, then restart Renoise."
        )
        print(msg)
        write_status(args.status_file, f"ERROR:{msg}")
        return 1

    if not args.no_activate:
        if not is_renoise_running():
            msg = "Renoise is not running — launch Renoise or press ⌘↩ to copy the shortcut instead."
            print(msg)
            write_status(args.status_file, f"ERROR:{msg}")
            return 1
        activate_renoise()

    if args.delay > 0:
        time.sleep(args.delay)

    post_keystroke(keycode, flags, is_mod_trigger)
    write_status(args.status_file, f"OK:{args.combo}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
