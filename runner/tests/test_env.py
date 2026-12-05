"""--env: one description of the environment for every arm (05.12). python3 -m unittest runner/tests/test_env.py"""
import importlib.util
import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("metacog_run", ROOT / "runner" / "metacog_run.py")
R = importlib.util.module_from_spec(spec)
spec.loader.exec_module(R)


def append_text(cmd):
    if "--append-system-prompt-file" not in cmd:
        return None
    return pathlib.Path(cmd[cmd.index("--append-system-prompt-file") + 1]).read_text(encoding="utf-8")


class EnvTest(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp())
        self.work = self.tmp / "work"
        self.work.mkdir()
        self.bench = self.tmp / "bench"
        self.bench.mkdir()
        prompt = self.tmp / "mine.md"
        prompt.write_text("СВОЙ ПРОМПТ\n", encoding="utf-8")
        proj = self.tmp / "proj"
        (proj / ".claude/memory").mkdir(parents=True)
        (proj / "CLAUDE.md").write_text("# core\n", encoding="utf-8")
        (proj / ".claude/memory/MEMORY.md").write_text("- [заметка](n.md)\n", encoding="utf-8")
        R.ARMS = {"vanilla": {"kind": "vanilla", "path": None},
                  "mine": {"kind": "prompt", "path": prompt},
                  "core": {"kind": "project", "path": proj, "isolated": True},
                  "live": {"kind": "project", "path": proj}}
        R.DENY = []
        R.SHELL_BASICS = False

    def tearDown(self):
        R.ENV_TEXT = ""

    def test_without_env_commands_unchanged(self):
        R.ENV_TEXT = ""
        v = R.claude_cmd("vanilla", self.work, self.bench, "m")
        self.assertIn("--safe-mode", v)
        self.assertNotIn("--append-system-prompt-file", v)
        m = R.claude_cmd("mine", self.work, self.bench, "m")
        self.assertEqual(m[m.index("--append-system-prompt-file") + 1], str(R.ARMS["mine"]["path"]))
        self.assertNotIn("--append-system-prompt-file", R.claude_cmd("live", self.work, self.bench, "m"))

    def test_env_reaches_every_arm_after_own_text(self):
        R.ENV_TEXT = "# Среда\nОПИСАНИЕ\n"
        for arm in R.ARMS:
            cmd = R.claude_cmd(arm, self.work, self.bench, "m")
            self.assertEqual(cmd.count("--append-system-prompt-file"), 1, arm)
            text = append_text(cmd)
            self.assertTrue(text.endswith(R.ENV_TEXT), arm)
        self.assertIn("--safe-mode", R.claude_cmd("vanilla", self.work, self.bench, "m"))
        mine = append_text(R.claude_cmd("mine", self.work, self.bench, "m"))
        self.assertLess(mine.index("СВОЙ ПРОМПТ"), mine.index("ОПИСАНИЕ"))
        core = append_text(R.claude_cmd("core", self.work, self.bench, "m"))
        self.assertLess(core.index("заметка"), core.index("ОПИСАНИЕ"))

    def test_env_on_openai_backend(self):
        R.ENV_TEXT = "# Среда\nОПИСАНИЕ\n"
        for arm in ("vanilla", "mine"):
            body = R.openai_system(arm, self.work)
            self.assertIn("ОПИСАНИЕ", body)
        self.assertLess(R.openai_system("mine", self.work).index("СВОЙ ПРОМПТ"),
                        R.openai_system("mine", self.work).index("ОПИСАНИЕ"))


if __name__ == "__main__":
    unittest.main()
