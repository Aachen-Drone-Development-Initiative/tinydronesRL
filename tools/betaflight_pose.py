"""Show Betaflight's attitude estimate over USB serial."""

import argparse
from math import atan2, cos, hypot, radians, sin
from pathlib import Path
import struct

import pyray as rl

import meteor_serial_api as meteor


MSP_ATTITUDE = 108
DEFAULT_MODEL = Path(__file__).resolve().parents[1] / "resources" / "drone" / "crazyflie.glb"
MODEL_SCALE = 10


def read_attitude():
    roll, pitch, yaw = struct.unpack("<hhh", meteor.msp_request(MSP_ATTITUDE))
    return roll / 10, pitch / 10, yaw


def attitude_matrix(roll, pitch, yaw):
    # The simulator model uses +X forward and +Z up. MSP heading increases clockwise.
    return rl.matrix_rotate_zyx((radians(roll), radians(pitch), radians(-yaw)))


def update_orbit_camera(camera):
    wheel = rl.get_mouse_wheel_move()
    dragging = rl.is_mouse_button_down(rl.MOUSE_BUTTON_LEFT)
    if not dragging and wheel == 0:
        return

    x, y, z = camera.position.x, camera.position.y, camera.position.z
    horizontal_distance = hypot(x, y)
    distance = max(1.6, min(8.0, hypot(horizontal_distance, z) * 0.9 ** wheel))
    azimuth = atan2(y, x)
    elevation = atan2(z, horizontal_distance)

    if dragging:
        mouse_delta = rl.get_mouse_delta()
        azimuth -= mouse_delta.x * 0.005
        elevation += mouse_delta.y * 0.005
        # Keep the view direction away from the camera's up axis at the poles.
        elevation_limit = radians(84)
        elevation = max(-elevation_limit, min(elevation_limit, elevation))

    horizontal_distance = distance * cos(elevation)
    camera.position = (horizontal_distance * cos(azimuth),
                       horizontal_distance * sin(azimuth),
                       distance * sin(elevation))


def draw_attitude(camera, model, attitude):
    rl.begin_mode_3d(camera)

    grid_color = rl.Color(65, 77, 93, 255)
    for line in range(-5, 6):
        offset = line * 0.25
        rl.draw_line_3d((-1.25, offset, -0.95), (1.25, offset, -0.95), grid_color)
        rl.draw_line_3d((offset, -1.25, -0.95), (offset, 1.25, -0.95), grid_color)

    if attitude is not None:
        model.transform = attitude_matrix(*attitude)
        rl.draw_model(model, (0, 0, 0), MODEL_SCALE, rl.WHITE)
        nose = rl.vector3_transform((0.38, 0, 0.04), model.transform)
        tip = rl.vector3_transform((0.85, 0, 0.04), model.transform)
        rl.draw_line_3d(nose, tip, rl.SKYBLUE)
        rl.draw_sphere(tip, 0.025, rl.SKYBLUE)

    rl.end_mode_3d()


def draw_readings(attitude, attitude_error):
    if attitude is not None:
        roll, pitch, yaw = attitude
        rl.draw_text(f"Roll {roll:+.1f}   Pitch {pitch:+.1f}   Yaw {yaw:03d} deg",
                     20, 18, 24, rl.RAYWHITE)
        rl.draw_text("Blue marker shows forward", 20, 48, 16, rl.SKYBLUE)
    if attitude_error:
        status = "Pose stale" if attitude is not None else "Waiting for attitude"
        rl.draw_text(f"{status} ({attitude_error})", 20, 74, 18, rl.ORANGE)


def run_viewer(model_path):
    rl.set_config_flags(rl.FLAG_WINDOW_RESIZABLE | rl.FLAG_MSAA_4X_HINT)
    rl.init_window(920, 680, "Betaflight Pose")
    if not rl.is_window_ready():
        raise RuntimeError("Could not open a raylib window")

    try:
        model = rl.load_model(str(model_path))
        try:
            if not rl.is_model_valid(model):
                raise RuntimeError(f"Could not load model: {model_path}")

            rl.set_window_min_size(600, 420)
            rl.set_target_fps(60)
            camera = rl.Camera3D((1.85, -1.6, 1.65), (0, 0, 0), (0, 0, 1), 40,
                                 rl.CAMERA_PERSPECTIVE)
            attitude = None

            while not rl.window_should_close():
                update_orbit_camera(camera)
                attitude_error = None
                try:
                    attitude = read_attitude()
                except (RuntimeError, struct.error) as error:
                    attitude_error = str(error)
                    meteor.reset_input_buffer()

                rl.begin_drawing()
                rl.clear_background(rl.Color(31, 37, 46, 255))
                draw_attitude(camera, model, attitude)
                draw_readings(attitude, attitude_error)
                rl.draw_text("Left-drag to orbit   Scroll to zoom", 20,
                             rl.get_screen_height() - 32, 16, rl.LIGHTGRAY)
                rl.end_drawing()
        finally:
            rl.unload_model(model)
    finally:
        rl.close_window()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("port", help="Betaflight MSP serial port, e.g. /dev/ttyACM0")
    parser.add_argument("--baud", type=int, default=115200, help="serial baud rate (default: 115200)")
    parser.add_argument("--model", type=Path, default=DEFAULT_MODEL, help="path to crazyflie.glb")
    args = parser.parse_args()

    if not args.model.is_file():
        parser.error(f"Model not found: {args.model}. See tools/README.md or pass --model.")

    try:
        meteor.connect(args.port, baudrate=args.baud, timeout=0.05)
        try:
            run_viewer(args.model)
        finally:
            meteor.disconnect()
    except (RuntimeError, OSError) as error:
        parser.exit(1, f"{error}\n")
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
