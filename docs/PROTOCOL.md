# Automatic Audio Switch Protocol Reference

## Connection

**USB Device Information:**
- **VID:PID**: `0x3eb:0x204b` (Atmel)
- **Interface**: Virtual COM port (USB CDC ACM)
- **Baud Rate**: 9600
- **Data Bits**: 8
- **Parity**: None
- **Stop Bits**: 1
- **Flow Control**: None

**Device Detection:**
```python
import serial.tools.list_ports

ports = serial.tools.list_ports.comports()
for port in ports:
    if port.vid == 0x3eb and port.pid == 0x204b:
        print(f"Found device at: {port.device}")
```

## Command Format

All commands follow this format:
```
$COMMAND\r\n
```

- Start with `$` character
- Command string (case-sensitive)
- End with carriage return and line feed (`\r\n`)

**Example:**
```python
serial.write(b"$I2\r\n")  # Switch to input 2
```

## Status Messages

The device automatically sends status messages **every 2 seconds** on the active input.

**Example Status Output:**
```
Signal on current input (2) lost ...
Transmitter: Off
Interrupt Status: 0x8 (TRANS_ERR)
S/PDIF Status:  0x40 (UNLOCK)
Flags: ZERO
```

**Key Status Fields:**
- `current input (N)` - Active input number (1-7)
- `Interrupt Status` - Interrupt flags (INVALID, TRANS_ERR, etc.)
- `S/PDIF Status` - Receiver status (UNLOCK when no signal)
- `Flags` - Signal quality flags (UNLOCK, INVALID, ZERO)

**Status Flags:**
- `UNLOCK` - S/PDIF receiver cannot lock onto data stream
- `INVALID` - Received packets marked as INVALID (no audio)
- `ZERO` - All bits in received packets are ZERO (no audio)
- `TRANS_ERR` - Transmitter error

## Input Numbering

The device uses an internal numbering scheme that differs from physical layout:

**4-Input Switch:**
- Physical Left→Right: **1 - 2 - 3 - 4**
- Internal Numbers: **1 - 2 - 3 - 4** (same)

**7-Input Switch:**
- Physical Left→Right: **1 - 5 - 2 - 6 - 3 - 7 - 4**
- Internal Numbers: **1 - 2 - 3 - 4 - 5 - 6 - 7** (different!)

**Example:** To cycle physically left-to-right on 7-input:
```python
for input_num in [1, 5, 2, 6, 3, 7, 4]:
    switch.switch_input(input_num)
```

## Commands Reference

### Input Switching

**Switch to Specific Input:**
```
$I[1-7]\r\n
```

Examples:
- `$I1\r\n` - Switch to input 1
- `$I2\r\n` - Switch to input 2
- `$I7\r\n` - Switch to input 7

**Response:** Device sends status message confirming switch:
```
Switch to Input: (2)
```

### Firmware Information

**Get Firmware Version:**
```
$FWV\r\n
```

**Response Example:**
```
FW Version:  v1.3.0
PCB Version: 7
Config:      OPTICAL_IN RCA/OPT_IN AUDIO_DAC
Settings:    INVALID_PAKETS_DETECTION ZERO_PAKETS_DETECTION
```

### Configuration Commands

**Invalid Packet Detection:**
- `$CI1\r\n` - Enable invalid packet detection
- `$CI0\r\n` - Disable invalid packet detection

**Zero Packet Detection:**
- `$CZ1\r\n` - Enable zero packet detection
- `$CZ0\r\n` - Disable zero packet detection

**Timeout Configuration:**
```
$CT[char]\r\n
```

Where `[char]` is ASCII character calculated as: `char_code = seconds + 50`

- Valid range: 1-200 seconds (ASCII 51-250)
- Default: 10 seconds (ASCII 60 = '<')

