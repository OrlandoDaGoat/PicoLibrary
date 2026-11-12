"""
# FeedbackStats.py
# Data model for tracking customer satisfaction kiosk feedback statistics.
# Encapsulates positive/negative vote counts, satisfaction percentage, and reset.
# Author: OrlandoDaGoat
"""

from Log import *


class FeedbackStats:
    """
    Tracks positive (happy) and negative (unhappy) customer votes.
    Calculates satisfaction percentage and supports full reset.

    Parameters:
    ----------
    None

    Examples:
    ---------
    1. Tallying votes:
        stats = FeedbackStats()
        stats.add_happy()
        stats.add_unhappy()
        print(stats.get_total_count())       # 2
        print(stats.calculate_percentage())  # 50.0

    2. Zero-vote safe usage:
        stats = FeedbackStats()
        print(stats.calculate_percentage())  # 0.0  (no ZeroDivisionError)
    """

    def __init__(self):
        Log.i("FeedbackStats: init")
        self._happy_count = 0
        self._unhappy_count = 0

    def add_happy(self):
        """Increment positive vote count by 1."""
        self._happy_count += 1
        Log.i(f"FeedbackStats: happy={self._happy_count}")

    def add_unhappy(self):
        """Increment negative vote count by 1."""
        self._unhappy_count += 1
        Log.i(f"FeedbackStats: unhappy={self._unhappy_count}")

    def get_happy_count(self):
        """Return positive vote count."""
        return self._happy_count

    def get_unhappy_count(self):
        """Return negative vote count."""
        return self._unhappy_count

    def get_total_count(self):
        """Return total votes cast."""
        return self._happy_count + self._unhappy_count

    def calculate_percentage(self):
        """
        Return satisfaction as a float percentage (0.0–100.0).
        Returns 0.0 when no votes have been cast.
        """
        total = self.get_total_count()
        if total == 0:
            return 0.0
        return (self._happy_count / total) * 100.0

    def reset(self):
        """Reset all vote counts to zero."""
        Log.i("FeedbackStats: reset")
        self._happy_count = 0
        self._unhappy_count = 0


if __name__ == "__main__":
    Log.i("FeedbackStats self-test starting...")
    s = FeedbackStats()

    assert s.get_total_count() == 0
    assert s.calculate_percentage() == 0.0
    Log.i("Test 1 passed: zero-vote init")

    s.add_happy(); s.add_happy()
    assert s.calculate_percentage() == 100.0
    Log.i("Test 2 passed: 2 happy = 100%")

    s.add_unhappy(); s.add_unhappy()
    assert s.calculate_percentage() == 50.0
    Log.i("Test 3 passed: 2+2 = 50%")

    s.reset()
    assert s.get_total_count() == 0 and s.calculate_percentage() == 0.0
    Log.i("Test 4 passed: reset")

    Log.i("Testing complete - all checks passed")

