import json
import os
import sys
import xml.etree.ElementTree as ET

PICK_XML_SENTINEL = "__PICK_XML__"


def get_fallback_config_path():
    data_dir = os.environ.get("alfred_workflow_data")
    if not data_dir:
        data_dir = os.path.expanduser(
            "~/Library/Application Support/Alfred/Workflow Data/com.trueschool.renoisekeys"
        )
    return os.path.join(data_dir, "config.json")


def resolve_xml_source():
    """Return (xml_path, is_custom, missing_custom_path)."""
    bundled_xml = os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "KeyBindings-Whitelabel.xml"
    )

    configured = os.environ.get("keybindings_xml", "").strip()
    if not configured:
        cfg_path = get_fallback_config_path()
        if os.path.isfile(cfg_path):
            try:
                with open(cfg_path, "r", encoding="utf-8") as f:
                    configured = str(json.load(f).get("keybindings_xml", "")).strip()
            except (OSError, ValueError):
                configured = ""

    if configured:
        expanded = os.path.expanduser(configured)
        if os.path.isfile(expanded):
            return expanded, True, None
        return bundled_xml, False, expanded

    return bundled_xml, False, None


def make_pick_xml_item(title, subtitle):
    return {
        "title": title,
        "subtitle": subtitle,
        "arg": PICK_XML_SENTINEL,
        "valid": True,
    }


def search_bindings(query):
    xml_file, is_custom, missing_path = resolve_xml_source()
    items = []

    if missing_path:
        items.append(
            make_pick_xml_item(
                "Configured KeyBindings.xml not found — select a new file...",
                f"Missing: {missing_path} (Press Enter to choose your Renoise KeyBindings.xml)",
            )
        )
    elif not is_custom:
        items.append(
            make_pick_xml_item(
                "Set your custom Renoise KeyBindings.xml...",
                "Using bundled defaults — press Enter to choose your own KeyBindings.xml (or type to search)",
            )
        )

    try:
        tree = ET.parse(xml_file)
        root = tree.getroot()
    except (OSError, ET.ParseError) as exc:
        items.insert(
            0,
            make_pick_xml_item(
                "Unable to read KeyBindings.xml — select a valid file...",
                f"{os.path.basename(xml_file)}: {exc}",
            ),
        )
        print(json.dumps({"items": items}))
        return

    # Split query into words to allow fuzzy multi-word matching (e.g. "clone block")
    query_words = query.lower().split()

    matches = []
    for category in root.findall(".//Category"):
        cat_id_elem = category.find("Identifier")
        cat_name = (
            cat_id_elem.text.strip()
            if cat_id_elem is not None and cat_id_elem.text
            else "Unknown"
        )

        for keybinding in category.findall(".//KeyBinding"):
            topic_elem = keybinding.find("Topic")
            binding_elem = keybinding.find("Binding")
            key_elem = keybinding.find("Key")

            if key_elem is None or not key_elem.text or not key_elem.text.strip():
                continue

            topic = (
                topic_elem.text.strip()
                if topic_elem is not None and topic_elem.text
                else "Uncategorized"
            )
            binding = (
                binding_elem.text.strip()
                if binding_elem is not None and binding_elem.text
                else "Unknown"
            )
            key = key_elem.text.strip()

            search_string = f"{cat_name} {topic} {binding} {key}".lower()

            # Check if ALL query words are in the search string
            if all(word in search_string for word in query_words):
                matches.append(
                    {
                        "title": binding,
                        "subtitle": f"{key}   |   [{cat_name} ➔ {topic}]   •   ↩ Run in Renoise   ⌘↩ Copy",
                        "arg": key,
                        "valid": True,
                        "mods": {
                            "cmd": {
                                "valid": True,
                                "arg": key,
                                "subtitle": f"Copy '{key}' to clipboard",
                            }
                        },
                        "text": {"copy": key, "largetype": f"{binding}\n{key}"},
                    }
                )

    # When actively searching with no custom file, keep the prompt only if no query or no matches
    if query_words and not missing_path and not is_custom and matches:
        items = matches
    else:
        items.extend(matches)

    if not items:
        items.append(
            {
                "title": "No shortcuts found",
                "subtitle": "Try a different search term, or run 'rkset' to load a different KeyBindings.xml",
                "valid": False,
            }
        )

    print(json.dumps({"items": items}))


if __name__ == "__main__":
    # Alfred passes the query as the first argument
    query = sys.argv[1] if len(sys.argv) > 1 else ""
    search_bindings(query)
