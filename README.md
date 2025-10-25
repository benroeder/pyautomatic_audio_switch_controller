# Automatic Audio Switch Controller

Python controller for the Automatic Audio Switch device - a hardware S/PDIF audio switcher with priority-based automatic input selection.

**Device:** [Available on Tindie](https://www.tindie.com/products/beni_skate/automatic-spdif-opticalrca-audio-switch/)

## Setup

```bash
# Create and activate virtual environment
python3 -m venv venv
source venv/bin/activate  # On macOS/Linux

# Install dependencies
pip install -r requirements.txt
```

## Usage

The device will be auto-detected by USB VID/PID (2341:0070). If you have multiple devices or need to specify a port manually, use the `-p` flag.

### Check Status

```bash
python -m audio_switch.cli status
```

### Switch Input

```bash
python -m audio_switch.cli switch 2  # Switch to input 2
```

### Get Firmware Info

```bash
python -m audio_switch.cli info
```

### Configure Settings

```bash
# Enable/disable invalid packet detection
python -m audio_switch.cli config --invalid on
python -m audio_switch.cli config --invalid off

# Enable/disable zero packet detection
python -m audio_switch.cli config --zero on

# Set timeout (1-200 seconds)
python -m audio_switch.cli config --timeout 15
```

### Automatic Switching

Control whether the device automatically falls back to lower priority inputs:

```bash
# Disable automatic switching (stay on current input)
python -m audio_switch.cli auto-off

# Enable automatic switching (default behavior)
python -m audio_switch.cli auto-on
```

When automatic switching is **disabled**:
- Device stays on current input regardless of signal quality
- Useful when you want manual control only
- Device may still switch to higher priority inputs when signal appears

When automatic switching is **enabled** (default):
- Device automatically falls back to lower priority inputs after timeout
- Detects invalid/zero packets and switches accordingly

### LED Control

Configure LED behavior on the device:

```bash
# Control active input LEDs (solid)
python -m audio_switch.cli led --active on
python -m audio_switch.cli led --active off

# Control inactive input LEDs (blinking)
python -m audio_switch.cli led --inactive on
python -m audio_switch.cli led --inactive off

# Control red LEDs on inputs without signal
python -m audio_switch.cli led --red on
python -m audio_switch.cli led --red off

# Change LED display mode
python -m audio_switch.cli led --mode standard
python -m audio_switch.cli led --mode alternative

# Combine multiple settings
python -m audio_switch.cli led --active off --inactive on --mode alternative
```

**LED Modes:**
- **Standard** (default): Active=solid, Inactive=blinking, Red/Green/Orange colors
- **Alternative**: Active signal=solid red, No signal=blinking red, Inactive with signal=solid green/orange, Inactive no signal=off

### Output Control

Configure audio output behavior:

```bash
# Keep outputs always on (even with no signal)
python -m audio_switch.cli output --always-on on

# Disable outputs when no signal (default)
python -m audio_switch.cli output --always-on off

# Forward invalid/zero packets (default)
python -m audio_switch.cli output --forward-invalid on

# Disable output when current input is invalid/zero
python -m audio_switch.cli output --forward-invalid off
```

### Monitor Device

Continuously monitor device status (Ctrl+C to stop):

```bash
python -m audio_switch.cli monitor
```

### Specify Port Manually

```bash
python -m audio_switch.cli -p /dev/cu.usbmodem101 status
```

### Cycle Through Inputs

Test all inputs by cycling through them in physical left-to-right order:

```bash
# Cycle through 4 inputs once
python cycle_inputs.py -n 4

# Cycle through 7 inputs
python cycle_inputs.py -n 7

# Custom delay (minimum 3 seconds for verification)
python cycle_inputs.py -n 7 -d 4

# Continuous cycling until Ctrl+C
python cycle_inputs.py -n 7 -c
```

## Python API

```python
from audio_switch import AudioSwitch

# Use context manager
with AudioSwitch() as switch:
    # Switch input
    switch.switch_input(2)

    # Read status
    messages = switch.read_status(timeout=2.0)
    for msg in messages:
        print(msg)

    # Configure
    switch.set_invalid_detection(True)
    switch.set_zero_detection(True)
    switch.set_timeout(15)  # seconds

    # Control automatic switching
    switch.disable_auto_switching()  # Stay on current input
    switch.enable_auto_switching()   # Auto fallback (default)

    # LED control
    switch.set_led_active(True)      # Enable active input LEDs
    switch.set_led_inactive(False)   # Disable inactive input LEDs
    switch.set_led_red(True)         # Enable red LEDs for no signal
    switch.set_led_mode(alternative=False)  # Standard mode

    # Output control
    switch.set_output_always_on(False)      # Disable when no signal (default)
    switch.set_output_forward_invalid(True)  # Forward invalid packets (default)

# Or manage connection manually
switch = AudioSwitch()
switch.connect()
switch.switch_input(1)
switch.disconnect()
```

## Device Information

- **USB VID:PID**: 0x3eb:0x204b (Atmel)
- **Interface**: Virtual COM port
- **Baud rate**: 9600
- **Command format**: `$CMD\r\n`

See `docs/PROTOCOL.md` for complete protocol reference.

**Device Documentation:** [Official PDF](https://d3s5r33r268y59.cloudfront.net/datasheets/10187/2024-05-22-07-24-01/Automatic_Audio_Switch.pdf) (cached version: `docs/Automatic_Audio_Switch.pdf`)

## Input Numbering

- **4-input switch**: 1-2-3-4 (left to right)
- **7-input switch**: 1-5-2-6-3-7-4 (left to right)

## License

MIT
