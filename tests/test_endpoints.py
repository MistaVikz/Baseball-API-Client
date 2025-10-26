import unittest
import logging
from unittest.mock import patch, Mock
import requests

from utils.endpoints import *

# Silence prints and logging for the duration of the test module
_print_patcher = None
_prev_logging_level = None

def setUpModule():
    global _print_patcher, _prev_logging_level
    _prev_logging_level = logging.getLogger().level
    logging.getLogger().setLevel(logging.CRITICAL)
    _print_patcher = patch("builtins.print")
    _print_patcher.start()

def tearDownModule():
    global _print_patcher, _prev_logging_level
    if _print_patcher:
        _print_patcher.stop()
    logging.getLogger().setLevel(_prev_logging_level if _prev_logging_level is not None else logging.NOTSET)


class TestGetSportsradarData(unittest.TestCase):
    def test_success_returns_json_and_calls_requests_with_headers(self):
        mock_resp = Mock()
        mock_resp.raise_for_status = Mock()
        mock_resp.json.return_value = {"status": "ok"}

        with patch("utils.endpoints.requests.get", return_value=mock_resp) as mock_get:
            url = "https://api.sportradar.test/endpoint"
            api_key = "TESTKEY"
            result = get_sportsradar_data(url, api_key)

            mock_get.assert_called_once()
            called_args, called_kwargs = mock_get.call_args
            self.assertEqual(called_args[0], url)
            self.assertIn("headers", called_kwargs)
            self.assertEqual(called_kwargs["headers"]["accept"], "application/json")
            self.assertEqual(called_kwargs["headers"]["x-api-key"], api_key)
            self.assertEqual(result, {"status": "ok"})

    def test_raise_http_error_propagates(self):
        mock_resp = Mock()
        mock_resp.raise_for_status.side_effect = requests.exceptions.HTTPError("Bad request")

        with patch("utils.endpoints.requests.get", return_value=mock_resp):
            with self.assertRaises(requests.exceptions.HTTPError):
                get_sportsradar_data("https://api.sportradar.test/endpoint", "KEY")

class TestGetDailyData(unittest.TestCase):
    def setUp(self):
        # minimal config used by get_daily_data
        self.config = {
            "CREDENTIALS": {"API_KEY": "TESTKEY", "ACCESS_LEVEL": "trial", "LANGUAGE_CODE": "en"},
            "ENDPOINTS": {
                "Daily": {
                    "schedule": "https://api.test/games/{year}/{month}/{day}/schedule.json",
                    "summary": "https://api.test/games/{year}/{month}/{day}/summary.json"
                }
            }
        }
        self.year = "2024"
        self.month = "07"
        self.day = "05"

    @patch("utils.endpoints.get_sportsradar_data")
    def test_returns_dataframe_from_top_level_games(self, mock_get):
        mock_get.return_value = {"games": [{"id": "g1", "home": "A"}, {"id": "g2", "home": "B"}]}
        df = get_daily_data(self.year, self.month, self.day, self.config, "schedule")
        self.assertIsInstance(df, pd.DataFrame)
        self.assertFalse(df.empty)
        self.assertEqual(len(df), 2)
        self.assertIn("id", df.columns)

    @patch("utils.endpoints.get_sportsradar_data")
    def test_returns_dataframe_from_league_games(self, mock_get):
        mock_get.return_value = {"league": {"games": [{"id": "g3", "away": "X"}]}}
        df = get_daily_data(self.year, self.month, self.day, self.config, "summary")
        self.assertIsInstance(df, pd.DataFrame)
        self.assertFalse(df.empty)
        self.assertEqual(len(df), 1)
        self.assertIn("id", df.columns)

    def test_unknown_endpoint_returns_empty_dataframe(self):
        df = get_daily_data(self.year, self.month, self.day, self.config, "nonexistent")
        self.assertIsInstance(df, pd.DataFrame)
        self.assertTrue(df.empty)

