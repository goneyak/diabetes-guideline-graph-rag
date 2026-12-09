"""Environment-loader regression tests; synthetic values only."""
import contextlib
import io
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
import load_env

class EnvTests(unittest.TestCase):
    def test_parse_and_expand(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/".env"
            path.write_text("# comment\nKEY = value=with=equals\nREF=${KEY}\n")
            data=load_env.load_env_file(path)
            self.assertEqual(data["KEY"]," value=with=equals")
            self.assertEqual(load_env.process_env_vars({"REF":"${KEY}"},data)["REF"],data["KEY"])

    def test_malformed_does_not_echo_value(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/".env"
            path.write_text("bad secret marker\n")
            with self.assertRaisesRegex(ValueError,"line 1") as exc:
                load_env.load_env_file(path)
            self.assertNotIn("secret marker",str(exc.exception))

    def test_main_redacts_values_and_arguments(self):
        secret="synthetic-never-print-value"
        stream=io.StringIO()
        with patch.dict(os.environ,{},clear=True), patch.object(load_env,"load_env_file",side_effect=[{"ROOT":secret},{"GEMINI_API_KEY":secret}]), patch.object(load_env.subprocess,"run",return_value=Mock(returncode=7)) as run, patch.object(sys,"argv",["load_env.py","command",secret]), contextlib.redirect_stdout(stream):
            with self.assertRaises(SystemExit) as exc:
                load_env.main()
            self.assertEqual(exc.exception.code,7)
            self.assertNotIn(secret,stream.getvalue())
            self.assertEqual(run.call_args.kwargs["env"]["GEMINI_API_KEY"],secret)

if __name__=="__main__":
    unittest.main()
