import unittest
import tempfile
import os
import json
import sys
from unittest.mock import patch
from io import StringIO

from utils.io import *

class TestLoadConfig(unittest.TestCase):
    def test_load_valid_config_file(self):
        sample = {
            "CREDENTIALS": {"API_KEY": "X", "ACCESS_LEVEL": "trial", "LANGUAGE_CODE": "en"},
            "ENDPOINTS": {"League": {"awards": "https://api.test/league/awards.json"}}
        }
        tf = tempfile.NamedTemporaryFile(mode="w", delete=False, suffix=".json")
        try:
            json.dump(sample, tf)
            tf.close()
            cfg = load_config(tf.name)
            self.assertIsInstance(cfg, dict)
            self.assertEqual(cfg, sample)
        finally:
            os.unlink(tf.name)

    def test_missing_file_raises_file_not_found(self):
        with self.assertRaises(FileNotFoundError):
            load_config("this_file_should_not_exist_12345.json")

    def test_invalid_json_raises_json_decode_error(self):
        tf = tempfile.NamedTemporaryFile(mode="w", delete=False, suffix=".json")
        try:
            tf.write("{ invalid json ")
            tf.close()
            with self.assertRaises(json.JSONDecodeError):
                load_config(tf.name)
        finally:
            os.unlink(tf.name)

class TestGetCommandLineArgs(unittest.TestCase):
    def test_parses_all_flags(self):
        argv = [
            "prog",
            "-c", "custom_config.json",
            "-d", "2024-07-05",
            "-dt", "schedule",
            "-s", "2024",
            "-st", "pre"
        ]
        with patch.object(sys, "argv", argv):
            args = get_command_line_args()
            self.assertEqual(args.config, "custom_config.json")
            self.assertEqual(args.date, "2024-07-05")
            self.assertEqual(args.data_type.lower(), "schedule")
            self.assertEqual(args.season, "2024")
            self.assertEqual(args.season_type, "PRE")  # lambda uppercases

class TestGetRequestType(unittest.TestCase):
    def setUp(self):
        self.config = {
            "ENDPOINTS": {
                "League": {"awards": "u"},
                "Daily": {"schedule": "u"},
                "Transactions": {"transactions": "u"},
                "Seasonal": {"season_awards": "u"}
            }
        }

    def make_args(self, dt):
        class A: pass
        a = A()
        a.data_type = dt
        return a

    def test_league_type(self):
        args = self.make_args("awards")
        self.assertEqual(get_request_type(args, self.config), "League")

    def test_daily_type(self):
        args = self.make_args("schedule")
        self.assertEqual(get_request_type(args, self.config), "Daily")

    def test_transactions_type(self):
        args = self.make_args("transactions")
        self.assertEqual(get_request_type(args, self.config), "Transactions")

    def test_seasonal_type(self):
        args = self.make_args("season_awards")
        self.assertEqual(get_request_type(args, self.config), "Seasonal")

    def test_unknown_returns_none(self):
        args = self.make_args("nonexistent")
        self.assertIsNone(get_request_type(args, self.config))

class TestDisplayMainMenu(unittest.TestCase):
    def setUp(self):
        self.sample_config = {
            "ENDPOINTS": {
                "League": {
                    "injuries": "https://api.test/league/injuries.json",
                    "teams": "https://api.test/league/teams.json"
                },
                "Daily": {
                    "schedule": "https://api.test/games/{year}/{month}/{day}/schedule.json"
                },
                "Transactions": {
                    "transactions": "https://api.test/league/{year}/{month}/{day}/transactions.json"
                },
                "Misc": "https://api.test/misc/info.json"
            }
        }

    def test_display_main_menu_prints_numbered_entries_without_urls(self):
        buf = StringIO()
        old_stdout = sys.stdout
        try:
            sys.stdout = buf
            display_main_menu(config=self.sample_config)
            output = buf.getvalue()
        finally:
            sys.stdout = old_stdout

        self.assertIn("Available Endpoints", output)
        self.assertIn("1: League - injuries", output)
        self.assertIn("2: League - teams", output)
        self.assertIn("3: Daily - schedule", output)
        self.assertIn("4: Transactions - transactions", output)
        # single-entry category uses dot format per implementation
        self.assertIn("5.", output)
        self.assertIn("Misc", output)
        # ensure URLs are not printed
        self.assertNotIn("https://api.test/league/injuries.json", output)

