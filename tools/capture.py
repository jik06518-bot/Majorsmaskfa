"""Capture a fresh save and opening with a trusted ParaLLEl N64 libretro core."""

import argparse
import ctypes as C
import json
import pathlib
import statistics
import time

from PIL import Image

Path = pathlib.Path
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("rom", type=Path)
parser.add_argument("folder", type=Path)
parser.add_argument(
    "--core",
    type=Path,
    default=Path(__file__).resolve().parents[2]
    / "majora-references/libretro/parallel_n64_libretro.so",
)
parser.add_argument("--frames", type=int, default=2800)
parser.add_argument("--every", type=int, default=80)
parser.add_argument(
    "--keys",
    type=Path,
    help="Override input with JSON [[first_frame, joypad_button], ...]",
)
parser.add_argument(
    "--save-in", type=Path, help="Restore an export made by this same core"
)
parser.add_argument(
    "--save-out", type=Path, help="Export libretro save RAM to a new file"
)
args = parser.parse_args()
if args.save_out and args.save_out.exists():
    parser.error("Choose a new file for --save-out")
if args.every < 1 or args.frames < 1:
    parser.error("Frame count and interval must be positive")
core = C.CDLL(str(args.core.resolve()))
U = C.c_uint
P = C.c_void_p
S = C.c_size_t
V = C.c_char_p


class Game(C.Structure):
    _fields_ = [("path", V), ("data", P), ("size", S), ("meta", V)]


class Var(C.Structure):
    _fields_ = [("key", V), ("value", V)]


class System(C.Structure):
    _fields_ = [
        ("name", V),
        ("version", V),
        ("extensions", V),
        ("full", C.c_bool),
        ("block", C.c_bool),
    ]


folder = args.folder.resolve()
folder.mkdir(exist_ok=False, parents=True)
directory = str(folder).encode()
options = {
    b"parallel-n64-gfxplugin": b"angrylion",
    b"parallel-n64-rspplugin": b"cxd4",
    b"parallel-n64-cpucore": b"dynamic_recompiler",
    b"parallel-n64-angrylion-multithread": b"4",
    b"parallel-n64-angrylion-sync": b"Low",
    b"parallel-n64-pak1": b"memory",
}
samples = []
frame_times = []
fmt = 0
frame = 0
keys = 0
stick = (0, 0)


@C.CFUNCTYPE(C.c_bool, U, P)
def env(cmd, data):
    global fmt
    if cmd in (9, 30, 31):
        C.cast(data, C.POINTER(V))[0] = directory
        return True
    if cmd == 10:
        fmt = C.cast(data, C.POINTER(U))[0]
        return True
    if cmd == 15:
        var = C.cast(data, C.POINTER(Var))[0]
        if var.key in options:
            var.value = options[var.key]
            return True
        return False
    if cmd == 16:
        x = C.cast(data, C.POINTER(Var))
        for i in range(300):
            if not x[i].key:
                break
            v = x[i]
            if v.key in options:
                print(v.key, v.value, flush=True)
        return True
    if cmd == 17:
        C.cast(data, C.POINTER(C.c_bool))[0] = False
        return True
    if cmd == 3:
        C.cast(data, C.POINTER(C.c_bool))[0] = True
        return True
    if cmd == 51:
        C.cast(data, C.POINTER(U))[0] = 1
        return True
    return cmd in (8, 11, 18, 32, 35, 37, 42)


@C.CFUNCTYPE(None, P, U, U, S)
def video(ptr, w, h, pitch):
    if not ptr or frame % args.every:
        return
    if ptr > 2**63:
        return
    im = Image.frombytes(
        "RGB",
        (w, h),
        C.string_at(ptr, h * pitch),
        "raw",
        ["BGR;15", "BGRX", "BGR;16"][fmt],
        pitch,
    )
    if (w, h) == (640, 240):
        im = im.resize((640, 480), Image.Resampling.BILINEAR)
    im.save(folder / f"{frame:05}.png")
    lo, hi = im.convert("L").getextrema()
    samples.append({"frame": frame, "range": hi - lo, "near_blank": hi - lo <= 8})


@C.CFUNCTYPE(None, C.c_int16, C.c_int16)
def audio(a, b):
    pass


