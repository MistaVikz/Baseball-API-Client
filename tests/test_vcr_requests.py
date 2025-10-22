import os
import unittest
import vcr

from utils.io import load_config
from utils.helpers import build_full_url
from utils.endpoints import get_sportsradar_data

# Use 'once' when recording (when RECORD_VCR=1). Otherwise do 'none' to avoid live calls.
record_mode = "once" if os.getenv("RECORD_VCR") == "1" else "none"
my_vcr = vcr.VCR(cassette_library_dir="tests/cassettes", record_mode=record_mode)

class TestVcrDailyIntegration(unittest.TestCase):
    @my_vcr.use_cassette("schedule_2024_07_05.yaml")
    def test_record_or_replay_daily_schedule(self):
        """
        This test will:
          - record a real call when RECORD_VCR=1 and cassette missing (record_mode='once')
          - replay the recorded cassette when RECORD_VCR is not set (record_mode='none')
        """
        cfg = load_config()  # uses your config/mlb_config.json by default
        # adjust endpoint key + date to match an endpoint you have configured
        endpoints = cfg.get("ENDPOINTS", {})
        # try to find a daily schedule endpoint in config
        daily_map = None
        for sec_name, sec in endpoints.items():
            if isinstance(sec, dict) and any(k.lower() == "schedule" for k in sec.keys()):
                daily_map = sec
                break
        if not daily_map:
            self.skipTest("No schedule endpoint configured in ENDPOINTS; skip live/replay test")

        endpoint_template = daily_map.get("schedule") or daily_map.get("Schedule")
        # choose a small, deterministic date used across runs
        year, month, day = "2024", "07", "05"
        url = build_full_url(endpoint_template, cfg["CREDENTIALS"], year=year, month=month, day=day)

        api_key = cfg["CREDENTIALS"]["API_KEY"]
        data = get_sportsradar_data(url, api_key)

        # Basic assertion to ensure response shape is as expected
        self.assertIsInstance(data, dict)
        # Expect either top-level "games" or "league"->"games"
        has_games = ("games" in data) or ("league" in data and isinstance(data.get("league"), dict) and "games" in data["league"])
        self.assertTrue(has_games, "Expected 'games' in response (top-level or under 'league')")

class TestVcrTransactionsIntegration(unittest.TestCase):
    @my_vcr.use_cassette("transactions_2024_07_05.yaml")
    def test_record_or_replay_transactions(self):
        cfg = load_config()  # loads config/mlb_config.json by default
        endpoints = cfg.get("ENDPOINTS", {}) or {}

        # Find a transactions endpoint (case-insensitive search)
        endpoint_template = None
        for sec in endpoints.values():
            if isinstance(sec, dict):
                for k, v in sec.items():
                    if k.lower() == "transactions":
                        endpoint_template = v
                        break
            if endpoint_template:
                break

        if not endpoint_template:
            self.skipTest("No transactions endpoint configured in ENDPOINTS; skipping live/replay test")

        # deterministic date for cassette
        year, month, day = "2024", "07", "05"
        url = build_full_url(endpoint_template, cfg["CREDENTIALS"], year=year, month=month, day=day)
        api_key = cfg["CREDENTIALS"]["API_KEY"]

        data = get_sportsradar_data(url, api_key)

        # Basic assertions: response should be a dict and contain transactions in some form
        self.assertIsInstance(data, dict)
        has_tx = False
        if isinstance(data.get("transactions"), list):
            has_tx = True
        elif isinstance(data.get("players"), list):
            # players with per-player transactions
            for p in data.get("players", []):
                if isinstance(p.get("transactions"), list) and p.get("transactions"):
                    has_tx = True
                    break
        elif isinstance(data.get("league"), dict) and isinstance(data["league"].get("transactions"), list):
            has_tx = True
        else:
            # fallback: look for any top-level list whose items look like transactions
            for v in data.values():
                if isinstance(v, list) and v and isinstance(v[0], dict):
                    keys = set(v[0].keys())
                    if {"desc", "transaction_type"}.intersection(keys) or ("id" in keys and "desc" in keys):
                        has_tx = True
                        break

        self.assertTrue(has_tx, "Expected transactions data (top-level, league, players->transactions, or fallback)")

