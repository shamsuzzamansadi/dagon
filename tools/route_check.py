#!/usr/bin/env python3
"""Plays the real exported game from New Game to the ending, with real window-system key events. Standard library only.

The build is run exactly as shipped, with its own window and nothing added to it. Keys reach it through the operating
system: XTEST on Linux and window messages on Windows. What the driver knows comes from what the build prints under
--verbose, which is what a player sees: the prompt, the caption, the beat and the menus.

  route_check.py <exported binary> <log dir> --display :99      Linux: on this X display. Never give it a real desktop.
  route_check.py <exported binary> <log dir> --windows-ci       Windows: only on a throwaway CI runner.

It plays four runs, each a new process on the same isolated storage:
  1. New Game to the ending, stopping to read everything that offers a prompt along the ground, and letting the epilogue finish.
  2. New Game to the ending again, reading nothing, as the shortest honest route.
  3. Continue from the Awakened save to the ending, by standing still until the returning sea reaches him.
  4. Continue from the same save, to show it is still there after the ending.

With --explore it plays one more after run 2: New Game to the ending as someone curious goes, and back left along the
second shelf for the third tablet. It fails unless each clue on the way was really read.
--only NAME plays one run by itself, on storage of its own, so that several can go at once on displays of their own.
The two that continue need a save, and get the one the game itself writes at the Awakened beat.

The New Game runs report how long each act took. These are scripted, by a driver that knows the puzzle. They are not playtests,
and say nothing about how long a person will take.
"""
import argparse
import os
import queue
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

PHASE_SECONDS = 240.0
HOP_HOLD_SECONDS = 0.2
HOP_EVERY_SECONDS = 0.7
# A full hop, held to its height: about 0.27 s to the top.
CLIMB_HOP_HOLD_SECONDS = 0.3
# Standing still at the ledge, the returning sea reaches him in about 4.3 s of game time (D73).
SEA_REACHES_SECONDS = 4.3
# What the exploring run must have read, in the game's own ids.
EXPLORED = {"abyss.crossing_mark", "abyss.beam_mark", "abyss.kneelers", "abyss.tablet_kneel", "abyss.relief", "canyon.statue", "abyss.tablet_eye"}
# Wall clock over a real window, so generous on the slow side only.
FLEE_MAX_SECONDS = 16.0

# Linux: a keysym name for xdotool. Windows: virtual key, scan code.
KEYS = {
    "enter": ("Return", 0x0D, 0x1C),
    "space": ("space", 0x20, 0x39),
    "left": ("a", 0x41, 0x1E),
    "right": ("d", 0x44, 0x20),
    "examine": ("e", 0x45, 0x12),
    "menu_down": ("Down", 0x28, 0x50),
    "menu_up": ("Up", 0x26, 0x48),
    "menu_right": ("Right", 0x27, 0x4D),
    "escape": ("Escape", 0x1B, 0x01),
}
EXTENDED_KEYS = ("menu_down", "menu_up", "menu_right")


class RouteFailed(Exception):
    pass


class LinuxKeys:
    def __init__(self, display):
        self.env = dict(os.environ, DISPLAY=display)

    def attach(self, process):
        pass

    def press(self, key):
        subprocess.run(["xdotool", "keydown", KEYS[key][0]], env=self.env, check=True)

    def release(self, key):
        subprocess.run(["xdotool", "keyup", KEYS[key][0]], env=self.env, check=True)


class WindowsKeys:
    """Window messages to the game's window, which is what M2's scripted Windows runs used. Nothing else receives them."""

    WM_KEYDOWN = 0x0100
    WM_KEYUP = 0x0101

    def __init__(self):
        import ctypes
        from ctypes import wintypes

        self.ctypes = ctypes
        self.user32 = ctypes.WinDLL("user32", use_last_error=True)
        self.user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
        self.wintypes = wintypes
        self.window = None

    def attach(self, process):
        ctypes = self.ctypes
        found = []
        callback_type = ctypes.WINFUNCTYPE(ctypes.c_bool, self.wintypes.HWND, self.wintypes.LPARAM)

        def visit(window, _):
            owner = self.wintypes.DWORD()
            self.user32.GetWindowThreadProcessId(window, ctypes.byref(owner))
            if owner.value == process.pid and self.user32.IsWindowVisible(window):
                found.append(window)
                return False
            return True

        for _ in range(300):
            self.user32.EnumWindows(callback_type(visit), 0)
            if found:
                self.window = found[0]
                return
            time.sleep(0.1)
        raise RouteFailed("the game opened no window")

    def _post(self, message, key, up):
        _, virtual_key, scan_code = KEYS[key]
        extended = 1 << 24 if key in EXTENDED_KEYS else 0
        lparam = 1 | (scan_code << 16) | extended | ((3 << 30) if up else 0)
        if not self.user32.PostMessageW(self.window, message, virtual_key, lparam):
            raise RouteFailed("a key message could not be posted")

    def press(self, key):
        self._post(self.WM_KEYDOWN, key, False)

    def release(self, key):
        self._post(self.WM_KEYUP, key, True)


