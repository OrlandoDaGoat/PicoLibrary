# Implementation Plan: Dynamic Office Nameplate System

## 1. Executive Summary & System Overview

The **Dynamic Office Nameplate System** is an embedded MicroPython application running on the Raspberry Pi Pico. It functions as an interactive, dynamic office door display that presents real-time information and availability for university personnel (Faculty, Staff, Administrators, and Student Workers).

The application architecture strictly follows the **Model-View-Controller (MVC)** design pattern, derived from the finalized UML class diagram and integrating the hardware drivers from `PicoLibrary`.

```
               +----------------------------------------------------+
               |                     CONTROLLER                     |
               |                     NamePlate                      |
               | - Manages employee list & active index             |
               | - Defers button IRQ events to main thread          |
               | - Ticks simulation & triggers LCD pagination       |
               +----------+--------------------+--------------------+
                          |                    |
             updates state|                    |renders state
                          v                    v
         +------------------------+   +---------------------------------+
         |         MODEL          |   |              VIEW               |
         |        Employee        |   |          NamePlateView          |
         | + Staff                |   | - 16x2 LCD text formatting      |
         | + StudentWorker        |   | - Multi-page presentation       |
         | + Faculty              |   +----------------+----------------+
         | + Administrator        |                    |
         |     <>-- Calendar      |                    | sends commands
         +------------------------+                    v
                                      +---------------------------------+
                                      |           HARDWARE              |
                                      | PicoLibrary Drivers:            |
                                      | - LCDDisplay (16x2 I2C Display) |
                                      | - LightStrip (Status NeoPixel)  |
                                      | - PassiveBuzzer (Audio feedback)|
                                      | - Button (3x inputs via IRQ)    |
                                      +---------------------------------+
```

---

## 2. Architecture & Class Responsibilities

Every class implements the responsibilities defined in the UML class diagram:

### A. Model Classes

1. **`Employee` (Base Class)**
   - **Attributes (In UML)**:
     - `_name: str` — Full name of the employee.
     - `_position: str` — Job title or role description.
     - `_available: str` — Current availability state (`"Available"`, `"Away"`, or `"Busy"`).
     - `_phone: str` — Office extension or phone number.
   - **Methods (In UML)**:
     - `__init__(name, phone, position, availability='Available')` — Initializes core profile data.
     - `cycleAvailability() -> None` — Cycles `_available` sequentially: `Available` $\rightarrow$ `Away` $\rightarrow$ `Busy` $\rightarrow$ `Available`.
     - `getAvailability() -> str` — Returns the current availability string.
     - `getName() -> str` — Returns employee name.
     - `getPhone() -> str` — Returns phone number.
     - `getPosition() -> str` — Returns position/title.

2. **`Staff` (Subclass of `Employee`)**
   - Inherits all attributes and methods from `Employee`. Represents general staff.

3. **`StudentWorker` (Subclass of `Employee`)**
   - Inherits all attributes and methods from `Employee`. Represents student employees.

4. **`Faculty` (Subclass of `Employee`)**
   - **Attributes (In UML)**:
     - `_courses: list` — List of course codes currently taught (e.g., `["CS101", "CS240"]`).
     - `_officeHours: str` — Scheduled office hours (e.g., `"MWF 10-12"`).
   - **Methods (In UML)**:
     - `__init__(name, phone, position, courses, officeHours)` — Calls `super().__init__` and stores courses and office hours.
     - `getCourses() -> list` — Returns the list of courses.
     - `getOfficeHours() -> str` — Returns office hours string.

5. **`Administrator` (Subclass of `Employee`)**
   - **Attributes (In UML)**:
     - `_calendar: Calendar` — Reference to an associated simulated calendar instance.
   - **Methods (In UML)**:
     - `__init__(name, phone, position, calendar)` — Calls `super().__init__` and binds the calendar.
     - `getAvailability() -> str` — **Overrides base method**. Queries `self._calendar.getCurrentStatus()` dynamically.
     - `cycleAvailability() -> None` — **Overrides base method**. Implemented as a safe no-op with a log message to enforce that administrator availability cannot be manually changed.

6. **`Calendar`**
   - **Attributes (In UML)**:
     - `_schedule: list` — Sequence of scheduled availability slots (e.g., `["Available", "Busy", "Away"]`).
   - **Methods (In UML)**:
     - `__init__(schedule)` — Stores the schedule.
     - `getCurrentStatus() -> str` — Returns the current scheduled status based on simulated elapsed time.