class TestVcrLeagueIntegration(unittest.TestCase):
    @my_vcr.use_cassette("league_injuries.yaml")
    def test_record_or_replay_league_injuries(self):
        cfg = load_config()
        endpoints = cfg.get("ENDPOINTS", {}) or {}

        # find injuries endpoint (case-insensitive)
        endpoint_template = None
        for sec in endpoints.values():
            if isinstance(sec, dict):
                for k, v in sec.items():
                    if k.lower() == "injuries":
                        endpoint_template = v
                        break
            if endpoint_template:
                break

        if not endpoint_template:
            self.skipTest("No 'injuries' endpoint configured in ENDPOINTS; skipping test")

        url = build_full_url(endpoint_template, cfg["CREDENTIALS"])
        api_key = cfg["CREDENTIALS"]["API_KEY"]

        data = get_sportsradar_data(url, api_key)

        self.assertIsInstance(data, dict)

        # Accept several common shapes: top-level "injuries", "league"->"injuries",
        # or a top-level list/dict that looks like injury items.
        has_injuries = False
        if isinstance(data.get("injuries"), list):
            has_injuries = True
        elif isinstance(data.get("league"), dict) and isinstance(data["league"].get("injuries"), list):
            has_injuries = True
        else:
            for v in data.values():
                if isinstance(v, list) and v and isinstance(v[0], dict):
                    keys = set(v[0].keys())
                    if {"player", "injury", "status"}.intersection(keys) or "id" in keys:
                        has_injuries = True
                        break

        self.assertTrue(has_injuries, "Expected injuries data in response (top-level or under 'league')")

class TestVcrSeasonalIntegration(unittest.TestCase):
    @my_vcr.use_cassette("season_standings_2024_REG.yaml")
    def test_record_or_replay_season_standings(self):
        cfg = load_config()
        endpoints = cfg.get("ENDPOINTS", {}) or {}

        # find standings endpoint (case-insensitive search across all sections)
        endpoint_template = None
        for sec in endpoints.values():
            if isinstance(sec, dict):
                for k, v in sec.items():
                    if k.lower() == "standings":
                        endpoint_template = v
                        break
            if endpoint_template:
                break

        if not endpoint_template:
            self.skipTest("No 'standings' endpoint configured in ENDPOINTS; skipping test")

        # deterministic season used for cassette
        season = "2024"
        season_type = cfg.get("DEFAULTS", {}).get("SEASON_TYPE", "REG")

        url = build_full_url(endpoint_template, cfg["CREDENTIALS"], season=season, season_type=season_type)
        api_key = cfg["CREDENTIALS"]["API_KEY"]

        data = get_sportsradar_data(url, api_key)

        self.assertIsInstance(data, dict)

        # Accept several common shapes: nested leagues -> divisions -> teams, top-level 'standings', or 'leagues'
        has_standings = False

        # common nested structure: league -> season -> leagues -> divisions -> teams
        if isinstance(data.get("league"), dict):
            season_block = data["league"].get("season") or data.get("season")
            if isinstance(season_block, dict) and season_block.get("leagues"):
                has_standings = True

        # top-level season/standings keys
        if not has_standings:
            if isinstance(data.get("season"), dict) and data["season"].get("leagues"):
                has_standings = True
        if not has_standings and "standings" in data:
            has_standings = True
        if not has_standings and isinstance(data.get("leagues"), list):
            has_standings = True

        # fallback: look for any list of dicts that contains team-like keys
        if not has_standings:
            for v in data.values():
                if isinstance(v, list) and v and isinstance(v[0], dict):
                    keys = set(v[0].keys())
                    if {"name", "id", "wins", "losses"}.intersection(keys):
                        has_standings = True
                        break

        self.assertTrue(has_standings, "Expected season standings data in response (nested leagues/divisions/teams or 'standings')")


if __name__ == "__main__":
    unittest.main()