"""
# Calendar.py
# Implementation of a simulated calendar schedule for dynamic employee availability
# Author: Orlando
"""

import time
from Log import *

try:
    ticks_ms = time.ticks_ms
except AttributeError:
    ticks_ms = lambda: int(time.time() * 1000)


class Calendar:
    """
    A simulated calendar for automatically managing administrator availability.
    Cycles through a predefined list of availability statuses based on elapsed time.

    Parameters:
    ----------
    schedule : list
        List of availability status strings (e.g., ["Available", "Busy", "Away"])

    Examples:
    ---------
    1. cal = Calendar(["Available", "Busy", "Away"])
       status = cal.getCurrentStatus()
    """

    SLOT_DURATION_MS = 15000  # Duration of each simulated status slot (15 seconds)

    def __init__(self, schedule):
        """
        Initialize the Calendar with a sequence of scheduled statuses.

        Parameters:
        ----------
        schedule : list
            List of status strings
        """
        self._schedule = list(schedule) if schedule else ["Available"]
        Log.i(f"Calendar initialized with {len(self._schedule)} slots: {self._schedule}")

    def getCurrentStatus(self):
        """
        Calculate and return the current availability status from the schedule
        based on system elapsed time.

        Returns:
        -------
        str
            Current status string from the schedule
        """
        slot_index = (ticks_ms() // self.SLOT_DURATION_MS) % len(self._schedule)
        status = self._schedule[slot_index]
        return status


if __name__ == "__main__":
    Log.i("Starting Calendar unit test")
    test_schedule = ["Available", "Busy", "Away"]
    calendar = Calendar(test_schedule)

    status = calendar.getCurrentStatus()
    Log.i(f"Current calendar status: {status}")
    assert status in test_schedule, f"Expected status in {test_schedule}, got {status}"

    Log.i("Testing complete - Calendar tests passed")

