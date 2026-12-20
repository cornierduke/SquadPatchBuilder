"""Squad Patch Builder 2.2. Only register editor menus, never build on startup."""
import builtins
from pathlib import Path
import re
import runpy
import traceback
import unreal as ue


def _register_spb22():
    args = ue.SystemLibrary.get_command_line()
    if re.search(r'(?:^|\s)-(?:run=|game\b|server\b|cook\b|runcommandlet\b)', args, re.I):
        return
    if getattr(builtins, "_spb_version", None) == "2.2.0":
        return
    tool = runpy.run_path(str(Path(__file__).resolve().with_name("spb_editor.py")))
    tool["install"]()
    builtins._spb_version = "2.2.0"
    ue.log("[Patch Builder] 2.2.0 startup registration complete")


try:
    _register_spb22()
except Exception:
    ue.log_warning("[Patch Builder] Startup failed. " + traceback.format_exc())

