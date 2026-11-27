import html as html_lib
import os
import re
import sys
import xml.etree.ElementTree as ET


def parse_keybindings_xml(xml_path):
    tree = ET.parse(xml_path)
    root = tree.getroot()

    categories = {}

    for category in root.findall(".//Category"):
        identifier = category.find("Identifier")
        if identifier is None or not identifier.text:
            continue
        cat_name = identifier.text.strip()

        for keybinding in category.findall(".//KeyBinding"):
            key_tag = keybinding.find("Key")
            # Only include bindings that actually have a keyboard mapping
            if key_tag is None or not key_tag.text or not key_tag.text.strip():
                continue

            topic_tag = keybinding.find("Topic")
            binding_tag = keybinding.find("Binding")

            topic_name = (
                topic_tag.text.strip()
                if topic_tag is not None and topic_tag.text
                else "Uncategorized"
            )
            binding_name = (
                binding_tag.text.strip()
                if binding_tag is not None and binding_tag.text
                else "Unknown"
            )
            key_combo = key_tag.text.strip()

            categories.setdefault(cat_name, {}).setdefault(topic_name, []).append(
                {
                    "name": binding_name,
                    "key": key_combo,
                }
            )

    # Sort categories with Global first, then alphabetically; topics alphabetically
    sorted_cat_names = sorted(
        categories.keys(),
        key=lambda c: (0 if c == "Global" else 1, c.lower()),
    )
    ordered = {}
    for cat_name in sorted_cat_names:
        ordered[cat_name] = {
            topic: categories[cat_name][topic]
            for topic in sorted(categories[cat_name].keys(), key=str.lower)
        }
    return ordered


def build_markup(categories):
    # 1. Table of Contents HTML
    toc_lines = ['        <nav id="toc" aria-label="Shortcut categories">']
    for cat_name in categories.keys():
        anchor_id = re.sub(r"\s+", "_", cat_name)
        toc_lines.append(
            f'            <a href="#{html_lib.escape(anchor_id, quote=True)}">{html_lib.escape(cat_name)}</a>'
        )
    toc_lines.append("        </nav>")
    toc_html = "\n".join(toc_lines)

    # 2. Cards HTML container
    cards_lines = ['        <div class="container" id="cardsContainer">']
    for cat_name, topics in categories.items():
        anchor_id = re.sub(r"\s+", "_", cat_name)
        cards_lines.append(
            f'            <section class="card" id="{html_lib.escape(anchor_id, quote=True)}">'
        )
        cards_lines.append(
            f'                <h2 class="category-title">{html_lib.escape(cat_name)}</h2>'
        )

        for topic_name, bindings in topics.items():
            cards_lines.append('                <div class="topic-group">')
            cards_lines.append(
                f'                    <h3 class="topic-title">&gt;&gt; {html_lib.escape(topic_name)}</h3>'
            )

            for b in bindings:
                parts = b["key"].split(" + ")
                key_html_parts = [f"<kbd>{html_lib.escape(p)}</kbd>" for p in parts]
                key_html = ' <span class="key-plus">+</span> '.join(key_html_parts)

                cards_lines.append('                    <div class="binding-row">')
                cards_lines.append(
                    f'                        <div class="binding-name">{html_lib.escape(b["name"])}</div>'
                )
                cards_lines.append(
                    f'                        <div class="binding-key key-combo">{key_html}</div>'
                )
                cards_lines.append("                    </div>")
            cards_lines.append("                </div>")
        cards_lines.append("            </section>")
    cards_html = "\n".join(cards_lines)

    return toc_html + "\n" + cards_html + "\n"


def update_guide(xml_path=None):
    # Defaults to your custom KeyBindings.xml if present, else KeyBindings-Whitelabel.xml
    if xml_path is None:
        xml_path = (
            "KeyBindings.xml"
            if os.path.exists("KeyBindings.xml")
            else "KeyBindings-Whitelabel.xml"
        )
    html_path = "RenoiseKeys.html"

    if not os.path.exists(xml_path) or not os.path.exists(html_path):
        print(f"Error: Make sure {xml_path} and {html_path} are in the same folder.")
        return 1

    print(f"Parsing {xml_path}...")
    categories = parse_keybindings_xml(xml_path)
    total_bindings = sum(
        len(bindings)
        for topics in categories.values()
        for bindings in topics.values()
    )

    new_html_content = build_markup(categories)

    with open(html_path, "r", encoding="utf-8") as f:
        html_doc = f.read()

    # Replace everything from <nav id="toc" ...> down to the noResults div
    pattern = re.compile(
        r'(^[ \t]*<nav id="toc"[^>]*>.*?\n)[ \t]*<div class="no-results" id="noResults"[^>]*>',
        re.DOTALL | re.MULTILINE,
    )

    if pattern.search(html_doc):
        replacement = (
            f'{new_html_content}            <div class="no-results" id="noResults" role="status">'
        )
        updated_html = pattern.sub(lambda _: replacement, html_doc, count=1)
        with open(html_path, "w", encoding="utf-8") as f:
            f.write(updated_html)
        print(
            f"Success! {html_path} updated from {xml_path} "
            f"({len(categories)} categories, {total_bindings} shortcuts)."
        )
        return 0
    else:
        print("Error: Could not find the target HTML structure to replace.")
        return 1


if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    custom_path = sys.argv[1] if len(sys.argv) > 1 else None
    sys.exit(update_guide(custom_path))