**Examples:**
- 5 seconds: ASCII 55 ('7') → `$CT7\r\n`
- 10 seconds: ASCII 60 ('<') → `$CT<\r\n`
- 15 seconds: ASCII 65 ('A') → `$CTA\r\n`
- 20 seconds: ASCII 70 ('F') → `$CTF\r\n`

**Python Helper:**
```python
def set_timeout(seconds):
    if not 1 <= seconds <= 200:
        raise ValueError("Timeout must be 1-200 seconds")
    char_code = seconds + 50
    return f"$CT{chr(char_code)}\r\n"
```

### LED Control

**Active Input LEDs (Solid):**
```
$CLA1\r\n - Enable LEDs on active input (solid)
$CLA0\r\n - Disable LEDs on active input
```

**Inactive Input LEDs (Blinking):**
```
$CLI1\r\n - Enable LEDs on inactive inputs (blinking)
$CLI0\r\n - Disable LEDs on inactive inputs
```

**Inactive Red LEDs (No Signal):**
```
$CLR1\r\n - Enable red LEDs on inactive inputs without signal
$CLR0\r\n - Disable red LEDs on inactive inputs without signal
```

**LED Display Mode:**
```
$CLM1\r\n - Standard mode (default)
$CLM0\r\n - Alternative mode
```

**Standard LED Mode (Default):**
| Input State | LED Behavior | Color Meaning |
|-------------|-------------|---------------|
| Active input | Solid | Red=no signal, Green=valid signal, Orange=invalid/zero |
| Inactive input | Blinking | Same color codes |

**Alternative LED Mode:**
| Input State | Signal Status | LED Behavior |
|-------------|---------------|--------------|
| Active input | No signal | Blinking red |
| Active input | Valid signal | Solid red |
| Active input | Invalid/zero | Blinking orange |
| Inactive input | No signal | LEDs off |
| Inactive input | Valid signal | Solid green |
| Inactive input | Invalid/zero | Solid orange |

### Output Control

**Output Behavior (No Signal on Any Input):**
```
$CO1\r\n - Disable outputs when no signal on any input (default)
$CO0\r\n - Keep all outputs always on
```

Use `$CO0` if you want audio output even when all inputs have no signal. Use `$CO1` (default) to mute output when no valid input is detected.

**Invalid/Zero Packet Forwarding:**
```
$CK1\r\n - Forward invalid/zero packets (default)
$CK0\r\n - Disable outputs when current input is invalid/zero
```

Use `$CK1` (default) to pass through S/PDIF packets even when marked invalid or containing zeros. Use `$CK0` to mute output when the current input has invalid/zero packets.

**Difference Between CO and CK:**
- **CO**: Controls output when **ALL** inputs have no signal
- **CK**: Controls output when **CURRENT** input has invalid/zero packets

**Example Scenarios:**

*Keep audio always playing (even silence):*
```python
serial.write(b"$CO0\r\n")  # Always on
serial.write(b"$CK1\r\n")  # Forward invalid
```

*Mute output when signal quality poor:*
```python
serial.write(b"$CO1\r\n")  # Disable when no signal
serial.write(b"$CK0\r\n")  # Don't forward invalid
```

### Firmware Update

**Enter Bootloader Mode:**
```
$FWU\r\n
```

⚠️ **Warning:** Device disconnects and enters Atmel bootloader mode. VID/PID changes. Use Atmel Flip tool for firmware updates.

## Timing Considerations

### Status Message Timing
- Device sends status **every 2 seconds** for active input
- Cannot monitor inactive inputs simultaneously
- Status messages are buffered in serial receive buffer

**Best Practice for Reading Status:**
```python
# Clear old buffered data
serial.reset_input_buffer()

# Send command
serial.write(b"$I2\r\n")

# Wait for fresh status (3+ seconds recommended)
time.sleep(3)

# Read new status
messages = []
while serial.in_waiting:
    line = serial.readline().decode('utf-8').strip()
    messages.append(line)
```

