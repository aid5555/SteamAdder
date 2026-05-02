import os
import sys
import subprocess
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shortcuts as sc

import decky_plugin


class Plugin:

    async def list_directory(self, path: str = "/home/deck") -> dict:
        return sc.list_directory(path)

    async def add_shortcut(self, name: str, exe: str) -> dict:
        try:
            raw_path = exe.strip('"')

            # Make .sh files executable
            if raw_path.endswith(".sh"):
                try:
                    os.chmod(raw_path, os.stat(raw_path).st_mode | 0o111)
                except Exception:
                    pass

            # Wrap path in quotes for Steam
            quoted = f'"{raw_path}"'
            start_dir = str(Path(raw_path).parent)

            idx = sc.add_shortcut(name, quoted, start_dir)
            return {
                "success": True,
                "message": f'Added "{name}". Restart Steam to see it.',
                "id": str(idx),
            }
        except Exception as exc:
            decky_plugin.logger.error(f"add_shortcut: {exc}")
            return {"success": False, "message": str(exc)}

    async def list_shortcuts(self) -> dict:
        try:
            return {"shortcuts": sc.list_shortcuts()}
        except Exception as exc:
            decky_plugin.logger.error(f"list_shortcuts: {exc}")
            return {"shortcuts": []}

    async def remove_shortcut(self, shortcut_id: str) -> dict:
        try:
            ok = sc.remove_shortcut(shortcut_id)
            return {"success": ok}
        except Exception as exc:
            decky_plugin.logger.error(f"remove_shortcut: {exc}")
            return {"success": False}

    async def _main(self):
        decky_plugin.logger.info("SteamAdder loaded")

    async def _unload(self):
        decky_plugin.logger.info("SteamAdder unloaded")