---

### B. View Classes

7. **`NamePlateView`**
   - **Attributes (In UML)**:
     - `_display: LCDDisplay` — Instance of `LCDDisplay` from `Displays.py`.
     - `_pageIndex: int` — Current active page index for multi-screen displays (starts at `0`).
   - **Methods (In UML)**:
     - `__init__(display)` — Stores the display instance and initializes `_pageIndex = 0`.
     - `showEmployee(employee) -> None` — Formats and writes 2 lines of 16 characters to the LCD display matching the current `_pageIndex` and `employee` type.
     - `nextPage(employee) -> None` — Advances `_pageIndex` to the next page for the given employee (wrapping to 0) and refreshes the LCD display.
     - `resetPage() -> None` — Resets `_pageIndex = 0`.

---

### C. Controller Class

8. **`NamePlate`**
   - **Attributes (In UML)**:
     - `_employees: list` — List of `Employee` instances.
     - `_currentIndex: int` — Index of the currently selected employee.
     - `_buttons: list` — List of three `Button` instances (`Previous`, `Next`, `Cycle`).
     - `_view: NamePlateView` — Reference to the view.
     - `_buzzer: PassiveBuzzer` — Audio feedback device.
     - `_lightStrip: LightStrip` — RGB LED status indicator.
   - **Proposed Timing & Event Attributes (Identified for UML Update)**:
     - `_pendingButton: str` — Holds the name of a pressed button from an interrupt callback so it can be safely handled in the main thread (`None` when idle).
     - `_lastPageChange: int` — Millisecond timestamp (`time.ticks_ms()`) tracking when the LCD was last paged for non-blocking automatic pagination.
     - `_lastAvailability: str` — Caches the active employee's last rendered availability to detect calendar transitions without constant redrawing.
   - **Methods (In UML)**:
     - `__init__(employees, buttons, view, buzzer, lightStrip)` — Sets up controller state and binds `self` as the handler for each button.
     - `previousEmployee() -> None` — Decrements `_currentIndex` (with wrap-around), plays navigation sound, resets view page, and updates display + LED strip.
     - `nextEmployee() -> None` — Increments `_currentIndex` (with wrap-around), plays navigation sound, resets view page, and updates display + LED strip.
     - `buttonPressed(name) -> None` — Callback invoked by `Button.py` on IRQ; records `name` into `_pendingButton` without performing blocking operations in the ISR.
     - `buttonReleased(name) -> None` — Callback invoked by `Button.py` on button release (no-op).
     - `cycleAvailability() -> None` — Calls `cycleAvailability()` on the current employee, then refreshes display and light strip.
     - `updateDisplay() -> None` — Instructs `_view` to render the active employee.
     - `updateLightStrip() -> None` — Queries current availability and sets the `LightStrip` color (Green for `Available`, Yellow for `Away`, Red for `Busy`).
     - `tick() -> None` — Periodic timer hook invoked by the main loop: processes deferred button events, advances LCD pagination every few seconds, and checks for administrator calendar updates.

---

## 3. Class Attribute Audit & Recommended UML Additions

Per requirement 2, every attribute used in the implementation has been checked against the UML diagram. Below is the complete audit:

| Class | Attribute in UML | Attribute in Code | Status / Recommendation |
| :--- | :--- | :--- | :--- |
| `Employee` | `name`, `position`, `available`, `phone` | `_name`, `_position`, `_available`, `_phone` | **100% Match**. No extra attributes needed. |
| `Staff` | None | None | **100% Match**. Inherits all from `Employee`. |
| `StudentWorker`| None | None | **100% Match**. Inherits all from `Employee`. |
| `Faculty` | `courses`, `officeHours` | `_courses`, `_officeHours` | **100% Match**. No extra attributes needed. |
| `Administrator`| `calendar` | `_calendar` | **100% Match**. Consistent with `Calendar`. |
| `Calendar` | `schedule` | `_schedule` | **100% Match**. Slot calculation uses `time.ticks_ms()` and class constant `SLOT_DURATION_MS = 15000`. |
| `NamePlateView`| `display`, `pageIndex` | `_display`, `_pageIndex` | **100% Match**. No extra attributes needed. |
| `NamePlate` | `employees`, `currentIndex`, `buttons`, `view`, `buzzer`, `lightStrip` | `_employees`, `_currentIndex`, `_buttons`, `_view`, `_buzzer`, `_lightStrip` | **Base attributes match UML**. |
| `NamePlate` | *Not in UML* | `_pendingButton : string` | **Recommended UML addition**: Stores the deferred button event from the hardware ISR to maintain interrupt safety. |
| `NamePlate` | *Not in UML* | `_lastPageChange : int` | **Recommended UML addition**: Timestamp for non-blocking automatic LCD page cycling. |
| `NamePlate` | *Not in UML* | `_lastAvailability : string` | **Recommended UML addition**: Caches previous availability to detect calendar transitions and prevent LCD flickering. |

