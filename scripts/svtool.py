"""One local CLI for direct SVU files, recipe builds, and window-only captures."""

import contextlib
import ctypes
import hashlib
import json
import math
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import svu  # noqa: E402
from provision import BASE, engine, verify  # noqa: E402

NATIVE = engine("native")
UI = engine("ui") / "scripts"
DUO = HERE.parents[1] / "desktop-duo/scripts/duo.py"
CONFIG = BASE / "state/config.json"
exe = os.environ.get("SV5_EXE")
if not exe and CONFIG.is_file():
    exe = json.loads(CONFIG.read_text(encoding="utf-8")).get("exe")
APP = Path(exe).expanduser().resolve() if exe else None
EXPECTED = "82f1a0f823450dcf9439370c3e7c601e99da05d5aba008ab96385f41398f001f"
if APP:
    os.environ["SV5_EXE"] = str(APP)
os.environ.update(
    SV5_HOME=str(BASE / "state"),
    PYTHONUTF8="1",
    PYTHONDONTWRITEBYTECODE="1",
)
SAMPLES = ("nrz-rz", "ami", "multiply")


def require(value, msg):
    if not value:
        raise ValueError(msg)


def show(value):
    print(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False))


def appcheck():
    require(
        APP is not None
        and APP.is_file()
        and APP.name.lower() == "sysvu_32.exe"
        and hashlib.sha256(APP.read_bytes()).hexdigest() == EXPECTED,
        "Expected SystemView 5 Build046; set SV5_EXE for this shell.",
    )


def invoke(script, *args, capture=False):
    proc = subprocess.run(
        [sys.executable, "-B", "-X", "utf8", str(script), *map(str, args)],
        stdout=subprocess.PIPE if capture else None,
        encoding="utf-8",
    )
    if not capture:
        return proc.returncode
    try:
        data = json.loads(proc.stdout)
    except ValueError:
        raise RuntimeError(f"Invalid response from {script.name}")
    require(
        proc.returncode == 0 and data.get("ok", True),
        data.get("error", "Operation failed"),
    )
    return data


def idle():
    import psutil

    busy = [
        p.pid
        for p in psutil.process_iter(["name"])
        if (p.info["name"] or "").lower() == "sysvu_32.exe"
    ]
    require(
        not busy,
        f"SystemView already open (PID {busy}); preserve the active session. Use shot or inspect.",
    )


def gui():
    verify("ui")
    sys.path.insert(0, str(UI))
    import mcp_server

    return mcp_server


def windows(m, pid=None, view="design"):
    import psutil

    found = []
    for w in m.sv.enum_windows():
        title = w["title"]
        if not title.startswith(
            "SystemView - " if view == "design" else "SystemView Analysis"
        ):
            continue
        owner = ctypes.c_ulong()
        ctypes.windll.user32.GetWindowThreadProcessId(w["hwnd"], ctypes.byref(owner))
        if pid and owner.value != pid:
            continue
        try:
            if Path(psutil.Process(owner.value).exe()).resolve() != APP:
                continue
        except psutil.Error:
            continue
        x, y, r, b = w["rect"]
        if r > x and b > y and not ctypes.windll.user32.IsIconic(w["hwnd"]):
            found.append(dict(w, pid=owner.value))
    return found


def capture(m, out, view, pid=None):
    appcheck()
    require(view in ("design", "analysis"), "Choose design or analysis")
    selected = windows(m, pid, view)
    require(len(selected) == 1, "Expected exactly one visible target window")
    w = selected[0]
    out = Path(out).resolve()
    require(out.suffix.lower() == ".png" and not out.exists(), "Use a new PNG name")
    out.parent.mkdir(parents=True, exist_ok=True)
    m.sv.hold_front(w["hwnd"])
    try:
        time.sleep(0.28)
        require(
            any(i["hwnd"] == w["hwnd"] for i in windows(m, w["pid"], view)),
            "Window changed",
        )
        ok, width, height = m.sv.capture_window(w["hwnd"], str(out))
    finally:
        m.sv.release_front(w["hwnd"])
    require(ok and out.is_file(), "PrintWindow failed")
    from PIL import Image

    with Image.open(out) as im:
        lo, hi = im.convert("L").getextrema()
        require(hi - lo > 10, "Blank capture; check the application")
    return dict(
        image=str(out), width=width, height=height, pid=w["pid"], title=w["title"]
    )


def children(parent):
    import win32gui as win

    items = []

    def collect(h, _):
        if win.IsWindowVisible(h):
            items.append(
                (h, win.GetClassName(h), win.GetWindowText(h).replace("&", ""))
            )
        return True

    win.EnumChildWindows(parent, collect, None)
    return items


