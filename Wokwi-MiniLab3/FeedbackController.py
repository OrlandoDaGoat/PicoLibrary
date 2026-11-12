
"""
# FeedbackController.py
# Central coordinator for the Customer Satisfaction Kiosk.
# Implements the StateModel handler interface and manages all hardware peripherals,
# button event queueing, statistics display, NeoPixel indicators, and alarm subsystem.
# Author: OrlandoDaGoat
"""

import time
from Log import *
from StateModel import StateModel
from Counters import SoftwareTimer
from Button import Button
from Sensors_advanced import UltrasonicSensor
from Displays import LCDDisplay
from LightStrip import LightStrip
from Lights import RED, GREEN
from Buzzer import PassiveBuzzer
from FeedbackStats import FeedbackStats


class FeedbackController:
    """
    Coordinates the kiosk hardware, drives the 4-state customer FSM via StateModel,
    and manages two independent concurrent subsystems:
      - Statistics Mode (LCD override, live updates, Red-button reset)
      - Management Alarm (non-blocking 2-tone buzzer, NeoPixel RED, acknowledgment,
        rearming)

    Button events are enqueued from hardware IRQ context into a preallocated
    bytearray ring buffer (zero heap allocation) and drained in the main loop.

    Parameters:
    ----------
    None

    Examples:
    ---------
    1. Starting the kiosk:
        c = FeedbackController()
        try:
            c.run()
        except KeyboardInterrupt:
            c.stop()
    """

    # Integer codes written into the IRQ-safe ring buffer
    _BTN_GREEN = 1
    _BTN_RED   = 2
    _BTN_STATS = 3
    _BTN_MGR   = 4

    # Satisfaction thresholds
    _LOW_SAT   = 30.0
    _HIGH_SAT  = 85.0

    # Alarm tone frequencies and toggle interval (ms)
    _TONE_A    = 600
    _TONE_B    = 800
    _ALARM_MS  = 300
    _LED_MS    = 3000

    def __init__(self):
        Log.i("FeedbackController: init")

        # Business model
        self._stats = FeedbackStats()

        # Subsystem state
        self._statisticsMode    = False
        self._alarmActive       = False
        self._alertAcknowledged = False
        self._lastAlarmToggle   = 0
        self._currentTone       = self._TONE_A
        self._audioBusyUntil    = 0
        self._awaitingDeparture = False
        self._feedbackLedColor = None
        self._feedbackLedUntil = 0

        # IRQ-safe ring buffer
        self._BUF = 16
        self._buf  = bytearray(self._BUF)
        self._head = 0
        self._tail = 0

        # Hardware peripherals
        Log.i("FeedbackController: connecting hardware")
        self._lcd    = LCDDisplay(sda=0, scl=1)
        self._uss    = UltrasonicSensor(trigger=2, echo=3,
                                        lowActive=True, threshold=10.0)
        self._buzzer = PassiveBuzzer(pin=15, name="Buzzer")
        self._strip  = LightStrip(pin=14, name="SatLED", numleds=8, brightness=0.5)

        # Buttons
        self._btn_green = Button(10, "green", handler=self, lowActive=True)
        self._btn_red   = Button(11, "red", handler=self, lowActive=True)
        self._btn_stats = Button(12, "stats", handler=self, lowActive=True)
        self._btn_mgr   = Button(13, "manager", handler=self, lowActive=True)

        # Timer & State Model
        self._timer = SoftwareTimer(name="cust_timer")
        self._model = StateModel(4, self, debug=False)

        self._model.addTimer(self._timer)

        # Custom events
        self._model.addCustomEvent("customer_detected")
        self._model.addCustomEvent("green_press")
        self._model.addCustomEvent("red_press")

        # Transition table
        self._model.addTransition(0, ["customer_detected"], 1)
        self._model.addTransition(1, ["green_press"], 2)
        self._model.addTransition(1, ["red_press"], 3)
        self._model.addTransition(1, ["cust_timer_timeout"], 0)
        self._model.addTransition(2, ["cust_timer_timeout"], 0)
        self._model.addTransition(3, ["cust_timer_timeout"], 0)

        # Initial hardware state
        self._strip.off()
        self._buzzer.stop()
        Log.i("FeedbackController: ready")

    # Lifecycle

    def run(self):
        """Start the state model main loop."""
        Log.i("FeedbackController: starting run loop")
        self._model.run()

    def stop(self):
        """Cleanly deactivate all hardware and stop the state model."""
        Log.i("FeedbackController: stopping")
        self._model.stop()
        self._buzzer.stop()
        self._strip.off()
        self._lcd.reset()
        self._btn_green.setHandler(None)
        self._btn_red.setHandler(None)
        self._btn_stats.setHandler(None)
        self._btn_mgr.setHandler(None)
        Log.i("FeedbackController: stopped cleanly")

    # Button IRQ callback

    def buttonPressed(self, name):
        if name == "green":
            code = self._BTN_GREEN
        elif name == "red":
            code = self._BTN_RED
        elif name == "stats":
            code = self._BTN_STATS
        else:
            code = self._BTN_MGR

        next_head = (self._head + 1) % self._BUF
        if next_head != self._tail:
            self._buf[self._head] = code
            self._head = next_head

    def buttonReleased(self, name):
        pass

    # StateModel handler interface

    def stateEntered(self, state, event):
        Log.i(f"-> State {state} (event: {event})")

        if state == 0:
            self._showWelcome()

        elif state == 1:
            self._timer.start(5)
            self._showSelection()

        elif state == 2:
            self._stats.add_happy()
            self._timer.start(5)
            self._startFeedbackLED(GREEN)

            self._buzzer.play(1000)
            self._audioBusyUntil = time.ticks_add(time.ticks_ms(), 150)
            self._showHappy()

        elif state == 3:
            self._stats.add_unhappy()
            self._timer.start(5)
            self._startFeedbackLED(RED)

            self._buzzer.play(300)
            self._audioBusyUntil = time.ticks_add(time.ticks_ms(), 250)
            self._showUnhappy()

    def stateLeft(self, state, event):
        Log.i(f"<- State {state} (event: {event})")
        if state in (1, 2, 3):
            self._timer.cancel()
        if state in (2, 3):
            self._awaitingDeparture = True

    def stateEvent(self, state, event):
        return False

    def stateDo(self, state):
        """
        Main-loop body called by StateModel.run() every cycle.
        """
        self._drainQueue()

        if state == 0:
            self._pollSensor()

        # Expire confirmation chime
        if self._audioBusyUntil != 0:
            if time.ticks_diff(self._audioBusyUntil, time.ticks_ms()) <= 0:
                self._buzzer.stop()
                self._audioBusyUntil = 0

        self._updateAlarm()
        self._expireFeedbackLED()

    # Queue draining

    def _drainQueue(self):
        while self._tail != self._head:
            code = self._buf[self._tail]
            self._tail = (self._tail + 1) % self._BUF

            if code == self._BTN_STATS:
                self._toggleStats()

            elif code == self._BTN_MGR:
                self._acknowledgeAlarm()

            elif code == self._BTN_GREEN:
                if self._model._curState == 1:
                    self._model.processEvent("green_press")

            elif code == self._BTN_RED:
                if self._statisticsMode:
                    self._resetStats()
                elif self._model._curState == 1:
                    self._model.processEvent("red_press")

    # Sensor polling with departure latch

    def _pollSensor(self):
        d = self._uss.distance()
        if self._awaitingDeparture:
            if d > 10.0 or d == -1:
                self._awaitingDeparture = False
        else:
            if 0.0 < d <= 10.0:
                self._awaitingDeparture = True
                self._model.processEvent("customer_detected")

    # Statistics subsystem

    def _toggleStats(self):
        self._statisticsMode = not self._statisticsMode
        Log.i(f"Stats mode: {self._statisticsMode}")
        if self._statisticsMode:
            self._showStats()
        else:
            self._restoreScreen()

    def _resetStats(self):
        Log.i("FeedbackController: stats reset")
        self._stats.reset()
        self._alarmActive = False
        self._alertAcknowledged = False
        self._audioBusyUntil = 0
        self._feedbackLedColor = None
        self._feedbackLedUntil = 0
        self._buzzer.stop()
        self._updateLights()
        self._showStats()

    def _showStats(self):
        happy   = self._stats.get_happy_count()
        unhappy = self._stats.get_unhappy_count()
        total   = self._stats.get_total_count()
        pct     = self._stats.calculate_percentage()

        sat_str = "N/A" if total == 0 else "{:.0f}%".format(pct)

        if happy > 999 or unhappy > 999 or total > 999:
            l0 = "P:{} N:{}".format(happy, unhappy)
            l1 = "T:{} S:{}".format(total, sat_str)
        else:
            l0 = "Pos:{} Neg:{}".format(happy, unhappy)
            l1 = "Tot:{} Sat:{}".format(total, sat_str)

        # MicroPython-compatible string padding
        self._lcd.showText((l0 + " " * 16)[:16], 0, 0)
        self._lcd.showText((l1 + " " * 16)[:16], 1, 0)

    def _restoreScreen(self):
        cur = self._model._curState
        self._lcd.reset()
        if cur == 0:
            self._showWelcome()
        elif cur == 1:
            self._showSelection()
        elif cur == 2:
            self._showHappy()
        elif cur == 3:
            self._showUnhappy()

    # LCD helpers

    def _showWelcome(self):
        if self._statisticsMode:
            self._showStats()
            return
        self._lcd.reset()
        self._lcd.showText("Welcome!        ", 0, 0)
        self._lcd.showText("                ", 1, 0)

    def _showSelection(self):
        if self._statisticsMode:
            self._showStats()
            return
        self._lcd.reset()
        self._lcd.showText("Rate your visit ", 0, 0)
        self._lcd.showText("Green=+ / Red=- ", 1, 0)

    def _showHappy(self):
        if self._statisticsMode:
            self._showStats()
            return
        self._lcd.reset()
        self._lcd.showText("Thank you!      ", 0, 0)
        self._lcd.showText("                ", 1, 0)

    def _showUnhappy(self):
        if self._statisticsMode:
            self._showStats()
            return
        self._lcd.reset()
        self._lcd.showText("Sorry to hear   ", 0, 0)
        self._lcd.showText("that!           ", 1, 0)

    # NeoPixel satisfaction indicator

    def _startFeedbackLED(self, color):
        """Show the latest rating color for three seconds."""
        self._feedbackLedColor = color
        self._feedbackLedUntil = time.ticks_add(
            time.ticks_ms(), self._LED_MS
        )
        self._updateLights()

    def _expireFeedbackLED(self):
        """Turn off ordinary rating LED after three seconds."""
        if self._feedbackLedColor is not None:
            if time.ticks_diff(
                time.ticks_ms(), self._feedbackLedUntil
            ) >= 0:
                self._feedbackLedColor = None
                self._feedbackLedUntil = 0
                self._updateLights()

    def _updateLights(self):
        total = self._stats.get_total_count()

        if total == 0:
            self._strip.off()
            return

        pct = self._stats.calculate_percentage()

        # Low-satisfaction alarm overrides ordinary feedback LEDs
        if pct < self._LOW_SAT:
            if self._alertAcknowledged:
                self._strip.off()
            else:
                self._strip.setColor(RED)

        elif self._feedbackLedColor is not None:
            self._strip.setColor(self._feedbackLedColor)

        else:
            self._strip.off()

    # Management alarm subsystem

    def _updateAlarm(self):
        # Wait until confirmation chime finishes
        if self._audioBusyUntil != 0:
            if time.ticks_diff(
                self._audioBusyUntil, time.ticks_ms()
            ) > 0:
                return

        total = self._stats.get_total_count()
        pct   = self._stats.calculate_percentage()

        # Rearm alarm when satisfaction recovers
        if self._alertAcknowledged and pct >= self._LOW_SAT:
            self._alertAcknowledged = False
            Log.i("Alarm re-armed (recovery >= 30%)")

        should_alarm = (
            total > 0
            and pct < self._LOW_SAT
            and not self._alertAcknowledged
        )

        if not should_alarm:
            if self._alarmActive:
                self._alarmActive = False
                self._buzzer.stop()
                self._updateLights()
            return

        # Activate alarm
        if not self._alarmActive:
            self._alarmActive = True
            self._lastAlarmToggle = 0
            self._updateLights()

        # Alternate tones
        now = time.ticks_ms()
        if time.ticks_diff(
            now, self._lastAlarmToggle
        ) >= self._ALARM_MS:

            self._lastAlarmToggle = now
            self._currentTone = (
                self._TONE_B
                if self._currentTone == self._TONE_A
                else self._TONE_A
            )
            self._buzzer.play(self._currentTone)

    def _acknowledgeAlarm(self):
        Log.i("FeedbackController: alarm acknowledged by manager")
        self._alertAcknowledged = True
        self._alarmActive = False
        self._audioBusyUntil = 0
        self._buzzer.stop()
        self._updateLights()


# Self-test entry point
if __name__ == "__main__":
    Log.i("Starting FeedbackController...")
    controller = FeedbackController()
    try:
        controller.run()
    except KeyboardInterrupt:
        Log.i("KeyboardInterrupt received.")
    finally:
        controller.stop()
        Log.i("Testing complete - controller stopped cleanly.")