### Command Timing
- Wait ~100ms after sending command before reading
- For verification, wait 2-3 seconds for status update
- No command acknowledgment (verify via status messages)

## Example Communication Session

```python
import serial
import time

# Connect
ser = serial.Serial('/dev/cu.usbmodem8444101', 9600, timeout=2)
time.sleep(0.1)

# Get firmware version
ser.write(b"$FWV\r\n")
time.sleep(1)
while ser.in_waiting:
    print(ser.readline().decode('utf-8').strip())

# Switch to input 2
ser.reset_input_buffer()
ser.write(b"$I2\r\n")
time.sleep(3)
while ser.in_waiting:
    line = ser.readline().decode('utf-8').strip()
    if 'current input' in line:
        print(f"Confirmed: {line}")

# Configure timeout to 15 seconds
ser.write(b"$CTA\r\n")  # ASCII 65 = 15 + 50
time.sleep(0.1)

# Enable invalid packet detection
ser.write(b"$CI1\r\n")
time.sleep(0.1)

# Close
ser.close()
```

## Disabling Automatic Switching

To disable automatic switching (device stays on current input):

```python
# Disable both invalid and zero packet detection
serial.write(b"$CI0\r\n")  # Disable invalid detection
serial.write(b"$CZ0\r\n")  # Disable zero detection
```

To re-enable automatic switching:

```python
serial.write(b"$CI1\r\n")  # Enable invalid detection
serial.write(b"$CZ1\r\n")  # Enable zero detection
```

**Note:** Even with auto-switching disabled, the device may still switch to higher priority inputs when a signal appears on them.

## Common Patterns

### Verify Input Switch
```python
def verify_switch(serial, input_num):
    serial.reset_input_buffer()
    serial.write(f"$I{input_num}\r\n".encode())
    time.sleep(3)

    while serial.in_waiting:
        line = serial.readline().decode('utf-8').strip()
        match = re.search(r'current input \((\d+)\)', line)
        if match and int(match.group(1)) == input_num:
            return True
    return False
```

### Monitor Continuous Status
```python
def monitor_status(serial):
    while True:
        if serial.in_waiting:
            line = serial.readline().decode('utf-8').strip()
            if line:
                print(f"[{time.strftime('%H:%M:%S')}] {line}")
        time.sleep(0.1)
```

## Troubleshooting

**Device Not Found:**
- Check VID:PID is `0x3eb:0x204b` (not `0x2341:0x0070` as in some docs)
- Device name may appear as "Audio Switch"
- Try `ls /dev/cu.*` or `ls /dev/ttyACM*`

**No Status Messages:**
- Device sends status every 2 seconds - wait longer
- Check timeout parameter on serial.Serial()
- Clear input buffer before reading: `serial.reset_input_buffer()`

**Switch Not Confirmed:**
- Wait minimum 3 seconds after command for status update
- Parse full status output for "current input (N)"
- Device may not switch if higher priority input has signal

**Commands Not Working:**
- Verify `\r\n` line endings (not just `\n`)
- Commands are case-sensitive
- Dollar sign `$` prefix is required
- Check baud rate is 9600

## Device Behavior Notes

### Automatic Switching Priority
- Lower input numbers have **higher priority**
- Input 1 > Input 2 > Input 3... etc.
- Device automatically switches to highest priority input with valid signal
- Manual switch commands override automatic behavior temporarily

### Signal Detection
- Device detects optical light or coaxial signal presence
- Analyzes S/PDIF packet validity (INVALID, ZERO flags)
- Falls back to lower priority input after timeout (default 10s)
- Higher priority input always overrides when signal appears

### Manual Override
- `$I[N]\r\n` command forces switch to specific input
- Device may auto-switch away if higher priority signal appears
- Disable auto-switching by disabling invalid/zero detection

## Additional Resources

- Firmware versions: v1.2.3, v1.3.0
- Full documentation: `docs/Automatic_Audio_Switch.pdf`
- Client tool and firmware updates available from manufacturer