def prepare_plot(m, pid, sink=None):
    """Respond only to the specific replot dialog within the owned process."""
    import re

    import win32gui as win
    import win32process

    clicked = False
    for _ in range(85):
        targets = windows(m, pid, "analysis")
        if not targets:
            time.sleep(0.15)
            continue
        target = targets[0]["hwnd"]
        popup = win.GetForegroundWindow()
        if (
            popup
            and win32process.GetWindowThreadProcessId(popup)[1] == pid
            and win.GetWindowText(popup) == "SystemView"
        ):
            buttons = {
                t: h for h, c, t in children(popup) if c == "ThunderRT6CommandButton"
            }
            require(
                {"Recompute All Windows", "Cancel", "Run Simulation and Replot"}
                <= buttons.keys(),
                "Unexpected SystemView dialog; inspect the test copy",
            )
            if not clicked:
                win.PostMessage(buttons["Run Simulation and Replot"], 0x00F5, 0, 0)
                clicked = True
            time.sleep(0.35)
            continue
        if not win.IsWindowEnabled(target):
            time.sleep(0.15)
            continue
        plots = {}
        for h, cls, title in children(target):
            match = re.fullmatch(r"w(\d+): Sink (\d+)", title)
            if match:
                plots[int(match[2])] = h
        if plots:
            if sink is None and any(not win.IsIconic(h) for h in plots.values()):
                return {"available_sinks": sorted(plots), "replot": clicked}
            chosen = min(plots) if sink is None else int(sink)
            require(chosen in plots, f"Available sinks: {sorted(plots)}")
            h = plots[chosen]
            win.ShowWindow(h, 3)
            time.sleep(0.45)
            require(
                not win.IsIconic(h) and ctypes.windll.user32.IsZoomed(h),
                "Plot did not maximize",
            )
            return {
                "available_sinks": sorted(plots),
                "expanded_sink": chosen,
                "replot": clicked,
            }
        time.sleep(0.15)
    raise RuntimeError(
        "No usable analysis plot. Check the current modal dialog and Analysis sink types."
    )


def run_copy(m, src, out, view, profile=None, changes=None, settle=1.0, sink=None):
    """Do not use upstream's screen-wide capture or answer save prompts."""
    appcheck()
    src = Path(src).resolve(strict=True)
    out = Path(out).resolve()
    with src.open("rb") as stream:
        header = stream.read(25)
    require(
        src.is_file()
        and src.suffix.lower() == ".svu"
        and header == b"SystemView/System File*1.",
        "Expected SystemView project",
    )
    require(
        str(out).isascii() and not out.exists(),
        "Use a fresh directory with an ASCII path",
    )
    require(view in ("design", "analysis") and 0.3 <= settle <= 120, "Bad view or wait")
    require(sink is None or view == "analysis", "Specify analysis view with a sink")
    if changes:
        require(profile, "For edits specify a calibrated JSON profile")
        import sim

        prof = sim.profiles.load(str(Path(profile).resolve(strict=True)))
        fields = {x["value"] for x in prof["param_dialog"]["fields"]}
        require(
            set(changes) <= fields
            and all(
                type(v) in (int, float) and math.isfinite(v) for v in changes.values()
            ),
            "Unknown field or invalid value",
        )
        cfg = sim.apply_profile(sim.load_config(None), prof)
    idle()
    out.mkdir(parents=True)
    copy = out / "Session.svu"
    copy.write_bytes(src.read_bytes())
    child = subprocess.Popen(
        [str(APP), str(copy)],
        cwd=APP.parent,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        stdin=subprocess.DEVNULL,
    )
    print(
        f"SystemView test copy PID {child.pid} at {copy}", file=sys.stderr, flush=True
    )
    for _ in range(120):
        candidates = windows(m, child.pid)
        if (
            len(candidates) == 1
            and candidates[0]["title"].casefold()
            == ("SystemView - " + str(copy)).casefold()
        ):
            break
        require(child.poll() is None, "SystemView exited during launch")
        time.sleep(0.2)
    else:
        raise RuntimeError("Didn't see expected copy; inspect any startup dialog")
    w = candidates[0]
    time.sleep(0.55)
    if changes:
        messages = []

        def log(s):
            messages.append(s)
            print(s, file=sys.stderr)

        import win32gui
        import win32process

        original = m.sv.enum_windows
        oldshot = m.sv.shot
        original_click = sim.click

        def own_windows():
            return [
                w
                for w in original()
                if win32process.GetWindowThreadProcessId(w["hwnd"])[1] == child.pid
            ]

        def owned_click(x, y, *args, **kwargs):
            h = win32gui.WindowFromPoint((int(x), int(y)))
            require(
                h and win32process.GetWindowThreadProcessId(h)[1] == child.pid,
                "Profile point outside test instance",
            )
            return original_click(x, y, *args, **kwargs)

        try:
            m.sv.enum_windows = own_windows
            m.sv.shot = lambda path: None
            sim.click = owned_click
            with contextlib.redirect_stdout(sys.stderr):
                require(
                    sim.step_params(cfg, changes, log, str(copy)) == 0,
                    "Parameter editing failed",
                )
            require(
                f"param dialog: {len(changes)} field(s) written" in messages,
                "Incomplete parameter edits",
            )
        finally:
            m.sv.enum_windows = original
            m.sv.shot = oldshot
            sim.click = original_click
    current = windows(m, child.pid)
    require(
        len(current) == 1
        and current[0]["title"] == w["title"]
        and current[0]["hwnd"] == w["hwnd"],
        "Project changed",
    )
    if use_duo():
        plan = dict(
            hwnd=w["hwnd"],
            pid=child.pid,
            title=w["title"],
            rect=current[0]["rect"],
            focus=True,
            groups=[{"do": [["key", "f5" if view == "design" else "shift+f5"]]}],
        )
        p = subprocess.run(
            [sys.executable, "-B", "-X", "utf8", str(DUO), "run"],
            input=json.dumps(plan),
            capture_output=True,
            encoding="utf-8",
        )
        require(p.returncode == 0, p.stdout or p.stderr)
    else:
        import win32gui
        import win32process

        h = w["hwnd"]
        require(
            win32gui.IsWindowEnabled(h)
            and win32process.GetWindowThreadProcessId(h)[1] == child.pid
            and win32gui.GetWindowText(h) == w["title"],
            "Test copy changed or blocked by a dialog.",
        )
        # Resolve the enabled Build046 menu entry on the owned copy only.
        action = (
            "Run System Simulation\tF5"
            if view == "design"
            else "Run System and Auto Plot\tShift+F5"
        )
        command = menu_action(win32gui.GetMenu(h), action)
        require(command, f"Missing or disabled SystemView action: {action}")
        win32gui.PostMessage(h, 0x0111, command, 0)  # WM_COMMAND
    time.sleep(settle)
    for _ in range(80):
        if windows(m, child.pid, view):
            break
        time.sleep(0.15)
    plotinfo = prepare_plot(m, child.pid, sink) if view == "analysis" else {}
    if view == "analysis":
        time.sleep(settle)
    result = capture(m, out / (view + ".png"), view, child.pid)
    return dict(
        **result,
        **plotinfo,
        copy=str(copy),
        status="simulation requested and window captured; verify the traces",
        parameters_requested=changes or {},
    )


