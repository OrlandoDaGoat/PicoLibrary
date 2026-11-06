"""
# NamePlate.py
# Controller class coordinating the dynamic office nameplate MVC architecture
# Author: Orlando
"""

import time
from Log import *
from Lights import GREEN, YELLOW, RED

try:
    ticks_ms = time.ticks_ms
except AttributeError:
    ticks_ms = lambda: int(time.time() * 1000)

try:
    ticks_diff = time.ticks_diff
except AttributeError:
    ticks_diff = lambda a, b: a - b


class NamePlate:
    """
    Controller for the Dynamic Office Nameplate System.
    Coordinates button interactions, employee navigation, LCD view updates,
    audio feedback, and availability status lighting.

    Parameters:
    ----------
    employees : list
        List of Employee model instances
    buttons : list
        List of Button instances
    view : NamePlateView
        View instance for rendering to LCD
    buzzer : PassiveBuzzer
        Passive buzzer instance for audio cues
    lightStrip : LightStrip
        LightStrip instance for availability status colors

    Examples:
    ---------
    1. controller = NamePlate([emp1, emp2], [btn1, btn2, btn3], view, buzzer, lightStrip)
       controller.tick()
    """

    PAGE_CYCLE_INTERVAL_MS = 3500

    def __init__(self, employees, buttons, view, buzzer, lightStrip):
        self._employees = list(employees) if employees else []
        self._currentIndex = 0
        self._buttons = list(buttons) if buttons else []
        self._view = view
        self._buzzer = buzzer
        self._lightStrip = lightStrip

        self._pendingButton = None
        self._lastPageChange = ticks_ms()
        self._lastAvailability = ""

        Log.i(f"NamePlate controller initialized with {len(self._employees)} employees")

        # Register controller as the handler for all configured buttons
        for btn in self._buttons:
            if hasattr(btn, 'setHandler'):
                btn.setHandler(self)

        # Initial display and lighting update
        self.updateDisplay()
        self.updateLightStrip()

    def buttonPressed(self, name):
        """
        Interrupt callback invoked by Button instances.
        Executes minimal ISR actions by recording the pending event.

        Parameters:
        ----------
        name : str
            Name identifier of the pressed button
        """
        self._pendingButton = name

    def buttonReleased(self, name):
        """
        Interrupt callback invoked by Button instances on release.

        Parameters:
        ----------
        name : str
            Name identifier of the released button
        """
        pass

    def previousEmployee(self):
        """Navigate to the previous employee in the list."""
        if not self._employees:
            return

        self._currentIndex = (self._currentIndex - 1) % len(self._employees)
        Log.i(f"Navigated to previous employee (index {self._currentIndex})")

        if self._buzzer and hasattr(self._buzzer, 'beep'):
            self._buzzer.beep(600, 80)

        if self._view and hasattr(self._view, 'resetPage'):
            self._view.resetPage()

        self._lastPageChange = ticks_ms()
        self.updateDisplay()
        self.updateLightStrip()

    def nextEmployee(self):
        """Navigate to the next employee in the list."""
        if not self._employees:
            return

        self._currentIndex = (self._currentIndex + 1) % len(self._employees)
        Log.i(f"Navigated to next employee (index {self._currentIndex})")

        if self._buzzer and hasattr(self._buzzer, 'beep'):
            self._buzzer.beep(800, 80)

        if self._view and hasattr(self._view, 'resetPage'):
            self._view.resetPage()

        self._lastPageChange = ticks_ms()
        self.updateDisplay()
        self.updateLightStrip()

    def cycleAvailability(self):
        """Cycle the availability of the currently active employee."""
        if not self._employees:
            return

        current_emp = self._employees[self._currentIndex]
        current_emp.cycleAvailability()
        self.updateDisplay()
        self.updateLightStrip()

    def updateDisplay(self):
        """Instruct the view to render the active employee."""
        if not self._employees or not self._view:
            return

        current_emp = self._employees[self._currentIndex]
        self._lastAvailability = current_emp.getAvailability()
        if hasattr(self._view, 'showEmployee'):
            self._view.showEmployee(current_emp)

    def updateLightStrip(self):
        """Set the LightStrip color corresponding to the active employee's availability."""
        if not self._employees or not self._lightStrip:
            return

        current_emp = self._employees[self._currentIndex]
        status = current_emp.getAvailability()

        color = GREEN
        if status == "Away":
            color = YELLOW
        elif status == "Busy":
            color = RED

        if hasattr(self._lightStrip, 'setColor'):
            self._lightStrip.setColor(color)
            Log.i(f"LightStrip set to {status} color {color}")

    def tick(self):
        """
        Periodic execution hook called in the main application loop.
        Processes deferred button interrupts, checks calendar availability changes,
        and triggers automatic LCD pagination.
        """
        # 1. Safely process any pending button event outside of ISR context
        if self._pendingButton is not None:
            btn_name = self._pendingButton
            self._pendingButton = None
            Log.i(f"Processing deferred button press: {btn_name}")

            if btn_name in ("btn_prev", "Previous", "prev"):
                self.previousEmployee()
            elif btn_name in ("btn_next", "Next", "next"):
                self.nextEmployee()
            elif btn_name in ("btn_cycle", "Cycle", "cycle"):
                self.cycleAvailability()

        # 2. Check for automatic administrator calendar status transitions
        if self._employees:
            current_emp = self._employees[self._currentIndex]
            current_avail = current_emp.getAvailability()
            if current_avail != self._lastAvailability:
                Log.i(f"Availability change detected: '{self._lastAvailability}' -> '{current_avail}'")
                self._lastAvailability = current_avail
                self.updateDisplay()
                self.updateLightStrip()

        # 3. Check for automatic LCD pagination timing
        now = ticks_ms()
        if ticks_diff(now, self._lastPageChange) >= self.PAGE_CYCLE_INTERVAL_MS:
            self._lastPageChange = now
            if self._employees and self._view and hasattr(self._view, 'nextPage'):
                self._view.nextPage(self._employees[self._currentIndex])


if __name__ == "__main__":
    Log.i("Starting NamePlate controller unit tests")

    from Employee import Staff, Faculty
    from Calendar import Calendar

    class DummyView:
        def __init__(self):
            self.pages_shown = 0
            self.last_emp = None
        def showEmployee(self, emp):
            self.last_emp = emp
            self.pages_shown += 1
        def nextPage(self, emp):
            self.pages_shown += 1
        def resetPage(self):
            pass

    class DummyBuzzer:
        def __init__(self):
            self.beeps = 0
        def beep(self, tone=500, duration=150):
            self.beeps += 1

    class DummyLightStrip:
        def __init__(self):
            self.color = None
        def setColor(self, color):
            self.color = color

    emp1 = Staff("Alice Green", "555-1111", "Technician")
    emp2 = Faculty("Dr. Turing", "555-2222", "Professor", ["CS101"], "MWF 1-3")
    view = DummyView()
    buzzer = DummyBuzzer()
    strip = DummyLightStrip()

    np = NamePlate([emp1, emp2], [], view, buzzer, strip)
    assert np._currentIndex == 0
    assert strip.color == GREEN

    # Test navigation
    np.nextEmployee()
    assert np._currentIndex == 1
    assert buzzer.beeps == 1

    # Test availability cycling
    np.cycleAvailability()
    assert emp2.getAvailability() == "Away"
    assert strip.color == YELLOW

    # Test deferred interrupt button processing
    np.buttonPressed("btn_prev")
    assert np._pendingButton == "btn_prev"
    np.tick()
    assert np._pendingButton is None
    assert np._currentIndex == 0

    Log.i("Testing complete - NamePlate tests passed")