class Game:
    """One run of the exported game, with its output read line by line."""

    def __init__(self, binary, keys, env, transcript, shots, log_path):
        self.keys = keys
        self.transcript = transcript
        self.shots = shots
        self.log_path = log_path
        self.lines = queue.Queue()
        self.started = time.monotonic()
        log_path.unlink(missing_ok=True)
        # The log file, because a Windows GUI build has no stdout to read. The project flushes it on every line.
        # The dummy audio driver, because a CI runner has no sound card, and the build has no audio yet.
        self.process = subprocess.Popen(
            [str(binary), "--verbose", "--audio-driver", "Dummy", "--log-file", str(log_path)], cwd=Path(binary).parent, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        )
        threading.Thread(target=self._read, daemon=True).start()
        keys.attach(self.process)
        self.errors = []
        self.held = set()
        self.seen = []
        self.reading_seconds = 0.0
        self.read_lines = set()
        # What the prompt is showing for, as the game last said: a focus id, or None once it is hidden.
        self.focus = None
        self.climb_started = 0.0
        self.x = self.y = 0.0
        # The whole prompt, or "" once it is hidden.
        self.prompt = ""

    def _read(self):
        while not self.log_path.exists():
            if self.process.poll() is not None:
                self.lines.put(None)
                return
            time.sleep(0.02)
        with open(self.log_path, encoding="utf-8", errors="replace") as log:
            partial = ""
            while True:
                exited = self.process.poll() is not None
                chunk = log.read()
                if chunk:
                    partial += chunk
                    *complete, partial = partial.split("\n")
                    arrived = time.monotonic()
                    for line in complete:
                        self.lines.put((arrived, line.rstrip("\r")))
                elif exited:
                    self.lines.put(None)
                    return
                else:
                    time.sleep(0.01)

    def _note(self, arrived, text):
        self.transcript.write(f"{arrived - self.started:8.2f}  {text}\n")
        self.transcript.flush()

    def _next_line(self, deadline):
        try:
            entry = self.lines.get(timeout=max(deadline - time.monotonic(), 0.01))
        except queue.Empty:
            return ""
        if entry is None:
            raise RouteFailed(f"the game exited with {self.process.wait()} before the route finished")
        arrived, line = entry
        if line.startswith(("ERROR", "SCRIPT ERROR", "USER ERROR")):
            self.errors.append(line)
            self._note(arrived, f"!! {line}")
        elif line.startswith("dagon: at "):
            self.x, self.y = (float(v) for v in line.split()[2:4])
        elif line.startswith("dagon:"):
            if line.startswith("dagon: prompt: "):
                self.prompt = line.split("] ", 1)[-1]
            elif line.startswith("dagon: prompt hidden"):
                self.prompt = ""
            self._note(arrived, line)
            self.seen.append((arrived, line))
            if line.startswith("dagon: focus: "):
                self.focus = line.split("dagon: focus: ")[1].strip()
            elif line.startswith("dagon: prompt hidden"):
                self.focus = None
        return line

    def back_off(self, direction, focus_id, seconds=20.0):
        """Walks away from something until its prompt has gone: a known place to start from, wherever walking up to
        it left the sailor."""
        if self.focus != focus_id:
            self.walk_until(direction, f"dagon: focus: {focus_id}", seconds)
        self.walk_until(direction, "dagon: prompt hidden", seconds)

    def wait_for(self, text, seconds=PHASE_SECONDS, unless=None):
        """Returns when a line contains the text, or fails. With unless, a line containing that fails at once."""
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            line = self._next_line(deadline)
            if unless and unless in line:
                raise RouteFailed(f"saw '{line}' while waiting for '{text}'")
            if text in line:
                return line
        raise RouteFailed(f"no '{text}' within {seconds:.0f} s")

    def walk_until(self, direction, text, seconds=PHASE_SECONDS, hop=True, unless=None, read=False):
        """Holds a direction until a line contains the text. Hopping as it goes crosses every obstacle in the level.
        With read, it stops at each thing that offers to be examined, once, and reads it to the end."""
        self.press(direction)
        deadline = time.monotonic() + seconds
        next_hop = time.monotonic() + HOP_EVERY_SECONDS
        hop_ends = 0.0
        try:
            while time.monotonic() < deadline:
                now = time.monotonic()
                if hop and not hop_ends and now >= next_hop:
                    self.press("space")
                    hop_ends = now + HOP_HOLD_SECONDS
                if hop_ends and now >= hop_ends:
                    self.release("space")
                    hop_ends = 0.0
                    next_hop = now + HOP_EVERY_SECONDS
                line = self._next_line(min(deadline, time.monotonic() + 0.03))
                if unless and unless in line:
                    raise RouteFailed(f"saw '{line}' while walking to '{text}'")
                if text in line:
                    return line
                if read and "dagon: focus: " in line and line.split("dagon: focus: ")[1].strip() not in self.read_lines:
                    if hop_ends:
                        self.release("space")
                        hop_ends = 0.0
                    self.release(direction)
                    deadline += self.read_what_is_offered()
                    self.press(direction)
                    next_hop = time.monotonic() + HOP_EVERY_SECONDS
            raise RouteFailed(f"walking {direction}: no '{text}' within {seconds:.0f} s")
        finally:
            if "space" in self.held:
                self.release("space")
            self.release(direction)

    def walk_for(self, direction, seconds, hop=False):
        """Holds a direction for a time, for a place the game logs nothing about."""
        try:
            self.walk_until(direction, "\0", seconds, hop=hop)
        except RouteFailed:
            pass

    def go_to(self, x, seconds=60.0, read=False, until=None):
        """Walks to a place, whichever way it is, hopping when something is in the way. With until, it stops early once
        that says so."""
        rightward = self.x < x
        direction = "right" if rightward else "left"
        there = until or (lambda: self.x >= x if rightward else self.x <= x)
        deadline = time.monotonic() + seconds
        moved = time.monotonic()
        last = (self.x, self.y)
        hop_ends = 0.0
        passed = set()
        self.press(direction)
        try:
            while not there():
                now = time.monotonic()
                if now > deadline:
                    raise RouteFailed(f"walking to {x:.0f} got to {self.x:.0f}, {self.y:.0f}")
                line = self._next_line(now + 0.02)
                if (self.x, self.y) != last:
                    last, moved = (self.x, self.y), time.monotonic()
                if hop_ends and now >= hop_ends:
                    self.release("space")
                    hop_ends = 0.0
                elif not hop_ends and now - moved > 0.2:
                    self.press("space")
                    hop_ends = now + CLIMB_HOP_HOLD_SECONDS
                    moved = now
                if read and self.prompt == "Examine" and self.focus and self.focus not in self.read_lines and self.focus not in passed:
                    # The game names what is in reach and then the prompt for it, so let both arrive. Only what is
                    # there to be examined is read here: anything else is a move in the game.
                    focus = self.focus
                    self.release(direction)
                    self.settle(0.1)
                    if self.prompt == "Examine" and self.focus == focus:
                        deadline += self.read_what_is_offered()
                        passed.add(focus)
                    self.press(direction)
                    moved = time.monotonic()
        finally:
            if "space" in self.held:
                self.release("space")
            self.release(direction)

    def settle(self, seconds):
        """Lets the game run on, still listening."""
        until = time.monotonic() + seconds
        while time.monotonic() < until:
            self._next_line(until)

    def use(self, text, expected, seconds=6.0):
        """Presses what is offered, once it is, and sees that the game answers."""
        deadline = time.monotonic() + seconds
        while self.prompt != text:
            if time.monotonic() > deadline:
                raise RouteFailed(f"'{text}' was not offered at {self.x:.0f}, {self.y:.0f}: '{self.prompt}'")
            self._next_line(time.monotonic() + 0.05)
        for _ in range(3):
            self.tap("examine")
            try:
                return self.wait_for(expected, 1.2)
            except RouteFailed:
                # A press can fall in the moment a thing takes to be ready again.
                if self.prompt != text:
                    break
        raise RouteFailed(f"'{text}' at {self.x:.0f}, {self.y:.0f} brought no '{expected}'")

    def climb_until(self, direction, text, seconds=30.0, unless=None):
        """Holds a direction and hops each time the game says the sailor has landed, until a line contains the text
        and he has landed with it still showing: how anyone climbs a run of ledges to something. Letting go in the
        air would drop him short. The game logs each landing with --verbose for this."""
        self.climb_started = self.climb_started or time.monotonic()
        self.press(direction)
        deadline = time.monotonic() + seconds
        self.press("space")
        hop_ends = time.monotonic() + CLIMB_HOP_HOLD_SECONDS
        showing = False
        found = ""
        try:
            while time.monotonic() < deadline:
                if hop_ends and time.monotonic() >= hop_ends:
                    self.release("space")
                    hop_ends = 0.0
                line = self._next_line(min(deadline, time.monotonic() + 0.01))
                if unless and unless in line:
                    raise RouteFailed(f"saw '{line}' while climbing to '{text}'")
                if text in line:
                    showing, found = True, line
                elif "dagon: prompt hidden" in line:
                    showing = False
                elif "dagon: landed" in line:
                    if showing:
                        # Landed with it in reach: wait a moment to be sure it stays, then stop here.
                        self.release(direction)
                        settle = time.monotonic() + 0.25
                        while time.monotonic() < settle:
                            more = self._next_line(settle)
                            if "dagon: prompt hidden" in more:
                                showing = False
                            elif text in more:
                                showing, found = True, more
                        if showing:
                            return found
                        self.press(direction)
                    if not hop_ends:
                        self.press("space")
                        hop_ends = time.monotonic() + CLIMB_HOP_HOLD_SECONDS
            raise RouteFailed(f"climbing {direction}: no '{text}' within {seconds:.0f} s")
        finally:
            if "space" in self.held:
                self.release("space")
            self.release(direction)

    def read_what_is_offered(self):
        """Examines what the prompt offers, and waits until its caption has run. Returns how long that took."""
        started = time.monotonic()
        time.sleep(0.25)
        self.tap("examine")
        seconds = self._wait_for_line_length()
        if seconds is None:
            # A story moment being said takes the first press, which cuts it short. The second examines.
            self.tap("examine")
            seconds = self._wait_for_line_length()
        if seconds is not None:
            time.sleep(seconds)
        took = time.monotonic() - started
        self.reading_seconds += took
        return took

    def _wait_for_line_length(self):
        deadline = time.monotonic() + 1.0
        while time.monotonic() < deadline:
            line = self._next_line(deadline)
            if "dagon: line: " in line and " seconds=" in line:
                self.read_lines.add(line.split("dagon: line: ")[1].split(" ")[0])
                return float(line.rsplit("seconds=", 1)[1])
        return None

    def press(self, key):
        self.keys.press(key)
        self.held.add(key)

    def release(self, key):
        self.keys.release(key)
        self.held.discard(key)

    def tap(self, key):
        self.press(key)
        time.sleep(0.12)
        self.release(key)
        time.sleep(0.12)

    def shot(self, name):
        if self.shots is not None:
            subprocess.run(["import", "-display", self.keys.env["DISPLAY"], "-window", "root", str(self.shots / f"{name}.png")], check=False)

    def quit_from_main_menu(self):
        """Focus starts on Continue when there is a save: four down to Quit to Desktop."""
        time.sleep(0.5)
        for _ in range(4):
            self.tap("menu_down")
        self.tap("enter")
        try:
            code = self.process.wait(timeout=20)
        except subprocess.TimeoutExpired as error:
            raise RouteFailed("Quit to Desktop did not end the game") from error
        if code != 0:
            raise RouteFailed(f"Quit to Desktop exited with {code}")
        self._note(time.monotonic(), f"exit {code}")

    def close(self):
        for key in list(self.held):
            self.keys.release(key)
        if self.process.poll() is None:
            self.process.kill()
            self.process.wait()