@C.CFUNCTYPE(S, P, S)
def batch(p, n):
    return n


@C.CFUNCTYPE(None)
def poll():
    pass


@C.CFUNCTYPE(C.c_int16, U, U, U, U)
def state(p, d, i, b):
    if p == 0 and d == 5 and i == 0 and b in (0, 1):
        return stick[b]
    if p == 0 and d == 1:
        return (keys >> b) & 1
    return 0


for k, f in [
    ("environment", env),
    ("video_refresh", video),
    ("audio_sample", audio),
    ("audio_sample_batch", batch),
    ("input_poll", poll),
    ("input_state", state),
]:
    getattr(core, "retro_set_" + k)(f)
info = System()
core.retro_get_system_info(C.byref(info))
print(info.name, info.version, info.full, flush=True)
core.retro_init()
rom = args.rom.resolve()
data = rom.read_bytes()
g = Game(str(rom).encode(), C.cast(V(data), P), len(data), None)
core.retro_load_game.restype = C.c_bool
if not core.retro_load_game(C.byref(g)):
    raise RuntimeError("Core rejected the image")
core.retro_set_controller_port_device(0, 1)
core.retro_get_memory_size.restype = S
core.retro_get_memory_data.restype = P


def save_ram():
    size = core.retro_get_memory_size(0)
    data = core.retro_get_memory_data(0)
    if not data or not 0 < size <= 16 * 1024 * 1024:
        raise RuntimeError("Save RAM unavailable")
    return data, size


if args.save_in:
    addr, size = save_ram()
    saved = args.save_in.read_bytes()
    if len(saved) != size:
        raise ValueError(f"Expected {size} bytes of save RAM")
    C.memmove(addr, saved, size)
start = time.monotonic()
# Controller IDs match this core's default layout (Start = 3, N64 A = 0).
# Allow for slight variation in boot, name entry and file select timing.
start_frames = [430, 570, 710, 1120, 1520, 1920]
a_frames = [820, 920, 1020, 1220, 1320, 1420, 1620, 1720, 1820, 2020, 2120, 2220]
events = [(f, 3) for f in start_frames] + [(f, 0) for f in a_frames]
directions = {
    "down": (0, 32767),
    "up": (0, -32767),
    "left": (-32767, 0),
    "right": (32767, 0),
}
if args.keys:
    events = json.loads(args.keys.read_text())
    for f, button in events:
        if (
            type(f) is not int
            or f < 0
            or not (
                type(button) is int
                and 0 <= button < 16
                or isinstance(button, str)
                and button in directions
            )
        ):
            parser.error("Invalid controller event")
for frame in range(args.frames + 1):
    keys = 0
    stick = (0, 0)
    for f, button in events:
        if button in directions:
            if 0 <= frame - f < 6:
                stick = directions[button]
        elif 0 <= frame - f <= 18:
            keys |= 1 << button
    t0 = time.perf_counter()
    core.retro_run()
    frame_times.append((time.perf_counter() - t0) * 1000)
    if frame % 240 == 0:
        print(frame, round(time.monotonic() - start, 1), flush=True)
if args.save_out:
    with args.save_out.open("xb") as file:
        file.write(C.string_at(*save_ram()))
core.retro_unload_game()
core.retro_deinit()
# Record frontend cost, not the game's internal frame rate. Leave screenshot
# encoding and startup out of the steady-state timing sample.
times = [dt for i, dt in enumerate(frame_times) if i >= 120 and i % args.every]
report = {
    "image": rom.name,
    "core": args.core.name,
    "frame_calls": len(frame_times),
    "sample_period": args.every,
    "samples": samples,
}
if times:
    report["host_ms_per_call"] = {
        "n": len(times),
        "mean": round(statistics.mean(times), 3),
        "median": round(statistics.median(times), 3),
        "p95": round(sorted(times)[int(0.95 * (len(times) - 1))], 3),
    }
(folder / "report.json").write_text(json.dumps(report, indent=2) + "\n")
if not samples or (args.frames >= 720 and all(x["near_blank"] for x in samples)):
    raise RuntimeError(
        "No visible image sampled; review frame interval and video backend"
    )
