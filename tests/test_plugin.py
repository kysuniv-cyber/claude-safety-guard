"""Packaging checks: manifests, the hook command and self-protection."""
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from test_guard import HOME  # also puts scripts/ on sys.path
import common
import rules

PLUGIN = Path(__file__).resolve().parents[1]


def read(name):
    return json.loads((PLUGIN / name).read_text(encoding="utf-8"))


class TestPlugin(unittest.TestCase):
    def test_names_match(self):
        entry = read(".claude-plugin/marketplace.json")["plugins"][0]
        self.assertEqual(read(".claude-plugin/plugin.json")["name"], entry["name"])

    def test_registered_command_runs(self):
        hook = read("hooks/hooks.json")["hooks"]["PreToolUse"][0]["hooks"][0]
        command = [hook["command"]] + [
            a.replace("${CLAUDE_PLUGIN_ROOT}", str(PLUGIN)) for a in hook["args"]]
        call = {"tool_name": "Read", "cwd": "c:/p", "tool_input": {"file_path": ".env"}}
        with tempfile.TemporaryDirectory() as tmp:
            env = {**os.environ, "USERPROFILE": tmp, "CLAUDE_PROJECT_DIR": tmp}
            result = subprocess.run(command, input=json.dumps(call), env=env,
                                    capture_output=True, text=True, encoding="utf-8")
        output = json.loads(result.stdout)["hookSpecificOutput"]
        self.assertEqual("deny", output["permissionDecision"])

    def test_protects_its_own_files(self):
        config = common.load_config(HOME, "c:/proj")
        path = common.normalize_path(PLUGIN / "scripts" / "rules.py", "c:/proj", HOME)
        self.assertEqual("ask", rules.check_file("write", path, config)[0])

    def test_example_config_loads(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / ".claude").mkdir()
            (Path(tmp) / ".claude" / "safety-guard.json").write_bytes(
                (PLUGIN / "examples" / "safety-guard.json").read_bytes())
            config = common.load_config(HOME, tmp)
        self.assertIn("*.secret", config["secret_patterns"])


if __name__ == "__main__":
    unittest.main()
