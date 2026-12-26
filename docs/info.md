![Gnome Knight running on the TinyTapeStation chip, with a SNES controller](images/silicon.jpg)

## How it works

TinyTapeStation is a retro games console built entirely from logic: there is no processor, no software and no frame buffer. It plays one game, *Gnome Knight*. A dragon is terrorising your village. Dodge it with the D-pad, hit it with your sword (A button), and protect the sheep: each one the dragon eats makes it longer.

- **Controllers.** One receiver drives an NES controller directly. Another listens to a SNES controller through the Gamepad Pmod. The SNES pad is used when it is connected, the NES pad otherwise.
- **Game logic.** It moves one step per video frame: the player and sword, the dragon's head choosing a target and its body following, the sheep's position from a pseudo-random generator, and a collision detector that decides who hit whom.
- **Picture.** 640x480 at 60 Hz from a 25 MHz clock. The picture processing unit draws up to 15 sprites from a ROM, working out each pixel as the beam reaches it.
- **Sound.** Saw, noise and square voices mixed to one PWM output (mono).

You have three hearts. The screen flashes red when the dragon hits you and blue when you hit the dragon. When the last heart goes, the chip resets the game by itself.

## How to test

1. Set all input switches to off. Connect the VGA Pmod and a monitor to the outputs, and the Gamepad Pmod with a SNES controller to the inputs.
2. Select the design, set the clock to 25 MHz and reset it. If the demo board's microcontroller drives the inputs, set it to leave them alone.
3. The game starts at once: a white screen with the knight on the left, three hearts at the top right, a sheep and a dragon.
4. The D-pad moves the knight and A swings the sword.

The first frame after a reset is black, and a short sound and a flash of the sword right after reset are normal. The sync pulses are active high.

A step-by-step bring-up plan, including tests that need no monitor, is in the [project repository](https://github.com/Sheffield-Chip-Design-Team/TinyTapeStation/blob/main/docs/bringup.md).

## External hardware

- **Display:** a VGA monitor through the [Tiny VGA Pmod](https://github.com/mole99/tiny-vga) on the outputs
- **Controller**, one of:
  - a SNES controller through the [Gamepad Pmod](https://github.com/psychogenic/gamepad-pmod) on the inputs
  - an NES controller by wire: data to `ui[0]`, clock from `uio[1]`, latch from `uio[2]`, powered from 3.3 V (the inputs are not 5 V tolerant)
- **Sound (optional):** the Tiny Tapeout Audio Pmod on the bidirectional pins, or an amplifier with a low-pass filter on `uio[7]`