def first_time(game, text, after=0.0):
    for arrived, line in game.seen:
        if arrived >= after and text in line:
            return arrived
    raise RouteFailed(f"the timing has no '{text}'")


MARKS = [("shore", "dagon: brass taken"), ("hollow", "dagon: the way under the ribs is open"), ("temple", "dagon: the counterweight is up"),
         ("procession", "dagon: the wall answers 4"), ("image", "dagon: the mural is whole"), ("stones", "dagon: puzzle solved")]


def cross_the_gully(game, name, mistake, read):
    if mistake:
        game.go_to(180)
        game.use("Knock out the peg", "dagon: spar=1")
        game.shot(name("03b-the-spar-thrown-back"))
    game.go_to(321)
    game.use("Lead the line under the anchor", "dagon: prompt")
    game.go_to(383)
    game.use("Make the line fast at the foot", "dagon: prompt")
    game.go_to(187)
    game.use("Knock out the peg", "dagon: spar=3")
    game.shot(name("03c-the-spar-across"))
    game.go_to(597, read=read)
    game.use("Pull the brass loose", "dagon: brass taken")


def open_the_hollow(game, name, read):
    game.go_to(2010, 90, read=read)
    game.climb_until("right", "Push the stone off")
    game.use("Push the stone off", "dagon: beam near=1 far=0")
    game.settle(1.4)
    game.shot(name("05b-the-raised-end"))
    game.go_to(2262)
    for _ in range(4):
        game.press("right")
        game.press("space")
        game.settle(0.3)
        game.release("space")
        game.settle(0.35)
        game.release("right")
        if game.y < -46 and game.x > 2290:
            break
        game.go_to(2262)
    if read:
        game.go_to(2350, read=True)
    game.go_to(2315)
    game.use("Push the stone off", "dagon: beam near=1 far=1 tilt=0")
    game.settle(1.4)
    game.go_to(2160)
    game.use("Push the stone right", "dagon: beam near=2")
    game.settle(1.4)
    game.go_to(2192)
    game.use("Push the stone right", "dagon: the way under the ribs is open")
    game.shot(name("05c-the-mouth-open"))
    game.settle(1.8)
    game.go_to(2139)
    game.settle(0.6)
    game.go_to(2153)
    game.settle(0.8)
    game.go_to(2000)


