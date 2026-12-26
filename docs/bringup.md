# TinyTapeStation bring-up plan

For a board with a TTSKY25b chip on it. Every step says what to do, what to expect and what a failure means. Steps 1 to 3 need nothing but the demo board: they draw part of the screen in the REPL, without a monitor.

**Status:** the chip works. On 21 September 2026 *Gnome Knight* ran on real silicon with a VGA monitor and a SNES controller through the Gamepad Pmod. The NES controller port, the sound and the top clock speed have not been recorded yet: those are steps 6, 7 and 8. The Python steps below pass in simulation against the RTL that was manufactured (`ttsky25b-tapeout`).

## What you need

- Tiny Tapeout demo board with a TTSKY25b chip, and a USB cable
- A [Tiny VGA Pmod](https://github.com/mole99/tiny-vga), a VGA cable and a monitor that accepts 640x480 at 60 Hz
- A [Gamepad Pmod](https://github.com/psychogenic/gamepad-pmod) and a SNES controller
- Step 6: an NES controller, a breakout for its plug and jumper wires. **Power it from 3.3 V, never 5 V:** the chip's inputs are not 5 V tolerant.
- Step 7: a Tiny Tapeout Audio Pmod with headphones or a speaker

## Where things plug in

| Header | Part | Pins used |
|---|---|---|
| Outputs (`uo`) | Tiny VGA Pmod | all 8 |
| Inputs (`ui`) | Gamepad Pmod | `ui[4]` latch, `ui[5]` clock, `ui[6]` data |
| Inputs (`ui`) | NES controller, by wire | `ui[0]` data |
| Bidirectional (`uio`) | NES controller, by wire | `uio[1]` clock, `uio[2]` latch |
| Bidirectional (`uio`) | Audio Pmod | `uio[7]` |

Set every input DIP switch to off, so that none of them fights the controller. The NES wires and the Audio Pmod share the `uio` header, so test them one at a time.

## Steps

### 1. Select the design

Confirm the factory test counts on the 7-segment display, then open the REPL (the [Commander app](https://commander.tinytapeout.com/) has one) and paste:

```python
from ttboard.mode import RPMode

tt.shuttle.tt_um_enjimneering_tts_top.enable()     # project 974
tt.mode = RPMode.ASIC_RP_CONTROL                   # the RP2 drives the inputs for now
tt.clock_project_stop()

def reset(ui=1):                                   # ui[0] high: no NES button pressed
    tt.ui_in.value = ui
    tt.reset_project(True)
    for _ in range(4):
        tt.clock_project_once()
    tt.reset_project(False)

reset()
print("outputs after reset =", tt.uo_out.value)
```

### 2. Line timing

```python
def period(bit, limit):
    last, seen = 1, []
    for n in range(limit):
        tt.clock_project_once()
        now = int(tt.uo_out.value[bit])
        if now and not last:
            seen.append(n)
            if len(seen) == 2:
                return seen[1] - seen[0]
        last = now

h = period(7, 2000)
print("hsync period =", h, "clocks")
assert h == 800
```

**Expect** 800 clocks: 31.25 kHz at 25 MHz. **If it returns `None`:** the design is not selected, or it is held in reset.

### 3. Draw the hearts without a monitor

Runs the clock slowly, catches the start of a frame, then steps through the top of the screen by hand and prints the three lives in the corner. About 55,000 hand-made clocks, so give it a minute.

```python
import time

reset()
tt.clock_project_PWM(1000000)                      # 25 times slower than normal
while not tt.uo_out.value[3]:                      # wait for vsync, about 0.4 s
    time.sleep_us(100)
tt.clock_project_stop()
while not tt.uo_out.value[0]:                      # step to the first white pixel
    tt.clock_project_once()

rows = []
for y in range(34):
    row = ""
    for x in range(800):
        if y >= 10 and y % 4 == 0 and 520 <= x < 640 and x % 3 == 0:
            row += "." if tt.uo_out.value[0] else "#"
        tt.clock_project_once()
    if row:
        rows.append(row)
        print(row)
assert 60 < sum(r.count("#") for r in rows) < 120
```

**Expect** three hearts, black (`#`) on white (`.`):

```text
....#..##........##.##........##..#.....
..#####..#.....#####..##.....#####.##...
..########.....#########.....########...
..########.....#########.....########...
....#####........#####........#####.....
.....##............#............##......
```

The first frame after a reset is black, which is normal. This step proves the frame timing, the picture processing unit and the sprite ROM before any monitor is involved.

### 4. The game on a monitor

Take the board out of USB power, plug in the VGA Pmod and the monitor, power up, repeat step 1 and then:

```python
reset()
tt.clock_project_PWM(25000000)
```

**Expect** a white screen with the knight on the left, three hearts at the top right, a sheep, and a dragon that comes for the knight. The game starts at once; there is no title screen. Left alone, the dragon takes the three lives, the screen flashing red each time, and the game then starts again by itself. **If the monitor shows nothing:** check the syncs with a scope (31.25 kHz on `uo[7]`, 59.5 Hz on `uo[3]`, both active **high** on this chip).

### 5. SNES controller

With the power off, plug in the Gamepad Pmod and the controller. Power up, repeat step 1, then hand the inputs over:

```python
tt.mode = RPMode.ASIC_MANUAL_INPUTS                # the RP2 lets go of ui
tt.reset_project(True)
tt.clock_project_PWM(25000000)
tt.reset_project(False)
```

**Expect** the D-pad to move the knight one tile a press and **A** to swing the sword. The screen flashes blue when the sword hits the dragon. Hold a direction and A together: both should work. The receiver ignores readings with three or more buttons held, on purpose. **If nothing moves:** look for pulses on `ui[4]` and `ui[5]`; without them the Pmod is not powered or not seated.

### 6. NES controller

Remove the Gamepad Pmod: the chip prefers a SNES pad whenever it sees one. Wire data to `ui[0]`, clock to `uio[1]`, latch to `uio[2]`, 3.3 V and GND. Repeat the last block of step 5.

**Expect** the same controls as step 5. **If nothing moves,** put a logic analyser on `uio[2]` and `uio[1]`: a latch pulse followed by eight clock pulses should repeat all the time, even with no controller plugged in.

### 7. Sound

Fit the Audio Pmod on the `uio` header. **Expect** a short sound when the sword swings, when the player is hurt and when a sheep is eaten. The output is mono PWM on `uio[7]`. A short sound right after reset is normal.

### 8. How fast will it go?

Try `clock_project_PWM` at 25, 27, 30 MHz and up until the picture breaks. Layout timing left 24.8 ns to spare at the slow corner of a 40 ns clock, so the monitor should give up long before the chip does. Note which one did.

## Results

One row per board. Add yours and open a pull request.

| Date | Board and chip | Who | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8: clean up to | Notes |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 21 Sep 2026 | Demo board, TTSKY25b | SHaRC | | | | pass | pass | | | | Photo in the [README](../README.md) |
| | | | | | | | | | | | |
