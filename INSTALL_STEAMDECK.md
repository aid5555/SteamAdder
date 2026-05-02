# Install Shortcut Manager on Steam Deck

Use this quick workflow on the Deck itself.

## Install On Steam Deck (Manual)

1. Copy your plugin folder to the Deck.  
   Your project folder (`SteamAdder`) should end up on Deck, for example:  
   `/home/deck/homebrew/plugins/ShortcutManager/`

2. Ensure Decky Loader is installed.  
   In Game Mode, open `...` (Quick Access) and confirm the Decky tab exists.  
   If not, install Decky first from [decky.xyz](https://decky.xyz).

3. Place files in Decky plugin layout.  
   Inside `/home/deck/homebrew/plugins/ShortcutManager/`, make sure you have:
   - `plugin.json`
   - frontend bundle entry (from your `src/index.tsx` build output)
   - backend Python files (`backend/main.py`, `backend/shortcuts.py`)

4. Restart Decky/Steam.  
   Easiest: reboot the Deck.  
   Then open `...` -> Decky and look for **Shortcut Manager**.

## Important: Build Step

This workspace has source TSX (`src/index.tsx`) but not a packaged frontend bundle.  
Decky loads built plugin output, so you need to either:

- use Decky's plugin template/build tooling, then copy build output into the plugin folder, or
- convert this project to Decky's expected build structure and run its build command on Deck.

## Verify It Works

- Open plugin in Game Mode.
- Try selecting a `.sh` file first (easiest validation).
- Add shortcut, then restart Steam if it does not appear immediately.
- For `.exe`, set Proton compatibility in Steam game properties.

If needed, generate a command-by-command install flow for Steam Deck Desktop Mode terminal next.

## Install On Steam Deck (Automated)

Yes. You can automate install/update with one script on Deck Desktop Mode.

1. Save this as `install_shortcut_manager.sh` on the Deck:

```bash
#!/usr/bin/env bash
set -euo pipefail

# --- Config ---
# Folder that contains your plugin source files.
SRC_DIR="${1:-$HOME/Downloads/SteamAdder}"
# Decky plugin destination folder.
DEST_DIR="$HOME/homebrew/plugins/ShortcutManager"

echo "Source:      $SRC_DIR"
echo "Destination: $DEST_DIR"

if [[ ! -d "$SRC_DIR" ]]; then
  echo "ERROR: source folder not found: $SRC_DIR"
  exit 1
fi

mkdir -p "$DEST_DIR/backend"

# Optional: build frontend if this is a Node project.
if [[ -f "$SRC_DIR/package.json" ]]; then
  echo "Detected package.json; attempting frontend build..."
  cd "$SRC_DIR"
  npm install
  npm run build
fi

# Required files (adjust these if your actual output names differ).
[[ -f "$SRC_DIR/plugin.json" ]] || { echo "ERROR: missing plugin.json"; exit 1; }
[[ -f "$SRC_DIR/backend/main.py" ]] || { echo "ERROR: missing backend/main.py"; exit 1; }
[[ -f "$SRC_DIR/backend/shortcuts.py" ]] || { echo "ERROR: missing backend/shortcuts.py"; exit 1; }

# Copy core files.
cp "$SRC_DIR/plugin.json" "$DEST_DIR/"
cp "$SRC_DIR/backend/main.py" "$DEST_DIR/backend/"
cp "$SRC_DIR/backend/shortcuts.py" "$DEST_DIR/backend/"

# Frontend bundle copy candidates (Decky setups vary).
if [[ -f "$SRC_DIR/dist/index.js" ]]; then
  cp "$SRC_DIR/dist/index.js" "$DEST_DIR/index.js"
elif [[ -f "$SRC_DIR/index.js" ]]; then
  cp "$SRC_DIR/index.js" "$DEST_DIR/index.js"
else
  echo "WARNING: frontend bundle not found (expected dist/index.js or index.js)."
  echo "         Build output may use a different filename/path; update script accordingly."
fi

echo "Install/update complete."
echo "Now restart Steam (or reboot Deck), then open Decky -> Shortcut Manager."
```

2. Make it executable:

```bash
chmod +x ./install_shortcut_manager.sh
```

3. Run it (default source path):

```bash
./install_shortcut_manager.sh
```

4. Or run with a custom source path:

```bash
./install_shortcut_manager.sh "/path/to/SteamAdder"
```

### Optional: one-command update alias

Add this to `~/.bashrc` on Deck:

```bash
alias update-shortcut-manager='$HOME/install_shortcut_manager.sh "$HOME/Downloads/SteamAdder"'
```

Then run:

```bash
update-shortcut-manager
```