> [!IMPORTANT]
> **Action Item for UML Diagram**: Add `-pendingButton : string`, `-lastPageChange : int`, and `-lastAvailability : string` to the `NamePlate` class box. This formally documents interrupt safety, pagination timing, and calendar change detection.

---

## 4. Hardware Verification & PicoLibrary Integration

### A. Verification of `PassiveBuzzer.beep()` with `Buzzer.py`

In `Buzzer.py`:
- `PassiveBuzzer` inherits from `Buzzer`.
- `Buzzer.beep(self, tone=500, duration=150)` is implemented as:
  ```python
  def beep(self, tone=500, duration=150):
      Log.i(f"Beeping {self._name} at {tone}hz for {duration} ms")
      self.play(tone)
      time.sleep(duration / 1000)
      self.stop()
  ```
- `PassiveBuzzer.play(tone)` sets the PWM frequency and duty cycle via `self._buz.duty_u16(int(self._volume * self.MAX))`.
- `PassiveBuzzer.stop()` silences the buzzer via `self._buz.duty_u16(0)`.

**Critical Finding**:
`Buzzer.beep()` calls `time.sleep()`. In MicroPython on RP2040:
1. Calling `time.sleep()` inside an Interrupt Service Routine (ISR) is illegal and causes a runtime crash or lockup.
2. Therefore, `buzzer.beep()` **must never be called directly within an interrupt callback**.
3. Because our controller uses the deferred event pattern (`_pendingButton`), `previousEmployee()` and `nextEmployee()` (which invoke `buzzer.beep(600, 80)`) execute exclusively in the **main loop** outside interrupt context. In this context, `PassiveBuzzer.beep()` functions cleanly and reliably.

---

### B. Verification of I2C LCD with `Displays.py` & Wokwi

In `Displays.py`:
- `LCDDisplay` constructor:
  ```python
  def __init__(self, rs=5, e=4, d4=3, d5=2, d6=1, d7=0, *, sda=-1, scl=-1):
  ```
- Passing `sda=0, scl=1`:
  - `Displays.py` validates the pair and sets `i2cid = 0`.
  - Instantiates `I2C(0, sda=Pin(0), scl=Pin(1), freq=400000)`.
  - Automatically discovers the LCD address via `I2C_ADDR = i2c.scan()[0]`.
  - Instantiates `pico_i2c_lcd.I2cLcd(i2c, I2C_ADDR, 2, 16)` using the PCF8574 expander.

**Wokwi Simulation & Hardware Alignment**:
- In Wokwi `diagram.json`, the I2C LCD is defined as:
  ```json
  { "type": "wokwi-lcd1602", "id": "lcd", "attrs": { "pins": "i2c" } }
  ```
- Wokwi defaults its PCF8574 backpack to address `0x27`, which is detected by `i2c.scan()`.
- **Connections**:
  - `SDA` $\rightarrow$ Pico `GP0` (Pin 1)
  - `SCL` $\rightarrow$ Pico `GP1` (Pin 2)
  - `VCC` $\rightarrow$ Pico `VBUS` (Pin 40, 5V) or `3V3` (Pin 36). *(On physical hardware, LCD1602 modules with PCF8574 backpacks require 5V VBUS for proper character contrast).*
  - `GND` $\rightarrow$ Pico `GND` (Pin 38)
- **Text Formatting Note**: `LCDDisplay.showText(text, row, col)` does not blank out old characters when writing a shorter string. To prevent visual corruption, all strings rendered by `NamePlateView` will be padded to exactly 16 characters: `f"{text:<16}"[:16]`.

---