class TestGetTransactionsData(unittest.TestCase):
    def setUp(self):
        self.config = {
            "CREDENTIALS": {"API_KEY": "TESTKEY", "ACCESS_LEVEL": "trial", "LANGUAGE_CODE": "en"},
            "ENDPOINTS": {
                "Transactions": {
                    "transactions": "https://api.test/league/{year}/{month}/{day}/transactions.json"
                }
            }
        }
        self.year = "2024"
        self.month = "07"
        self.day = "05"

    @patch("utils.endpoints.get_sportsradar_data")
    def test_players_transactions_flattened(self, mock_get):
        mock_get.return_value = {
            "players": [
                {
                    "id": "p1",
                    "first_name": "John",
                    "last_name": "Doe",
                    "full_name": "John Doe",
                    "position": "P",
                    "primary_position": "RP",
                    "status": "A",
                    "jersey_number": "12",
                    "transactions": [
                        {"id": "t1", "desc": "Recalled", "transaction_type": "REC"}
                    ]
                }
            ]
        }

        df = get_transactions_data(self.year, self.month, self.day, self.config)
        self.assertIsInstance(df, pd.DataFrame)
        if df.empty:
            self.fail(f"Expected non-empty DataFrame, got empty. df:\n{df}")
        # implementation adds player_id and player fields (full_name kept as 'full_name')
        self.assertIn("player_id", df.columns)
        self.assertIn("full_name", df.columns)
        self.assertEqual(df["full_name"].iloc[0], "John Doe")
        self.assertEqual(len(df), 1)

    @patch("utils.endpoints.get_sportsradar_data")
    def test_no_transactions_in_response_returns_empty_df(self, mock_get):
        mock_get.return_value = {}
        df = get_transactions_data(self.year, self.month, self.day, self.config)
        self.assertIsInstance(df, pd.DataFrame)
        self.assertTrue(df.empty)

    def test_missing_endpoint_returns_empty_df(self):
        bad_config = {"CREDENTIALS": self.config["CREDENTIALS"], "ENDPOINTS": {}}
        df = get_transactions_data(self.year, self.month, self.day, bad_config)
        self.assertIsInstance(df, pd.DataFrame)
        self.assertTrue(df.empty)

class TestGetLeagueData(unittest.TestCase):
    def setUp(self):
        self.config = {
            "CREDENTIALS": {"API_KEY": "TESTKEY", "ACCESS_LEVEL": "trial", "LANGUAGE_CODE": "en"},
            "ENDPOINTS": {
                "League": {
                    "venues": "https://api.test/league/venues.json",
                    "league_hierarchy": "https://api.test/league/hierarchy.json",
                    "league_depth_chart": "https://api.test/league/depth.json"
                }
            }
        }

    @patch("utils.endpoints.get_sportsradar_data")
    def test_venues_normalized(self, mock_get):
        mock_get.return_value = {
            "venues": [
                {"name": "PETCO Park", "id": "v1", "capacity": 40222, "location": {"lat": "32.7075", "lng": "-117.1568"}},
                {"name": "Las Vegas Ballpark", "id": "v2", "capacity": 10000}
            ]
        }
        df = get_league_data(self.config, "venues")
        self.assertIsInstance(df, pd.DataFrame)
        self.assertFalse(df.empty)
        self.assertIn("name", df.columns)
        self.assertIn("id", df.columns)

    @patch("utils.endpoints.get_sportsradar_data")
    def test_league_hierarchy_flattens_teams(self, mock_get):
        mock_get.return_value = {
            "leagues": [
                {
                    "alias": "NL",
                    "divisions": [
                        {
                            "alias": "W",
                            "teams": [
                                {"name": "Dodgers", "market": "Los Angeles", "abbr": "LAD", "id": "t1"}
                            ]
                        }
                    ]
                }
            ]
        }
        df = get_league_data(self.config, "league_hierarchy")
        self.assertIsInstance(df, pd.DataFrame)
        self.assertFalse(df.empty)
        self.assertIn("name", df.columns)
        self.assertIn("market", df.columns)

    @patch("utils.endpoints.get_sportsradar_data")
    def test_depth_chart_nested(self, mock_get):
        mock_get.return_value = {
            "teams": [
                {
                    "name": "Rockies",
                    "players": [{"id": "p1", "full_name": "Player One"}],
                    "positions": [
                        {"position": "C", "players": [{"id": "p2", "full_name": "Player Two"}]}
                    ]
                }
            ]
        }
        df = get_league_data(self.config, "league_depth_chart")
        self.assertIsInstance(df, pd.DataFrame)
        self.assertFalse(df.empty)
        # ensure at least one expected player column exists
        self.assertTrue(any(col in df.columns for col in ["id", "full_name", "player_id"]))

    def test_unknown_endpoint_returns_empty(self):
        df = get_league_data(self.config, "nonexistent")
        self.assertIsInstance(df, pd.DataFrame)
        self.assertTrue(df.empty)

