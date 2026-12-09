"""No live AWS calls: direct execution safety contract."""
import contextlib
import importlib.util
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))
import direct_neptune_loader as loader


class DirectNeptuneTests(unittest.TestCase):
    def test_import_does_not_resolve_credentials(self):
        with patch("boto3.Session") as session:
            spec = importlib.util.spec_from_file_location("direct_isolated", SRC / "direct_neptune_loader.py")
            spec.loader.exec_module(importlib.util.module_from_spec(spec))
            session.assert_not_called()

    def test_missing_credentials_and_insecure_endpoint(self):
        with patch.object(loader.boto3, "Session") as session:
            with self.assertRaises(ValueError):
                loader.connect_to_neptune("ws://example.invalid:8182/gremlin")
            session.assert_not_called()
            session.return_value.get_credentials.return_value = None
            with self.assertRaisesRegex(ValueError, "credentials"):
                loader.connect_to_neptune("wss://example.invalid:8182/gremlin")

    def test_connection_signs_only_when_requested(self):
        with patch.object(loader.boto3, "Session") as session, \
                patch.object(loader, "SigV4Auth") as sign, \
                patch.object(loader.client, "Client") as client:
            session.return_value.region_name = "eu-west-1"
            creds = session.return_value.get_credentials.return_value.get_frozen_credentials.return_value
            endpoint = "wss://example.invalid:8182/gremlin"
            self.assertIs(loader.connect_to_neptune(endpoint), client.return_value)
            sign.assert_called_once_with(creds, "neptune-db", "eu-west-1")
            sign.return_value.add_auth.assert_called_once()
            client.assert_called_once_with(endpoint, "g", headers={})

    def test_stops_after_ambiguous_failure_without_retry_or_query_log(self):
        client = Mock()
        client.submit.return_value.all.return_value.result.side_effect = [
            [], RuntimeError("secret remote response")]
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(loader.execute_queries(client, ["first", "private-query", "third"]), (1, 1))
        self.assertEqual(client.submit.call_count, 2)
        self.assertNotIn("private-query", out.getvalue())
        self.assertNotIn("secret remote response", out.getvalue())

    def test_requires_opt_in_before_io(self):
        with patch.object(loader, "load_queries") as read, patch.object(loader, "connect_to_neptune") as connect:
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as exc:
                loader.main(["--input", "x.txt", "--endpoint", "wss://example.invalid/gremlin"])
            self.assertEqual(exc.exception.code, 2)
            read.assert_not_called()
            connect.assert_not_called()

    def test_cli_failure_is_nonzero_and_connection_closed(self):
        with patch.object(loader, "load_queries", return_value=["a", "b", "c"]), \
                patch.object(loader, "connect_to_neptune") as connect, \
                patch.object(loader, "execute_queries", return_value=(1, 1)), \
                contextlib.redirect_stdout(io.StringIO()) as out:
            result = loader.main(["--input", "x.txt", "--endpoint", "wss://example.invalid/gremlin",
                                  "--execute-reviewed-script"])
            self.assertEqual(result, 1)
            self.assertIn("not submitted: 1", out.getvalue())
            connect.return_value.close.assert_called_once()

    def test_empty_file_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "empty.txt"
            p.write_text("\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Empty"):
                loader.load_queries(p)


if __name__ == "__main__":
    unittest.main()
