"""
data_ingester.py - Synthetic dataset cleaning and ingestion

Per design doc §3.5 and §6.1, the DataIngester class is responsible for
reading the raw synthetic dataset CSVs, validating each record, and
producing a stream of clean records ready to insert into the platform's
data structures. Bad data (missing fields, negative scores, malformed
rows, etc.) is logged and skipped so it never reaches a query path.

The cleaning rules below correspond directly to the noise types described
in design doc §1.6 ("Dataset Description"):
  - missing display_name        -> filled from username
  - duplicate player IDs        -> keep first, skip rest
  - missing country fields      -> filled with "Unknown"
  - missing end_time            -> filled with start_time
  - null / negative scores      -> session rejected
  - inconsistent timestamps     -> kept as-is (string), validation deferred

Lab: ECE 3822 Final Project — The Arcade
Author: Chuqi Zhang
"""

import os


# ---------------------------------------------------------------------------
# Skip-reason constants — used so the caller can analyse rejection patterns
# ---------------------------------------------------------------------------
REASON_EMPTY_PLAYER_ID    = "empty_player_id"
REASON_EMPTY_USERNAME     = "empty_username"
REASON_EMPTY_PASSWORD     = "empty_password"
REASON_DUPLICATE_PLAYER   = "duplicate_player_id"
REASON_EMPTY_SESSION_ID   = "empty_session_id"
REASON_NULL_SCORE         = "null_or_invalid_score"
REASON_NEGATIVE_SCORE     = "negative_score"
REASON_MISSING_END_TIME   = "missing_end_time_filled"   # warn, not reject
REASON_MISSING_DISPLAY    = "missing_display_filled"    # warn, not reject
REASON_MISSING_COUNTRY    = "missing_country_filled"    # warn, not reject


