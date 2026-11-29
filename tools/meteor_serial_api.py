import struct
import serial

# Drone, viewed from above where front is facing up.
# Numbers follow Betaflight's QUAD X mixer with the factory motor mapping.
#
#        4                 2
#          \      ^      /
#           \           /
#               [FC]
#           /           \
#          /             \
#        3                 1

BR = 1  # Bottom Right
TR = 2  # Top Right
BL = 3  # Bottom Left
TL = 4  # Top Left
ALL_MOTORS = (BR, TR, BL, TL)

# MSP command IDs
_MSP_READ_STATUS = 101
_MSP_READ_BATTERY_STATE = 130
_MSP_READ_MOTOR_TELEMETRY = 139
_MSP_WRITE_MOTOR_OUTPUTS = 214

# MSP motor values use the legacy 1000-2000 PWM scale.
# With standard DShot, 1000 maps to stop (0) and 1001-2000 map linearly to 48-2047.
# The ESC receives these values in digital DShot frames.
MSP_THROTTLE_MIN = 1000
MSP_THROTTLE_MAX = 2000

_ZERO_THROTTLE_OUTPUTS = (MSP_THROTTLE_MIN,) * 4

# Each little-endian motor record contains RPM, invalid packet rate, ESC temperature,
# voltage, current, and consumed charge. A one-byte motor count precedes the records.
_PER_MOTOR_TELEMETRY_STRUCT = struct.Struct("<IHBHHH")
_port = None


def msp_request(command, payload=b""):
    """Send an MSP v1 command and return its reply payload as bytes."""

    def msp_checksum(data):
        checksum = 0
        for byte in data:
            checksum ^= byte
        return checksum
    
    request_body = bytes((len(payload), command)) + payload
    _port.write(b"$M<" + request_body + bytes((msp_checksum(request_body),)))

    reply_header = _port.read(5)
    if len(reply_header) != 5 or reply_header[:3] != b"$M>" or reply_header[4] != command:
        raise RuntimeError(f"Missing or unexpected MSP reply for command {command}")

    # The length in the header counts payload bytes. One checksum byte follows.
    reply_size = reply_header[3] + 1
    reply_body = _port.read(reply_size)
    if len(reply_body) != reply_size or msp_checksum(reply_header[3:] + reply_body):
        raise RuntimeError(f"Incomplete or corrupt MSP reply for command {command}")
    return reply_body[:-1]


def connect(port, *, baudrate=115200, timeout=0.5):
    """Open one USB serial connection."""
    global _port
    _port = serial.Serial(port, baudrate, timeout=timeout, write_timeout=timeout, exclusive=True)


def reset_input_buffer():
    """Discard unread bytes on the shared connection."""
    _port.reset_input_buffer()


def disconnect():
    """Close the serial connection."""
    _port.close()


def throttle_to_msp(throttle):
    """Convert normalized throttle in [0, 1] to an integer MSP motor value."""
    if not 0 <= throttle <= 1:
        raise ValueError("Normalized throttle must be in the range [0, 1]")
    if throttle == 0:
        return MSP_THROTTLE_MIN

    throttle_span = MSP_THROTTLE_MAX - MSP_THROTTLE_MIN
    return MSP_THROTTLE_MIN + max(1, round(throttle * throttle_span))


def set_motor(motor, throttle):
    """Set one motor to an integer MSP value and stop the other three."""
    set_motors((motor,), throttle)


def set_motors(motors, throttle):
    """Set selected motors to an integer MSP value from 1000 to 2000."""
    if not MSP_THROTTLE_MIN <= throttle <= MSP_THROTTLE_MAX:
        raise ValueError(f"MSP throttle must be in [{MSP_THROTTLE_MIN}, {MSP_THROTTLE_MAX}]")

    outputs = list(_ZERO_THROTTLE_OUTPUTS)
    for motor in motors:
        motor_index = ALL_MOTORS.index(motor)
        outputs[motor_index] = throttle

    msp_request(_MSP_WRITE_MOTOR_OUTPUTS, struct.pack("<4H", *outputs))


def stop_motors():
    """Send zero throttle to all four motors."""
    reset_input_buffer()
    msp_request(_MSP_WRITE_MOTOR_OUTPUTS, struct.pack("<4H", *_ZERO_THROTTLE_OUTPUTS))


def read_rpm():
    """Return mechanical RPM by motor number. Zero can also mean no signal."""
    data = msp_request(_MSP_READ_MOTOR_TELEMETRY)
    motor_count = data[0]
    rpm_by_motor = {}
    for motor_index in range(motor_count):
        offset = 1 + motor_index * _PER_MOTOR_TELEMETRY_STRUCT.size
        motor_number = motor_index + 1
        rpm_by_motor[motor_number] = _PER_MOTOR_TELEMETRY_STRUCT.unpack_from(data, offset)[0]
    return rpm_by_motor


def read_battery():
    """Return battery voltage in volts, current in amps, and cell count."""
    battery_state = msp_request(_MSP_READ_BATTERY_STATE)
    # Cell count at byte 0, signed current at byte 6, and voltage at byte 9.
    cell_count, current_centiamps, voltage_centivolts = struct.unpack_from("<B5xhxH", battery_state)
    return {
        "voltage_v": voltage_centivolts / 100,
        "current_a": current_centiamps / 100,
        "cell_count": cell_count,
    }


def status():
    """Print arming state, battery readings, motor count, and RPM."""
    flight_status = msp_request(_MSP_READ_STATUS)
    battery = read_battery()
    rpm_by_motor = read_rpm()

    # The ARM mode flag is bit 0 of the mode flags starting at byte 6.
    armed = bool(flight_status[6] & 1)

    print(f"Armed: {'yes' if armed else 'no'}")
    if battery["cell_count"]:
        print(f"Battery: {battery['voltage_v']:.2f} V, {battery['current_a']:.2f} A "
              f"({battery['cell_count']}S)")
    else:
        print("Battery: not detected")
    motor_rpm = ", ".join(f"{motor}={rpm}" for motor, rpm in rpm_by_motor.items())
    print(f"Motors: {len(rpm_by_motor)}")
    print(f"Motor RPM: {motor_rpm}")


def close():
    """Stop all motors and close the serial port."""
    try:
        stop_motors()
    finally:
        disconnect()
