import unittest
import tempfile
import os
import json
import sys
from unittest.mock import patch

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