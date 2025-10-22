import unittest
from utils.helpers import *

class TestBuildFullUrl(unittest.TestCase):
    def setUp(self):
        self.creds = {"ACCESS_LEVEL": "trial", "LANGUAGE_CODE": "en"}

    def test_basic_substitution(self):
        base = "https://api.test/{access_level}/{language_code}/resource.json"
        url = build_full_url(base, self.creds)
        self.assertEqual(url, "https://api.test/trial/en/resource.json")

    def test_date_placeholders(self):
        base = "https://api.test/{access_level}/games/{year}/{month}/{day}/summary.json"
        url = build_full_url(base, self.creds, year="2024", month="07", day="05")
        self.assertEqual(url, "https://api.test/trial/games/2024/07/05/summary.json")

    def test_season_and_season_type(self):
        base = "https://api.test/seasons/{season}/{season_type}/rankings.json"
        url = build_full_url(base, self.creds, season="2024", season_type="REG")
        self.assertEqual(url, "https://api.test/seasons/2024/REG/rankings.json")

    def test_extra_path_vars_override(self):
        base = "https://api.test/{access_level}/{language_code}/v{version}/resource.json"
        url = build_full_url(base, self.creds, version="2")
        self.assertEqual(url, "https://api.test/trial/en/v2/resource.json")

class TestFlattenNested(unittest.TestCase):
    def test_leaf_dict_returns_single_record(self):
        data = {"a": 1, "b": 2}
        records = flatten_nested(data)
        self.assertIsInstance(records, list)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0], {"a": 1, "b": 2})

    def test_list_of_dicts_produces_multiple_records(self):
        data = [{"id": "x"}, {"id": "y"}]
        records = flatten_nested(data)
        self.assertEqual(len(records), 2)
        self.assertCountEqual([r["id"] for r in records], ["x", "y"])

    def test_nested_structure_preserves_parent_context(self):
        data = {
            "meta": {"season": 2024},
            "league": {
                "league_id": "L1",
                "divisions": [
                    {
                        "division_alias": "W",
                        "teams": [
                            {"team_name": "Dodgers", "team_id": "t1"}
                        ]
                    }
                ]
            }
        }
        records = flatten_nested(data)
        # Expect at least two records: one from meta (season) and one from the team leaf
        self.assertTrue(any("team_id" in r for r in records))
        team_rec = next(r for r in records if r.get("team_id") == "t1")
        self.assertEqual(team_rec["team_name"], "Dodgers")
        self.assertEqual(team_rec["division_alias"], "W")
        self.assertEqual(team_rec["league_id"], "L1")

    def test_non_dict_or_list_returns_empty(self):
        records = flatten_nested("not-a-structure")
        self.assertEqual(records, [])