class TestGetSeasonData(unittest.TestCase):
    def setUp(self):
        self.season = "2024"
        self.default_cfg = {
            "CREDENTIALS": {"API_KEY": "TESTKEY", "ACCESS_LEVEL": "trial", "LANGUAGE_CODE": "en"},
            "DEFAULTS": {"SEASON_TYPE": "REG"},
            "ENDPOINTS": {
                "Season": {
                    "seasonal_awards": "https://api.test/seasons/{season}/{season_type}/awards.json",
                    "standings": "https://api.test/seasons/{season}/{season_type}/standings.json"
                }
            }
        }

    def test_seasonal_awards_uses_awards_flattener(self):
        cfg = self.default_cfg.copy()
        sample_records = [{"award_name": "Gold Glove", "recipient_name": "Player One"}]
        with patch("utils.endpoints.get_sportsradar_data", return_value={"awards": []}) as mock_get:
            with patch("utils.endpoints.flatten_season_awards", return_value=sample_records) as mock_flat:
                df = get_season_data(self.season, cfg, "seasonal_awards", season_type="REG")
        self.assertIsInstance(df, pd.DataFrame)
        self.assertFalse(df.empty)
        self.assertIn("award_name", df.columns)
        self.assertEqual(df.iloc[0]["award_name"], "Gold Glove")

    def test_standings_uses_rankings_flattener(self):
        cfg = self.default_cfg.copy()
        sample_rankings = [{"name": "Tigers", "wins": 90, "losses": 72}]
        with patch("utils.endpoints.get_sportsradar_data", return_value={"season": {"leagues": []}}) as mock_get:
            with patch("utils.endpoints.flatten_season_rankings", return_value=sample_rankings) as mock_flat:
                df = get_season_data(self.season, cfg, "standings", season_type="REG")
        self.assertIsInstance(df, pd.DataFrame)
        self.assertFalse(df.empty)
        self.assertIn("name", df.columns)
        self.assertEqual(df.iloc[0]["name"], "Tigers")

    def test_missing_endpoint_returns_empty_df(self):
        cfg = {
            "CREDENTIALS": {"API_KEY": "TESTKEY"},
            "ENDPOINTS": {}
        }
        df = get_season_data(self.season, cfg, "standings", season_type="REG")
        self.assertIsInstance(df, pd.DataFrame)
        self.assertTrue(df.empty)

    def test_exception_in_request_returns_empty_df(self):
        cfg = self.default_cfg.copy()
        with patch("utils.endpoints.get_sportsradar_data", side_effect=Exception("boom")):
            df = get_season_data(self.season, cfg, "standings", season_type="REG")
        self.assertIsInstance(df, pd.DataFrame)
        self.assertTrue(df.empty)

if __name__ == "__main__":
    unittest.main()