def turn_the_water(game, name, read):
    game.go_to(1862, read=read)
    game.use("Turn the stone", "dagon: water stone=0 face=1")
    game.go_to(1626)
    game.settle(0.7)
    # Off the gallery's end he lands on the first ledge or, a little later let go of, on the one the stone is over.
    if game.y < 165:
        game.go_to(1592)
        game.settle(0.4)
        game.go_to(1622)
        game.settle(0.4)
    for face in (1, 2):
        game.use("Turn the stone", f"dagon: water stone=1 face={face}")
    game.go_to(1592)
    game.settle(0.8)
    game.go_to(1955, read=read)
    for face in (1, 2):
        game.use("Turn the stone", f"dagon: water stone=2 face={face}")
    game.wait_for("dagon: the counterweight is up", 8)
    game.shot(name("05d-the-counterweight"))
    game.settle(2.0)
    game.go_to(2650, read=read)


def fill_the_place(game, name, mistake, read):
    game.go_to(2738, read=read)
    game.use("Set the light and the brass here", "dagon: light=0")
    game.go_to(2811 if mistake else 2813)
    if mistake:
        game.use("Stand for the carving", "dagon: the wall answers 3")
        game.shot(name("05e-he-walks-on"))
        game.settle(2.2)
    game.go_to(game.x - 2)
    game.use("Stand for the carving", "dagon: the wall answers 4")
    game.wait_for("dagon: passage open", 5)
    game.shot(name("05f-the-passage-open"))