class TestGetSelection(unittest.TestCase):
    def setUp(self):
        self.sample_config = {
            "ENDPOINTS": {
                "League": {
                    "injuries": "https://api.test/league/injuries.json",
                    "teams": "https://api.test/league/teams.json"
                },
                "Daily": {
                    "schedule": "https://api.test/games/{year}/{month}/{day}/schedule.json"
                },
                "Transactions": {
                    "transactions": "https://api.test/league/{year}/{month}/{day}/transactions.json"
                },
                "Misc": "https://api.test/misc/info.json"
            }
        }

    def test_get_selection_numeric_and_string_inputs(self):
        self.assertEqual(get_selection(1, self.sample_config), ("League", "injuries"))
        self.assertEqual(get_selection("2", self.sample_config), ("League", "teams"))
        self.assertEqual(get_selection(3, self.sample_config), ("Daily", "schedule"))
        self.assertEqual(get_selection(4, self.sample_config), ("Transactions", "transactions"))

    def test_get_selection_single_entry_returns_name_none(self):
        cat, name = get_selection(5, self.sample_config)
        self.assertEqual(cat, "Misc")
        self.assertIsNone(name)

    def test_get_selection_invalid_inputs_return_none_none(self):
        self.assertEqual(get_selection(0, self.sample_config), (None, None))
        self.assertEqual(get_selection(999, self.sample_config), (None, None))
        self.assertEqual(get_selection("not-a-number", self.sample_config), (None, None))

class TestGetDateInput(unittest.TestCase):
    def test_valid_iso_date_returns_components(self):
        y, m, d = get_date_input("2024-07-05")
        self.assertEqual((y, m, d), ("2024", "07", "05"))

    def test_non_padded_date_is_normalized(self):
        y, m, d = get_date_input("2024-7-5")
        self.assertEqual((y, m, d), ("2024", "07", "05"))

    def test_invalid_date_returns_none_tuple(self):
        self.assertEqual(get_date_input("2024-13-01"), (None, None, None))
        self.assertEqual(get_date_input("not-a-date"), (None, None, None))

    def test_empty_string_returns_none_tuple(self):
        self.assertEqual(get_date_input(""), (None, None, None))

    def test_input_prompt_used_when_no_arg(self):
        with patch("builtins.input", return_value="2024-07-05"):
            y, m, d = get_date_input(None)
            self.assertEqual((y, m, d), ("2024", "07", "05"))

    def test_input_prompt_trims_whitespace(self):
        with patch("builtins.input", return_value=" 2024-7-5 \n"):
            y, m, d = get_date_input(None)
            self.assertEqual((y, m, d), ("2024", "07", "05"))

class TestGetSeasonInput(unittest.TestCase):
    def test_valid_direct_and_normalized(self):
        season, st = get_season_input("2024", "pre")
        self.assertEqual((season, st), ("2024", "PRE"))

    def test_invalid_season_returns_none(self):
        self.assertEqual(get_season_input("24", "REG"), (None, None))
        self.assertEqual(get_season_input("abcd", "REG"), (None, None))

    def test_invalid_season_type_returns_none(self):
        self.assertEqual(get_season_input("2024", "BAD"), (None, None))

    @patch("builtins.input", side_effect=["2024", ""])
    def test_prompted_uses_default_type(self, mock_in):
        season, st = get_season_input(None, None)
        self.assertEqual((season, st), ("2024", "REG"))

    @patch("builtins.input", side_effect=["2024", "pre"])
    def test_prompted_normalizes_type(self, mock_in):
        season, st = get_season_input(None, None)
        self.assertEqual((season, st), ("2024", "PRE"))
                   
class TestOutputFilenameValidateFuncs(unittest.TestCase):
    def test_output_filename_date_and_season(self):
        fn = output_filename("Schedule", year="2024", month="7", day="5", season="2024", season_type="REG")
        # should include data_type, date, season, season_type
        self.assertIn("schedule", fn)
        self.assertIn("2024-07-05", fn)
        self.assertIn("REG", fn)

    def test_output_filename_no_date_but_season(self):
        fn = output_filename("season_awards", season="2024", season_type="PRE")
        self.assertTrue(fn.startswith("season_awards"))
        self.assertIn("2024", fn)
        self.assertIn("PRE", fn)

    def test_validate_date(self):
        self.assertTrue(validate_date("2024-07-05"))
        self.assertFalse(validate_date("2024-13-01"))
        self.assertFalse(validate_date("not-a-date"))

    def test_validate_season(self):
        self.assertTrue(validate_season("2024"))
        self.assertFalse(validate_season("24"))
        self.assertFalse(validate_season("abcd"))

class TestValidateDataType(unittest.TestCase):
    def setUp(self):
        self.config = {
            "ENDPOINTS": {
                "League": {"awards": "u", "teams": "u"},
                "Daily": {"schedule": "u"},
            }
        }

    def test_valid_type(self):
        self.assertTrue(validate_data_type("awards", self.config))
        self.assertTrue(validate_data_type("SCHEDULE", self.config))  # case-insensitive

    def test_invalid_raises(self):
        with self.assertRaises(ValueError) as cm:
            validate_data_type("nonexistent", self.config)
        msg = str(cm.exception)
        self.assertIn("Invalid data_type", msg)
        # valid options should be listed
        self.assertIn("awards", msg)
        self.assertIn("schedule", msg)

if __name__ == "__main__":
    unittest.main()