class DataIngester:
    """Cleans and validates raw CSV data before it reaches a data structure.

    Usage:
        ingester = DataIngester()
        for player_dict in ingester.load_players("data/players.csv"):
            # player_dict is guaranteed to have non-empty player_id,
            # username, password, display_name, and country.
            ...

        for session_dict in ingester.load_sessions("data/sessions.csv"):
            # session_dict is guaranteed to have non-empty session_id,
            # numeric non-negative score, and end_time (filled if missing).
            ...

        # After ingestion, the caller can inspect what was rejected:
        ingester.print_summary()
    """

    def __init__(self):
        # Counters per skip reason, keyed by REASON_* constants above.
        # Using a plain dict here is fine — DataIngester itself is only
        # used at startup, not in any query path, so it's not bound by
        # the "no Python builtins inside data structures" rule.
        self.skip_counts = {}

        # Track player_ids we've already accepted, so we can detect dupes.
        # Reset every time load_players() is called.
        self._seen_player_ids = set()

    # ----- public API -----

    def load_players(self, csv_path):
        """Yield clean player records, one dict per row that passes validation.

        Each yielded dict has keys:
          player_id, username, password, display_name, country

        Rows that cannot be cleaned are skipped and counted in skip_counts.
        """
        self._seen_player_ids = set()

        with open(csv_path, "r", encoding="utf-8") as f:
            header = f.readline().strip()
            cols = self._parse_header(header)

            for line_no, line in enumerate(f, start=2):
                row = self._parse_row(line)
                if row is None:
                    continue

                cleaned = self._clean_player_row(row, cols, line_no)
                if cleaned is None:
                    continue

                yield cleaned

    def load_sessions(self, csv_path):
        """Yield clean session records, one dict per row that passes validation.

        Each yielded dict has keys:
          session_id, player_id, game_id, score, start_time, end_time, outcome

        Rows with null/invalid/negative scores are rejected.
        Rows missing end_time get start_time substituted (logged as a warning).
        """
        with open(csv_path, "r", encoding="utf-8") as f:
            header = f.readline().strip()
            cols = self._parse_header(header)

            for line_no, line in enumerate(f, start=2):
                row = self._parse_row(line)
                if row is None:
                    continue

                cleaned = self._clean_session_row(row, cols, line_no)
                if cleaned is None:
                    continue

                yield cleaned

    def print_summary(self):
        """Print a human-readable summary of what was rejected and why.

        Useful for debugging the dataset and for the final report's
        data cleaning section.
        """
        if not self.skip_counts:
            print("[DataIngester] No records were skipped or fixed up.")
            return

        print("[DataIngester] Cleaning summary:")
        for reason in sorted(self.skip_counts.keys()):
            count = self.skip_counts[reason]
            print(f"  {reason:30s} {count:>6} records")

    def get_skip_summary(self):
        """Return a copy of the skip-counts dict for programmatic inspection."""
        return dict(self.skip_counts)

    # ----- internal helpers -----

    def _record_skip(self, reason):
        """Increment the counter for a given skip reason."""
        self.skip_counts[reason] = self.skip_counts.get(reason, 0) + 1

    def _parse_header(self, header_line):
        """Map column names to their index in the CSV.

        Returns a dict like {"player_id": 0, "username": 1, ...}.
        Tolerant of extra/missing columns — only the known names are mapped.
        """
        cols = {}
        names = [name.strip().lower() for name in header_line.split(",")]
        for idx, name in enumerate(names):
            cols[name] = idx
        return cols

    def _parse_row(self, line):
        """Split a CSV line into a list of cell values.

        Returns None if the line is empty/whitespace-only.
        Naive splitter — adequate for our synthetic dataset which contains
        no embedded commas. A real-world ingester would use the csv module.
        """
        line = line.rstrip("\r\n")
        if line.strip() == "":
            return None
        return [cell.strip() for cell in line.split(",")]

    def _get_field(self, row, cols, name):
        """Safely look up a column by name. Returns "" if column or row is short."""
        idx = cols.get(name)
        if idx is None or idx >= len(row):
            return ""
        return row[idx]

    def _clean_player_row(self, row, cols, line_no):
        """Apply player validation rules. Returns clean dict or None to skip."""
        player_id    = self._get_field(row, cols, "player_id")
        username     = self._get_field(row, cols, "username")
        password     = self._get_field(row, cols, "password")
        display_name = self._get_field(row, cols, "display_name")
        country      = self._get_field(row, cols, "country")

        # Reject: missing primary key
        if player_id == "":
            self._record_skip(REASON_EMPTY_PLAYER_ID)
            return None

        # Reject: missing username (would break login)
        if username == "":
            self._record_skip(REASON_EMPTY_USERNAME)
            return None

        # Reject: missing password (would break authentication)
        if password == "":
            self._record_skip(REASON_EMPTY_PASSWORD)
            return None

        # Reject: duplicate player_id (keep first occurrence)
        if player_id in self._seen_player_ids:
            self._record_skip(REASON_DUPLICATE_PLAYER)
            return None
        self._seen_player_ids.add(player_id)

        # Repair: missing display_name -> use username
        if display_name == "":
            display_name = username
            self._record_skip(REASON_MISSING_DISPLAY)

        # Repair: missing country -> "Unknown"
        if country == "":
            country = "Unknown"
            self._record_skip(REASON_MISSING_COUNTRY)

        return {
            "player_id":    player_id,
            "username":     username.lower(),
            "password":     password,
            "display_name": display_name,
            "country":      country,
        }

    def _clean_session_row(self, row, cols, line_no):
        """Apply session validation rules. Returns clean dict or None to skip."""
        session_id  = self._get_field(row, cols, "session_id")
        player_id   = self._get_field(row, cols, "player_id")
        game_id     = self._get_field(row, cols, "game_id")
        score_text  = self._get_field(row, cols, "score")
        start_time  = self._get_field(row, cols, "start_time")
        end_time    = self._get_field(row, cols, "end_time")
        outcome     = self._get_field(row, cols, "outcome")

        # Reject: missing session primary key
        if session_id == "":
            self._record_skip(REASON_EMPTY_SESSION_ID)
            return None

        # Reject: score that won't parse
        try:
            score = int(float(score_text))
        except (ValueError, TypeError):
            self._record_skip(REASON_NULL_SCORE)
            return None

        # Reject: negative scores (per design doc — these are noise, not legal data)
        if score < 0:
            self._record_skip(REASON_NEGATIVE_SCORE)
            return None

        # Repair: missing end_time -> use start_time (zero-duration session)
        if end_time == "" and start_time != "":
            end_time = start_time
            self._record_skip(REASON_MISSING_END_TIME)

        return {
            "session_id": session_id,
            "player_id":  player_id,
            "game_id":    game_id,
            "score":      score,
            "start_time": start_time,
            "end_time":   end_time,
            "outcome":    outcome,
        }