def mend_the_image(game, name, mistake, read):
    if mistake:
        game.go_to(3985, read=read)
        game.use("Press the kneeling stone", "dagon: the mural breaks at")
        game.shot(name("07-the-broken-image"))
        game.settle(2.2)
    for panel, x, turns in ((0, 3864, 2), (1, 3898, 3), (2, 3932, 1)):
        game.go_to(x, read=read)
        for _ in range(turns):
            game.use("Turn the panel", f"dagon: panel={panel}")
    game.shot(name("07b-the-image-whole"))


def press_the_stones(game, name):
    for x, stone, answer, shot in ((4168, "wave", "dagon: puzzle accepted step=0", "08-first-stone"), (3992, "kneeling", "dagon: puzzle accepted step=1", "09-second-stone"), (4079, "eye", "dagon: puzzle solved", None)):
        game.go_to(x)
        game.use(f"Press the {stone} stone", answer)
        if shot:
            game.shot(name(shot))


def explore_the_second_shelf(game, name):
    """Back left from the Monolith's side: up from the far rock, past the statue, to the third tablet."""
    for attempt in range(6):
        # The shelf ends at 3570 and is as high as he can reach, so the jump has to start on the rock's near half.
        game.go_to(3596 - 2 * attempt)
        game.settle(0.4)
        game.press("space")
        game.press("left")
        game.settle(CLIMB_HOP_HOLD_SECONDS)
        game.release("space")
        landed = time.monotonic() + 2.0
        while game.x > 3558 and game.y < -1 and time.monotonic() < landed:
            game.settle(0.03)
        game.release("left")
        game.settle(0.3)
        if game.y < -30:
            break
    # The Monolith's own line is still being spoken, and while it is, a press only skips it.
    game.settle(8.0)
    game.go_to(3440, read=True)
    game.shot(name("06b-the-third-tablet"))
    missing = EXPLORED - game.read_lines
    if missing:
        raise RouteFailed(f"the exploring run never read {sorted(missing)}")