### C. Verification of NeoPixel LightStrip with `LightStrip.py` & Wokwi

In `LightStrip.py`:
- `LightStrip` extends `Light` and wraps MicroPython's built-in `neopixel.NeoPixel`:
  ```python
  def __init__(self, pin=2, name='Neopixel', numleds=16, brightness=0.5):
      self._np = neopixel.NeoPixel(machine.Pin(pin), numleds)
  ```
- Colors are imported from `Lights.py`:
  - `GREEN = (0, 255, 0)` $\rightarrow$ Available
  - `YELLOW = (255, 200, 0)` $\rightarrow$ Away
  - `RED = (255, 0, 0)` $\rightarrow$ Busy
- `LightStrip.setColor(color)` assigns the RGB tuple across all LEDs and immediately invokes `self._np.write()`.

**Wokwi Simulation & Hardware Alignment**:
- In Wokwi, `wokwi-neopixel` or an 8-LED strip connects:
  - `DIN` $\rightarrow$ Pico `GP2` (Pin 4)
  - `VDD` $\rightarrow$ Pico `VBUS` (Pin 40) or `3V3` (Pin 36)
  - `VSS` (GND) $\rightarrow$ Pico `GND` (Pin 38)
- On physical hardware, powering addressable LEDs from `VBUS` prevents pulling excessive current through the Pico's 3.3V internal voltage regulator.

---

## 5. Interrupt Safety & Button Event Architecture

### A. Analysis of `Button.py` Interrupt Implementation

In `Button.py`:
```python
def setHandler(self, handler):
    self._handler = handler
    if self._handler:
        self._pin.irq(trigger = Pin.IRQ_FALLING | Pin.IRQ_RISING, handler = self._callback)

def _callback(self, pin):
    t = time.ticks_ms()
    v = self._pin.value()
    if ((self._lastStatus == None or self._lastStatus != v) and t - self._debounce_time) > 50:
        self._debounce_time = t
        self._lastStatus = v
        if self._handler is not None:
            if self.isPressed():
                Log.i(f'Button {self._name} pressed')
                self._handler.buttonPressed(self._name)
            else:
                Log.i(f'Button {self._name} released')
                self._handler.buttonReleased(self._name)
```

**Key Architectural Constraints**:
1. `_callback` is executed directly as a **hardware interrupt handler (hard ISR)** on the RP2040.
2. When `_callback` runs, it calls `self._handler.buttonPressed(self._name)` inside the ISR.
3. MicroPython ISR rules strictly forbid:
   - Calling `time.sleep()` (used by `buzzer.beep()`).
   - Lengthy bus transactions like sending 32 bytes over I2C to the LCD.
   - PIO writes for NeoPixels.
   - Dynamic memory allocation on the heap (which can raise `MemoryError: memory allocation failed, heap is locked`).

---

### B. Safe Deferred Event Handling via `tick()`

To eliminate interrupt hazards without modifying `Button.py`:

```
[ User presses Button ]
          |
          v
  Button._callback (Hardware ISR)
          |
          v
  NamePlate.buttonPressed(name)
          |
  [ Minimal ISR action: sets self._pendingButton = name ]
          |
     (ISR exits immediately in < 1 microsecond)
          |
  ======================================================
  Main Execution Loop (Thread Context in main.py)
          |
          v
  NamePlate.tick()
          ├── 1. Checks self._pendingButton:
          │      ├── If "btn_prev"  -> self.previousEmployee()
          │      ├── If "btn_next"  -> self.nextEmployee()
          │      └── If "btn_cycle" -> self.cycleAvailability()
          │      (Buzzer beep, I2C LCD write, NeoPixel write execute safely here)
          │
          ├── 2. Checks Administrator calendar update:
          │      └── If current availability changed -> refresh LCD & LED
          │
          └── 3. Checks LCD pagination timer:
                 └── If > 3500 ms elapsed -> self._view.nextPage(current_emp)
```

This guarantees 100% interrupt safety while ensuring responsive user interaction (serviced within 20–50 ms).

---

## 6. LCD Pagination & Calendar Simulation Details

### A. LCD Pages by Employee Role

A 16x2 LCD display provides 2 rows of 16 characters each. Each line is padded to 16 characters (`f"{text:<16}"[:16]`).

