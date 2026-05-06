"""
test_data_ingester.py - Unit tests for the DataIngester class

Validates that all 8 documented edge-case behaviours from design doc §6.1
are handled correctly:
  - empty player_id     -> reject
  - empty username      -> reject
  - empty password      -> reject
  - duplicate player_id -> keep first, reject rest
  - empty session_id    -> reject
  - non-numeric score   -> reject
  - negative score      -> reject
  - missing end_time    -> repair (use start_time), keep record

Run from project root:
    python -m unittest tests.test_data_ingester
"""

import os
import sys
import tempfile
import unittest

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, PROJECT_ROOT)

from platform_server.data_ingester import (
    DataIngester,
    REASON_EMPTY_PLAYER_ID,
    REASON_EMPTY_USERNAME,
    REASON_EMPTY_PASSWORD,
    REASON_DUPLICATE_PLAYER,
    REASON_EMPTY_SESSION_ID,
    REASON_NULL_SCORE,
    REASON_NEGATIVE_SCORE,
    REASON_MISSING_END_TIME,
    REASON_MISSING_DISPLAY,
    REASON_MISSING_COUNTRY,
)


def write_temp_csv(content):
    """Write content to a temp CSV and return its path."""
    fd, path = tempfile.mkstemp(suffix='.csv', text=True)
    with os.fdopen(fd, 'w', encoding='utf-8') as f:
        f.write(content)
    return path


class TestPlayerIngestion(unittest.TestCase):
    """Player-row validation tests."""

    def test_clean_record_passes_through(self):
        path = write_temp_csv(
            "player_id,username,password,display_name,country\n"
            "p001,alice,pw,Alice,USA\n"
        )
        ingester = DataIngester()
        results = list(ingester.load_players(path))
        os.unlink(path)
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]['player_id'], 'p001')
        self.assertEqual(results[0]['username'], 'alice')

    def test_empty_player_id_rejected(self):
        path = write_temp_csv(
            "player_id,username,password,display_name,country\n"
            ",alice,pw,Alice,USA\n"
        )
        ingester = DataIngester()
        results = list(ingester.load_players(path))
        os.unlink(path)
        self.assertEqual(len(results), 0)
        self.assertEqual(ingester.get_skip_summary().get(REASON_EMPTY_PLAYER_ID), 1)

    def test_empty_username_rejected(self):
        path = write_temp_csv(
            "player_id,username,password,display_name,country\n"
            "p001,,pw,Alice,USA\n"
        )
        ingester = DataIngester()
        results = list(ingester.load_players(path))
        os.unlink(path)
        self.assertEqual(len(results), 0)
        self.assertEqual(ingester.get_skip_summary().get(REASON_EMPTY_USERNAME), 1)

    def test_empty_password_rejected(self):
        path = write_temp_csv(
            "player_id,username,password,display_name,country\n"
            "p001,alice,,Alice,USA\n"
        )
        ingester = DataIngester()
        results = list(ingester.load_players(path))
        os.unlink(path)
        self.assertEqual(len(results), 0)
        self.assertEqual(ingester.get_skip_summary().get(REASON_EMPTY_PASSWORD), 1)

    def test_duplicate_player_id_keeps_first(self):
        path = write_temp_csv(
            "player_id,username,password,display_name,country\n"
            "p001,alice,pw,Alice,USA\n"
            "p001,duplicate,pw2,Dup,UK\n"
            "p002,bob,pw,Bob,USA\n"
        )
        ingester = DataIngester()
        results = list(ingester.load_players(path))
        os.unlink(path)
        self.assertEqual(len(results), 2)
        self.assertEqual(results[0]['username'], 'alice')   # first wins
        self.assertEqual(results[1]['username'], 'bob')
        self.assertEqual(ingester.get_skip_summary().get(REASON_DUPLICATE_PLAYER), 1)

    def test_missing_display_name_filled_from_username(self):
        path = write_temp_csv(
            "player_id,username,password,display_name,country\n"
            "p001,alice,pw,,USA\n"
        )
        ingester = DataIngester()
        results = list(ingester.load_players(path))
        os.unlink(path)
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]['display_name'], 'alice')
        self.assertEqual(ingester.get_skip_summary().get(REASON_MISSING_DISPLAY), 1)

    def test_missing_country_filled_with_unknown(self):
        path = write_temp_csv(
            "player_id,username,password,display_name,country\n"
            "p001,alice,pw,Alice,\n"
        )
        ingester = DataIngester()
        results = list(ingester.load_players(path))
        os.unlink(path)
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]['country'], 'Unknown')
        self.assertEqual(ingester.get_skip_summary().get(REASON_MISSING_COUNTRY), 1)