def flee(game, name, high):
    game.go_to(2664 if high else 2330)
    if high:
        for _ in range(40):
            if game.y < -45:
                break
            game.press("left")
            game.press("space")
            game.settle(0.3)
            game.release("space")
            game.settle(0.35)
    else:
        game.go_to(2313)
        # The lift has come for him by itself.
        risen = time.monotonic() + 8.0
        while game.y > 4:
            if time.monotonic() > risen:
                raise RouteFailed(f"the lift left him at {game.x:.0f}, {game.y:.0f}")
            game.settle(0.1)
    game.shot(name("13b-the-flight"))
    game.release("left")
    game.walk_until("left", "dagon: beat=ended", 25, hop=False)


def report_timing(game, profile, begun, prologue_seconds):
    """How the run's time was spent, from when each line arrived. Scripted, knowing the puzzle: not a playtest."""
    abyss = first_time(game, "dagon: beat=abyss")
    monolith = first_time(game, "dagon: beat=monolith")
    witness = first_time(game, "dagon: beat=witness")
    ended = first_time(game, "dagon: beat=ended")
    card = first_time(game, "dagon: ending card shown")
    menu = first_time(game, "dagon: save status=", card)
    cinematics = 0.0
    start = None
    for arrived, line in game.seen:
        if "dagon: cinematic start" in line:
            start = arrived
        elif "dagon: cinematic finalized" in line and start is not None:
            cinematics += arrived - start
            start = None
    parts, since = [], begun
    for part, mark in MARKS:
        done = first_time(game, mark)
        parts.append(f"{part}={done - since:.0f}s")
        since = done
    walking = (ended - begun) - cinematics - game.reading_seconds
    text = (
        f"ROUTE_TIMING profile={profile} solutions=known-to-the-script prologue={prologue_seconds:.0f}s total={menu - begun:.0f}s to-ending-card={card - begun:.0f}s"
        f" | acts: shore={abyss - begun:.0f}s abyss={monolith - abyss:.0f}s monolith={witness - monolith:.0f}s witness-and-escape={ended - witness:.0f}s collapse={card - ended:.0f}s epilogue-and-credits={menu - card:.0f}s"
        f" | from the last to: {' '.join(parts)}"
        f" | spent: playing={walking:.0f}s reading={game.reading_seconds:.0f}s cinematics={cinematics:.0f}s"
    )
    print(text)
    game.transcript.write(text + "\n")


