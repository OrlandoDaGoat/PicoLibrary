To capture the exact serial output, diagnose the blank screen/LEDs, and inspect any MicroPython tracebacks, I have created a dedicated diagnostic tool: capture_output.ps1.

1. Why the Display and NeoPixel Remained Blank

When the previous upload script transferred large files (such as Displays.py at ~8.2 KB, which is ~11,000 characters in base64), it sent the entire string as a single, unchunked REPL command.

In MicroPython, the raw REPL serial buffer has a limited size (typically 256–512 bytes). Sending thousands of characters in one block causes a buffer overflow, which either:

Silently corrupts large files (resulting in a SyntaxError or incomplete class definition at import time).
Leaves the raw REPL in an un-reset state, preventing MicroPython from auto-executing main.py.

Because upload_to_wokwi.ps1 closed the socket immediately after issuing the reset command, the terminal never printed the serial feedback or tracebacks emitted during boot.

2. How to Capture the Live MicroPython Traceback

With your Wokwi simulation running in the editor:

Open your PowerShell terminal and run:

powershell
.\capture_output.ps1

capture_output.ps1 will perform 4 diagnostics:

Interrupts and queries the simulator over port 4000.
Lists all files on the virtual Pico and checks their actual byte sizes (to confirm whether Displays.py, main.py, etc., were stored completely).
Explicitly imports main.py inside a try...except block and prints the full sys.print_exception() traceback if any syntax or runtime error occurred.
Calls setup_nameplate() directly and outputs the hardware initialization logs.
3. Upgraded upload_to_wokwi.ps1

I also upgraded the main upload script with two key improvements:

Safe Chunked File Upload: Divides files into 256-character base64 chunks (192 bytes each), preventing MicroPython serial buffer overruns and checking execution responses after each chunk.
Live Serial Output Streaming: After triggering the soft reboot, the script now remains connected for 4 seconds to stream all live print() / Log.i() statements and any boot tracebacks directly to your terminal.

If the files were previously corrupted, running:

powershell
.\upload_to_wokwi.ps1

will re-upload all 14 files cleanly in safe chunks and display the live boot logs immediately.