class TestFlattenTeamsHierarchy(unittest.TestCase):
    def test_simple_teams_list(self):
        data = {"teams": [{"name": "Tigers", "market": "Detroit", "abbr": "DET", "id": "t1"}]}
        records = flatten_teams_hierarchy(data)
        self.assertIsInstance(records, list)
        self.assertEqual(len(records), 1)
        rec = records[0]
        self.assertEqual(rec.get("name"), "Tigers")
        self.assertEqual(rec.get("market"), "Detroit")
        self.assertEqual(rec.get("abbr"), "DET")
        self.assertEqual(rec.get("id"), "t1")

    def test_nested_league_division_includes_league_context(self):
        data = {
            "league": {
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
        }
        records = flatten_teams_hierarchy(data)
        self.assertEqual(len(records), 1)
        rec = records[0]
        # team fields present
        self.assertEqual(rec.get("name"), "Dodgers")
        # league context should be included as a dict under 'league'
        self.assertIn("league", rec)
        self.assertIsInstance(rec["league"], dict)
        self.assertEqual(rec["league"].get("alias"), "NL")

    def test_list_of_structures(self):
        data = [
            {"teams": [{"name": "A", "id": "a1"}]},
            {"teams": [{"name": "B", "id": "b1"}]}
        ]
        records = flatten_teams_hierarchy(data)
        self.assertEqual(len(records), 2)
        names = {r["name"] for r in records}
        self.assertSetEqual(names, {"A", "B"})

    def test_non_dict_or_list_returns_empty(self):
        self.assertEqual(flatten_teams_hierarchy("not-structure"), [])
        self.assertEqual(flatten_teams_hierarchy(123), [])

class TestFlattenSeasonRankings(unittest.TestCase):
    def test_simple_teams_list_includes_rank_fields(self):
        data = {
            "teams": [
                {"name": "Tigers", "id": "t1", "rank": {"division": 1, "league": 5}}
            ]
        }
        records = flatten_season_rankings(data)
        self.assertIsInstance(records, list)
        self.assertEqual(len(records), 1)
        rec = records[0]
        self.assertEqual(rec.get("name"), "Tigers")
        self.assertEqual(rec.get("id"), "t1")
        self.assertIn("rank_division", rec)
        self.assertIn("rank_league", rec)
        self.assertEqual(rec["rank_division"], 1)
        self.assertEqual(rec["rank_league"], 5)

    def test_nested_league_division_propagates_context_and_ranks(self):
        data = {
            "league": {
                "alias": "NL",
                "divisions": [
                    {
                        "alias": "W",
                        "teams": [
                            {"name": "Dodgers", "market": "Los Angeles", "abbr": "LAD", "id": "t1",
                             "rank": {"division": 1, "league": 3}}
                        ]
                    }
                ]
            }
        }
        records = flatten_season_rankings(data)
        self.assertEqual(len(records), 1)
        rec = records[0]
        # team fields present
        self.assertEqual(rec.get("name"), "Dodgers")
        self.assertEqual(rec.get("id"), "t1")
        # rank fields flattened
        self.assertEqual(rec.get("rank_division"), 1)
        self.assertEqual(rec.get("rank_league"), 3)
        # parent league context should appear (either as nested dict or flattened keys)
        self.assertTrue("league" in rec or "alias" in rec or "market" in rec)

    def test_list_of_structures_produces_multiple_records(self):
        data = [
            {"teams": [{"name": "A", "id": "a1", "rank": {"division": 1}}]},
            {"teams": [{"name": "B", "id": "b1", "rank": {"division": 2}}]}
        ]
        records = flatten_season_rankings(data)
        self.assertEqual(len(records), 2)
        ids = {r["id"] for r in records}
        self.assertSetEqual(ids, {"a1", "b1"})

    def test_non_dict_or_list_returns_empty(self):
        self.assertEqual(flatten_season_rankings("not-structure"), [])
        self.assertEqual(flatten_season_rankings(123), [])

class TestFlattenSeasonAwards(unittest.TestCase):
    def test_basic_award_with_recipient(self):
        data = {
            "league": {"alias": "MLB", "name": "Major League Baseball", "id": "L1"},
            "season": {"id": "S1", "year": 2024, "type": "REG"},
            "awards": [
                {
                    "award": {
                        "name": "NL Gold Glove",
                        "description": "Best defender",
                        "type": "Player",
                        "effective_date": "2024-11-03",
                        "awarded_time_frequency": "annual",
                        "awarded_time_period": "2024",
                        "id": "a1",
                        "recipients": [
                            {
                                "level": "winner",
                                "team": {"name": "Giants", "market": "San Francisco", "abbr": "SF", "id": "t2"},
                                "name": "Patrick Bailey",
                                "position": "C",
                                "id": "p1"
                            }
                        ]
                    }
                }
            ]
        }
        records = flatten_season_awards(data)
        self.assertIsInstance(records, list)
        self.assertEqual(len(records), 1)
        rec = records[0]
        # top-level context
        self.assertEqual(rec.get("league_alias"), "MLB")
        self.assertEqual(rec.get("season_year"), 2024)
        # award fields
        self.assertEqual(rec.get("award_name"), "NL Gold Glove")
        self.assertEqual(rec.get("award_id"), "a1")
        # recipient fields
        self.assertEqual(rec.get("recipient_name"), "Patrick Bailey")
        self.assertEqual(rec.get("recipient_position"), "C")
        # recipient team fields flattened
        self.assertEqual(rec.get("recipient_team_name"), "Giants")
        self.assertEqual(rec.get("recipient_team_id"), "t2")

    def test_award_with_no_recipients_emits_row(self):
        data = {
            "league": {"alias": "MLB"},
            "season": {"year": 2024},
            "awards": [
                {"award": {"name": "Special Award", "id": "a2"}}
            ]
        }
        records = flatten_season_awards(data)
        self.assertIsInstance(records, list)
        self.assertEqual(len(records), 1)
        rec = records[0]
        self.assertEqual(rec.get("award_name"), "Special Award")
        # no recipient keys present
        self.assertFalse(any(k.startswith("recipient_") for k in rec.keys()))

    def test_multiple_awards_and_recipients(self):
        data = {
            "league": {"alias": "MLB"},
            "season": {"year": 2024},
            "awards": [
                {
                    "award": {
                        "name": "Award A",
                        "id": "aA",
                        "recipients": [
                            {"name": "Alice", "id": "pA1"},
                            {"name": "Aaron", "id": "pA2"}
                        ]
                    }
                },
                {
                    "award": {
                        "name": "Award B",
                        "id": "aB",
                        "recipients": [
                            {"name": "Bob", "id": "pB1"}
                        ]
                    }
                }
            ]
        }
        records = flatten_season_awards(data)
        self.assertEqual(len(records), 3)
        names = {r.get("recipient_name") for r in records}
        self.assertSetEqual(names, {"Alice", "Aaron", "Bob"})

    def test_non_dict_or_list_returns_empty(self):
        self.assertEqual(flatten_season_awards("not-a-dict"), [])
        self.assertEqual(flatten_season_awards(123), [])

if __name__ == "__main__":
    unittest.main()