def run_new_game_to_the_ending(game, profile):
    read = profile != "direct"
    name = lambda shot: shot if profile == "reading" else f"{profile}-{shot}"
    line = game.wait_for("dagon: save status=")
    time.sleep(0.5)
    game.shot(name("01-main-menu"))
    # With a save, Continue has focus, and New Game asks first with Cancel highlighted.
    if "status=0" in line:
        game.tap("menu_up")
        game.tap("enter")
        time.sleep(0.3)
        game.tap("menu_right")
    game.tap("enter")
    # New Game shows How to Play on the main menu, and Begin starts the prologue.
    game.wait_for("dagon: introduction shown")
    time.sleep(0.5)
    game.shot(name("02-introduction"))
    game.tap("enter")
    # The reading run lets the prologue play through at its own pace; the direct run skips it.
    shown = time.monotonic()
    game.wait_for("dagon: prologue shown")
    time.sleep(0.5)
    game.shot(name("03-prologue"))
    if read:
        game.wait_for("dagon: prologue finished skipped=false", 120)
    else:
        game.tap("escape")
        game.wait_for("dagon: prologue finished skipped=true", 10)
    prologue_seconds = time.monotonic() - shown
    begun = time.monotonic()

    # Nothing stands between the prologue and the game. He gets up, and the prompt comes when the game is the player's.
    game.wait_for("dagon: cinematic finalized clip=shore_wake", 15)
    game.wait_for("dagon: prompt: [E] Examine")
    time.sleep(0.3)
    if read:
        game.read_what_is_offered()
    else:
        game.tap("examine")
        game.wait_for("dagon: caption: My boat")
    time.sleep(0.2)
    game.shot(name("03-boat-caption"))

    mistake = profile != "direct"
    cross_the_gully(game, name, mistake, read)
    game.go_to(760, read=read)
    game.shot(name("04-abyss"))
    game.go_to(1045, read=read)
    if read:
        game.settle(3.6)
    game.shot(name("05-ritual"))
    open_the_hollow(game, name, read)
    turn_the_water(game, name, read)
    fill_the_place(game, name, mistake, read)
    game.go_to(3664, read=read)
    game.shot(name("06-monolith"))
    if profile == "exploring":
        explore_the_second_shelf(game, name)
    mend_the_image(game, name, mistake, read)
    press_the_stones(game, name)
    game.wait_for("dagon: beat=awakened", 5)
    time.sleep(2.0)
    game.shot(name("10-awakening"))
    game.wait_for("dagon: cinematic finalized clip=monolith_awaken", 20)
    game.wait_for("Checkpoint saved", 5)
    time.sleep(0.3)
    game.shot(name("11-gate-open"))

    game.walk_until("right", "dagon: beat=witness", hop=False)
    time.sleep(10.0)
    game.shot(name("12-reveal"))
    game.wait_for("dagon: cinematic finalized clip=dagon_reveal", 20)
    game.wait_for("dagon: beat=fleeing", 5)
    time.sleep(0.5)
    game.shot(name("13-fleeing"))
    # Rock has come down across the way back. The direct run goes down through the temple, the others over the top.
    flee(game, name, high=profile != "direct")
    time.sleep(1.5)
    game.shot(name("14-collapse"))
    game.wait_for("dagon: ending card shown", 20)
    time.sleep(0.5)
    game.shot(name("15-epilogue-first-line"))
    if read:
        # All of it, at the pace it sets itself.
        game.wait_for("dagon: ending line: ending.rising", 90)
        time.sleep(6.0)
        game.shot(name("16-epilogue-whole"))
    else:
        for _ in range(3):
            time.sleep(0.4)
            game.tap("enter")
    time.sleep(0.5)
    game.tap("enter")
    time.sleep(0.5)
    game.shot(name("17-credits"))
    game.tap("enter")
    game.wait_for("dagon: save status=", 20)
    time.sleep(0.5)
    game.shot(name("18-main-menu-after-the-ending"))
    report_timing(game, profile, begun, prologue_seconds)
    game.quit_from_main_menu()


def run_new_game_reading(game):
    run_new_game_to_the_ending(game, "reading")


def run_new_game_direct(game):
    run_new_game_to_the_ending(game, "direct")


def run_new_game_exploring(game):
    run_new_game_to_the_ending(game, "exploring")


def run_continue_and_wait_out_the_flee(game):
    game.wait_for("dagon: save status=")
    time.sleep(0.5)
    game.tap("enter")
    game.wait_for("dagon: session start beat=3 persisted=3")
    game.walk_until("right", "dagon: beat=witness", hop=False)
    game.wait_for("dagon: beat=fleeing", 30)
    started = time.monotonic()
    # No input at all from here. The sea comes, and the game ends as if he had run.
    game.wait_for("dagon: flee ended by the sea", FLEE_MAX_SECONDS)
    game.wait_for("dagon: beat=ended", 5)
    took = time.monotonic() - started
    game._note(time.monotonic(), f"the sea reached him after {took:.2f} s of wall clock")
    if took < SEA_REACHES_SECONDS - 1.0:
        raise RouteFailed(f"the sea reached him after only {took:.2f} s")
    game.wait_for("dagon: ending card shown", 20)
    for _ in range(3):
        time.sleep(0.4)
        game.tap("enter")
    time.sleep(0.5)
    game.tap("enter")
    time.sleep(0.5)
    game.tap("enter")
    game.wait_for("dagon: save status=", 20)
    game.quit_from_main_menu()


