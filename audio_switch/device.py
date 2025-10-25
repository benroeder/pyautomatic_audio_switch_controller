"""Serial communication with Automatic Audio Switch."""

import serial
import serial.tools.list_ports
import time


class AudioSwitch:
    """
    Interface to Automatic Audio Switch device.

    Parameters
    ----------
    port : str, optional
        Serial port path. If None, auto-detects by VID/PID.
    baudrate : int, default=9600
        Serial communication baud rate.
    timeout : float, default=2.0
        Read timeout in seconds.
    """

    VID_PID = "3eb:204b"  # USB VID:PID for the device (Atmel)

    def __init__(self, port=None, baudrate=9600, timeout=2.0):
        if port is None:
            port = self._find_device()

        self.port = port
        self.baudrate = baudrate
        self.timeout = timeout
        self.serial = None

    def _find_device(self):
        """Find device by VID/PID."""
        ports = serial.tools.list_ports.comports()
        for port in ports:
            if port.vid == 0x3eb and port.pid == 0x204b:
                return port.device
        raise RuntimeError(f"Device not found (VID:PID {self.VID_PID})")

    def connect(self):
        """Open serial connection to device."""
        self.serial = serial.Serial(
            self.port,
            baudrate=self.baudrate,
            timeout=self.timeout
        )
        time.sleep(0.1)  # Give device time to initialize

    def disconnect(self):
        """Close serial connection."""
        if self.serial and self.serial.is_open:
            self.serial.close()

    def send_command(self, command):
        """
        Send command to device.

        Parameters
        ----------
        command : str
            Command without $ prefix or \\r\\n suffix.
        """
        if not self.serial or not self.serial.is_open:
            raise RuntimeError("Not connected. Call connect() first.")

        cmd = f"${command}\r\n".encode()
        self.serial.write(cmd)
        time.sleep(0.1)

    def read_status(self, timeout=2.0):
        """
        Read status messages from device.

        Parameters
        ----------
        timeout : float, default=2.0
            How long to read messages in seconds.

        Returns
        -------
        list of str
            Status messages received.
        """
        if not self.serial or not self.serial.is_open:
            raise RuntimeError("Not connected. Call connect() first.")

        messages = []
        start = time.time()

        while time.time() - start < timeout:
            if self.serial.in_waiting:
                line = self.serial.readline().decode('utf-8', errors='ignore').strip()
                if line:
                    messages.append(line)
            time.sleep(0.1)

        return messages

    def switch_input(self, input_num):
        """
        Switch to specific input.

        Parameters
        ----------
        input_num : int
            Input number (1-7, depending on device model).
        """
        self.send_command(f"I{input_num}")

    def get_firmware_version(self):
        """Get firmware version and configuration."""
        self.send_command("FWV")
        return self.read_status(timeout=1.0)

    def set_invalid_detection(self, enabled):
        """Enable/disable invalid packet detection."""
        self.send_command(f"CI{1 if enabled else 0}")

    def set_zero_detection(self, enabled):
        """Enable/disable zero packet detection."""
        self.send_command(f"CZ{1 if enabled else 0}")

    def set_timeout(self, seconds):
        """
        Set timeout for falling back to lower priority input.

        Parameters
        ----------
        seconds : int
            Timeout in seconds (1-200).
        """
        if not 1 <= seconds <= 200:
            raise ValueError("Timeout must be between 1 and 200 seconds")

        # Convert seconds to ASCII character (51-250 range)
        char_code = seconds + 50
        if not 51 <= char_code <= 250:
            raise ValueError(f"Invalid timeout: {seconds}")

        self.send_command(f"CT{chr(char_code)}")

    def disable_auto_switching(self):
        """
        Disable automatic input switching.

        Disables both invalid and zero packet detection, so the device
        will stay on the current input regardless of signal quality.
        Note: Device may still switch to higher priority inputs when
        signal appears.
        """
        self.set_invalid_detection(False)
        self.set_zero_detection(False)

    def enable_auto_switching(self):
        """
        Enable automatic input switching.

        Enables both invalid and zero packet detection, allowing the
        device to automatically fall back to lower priority inputs
        when signal quality is poor.
        """
        self.set_invalid_detection(True)
        self.set_zero_detection(True)

    def set_led_active(self, enabled):
        """
        Enable/disable LEDs on current active input (solid LED).

        Parameters
        ----------
        enabled : bool
            True to enable, False to disable.
        """
        self.send_command(f"CLA{1 if enabled else 0}")

    def set_led_inactive(self, enabled):
        """
        Enable/disable LEDs on inactive inputs (blinking LEDs).

        Parameters
        ----------
        enabled : bool
            True to enable, False to disable.
        """
        self.send_command(f"CLI{1 if enabled else 0}")

    def set_led_red(self, enabled):
        """
        Enable/disable red LEDs on inactive inputs without signal.

        Parameters
        ----------
        enabled : bool
            True to enable blinking red LEDs, False to disable.
        """
        self.send_command(f"CLR{1 if enabled else 0}")

    def set_led_mode(self, alternative=False):
        """
        Set LED display mode.

        Parameters
        ----------
        alternative : bool
            True for alternative LED mode, False for standard mode (default).

        Notes
        -----
        Standard mode:
            - Active input: solid LED
            - Inactive inputs: blinking LED
            - Red=no signal, Green=signal, Orange=invalid/zero

        Alternative mode:
            - Active input with signal: solid red
            - Active input no signal: blinking red
            - Inactive inputs with signal: solid green/orange
            - Inactive inputs no signal: LEDs off
        """
        self.send_command(f"CLM{0 if alternative else 1}")

    def set_output_always_on(self, enabled):
        """
        Control output behavior when no signal.

        Parameters
        ----------
        enabled : bool
            True to keep outputs always on.
            False to disable outputs when no signal on any input (default).
        """
        self.send_command(f"CO{0 if enabled else 1}")

    def set_output_forward_invalid(self, enabled):
        """
        Control whether to forward invalid/zero packets.

        Parameters
        ----------
        enabled : bool
            True to forward invalid/zero packets (default).
            False to disable outputs when current input is invalid/zero.
        """
        self.send_command(f"CK{1 if enabled else 0}")

    def __enter__(self):
        """Context manager entry."""
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.disconnect()