def menu_action(menu, action):
    import win32gui as win
    from ctypes import wintypes

    user = ctypes.windll.user32
    handle = wintypes.HMENU(menu)
    for i in range(win.GetMenuItemCount(menu)):
        if user.GetMenuState(handle, i, 0x400) & 3:  # by position, disabled or greyed
            continue
        child = win.GetSubMenu(menu, i)
        if child:
            found = menu_action(child, action)
            if found:
                return found
        else:
            text = ctypes.create_unicode_buffer(256)
            user.GetMenuStringW(handle, i, text, len(text), 0x400)
            if text.value.replace("&", "") == action:
                return win.GetMenuItemID(menu, i)
    return None


def use_duo():
    return (
        DUO.is_file()
        and Path(sys.prefix) == Path.home() / ".local/share/desktop-duo/venv"
    )


def serve(m):
    # Use upstream stdio transport. Restrict input to copies and capture one window only.
    def inspect_tool(a):
        result = {"design": windows(m), "analysis": windows(m, view="analysis")}
        if a.get("file"):
            result["project"] = svu.inspect_bytes(Path(a["file"]).read_bytes())
        return [m._text_block(result)], True

    def run_tool(a):
        require(
            not set(a) - {"file", "out", "kind", "profile", "set", "settle", "sink"},
            "Unexpected run arguments",
        )
        obj = run_copy(
            m,
            a["file"],
            a["out"],
            a.get("kind", "design"),
            a.get("profile"),
            a.get("set"),
            a.get("settle", 1),
            a.get("sink"),
        )
        return [m._text_block(obj), m._image_block(obj["image"])], True

    def shot_tool(a):
        obj = capture(m, a["out"], a.get("kind", "design"), a.get("pid"))
        return [m._text_block(obj), m._image_block(obj["image"])], True

    m.HANDLERS.update(
        systemview_run=run_tool,
        systemview_inspect=inspect_tool,
        systemview_screenshot=shot_tool,
    )
    kind = {"type": "string", "enum": ["analysis", "design"]}
    string = {"type": "string"}
    for tool in m.TOOLS:
        if tool["name"] == "systemview_run":
            tool["description"] = (
                "Run a copy in a new ASCII output directory. Optional edits use an explicit calibrated profile. Verify image."
            )
            tool["inputSchema"] = dict(
                type="object",
                properties=dict(
                    file=string,
                    out=string,
                    kind=kind,
                    profile=string,
                    set={"type": "object"},
                    settle={"type": "number"},
                    sink={"type": "integer"},
                ),
                required=["file", "out"],
                additionalProperties=False,
            )
        elif tool["name"] == "systemview_screenshot":
            tool["description"] = (
                "Capture a SystemView window to a new .png file. Default design."
            )
            tool["inputSchema"] = dict(
                type="object",
                properties=dict(out=string, kind=kind, pid={"type": "integer"}),
                required=["out"],
                additionalProperties=False,
            )
    m.main()


