import json
import os
import subprocess
import sys
import xml.etree.ElementTree as ET

BUNDLE_ID = os.environ.get("alfred_workflow_bundleid", "com.trueschool.renoisekeys")
CONFIG_VAR = "keybindings_xml"


def get_fallback_config_path():
    data_dir = os.environ.get("alfred_workflow_data")
    if not data_dir:
        data_dir = os.path.expanduser(
            f"~/Library/Application Support/Alfred/Workflow Data/{BUNDLE_ID}"
        )
    return os.path.join(data_dir, "config.json")


def choose_xml_file():
    """Open a native macOS file picker so the user can choose any KeyBindings.xml."""
    applescript = (
        'activate\n'
        'set chosenFile to choose file '
        'with prompt "Select your Renoise KeyBindings.xml file:" '
        'of type {"public.xml", "xml"}\n'
        'return POSIX path of chosenFile'
    )
    proc = subprocess.run(
        ["osascript", "-e", applescript],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        # User pressed Cancel (error -128) or dialog aborted
        return None
    return proc.stdout.strip()


def validate_renoise_xml(xml_path):
    """Validate that xml_path is a Renoise KeyBindings XML and return (categories, shortcuts)."""
    tree = ET.parse(xml_path)
    root = tree.getroot()

    categories = root.findall(".//Category")
    if not categories:
        raise ValueError("No Renoise <Category> entries found in this XML file.")

    shortcut_count = 0
    for cat in categories:
        for kb in cat.findall(".//KeyBinding"):
            key_el = kb.find("Key")
            if key_el is not None and key_el.text and key_el.text.strip():
                shortcut_count += 1

    if shortcut_count == 0:
        raise ValueError("No bound shortcuts (<Key>) found in this XML file.")

    return len(categories), shortcut_count


def save_configuration(xml_path):
    """Save chosen path to Alfred's workflow configuration and fallback JSON."""
    escaped_path = xml_path.replace("\\", "\\\\").replace('"', '\\"')
    escaped_bundle = BUNDLE_ID.replace("\\", "\\\\").replace('"', '\\"')
    applescript = (
        'tell application id "com.runningwithcrayons.Alfred" '
        f'to set configuration "{CONFIG_VAR}" to value "{escaped_path}" '
        f'in workflow "{escaped_bundle}"'
    )
    subprocess.run(["osascript", "-e", applescript], capture_output=True, text=True)

    cfg_path = get_fallback_config_path()
    try:
        os.makedirs(os.path.dirname(cfg_path), exist_ok=True)
        with open(cfg_path, "w", encoding="utf-8") as f:
            json.dump({CONFIG_VAR: xml_path}, f, indent=2)
    except OSError:
        pass


def main():
    xml_path = sys.argv[1].strip() if len(sys.argv) > 1 and sys.argv[1].strip() else None
    if not xml_path or xml_path == "__PICK_XML__":
        xml_path = choose_xml_file()
        if not xml_path:
            # Cancelled by user; emit nothing so Alfred doesn't show an empty error
            return 0

    xml_path = os.path.expanduser(xml_path)
    if not os.path.isfile(xml_path):
        print(f"Error: File not found ({xml_path})")
        return 1

    try:
        cat_count, shortcut_count = validate_renoise_xml(xml_path)
    except (OSError, ET.ParseError, ValueError) as exc:
        print(f"Invalid Renoise XML: {exc}")
        return 1

    save_configuration(xml_path)
    print(
        f"Loaded {shortcut_count} shortcuts ({cat_count} categories) from {os.path.basename(xml_path)}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
