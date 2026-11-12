"""
# main.py
# Application entry point for the Customer Satisfaction Kiosk.
# Instantiates FeedbackController and starts the kiosk main loop.
# Author: OrlandoDaGoat
"""

from Log import *
from FeedbackController import FeedbackController

Log.level = INFO   # Set to DEBUG to see full state-transition trace

if __name__ == "__main__":
    Log.i("=== Satisfaction Kiosk Starting ===")
    controller = FeedbackController()
    try:
        controller.run()
    except KeyboardInterrupt:
        Log.i("Shutdown requested.")
    finally:
        controller.stop()
        Log.i("=== Kiosk Offline ===")