def run_continue_after_the_ending(game):
    game.wait_for("dagon: save status=")
    time.sleep(0.5)
    game.tap("enter")
    game.wait_for("dagon: session start beat=3 persisted=3")
    time.sleep(1.0)
    game.shot("19-continue-after-the-ending")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("binary", type=Path)
    parser.add_argument("logs", type=Path)
    parser.add_argument("--display", help="Linux: the X display to run on. Never a real desktop.")
    parser.add_argument("--windows-ci", action="store_true", help="Windows: run on this machine's desktop. Only for a throwaway CI runner.")
    parser.add_argument("--shots", type=Path, help="Linux: also save screenshots here, with ImageMagick's import.")
    parser.add_argument("--explore", action="store_true", help="Also play the exploring run, a fifth.")
    parser.add_argument("--only", help="Play only this run, by its name below.")
    args = parser.parse_args()
    args.binary = args.binary.resolve()

    if sys.platform == "win32":
        if not args.windows_ci or os.environ.get("CI") != "true":
            sys.exit("route_check: this posts keys to a real window. It runs on Windows only with --windows-ci, on a CI runner.")
        keys = WindowsKeys()
    else:
        if not args.display:
            sys.exit("route_check: name the private X display with --display. It never uses the desktop's.")
        if shutil.which("xdotool") is None:
            sys.exit("route_check: xdotool is not installed.")
        keys = LinuxKeys(args.display)

    args.logs.mkdir(parents=True, exist_ok=True)
    if args.shots:
        args.shots.mkdir(parents=True, exist_ok=True)
    storage = tempfile.mkdtemp(prefix="dagon-test-")
    env = dict(os.environ, DAGON_STORAGE_DIR=storage.replace("\\", "/"), XDG_DATA_HOME=storage, APPDATA=storage, LOCALAPPDATA=storage)
    if args.display:
        env["DISPLAY"] = args.display
    env.pop("WAYLAND_DISPLAY", None)
    env.pop("DAGON_AUTOSTART", None)

    runs = [
        ("new-game-reading-everything", run_new_game_reading),
        ("new-game-direct", run_new_game_direct),
        ("continue-and-wait-out-the-flee", run_continue_and_wait_out_the_flee),
        ("continue-after-the-ending", run_continue_after_the_ending),
    ]
    if args.explore:
        runs.insert(2, ("new-game-exploring", run_new_game_exploring))
    if args.only:
        runs = [entry for entry in runs if entry[0] == args.only]
        if not runs:
            sys.exit(f"route_check: there is no run named {args.only}")
        if args.only.startswith("continue"):
            (Path(storage) / "save.dat").write_text("dagon_save=1\nbeat=awakened\ncheckpoint=Awakened\n")
    failures = 0
    try:
        for name, run in runs:
            with open(args.logs / f"route-{name}.log", "w", encoding="utf-8") as transcript:
                game = Game(args.binary, keys, env, transcript, args.shots, args.logs.resolve() / f"game-{name}.log")
                try:
                    run(game)
                    if game.errors:
                        raise RouteFailed(f"the game logged errors: {game.errors[:3]}")
                    print(f"ROUTE {name}: ok")
                except RouteFailed as error:
                    failures += 1
                    transcript.write(f"FAILED: {error}\n")
                    print(f"ROUTE {name}: FAILED: {error}")
                finally:
                    game.close()
            if failures:
                break
        for file_name in ("save.dat", "save.bak"):
            path = Path(storage) / file_name
            print(f"ROUTE {file_name}: " + (path.read_text().replace(chr(10), " ") if path.exists() else "absent"))
    finally:
        shutil.rmtree(storage, ignore_errors=True)
    print(f"ROUTE_RESULT runs={len(runs)} failed={failures}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
