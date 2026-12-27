# pylint: disable=no-self-use

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import call, patch
from tcms_tap_plugin import Plugin, main


class MainFuncTestCase(unittest.TestCase):
    def test_when_calling_main_with_arguments_then_parse(self):
        with patch("tcms_tap_plugin.Plugin.parse") as parse:
            main([__file__, "output.tap"])
            parse.assert_called_with(["output.tap"])

    def test_when_calling_main_without_arguments_then_usage(self):
        with self.assertRaisesRegex(SystemExit, "2"):
            main([__file__])

    @unittest.expectedFailure
    def test_expected_traceback_for_te_comment(self):
        raise RuntimeError("This is expected")


class PluginTestCase(unittest.TestCase):
    @patch("tcms_tap_plugin.Backend")
    def test_traceback_for_last_result_in_each_file(self, backend_class):
        backend = backend_class.return_value
        backend.test_case_get_or_create.return_value = ({"id": 1}, False)
        backend.add_test_case_to_run.side_effect = [[{"id": 10}], [{"id": 20}]]

        with TemporaryDirectory() as directory:
            first = Path(directory, "first.tap")
            first.write_text(
                "1..1\nnot ok 1 first\n# first failure\n", encoding="utf-8"
            )
            second = Path(directory, "second.tap")
            second.write_text(
                "# suite header\nnot ok 1 second\n# second failure\n# details\n1..1\n",
                encoding="utf-8",
            )
            Plugin().parse([str(first), str(second)])

        self.assertEqual(
            backend.add_comment.call_args_list,
            [
                call(10, "<pre>\nfirst failure</pre>"),
                call(20, "<pre>\nsecond failure\ndetails</pre>"),
            ],
        )
        backend.finish_test_run.assert_called_once_with()
