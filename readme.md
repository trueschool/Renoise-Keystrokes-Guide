# RenoiseKeys 🎹

A beautifully formatted, searchable, and printable HTML cheat sheet for [Renoise](https://www.renoise.com/) tracker keyboard shortcuts.

Open `RenoiseKeys.html` in any browser to browse the built-in shortcuts — or **drag and drop any Renoise `KeyBindings.xml` file** (or browse for it on your device) to display your own custom keybindings live in the same cyberpunk visual style, with no setup or scripts required!

This repository also includes a generic "whitelabel" `KeyBindings-Whitelabel.xml` using Renoise's default keybindings, an **Alfred Workflow** (for macOS), and an optional **Python generator script** if you want to permanently bake a custom XML file into `RenoiseKeys.html`.

## Features
* 📂 **Drag & Drop / Device File Picker**: Drop any Renoise `KeyBindings.xml` anywhere onto `RenoiseKeys.html` or click **Browse Device...** to parse and display your custom keybindings instantly in the browser (100% local — nothing is uploaded).
* 💾 **Remembers Your Last File**: Custom XML files loaded in the browser are saved in `localStorage`, with a one-click **Reset Default** button to restore the built-in guide.
* 🎨 **Interactive HTML Guide**: A cyberpunk-themed, searchable, categorized cheat sheet with live match counts and category jump links.
* 🖨 **Print-Ready**: Includes a **Print** button and CSS optimized for printing a clean 3-column physical copy.
* 🔍 **Alfred Workflow (macOS)**: Instantly search your shortcuts system-wide using the `rk` keyword.
* 🛠 **Optional Static Generator**: Includes `generate_guide.py` to bake any `KeyBindings.xml` directly into `RenoiseKeys.html` as the built-in default.

---

## 🚀 Getting Started

1. Open `RenoiseKeys.html` in any web browser.
2. Use the search bar to filter shortcuts by action, key combo, topic, or category, or click any category in the top navigation bar to jump straight to it.
3. To display **your own custom Renoise keybindings**:
   * **Drag and drop** your `KeyBindings.xml` anywhere onto the page, **or**
   * Click **Browse Device...** and select your `KeyBindings.xml` from your computer.

### Where to find your `KeyBindings.xml`
* **macOS:** `~/Library/Preferences/Renoise/V3.x.x/KeyBindings.xml` *(Tip: press `Cmd + Shift + G` inside the macOS file dialog to paste the folder path directly)*
* **Windows:** `%appdata%\Renoise\V3.x.x\KeyBindings.xml`
* **Linux:** `~/.renoise/V3.x.x/KeyBindings.xml`

*(You can also export it directly from within Renoise via **Preferences → Keys → Export**.)*

---

## 🔍 RenoiseKeys for Alfred (macOS)

If you use [Alfred](https://www.alfredapp.com/) on a Mac, you can search **and execute** your Renoise shortcuts right from Alfred — pointing to your own `KeyBindings.xml` with no hardcoded paths!

1. Download or locate the `RenoiseKeys for Alfred.alfredworkflow` file in this repository.
2. Double-click the file to import the workflow into Alfred. On import, Alfred will prompt you with a **Renoise KeyBindings.xml** file picker where you can drag-and-drop or browse for your custom XML (or leave it blank to use the bundled defaults).
3. Bring up Alfred and type `rk` (or `rk <search term>`, e.g., `rk render pattern`) to instantly find any shortcut:
   * Press **`Enter` (`↩`)** to activate Renoise and **execute the keystroke directly in Renoise** via macOS CoreGraphics (`CGEvent`).
   * Press **`Cmd + Enter` (`⌘↩`)** to copy the shortcut text to your clipboard instead.
   * If you haven't selected a custom file yet, `rk` will also show a **"Set your custom Renoise KeyBindings.xml..."** prompt at the top of results.
4. Anytime you update your Renoise keybindings, run **`rkset`** in Alfred (or open **Configure Workflow...** in Alfred Preferences) to pick your latest `KeyBindings.xml` file.

> **macOS Permission Note:** To fire keystrokes into Renoise, grant Accessibility permission to Alfred in **System Settings → Privacy & Security → Accessibility**. (If you want a launcher that lives *inside* Renoise's own interface with automatic view switching and native Lua Transport actions, check out [KeyGun](https://github.com/trueschool/keygun).)

---

## 🛠 Optional: Bake a Custom Default into `RenoiseKeys.html`

You no longer need Python just to view your own keybindings in `RenoiseKeys.html` — just drop or browse for your XML file in the browser. However, if you want to permanently embed a specific `KeyBindings.xml` into `RenoiseKeys.html` as its built-in default (for example, to host or share a pre-populated guide):

### Prerequisites
* Python 3 installed on your machine.

### Instructions

1. Place your `KeyBindings.xml` in this folder.
2. Run the generator script (defaults to `KeyBindings.xml` if present, otherwise `KeyBindings-Whitelabel.xml`):
   ```bash
   python3 generate_guide.py
   ```
   Or pass a specific XML file path explicitly:
   ```bash
   python3 generate_guide.py KeyBindings-Whitelabel.xml
   ```
3. Open `RenoiseKeys.html` to see the updated built-in shortcuts.

---

## 🤝 Contributions
Pull requests are welcome! If you want to improve the HTML/CSS styling, client-side XML loader, Alfred workflow, or Python generator, feel free to fork and submit a PR.