1. **Staff & StudentWorker** (2 Pages):
   - **Page 0 (Identity & Status)**:
     - Row 0: `f"{emp.getName():<16}"[:16]` (e.g., `"Jane Doe        "`)
     - Row 1: `f"[{emp.getAvailability()[:4]}] {emp.getPosition()}"[:16]` (e.g., `" [Avai] Lab Tech"`)
   - **Page 1 (Contact)**:
     - Row 0: `"Office Phone:   "`
     - Row 1: `f"{emp.getPhone():<16}"[:16]` (e.g., `"555-0199        "`)

2. **Faculty** (3 Pages):
   - **Page 0 (Identity & Status)**:
     - Row 0: `f"{emp.getName():<16}"[:16]` (e.g., `"Dr. Alan Turing"`)
     - Row 1: `f"[{emp.getAvailability()[:4]}] Prof.  "`
   - **Page 1 (Office Hours)**:
     - Row 0: `"Office Hours:   "`
     - Row 1: `f"{emp.getOfficeHours():<16}"[:16]` (e.g., `"MWF 10-12 PM    "`)
   - **Page 2 (Courses)**:
     - Row 0: `"Courses:        "`
     - Row 1: `f"{', '.join(emp.getCourses()):<16}"[:16]` (e.g., `"CS101, CS240    "`)

3. **Administrator** (2 Pages):
   - **Page 0 (Identity & Status)**:
     - Row 0: `f"{emp.getName():<16}"[:16]` (e.g., `"Dean Evans     "`)
     - Row 1: `f"[{emp.getAvailability()[:4]}] Admin "` *(Dynamic availability from Calendar)*
   - **Page 1 (Contact)**:
     - Row 0: `"Office Phone:   "`
     - Row 1: `f"{emp.getPhone():<16}"[:16]`

---

### B. Dynamic Calendar Simulation

- `Calendar` schedule: `["Available", "Busy", "Away", "Busy"]`.
- `Calendar.getCurrentStatus()` resolves active slots deterministically:
  $$\text{slot\_index} = \left(\left\lfloor \frac{\text{time.ticks\_ms}()}{15000} \right\rfloor\right) \pmod{\text{len}(\text{schedule})}$$
  *(Simulated status advances every 15 seconds).*
- In `NamePlate.tick()`, if the active employee is an `Administrator` and their availability changes, `updateDisplay()` and `updateLightStrip()` update immediately.

---

## 7. Python Files to Create

In accordance with project conventions, every new class file will feature:
1. Triple-quoted header with module description and author (`Orlando`).
2. Logging via `from Log import *` (`Log.i()`).
3. Self-contained `if __name__ == "__main__":` test execution block.

| File Name | Classes Implemented | Description & Purpose |
| :--- | :--- | :--- |
| `Calendar.py` | `Calendar` | Implements calendar schedule progression and status queries. |
| `Employee.py` | `Employee`, `Staff`, `StudentWorker`, `Faculty`, `Administrator` | Core domain hierarchy, availability cycling, and role-specific data. Grouped in a cohesive module to optimize MicroPython imports. |
| `NamePlateView.py` | `NamePlateView` | Formats and renders 16x2 text pages to `LCDDisplay` based on employee role and active page index. |
| `NamePlate.py` | `NamePlate` | Controller coordinating deferred button events, navigation, audio/visual cues, and periodic simulation ticking. |
| `main.py` | Application Entry Point | Instantiates hardware drivers, builds the employee dataset, wires MVC objects, and runs the non-blocking execution loop. |

---

## 8. Proposed Wokwi Circuit & GPIO Connections

### A. Component Table

| Component | Wokwi Type | Quantity | Purpose |
| :--- | :--- | :--- | :--- |
| Microcontroller | `board-pi-pico` | 1 | Main computation & GPIO control |
| Display | `wokwi-lcd1602` (I2C) | 1 | 16x2 text display for nameplate data |
| Buttons | `wokwi-pushbutton` | 3 | Previous, Next, and Cycle inputs |
| Buzzer | `wokwi-buzzer` | 1 | Navigation audio feedback |
| Status Light | `wokwi-neopixel` (or 8-LED strip) | 1 | RGB Availability Indicator |

---

### B. Pin Mapping & Wiring Table

