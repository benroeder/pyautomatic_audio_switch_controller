#!/usr/bin/env python3
"""Command-line interface for Automatic Audio Switch."""

import argparse
import sys
from .device import AudioSwitch


def cmd_status(args):
    """Show device status."""
    with AudioSwitch(args.port) as switch:
        print(f"Connected to {switch.port}")
        print("\nReading status (2 seconds)...")
        messages = switch.read_status(timeout=2.0)

        if messages:
            for msg in messages:
                print(msg)
        else:
            print("No status messages received")


def cmd_switch(args):
    """Switch to specific input."""
    with AudioSwitch(args.port) as switch:
        print(f"Switching to input {args.input}")
        switch.switch_input(args.input)
        print("Done")


def cmd_info(args):
    """Get firmware version."""
    with AudioSwitch(args.port) as switch:
        print("Firmware version:")
        info = switch.get_firmware_version()
        for line in info:
            print(line)


def cmd_config(args):
    """Change device configuration."""
    with AudioSwitch(args.port) as switch:
        if args.invalid is not None:
            enabled = args.invalid == "on"
            print(f"Setting invalid packet detection: {'ON' if enabled else 'OFF'}")
            switch.set_invalid_detection(enabled)

        if args.zero is not None:
            enabled = args.zero == "on"
            print(f"Setting zero packet detection: {'ON' if enabled else 'OFF'}")
            switch.set_zero_detection(enabled)

        if args.timeout is not None:
            print(f"Setting timeout: {args.timeout} seconds")
            switch.set_timeout(args.timeout)

        print("Configuration updated")


def cmd_monitor(args):
    """Monitor device status continuously."""
    print("Monitoring device (Ctrl+C to stop)...")
    print()

    with AudioSwitch(args.port) as switch:
        try:
            while True:
                messages = switch.read_status(timeout=2.0)
                for msg in messages:
                    print(msg)
        except KeyboardInterrupt:
            print("\nStopped")


def cmd_auto_on(args):
    """Enable automatic switching."""
    with AudioSwitch(args.port) as switch:
        print("Enabling automatic switching...")
        switch.enable_auto_switching()
        print("Automatic switching enabled")
        print("Device will automatically fall back to lower priority inputs")


def cmd_auto_off(args):
    """Disable automatic switching."""
    with AudioSwitch(args.port) as switch:
        print("Disabling automatic switching...")
        switch.disable_auto_switching()
        print("Automatic switching disabled")
        print("Device will stay on current input regardless of signal quality")


def cmd_led(args):
    """Configure LED settings."""
    with AudioSwitch(args.port) as switch:
        changed = False

        if args.active is not None:
            enabled = args.active == "on"
            print(f"Setting active input LEDs: {'ON' if enabled else 'OFF'}")
            switch.set_led_active(enabled)
            changed = True

        if args.inactive is not None:
            enabled = args.inactive == "on"
            print(f"Setting inactive input LEDs: {'ON' if enabled else 'OFF'}")
            switch.set_led_inactive(enabled)
            changed = True

        if args.red is not None:
            enabled = args.red == "on"
            print(f"Setting red LEDs (no signal): {'ON' if enabled else 'OFF'}")
            switch.set_led_red(enabled)
            changed = True

        if args.mode is not None:
            alt = args.mode == "alternative"
            print(f"Setting LED mode: {args.mode}")
            switch.set_led_mode(alternative=alt)
            changed = True

        if changed:
            print("LED configuration updated")
        else:
            print("No LED settings changed (use --help to see options)")


def cmd_output(args):
    """Configure output settings."""
    with AudioSwitch(args.port) as switch:
        changed = False

        if args.always_on is not None:
            enabled = args.always_on == "on"
            print(f"Output always on: {'ON' if enabled else 'OFF'}")
            switch.set_output_always_on(enabled)
            changed = True

        if args.forward_invalid is not None:
            enabled = args.forward_invalid == "on"
            print(f"Forward invalid packets: {'ON' if enabled else 'OFF'}")
            switch.set_output_forward_invalid(enabled)
            changed = True

        if changed:
            print("Output configuration updated")
        else:
            print("No output settings changed (use --help to see options)")


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Control Automatic Audio Switch device",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    parser.add_argument(
        "-p", "--port", help="Serial port (auto-detects if not specified)"
    )

    subparsers = parser.add_subparsers(dest="command", help="Command to execute")
    subparsers.required = True

    # Status command
    parser_status = subparsers.add_parser("status", help="Show device status")
    parser_status.set_defaults(func=cmd_status)

    # Switch command
    parser_switch = subparsers.add_parser("switch", help="Switch to specific input")
    parser_switch.add_argument("input", type=int, help="Input number (1-7)")
    parser_switch.set_defaults(func=cmd_switch)

    # Info command
    parser_info = subparsers.add_parser("info", help="Show firmware version")
    parser_info.set_defaults(func=cmd_info)

    # Config command
    parser_config = subparsers.add_parser("config", help="Change device configuration")
    parser_config.add_argument(
        "--invalid", choices=["on", "off"], help="Invalid packet detection"
    )
    parser_config.add_argument(
        "--zero", choices=["on", "off"], help="Zero packet detection"
    )
    parser_config.add_argument("--timeout", type=int, help="Timeout in seconds (1-200)")
    parser_config.set_defaults(func=cmd_config)

    # Monitor command
    parser_monitor = subparsers.add_parser(
        "monitor", help="Monitor device status continuously"
    )
    parser_monitor.set_defaults(func=cmd_monitor)

    # Auto-on command
    parser_auto_on = subparsers.add_parser("auto-on", help="Enable automatic switching")
    parser_auto_on.set_defaults(func=cmd_auto_on)

    # Auto-off command
    parser_auto_off = subparsers.add_parser(
        "auto-off", help="Disable automatic switching"
    )
    parser_auto_off.set_defaults(func=cmd_auto_off)

    # LED command
    parser_led = subparsers.add_parser("led", help="Configure LED settings")
    parser_led.add_argument(
        "--active", choices=["on", "off"], help="Active input LEDs (solid)"
    )
    parser_led.add_argument(
        "--inactive", choices=["on", "off"], help="Inactive input LEDs (blinking)"
    )
    parser_led.add_argument(
        "--red", choices=["on", "off"], help="Red LEDs on inputs without signal"
    )
    parser_led.add_argument(
        "--mode", choices=["standard", "alternative"], help="LED display mode"
    )
    parser_led.set_defaults(func=cmd_led)

    # Output command
    parser_output = subparsers.add_parser("output", help="Configure output settings")
    parser_output.add_argument(
        "--always-on", choices=["on", "off"], help="Keep outputs always on"
    )
    parser_output.add_argument(
        "--forward-invalid", choices=["on", "off"], help="Forward invalid/zero packets"
    )
    parser_output.set_defaults(func=cmd_output)

    args = parser.parse_args()

    try:
        args.func(args)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