def main(argv):
    import argparse

    if argv and argv[0] in ("sine", "am", "dsb", "inspect"):
        return invoke(HERE / "svu.py", *argv)
    ap = argparse.ArgumentParser(
        description=__doc__ + " Also: sine/am/dsb/inspect (see individual --help)."
    )
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("doctor", "mcp", "profiles"):
        sub.add_parser(name)
    sub.add_parser("config").add_argument("exe", type=Path)
    for name in ("build", "check"):
        cmd = sub.add_parser(name)
        cmd.add_argument("recipe", help="nrz-rz, ami, multiply or JSON recipe")
        if name == "build":
            cmd.add_argument("--out", type=Path, required=True)
    sub.add_parser("verify").add_argument("directory", type=Path)
    shot = sub.add_parser("shot")
    shot.add_argument("out", type=Path)
    shot.add_argument("--pid", type=int)
    run = sub.add_parser("run")
    run.add_argument("file", type=Path)
    run.add_argument("--out", type=Path, required=True)
    run.add_argument("--profile")
    run.add_argument("--sink", type=int)
    run.add_argument("--set", action="append", default=[], dest="changes")
    run.add_argument("--settle", type=float, default=1.0)
    for item in (shot, run):
        item.add_argument("--view", choices=("design", "analysis"), default="design")
    args = ap.parse_args(argv)
    if args.cmd == "config":
        verify("native")
        return invoke(
            NATIVE / "sv.py", "config", "--exe", args.exe.resolve(strict=True)
        )
    if args.cmd == "doctor":
        import PIL
        import psutil

        pins = {key: verify(key) for key in ("native", "ui")}
        m = gui()
        show(
            dict(
                engines=pins,
                native=invoke(NATIVE / "sv.py", "doctor", capture=True)["result"],
                desktop_duo=invoke(DUO, "doctor", capture=True) if use_duo() else None,
                pillow=PIL.__version__,
                psutil=psutil.__version__,
                mcp_tools=[tool["name"] for tool in m.TOOLS],
                recipes=SAMPLES,
            )
        )
    elif args.cmd in ("build", "check", "verify"):
        verify("native")
        if args.cmd == "verify":
            return invoke(
                NATIVE / "sv.py", "model", "verify", args.directory.resolve(strict=True)
            )
        p = (
            NATIVE / "recipes" / (args.recipe + ".json")
            if args.recipe in SAMPLES
            else Path(args.recipe).resolve(strict=True)
        )
        if args.cmd == "check":
            sys.path.insert(0, str(NATIVE))
            from svapi.runner import validate_recipe

            data = json.loads(p.read_text(encoding="utf-8-sig"))
            validate_recipe(data)
            show(
                dict(
                    recipe=str(p),
                    nodes=len(data["nodes"]),
                    edges=len(data["edges"]),
                    syntax="ok",
                    runtime="not tested",
                )
            )
            return 0
        appcheck()
        idle()
        dest = args.out.resolve()
        require(
            not dest.exists() and str(dest).isascii(),
            "Build needs a new ASCII output directory",
        )
        result = invoke(
            NATIVE / "sv.py", "model", "build", p, "--out", dest, capture=True
        )["result"]
        require(
            result["passed"]
            and json.loads((dest / "verification.json").read_text(encoding="utf-8"))[
                "passed"
            ],
            "Model did not pass",
        )
        show(
            dict(
                passed=True,
                directory=str(dest),
                model=str(dest / "model-with-results.svu"),
                exports=sorted(f.name for f in dest.glob("*.csv")),
            )
        )
    elif args.cmd == "profiles":
        verify("ui")
        show([str(p) for p in (engine("ui") / "systems").glob("*.json")])
    elif args.cmd == "run":
        edits = {}
        for item in args.changes:
            key, val = item.split("=", 1)
            edits[key] = float(val)
        show(
            run_copy(
                gui(),
                args.file,
                args.out,
                args.view,
                args.profile,
                edits,
                args.settle,
                args.sink,
            )
        )
    elif args.cmd == "shot":
        show(capture(gui(), args.out, args.view, args.pid))
    elif args.cmd == "mcp":
        serve(gui())
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Exception as exc:
        print(
            json.dumps(dict(ok=False, error=str(exc)), ensure_ascii=False),
            file=sys.stderr,
        )
        sys.exit(1)
