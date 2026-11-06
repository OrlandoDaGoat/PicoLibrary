"""
# main.py
# Application entry point for the Dynamic Office Nameplate System on Raspberry Pi Pico / Wokwi
# Author: Orlando
"""

import time
from Log import *
from Displays import LCDDisplay
from Buzzer import PassiveBuzzer
from LightStrip import LightStrip
from Button import Button

from Calendar import Calendar
from Employee import Staff, StudentWorker, Faculty, Administrator
from NamePlateView import NamePlateView
from NamePlate import NamePlate


def setup_nameplate():
    """
    Initialize hardware peripherals, configure sample employee data,
    and return the running NamePlate controller.
    """
    Log.i("Initializing Dynamic Office Nameplate System...")

    # 1. Initialize 16x2 I2C LCD Display (GP0=SDA, GP1=SCL)
    Log.i("Configuring LCDDisplay (I2C on GP0/GP1)...")
    try:
        lcd = LCDDisplay(sda=0, scl=1)
    except Exception as e:
        Log.e(f"Failed to initialize LCDDisplay: {e}")
        lcd = None

    # 2. Initialize Passive Buzzer (GP15)
    Log.i("Configuring PassiveBuzzer on GP15...")
    try:
        buzzer = PassiveBuzzer(pin=15, name="NavBuzzer")
    except Exception as e:
        Log.e(f"Failed to initialize PassiveBuzzer: {e}")
        buzzer = None

    # 3. Initialize LightStrip (GP2, 16 LEDs)
    Log.i("Configuring LightStrip on GP2...")
    try:
        light_strip = LightStrip(pin=2, name="StatusStrip", numleds=16, brightness=0.5)
    except Exception as e:
        Log.e(f"Failed to initialize LightStrip: {e}")
        light_strip = None

    # 4. Initialize Navigation and Control Buttons (Active LOW with internal pull-ups)
    Log.i("Configuring Buttons: Previous (GP10), Next (GP11), Cycle (GP12)...")
    btn_prev = Button(pin=10, name="btn_prev", lowActive=True)
    btn_next = Button(pin=11, name="btn_next", lowActive=True)
    btn_cycle = Button(pin=12, name="btn_cycle", lowActive=True)
    buttons = [btn_prev, btn_next, btn_cycle]

    # 5. Populate Sample University Employee Directory
    Log.i("Creating sample employee directory...")
    faculty_emp = Faculty(
        name="Dr. Alan Turing",
        phone="555-4401",
        position="Professor",
        courses=["CS101", "CS240"],
        officeHours="MWF 10-12 PM"
    )

    staff_emp = Staff(
        name="Sarah Connor",
        phone="555-2100",
        position="Office Manager"
    )

    student_emp = StudentWorker(
        name="Alex Rivera",
        phone="555-3305",
        position="Lab Assistant"
    )

    # Simulated Administrator Calendar: changes status automatically
    admin_cal = Calendar(schedule=["Available", "Busy", "Away", "Busy"])
    admin_emp = Administrator(
        name="Dean Evans",
        phone="555-1000",
        position="Associate Dean",
        calendar=admin_cal
    )

    employees = [faculty_emp, staff_emp, student_emp, admin_emp]

    # 6. Instantiate View and Controller
    Log.i("Instantiating NamePlateView and NamePlate Controller...")
    view = NamePlateView(display=lcd)
    controller = NamePlate(
        employees=employees,
        buttons=buttons,
        view=view,
        buzzer=buzzer,
        lightStrip=light_strip
    )

    return controller, lcd, buzzer, light_strip


def main():
    """Main execution loop running the controller non-blocking tick."""
    controller, lcd, buzzer, light_strip = setup_nameplate()
    Log.i("Dynamic Office Nameplate System running. Press Ctrl+C to stop.")

    try:
        while True:
            controller.tick()
            time.sleep_ms(20)
    except KeyboardInterrupt:
        Log.i("Shutting down Dynamic Office Nameplate System...")
        if buzzer:
            buzzer.stop()
        if light_strip:
            light_strip.off()
        if lcd:
            lcd.clear()
        Log.i("System stopped safely.")


if __name__ == "__main__":
    main()

