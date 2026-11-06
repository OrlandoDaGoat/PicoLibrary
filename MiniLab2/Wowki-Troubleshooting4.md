Ran create wokwi_web_bundle folder
Ran create zip bundle

I have prepared your project specifically for **Wokwi Web ([wokwi.com](https://wokwi.com))**. This bypasses all local PowerShell scripts, TCP serial bridging, and firmware issues by using Wokwi’s native multi-file browser environment.

---

### 1. `diagram.json` Compatibility Verification

Your [diagram.json](file:///c:/Users/orlan/OneDrive/Documents/VibeCode%20Projects/MiniLab2%20Antigravity/PicoLibrary/diagram.json) is **100% compatible with Wokwi Web**:
- **Pico Board**: Standard `board-pi-pico`.
- **16x2 LCD**: `wokwi-lcd1602` with `attrs: { "pins": "i2c" }` wired to `GP0` (SDA) and `GP1` (SCL), powered by `VBUS` (5V).
- **RGB LightStrip**: `wokwi-led-ring` (16 pixels) on `GP2` (DIN).
- **Audio**: `wokwi-buzzer` on `GP15` (PWM).
- **Buttons**: 3 `wokwi-pushbutton` components labeled `Prev` (`GP10`), `Next` (`GP11`), and `Cycle` (`GP12`), pulled LOW to `GND`.

---

### 2. Prepared Files Bundle

To make transferring to Wokwi Web effortless, I gathered all required files into a dedicated folder and a zip archive in your workspace:

📁 **Directory**: [`wokwi_web_bundle/`](file:///c:/Users/orlan/OneDrive/Documents/VibeCode%20Projects/MiniLab2%20Antigravity/PicoLibrary/wokwi_web_bundle)  
📦 **Zip Archive**: [`wokwi_project_bundle.zip`](file:///c:/Users/orlan/OneDrive/Documents/VibeCode%20Projects/MiniLab2%20Antigravity/PicoLibrary/wokwi_project_bundle.zip)

#### The 14 Required Python Files + Circuit:
| Custom Application Files | PicoLibrary Modules | Hardware Driver Dependencies |
| :--- | :--- | :--- |
| `main.py` | `Button.py` | `lcd_api.py` |
| `NamePlate.py` | `Buzzer.py` | `pico_i2c_lcd.py` |
| `NamePlateView.py` | `Displays.py` | `gpio_lcd.py` |
| `Employee.py` | `LightStrip.py` | `diagram.json` (Circuit) |
| `Calendar.py` | `Lights.py` | |
| | `Log.py` | |

---

### 3. Fastest Way to Load and Run in Wokwi Web (Under 60 Seconds)

1. **Open the MicroPython Pico Template**:
   Go to **[wokwi.com/projects/new/micropython-pi-pico](https://wokwi.com/projects/new/micropython-pi-pico)** in your browser.

2. **Paste `diagram.json`**:
   - In the Wokwi Web editor, click on the **`diagram.json`** tab.
   - Replace its entire contents with the text from [diagram.json](file:///c:/Users/orlan/OneDrive/Documents/VibeCode%20Projects/MiniLab2%20Antigravity/PicoLibrary/wokwi_web_bundle/diagram.json).
   - The visual schematic (Pico, LCD, 16-LED ring, buzzer, and 3 buttons) will instantly appear in the preview pane.

3. **Add the Python Files (Drag & Drop or Multi-Upload)**:
   - **Option A (Drag & Drop)**: Open your local folder [`wokwi_web_bundle`](file:///c:/Users/orlan/OneDrive/Documents/VibeCode%20Projects/MiniLab2%20Antigravity/PicoLibrary/wokwi_web_bundle) in Windows File Explorer. Select all the `.py` files and drag them directly into the Wokwi Web code editor tab bar.
   - **Option B (Upload Menu)**: In Wokwi Web, click the small down arrow **`▾`** next to the tab names $\rightarrow$ select **"Upload file..."** $\rightarrow$ select all files inside [`wokwi_web_bundle`](file:///c:/Users/orlan/OneDrive/Documents/VibeCode%20Projects/MiniLab2%20Antigravity/PicoLibrary/wokwi_web_bundle) $\rightarrow$ click Open. (If asked to overwrite `main.py`, choose Overwrite).

4. **Click Play**:
   Click the green **Play** button:
   - MicroPython boots natively.
   - The LCD displays **Dr. Alan Turing** and `[Avai] Professor`.
   - The NeoPixel ring lights up **Green**.
   - Every 3.5 seconds, the LCD automatically cycles to **Office Hours**, then **Courses**, and loops back.
   - Click **Next** / **Prev** to hear navigation tones and change employees.
   - Click **Cycle** on non-administrator employees to toggle availability between **Available** (Green), **Away** (Yellow), and **Busy** (Red).