| Pico Pin | GPIO / Function | Connected Component & Pin | Wiring Details |
| :--- | :--- | :--- | :--- |
| **Pin 1** | `GP0` (I2C0 SDA) | LCD1602 `SDA` | I2C Serial Data line |
| **Pin 2** | `GP1` (I2C0 SCL) | LCD1602 `SCL` | I2C Serial Clock line |
| **Pin 4** | `GP2` (PIO / Out) | NeoPixel / LightStrip `DIN` | Data input for addressable RGB LEDs |
| **Pin 14** | `GP10` (In / Pull-Up) | Button 1 (`btn_prev`) Pin 1.0 | Pin 2.0 to GND (active LOW) |
| **Pin 15** | `GP11` (In / Pull-Up) | Button 2 (`btn_next`) Pin 1.0 | Pin 2.0 to GND (active LOW) |
| **Pin 16** | `GP12` (In / Pull-Up) | Button 3 (`btn_cycle`) Pin 1.0 | Pin 2.0 to GND (active LOW) |
| **Pin 20** | `GP15` (PWM / Out) | Passive Buzzer `+` (Pin 1) | Buzzer signal line |
| **Pin 36** | `3V3(OUT)` | NeoPixel `VDD` | 3.3V Power rail |
| **Pin 40** | `VBUS` (5V) | LCD `VCC` | 5V Power rail (for I2C LCD contrast) |
| **Pin 38** | `GND` | LCD `GND`, NeoPixel `GND`, Buzzer `-`, Buttons Pin 2.0 | Common Ground rail |

---

## 9. Implementation Sequence & Testing Strategy

### Phase 1: Model Implementation & Unit Verification
1. **`Calendar.py`**:
   - Implement `Calendar` (`_schedule`, `getCurrentStatus`).
   - Run verification in `if __name__ == "__main__":` simulating time progression and validating slot wrap-around.
2. **`Employee.py`**:
   - Implement `Employee`, `Staff`, `StudentWorker`, `Faculty`, `Administrator`.
   - Run verification in `if __name__ == "__main__":`:
     - Test `cycleAvailability()` on `Staff` and `Faculty` (`Available` $\rightarrow$ `Away` $\rightarrow$ `Busy` $\rightarrow$ `Available`).
     - Test `Administrator` calendar resolution and verify that `cycleAvailability()` is a safe no-op.

### Phase 2: View Implementation
3. **`NamePlateView.py`**:
   - Implement `NamePlateView` with `_pageIndex`, `showEmployee()`, `nextPage()`, and `resetPage()`.
   - Implement 16-character string padding and truncation.
   - Run verification in `if __name__ == "__main__":` testing page transitions across all employee roles.

### Phase 3: Controller & Integration
4. **`NamePlate.py`**:
   - Implement `NamePlate` controller methods.
   - Wire deferred button handling via `_pendingButton`.
   - Implement `tick()` with non-blocking elapsed time checks for LCD pagination and calendar tracking.
5. **`main.py` & Wokwi Configuration**:
   - Generate `diagram.json` and `wokwi.toml`.
   - Initialize hardware pin instances and populate sample test employees:
     - 1 Faculty (with courses and office hours)
     - 1 Staff member
     - 1 Student worker
     - 1 Administrator (with 4-slot dynamic calendar)
   - Launch main execution loop.

### Phase 4: End-to-End Acceptance Testing
- **Test 1 (Navigation & Sound)**: Press `btn_next` and `btn_prev` $\rightarrow$ Verify buzzer emits navigation tone and LCD resets to Page 0 of the new employee.
- **Test 2 (Availability Cycling)**: Press `btn_cycle` on Faculty/Staff $\rightarrow$ Verify LightStrip toggles Green $\rightarrow$ Yellow $\rightarrow$ Red and LCD text updates.
- **Test 3 (Administrator Protection)**: Navigate to Administrator and press `btn_cycle` $\rightarrow$ Verify status and LightStrip do not change manually.
- **Test 4 (Calendar Simulation)**: Keep Administrator active $\rightarrow$ Observe automatic status transition and LightStrip color update after 15 seconds.
- **Test 5 (Automatic Pagination)**: Navigate to Faculty $\rightarrow$ Without pressing any buttons, verify LCD cycles every 3.5 seconds across Page 0 (Name/Role), Page 1 (Office Hours), and Page 2 (Courses).
- **Test 6 (Interrupt Safety)**: Press buttons rapidly $\rightarrow$ Verify the system remains completely responsive without lockups, exceptions, or memory allocation errors.