class TestSessionIngestion(unittest.TestCase):
    """Session-row validation tests."""

    def test_clean_session_passes_through(self):
        path = write_temp_csv(
            "session_id,player_id,game_id,score,start_time,end_time,outcome\n"
            "s001,p001,chuqi,95,2026-01-01,2026-01-01,complete\n"
        )
        ingester = DataIngester()
        results = list(ingester.load_sessions(path))
        os.unlink(path)
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]['score'], 95)

    def test_empty_session_id_rejected(self):
        path = write_temp_csv(
            "session_id,player_id,game_id,score,start_time,end_time,outcome\n"
            ",p001,chuqi,95,2026-01-01,2026-01-01,complete\n"
        )
        ingester = DataIngester()
        results = list(ingester.load_sessions(path))
        os.unlink(path)
        self.assertEqual(len(results), 0)
        self.assertEqual(ingester.get_skip_summary().get(REASON_EMPTY_SESSION_ID), 1)

    def test_negative_score_rejected(self):
        path = write_temp_csv(
            "session_id,player_id,game_id,score,start_time,end_time,outcome\n"
            "s001,p001,chuqi,-50,2026-01-01,2026-01-01,complete\n"
        )
        ingester = DataIngester()
        results = list(ingester.load_sessions(path))
        os.unlink(path)
        self.assertEqual(len(results), 0)
        self.assertEqual(ingester.get_skip_summary().get(REASON_NEGATIVE_SCORE), 1)

    def test_non_numeric_score_rejected(self):
        path = write_temp_csv(
            "session_id,player_id,game_id,score,start_time,end_time,outcome\n"
            "s001,p001,chuqi,abc,2026-01-01,2026-01-01,complete\n"
        )
        ingester = DataIngester()
        results = list(ingester.load_sessions(path))
        os.unlink(path)
        self.assertEqual(len(results), 0)
        self.assertEqual(ingester.get_skip_summary().get(REASON_NULL_SCORE), 1)

    def test_empty_score_rejected(self):
        path = write_temp_csv(
            "session_id,player_id,game_id,score,start_time,end_time,outcome\n"
            "s001,p001,chuqi,,2026-01-01,2026-01-01,complete\n"
        )
        ingester = DataIngester()
        results = list(ingester.load_sessions(path))
        os.unlink(path)
        self.assertEqual(len(results), 0)
        self.assertEqual(ingester.get_skip_summary().get(REASON_NULL_SCORE), 1)

    def test_missing_end_time_filled_from_start(self):
        path = write_temp_csv(
            "session_id,player_id,game_id,score,start_time,end_time,outcome\n"
            "s001,p001,chuqi,95,2026-01-01,,complete\n"
        )
        ingester = DataIngester()
        results = list(ingester.load_sessions(path))
        os.unlink(path)
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]['end_time'], '2026-01-01')
        self.assertEqual(ingester.get_skip_summary().get(REASON_MISSING_END_TIME), 1)


class TestMixedDataset(unittest.TestCase):
    """Test ingester on a heterogeneous dataset to verify counts."""

    def test_realistic_noise_mix(self):
        path = write_temp_csv(
            "player_id,username,password,display_name,country\n"
            "p001,alice,pw,Alice,USA\n"      # clean
            "p002,bob,pw,,USA\n"             # missing display
            ",charlie,pw,Charlie,UK\n"       # empty id
            "p004,,pw,Dan,UK\n"              # empty username
            "p005,eve,,Eve,UK\n"             # empty password
            "p001,dup,pw,Dup,IT\n"           # duplicate id
            "p007,frank,pw,Frank,\n"         # missing country
        )
        ingester = DataIngester()
        results = list(ingester.load_players(path))
        os.unlink(path)

        # 3 should pass: alice, bob (display repaired), frank (country repaired)
        self.assertEqual(len(results), 3)

        s = ingester.get_skip_summary()
        self.assertEqual(s.get(REASON_EMPTY_PLAYER_ID), 1)
        self.assertEqual(s.get(REASON_EMPTY_USERNAME), 1)
        self.assertEqual(s.get(REASON_EMPTY_PASSWORD), 1)
        self.assertEqual(s.get(REASON_DUPLICATE_PLAYER), 1)
        self.assertEqual(s.get(REASON_MISSING_DISPLAY), 1)
        self.assertEqual(s.get(REASON_MISSING_COUNTRY), 1)


if __name__ == '__main__':
    unittest.main()