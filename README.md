<h1 align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/logo/tinytapestation-dark.svg">
    <img src="docs/logo/tinytapestation-light.svg" width="607" alt="TinyTapeStation">
  </picture>
</h1>

[![Tests](../../actions/workflows/test.yaml/badge.svg)](../../actions/workflows/test.yaml) [![Layout](../../actions/workflows/gds.yaml/badge.svg)](../../actions/workflows/gds.yaml) [![Datasheet](../../actions/workflows/docs.yaml/badge.svg)](../../actions/workflows/docs.yaml) [![Simulation](../../actions/workflows/simulation.yml/badge.svg)](../../actions/workflows/simulation.yml)

**A retro games console on a chip, designed by students and running on real silicon.** There is no processor, no memory chip and no software: every pixel, sound and dragon is logic.

<p align="center"><img src="docs/images/silicon.jpg" width="640" alt="The game Gnome Knight on a monitor, driven by the TinyTapeStation chip on a Tiny Tapeout demo board with a SNES controller"></p>

It plays one game, *Gnome Knight*. A dragon is terrorising your village. Dodge it with the D-pad, hit it with your sword (A), and protect the sheep: each one the dragon eats makes it longer.

**[Tiny Tapeout page](https://tinytapeout.com/chips/ttsky25b/tt_um_enjimneering_tts_top)** · **[Datasheet](docs/info.md)** · **[Architecture](docs/architecture.md)** · **[Bring-up plan](docs/bringup.md)** · **[Manufactured version](../../releases/tag/ttsky25b-tapeout)** · **[SHaRC website](https://sheffield-chip-design-team.github.io/SHaRC/projects.html)**

## At a glance

| | |
|---|---|
| Made on | Tiny Tapeout SKY 25b, project 974, SkyWater 130 nm |
| Status | **Working in silicon** (VGA and SNES controller, September 2026). NES port and sound: [not yet recorded](docs/bringup.md#results) |
| Size | 2x2 tiles, 334.88 × 225.76 µm |
| Logic | 4,578 standard cells, 628 of them flip-flops, joined by 79 mm of wire |
| Clock | 25 MHz, with 24.8 ns of each 40 ns cycle to spare at the slowest corner |
| Video | 640x480 at 60 Hz, up to 15 sprites, drawn as the beam moves: there is no frame buffer |
| Sound | Three voices (saw, noise, square) mixed to one PWM pin |
| Controllers | SNES through the Gamepad Pmod, or NES by wire |

## Play it

- **In your browser:** build one file and paste it into the [VGA Playground](https://vga-playground.com). It simulates the whole chip ([how](simulation/README.md)).
- **On the chip:** a demo board with a TTSKY25b chip, a [Tiny VGA Pmod](https://github.com/mole99/tiny-vga) and a [Gamepad Pmod](https://github.com/psychogenic/gamepad-pmod). Follow the [bring-up plan](docs/bringup.md).
- **On an FPGA:** `make -C fpga/nexys-a7 bit` for a Digilent Nexys A7 ([connections](fpga/nexys-a7/README.md)).

## How it works

```mermaid
flowchart LR
  PAD[SNES or NES pad] --> P[Player and sword] --> C{Collision<br>detector}
  RND[Random numbers] --> S[Sheep] --> C
  P & S -- target --> D[Dragon] --> C
  C --> A[Audio unit] --> SPK[PWM sound]
  C --> L[Hearts] --> G
  P & S & D --> G[Picture unit] --> VGA[VGA monitor]
```

The game moves one step per video frame. While the beam is off the bottom of the screen, the chip samples the controller, moves the player and the dragon, and works out who hit whom. While the beam is on the screen, the picture unit decides each pixel's colour just in time. When the third heart goes, the chip resets itself and the game starts again.

The full module list is in [docs/architecture.md](docs/architecture.md).

## Pins

| Pin | Signal | Pin | Signal |
|---|---|---|---|
| `ui[0]` | NES data | `uo[0]` `uo[4]` | Red, high and low bit |
| `ui[4]` | Gamepad Pmod latch | `uo[1]` `uo[5]` | Green, high and low bit |
| `ui[5]` | Gamepad Pmod clock | `uo[2]` `uo[6]` | Blue, high and low bit |
| `ui[6]` | Gamepad Pmod data | `uo[3]` | Vertical sync |
| `uio[1]` | NES clock (output) | `uo[7]` | Horizontal sync |
| `uio[2]` | NES latch (output) | `uio[7]` | PWM sound (output) |

The VGA, Gamepad and Audio Pmods all plug straight into the demo board. Controllers must run from 3.3 V: the inputs are not 5 V tolerant.

## Good to know

- The first frame after a reset is black, and a short sound with a flash of the sword right after reset is normal.
- The SNES pad wins when both controllers are connected.
- Readings with three or more SNES buttons held are ignored, on purpose: the last good reading stays.

## Layout

The layout submitted to Tiny Tapeout ([`tinytapeout-sky-25b`](https://github.com/TinyTapeout/tinytapeout-sky-25b/tree/main/projects/tt_um_enjimneering_tts_top), built from commit `9d11d45`), 334.88 × 225.76 µm (2x2 tiles) in SKY130:

<p align="center"><img src="docs/layout/all_layers.png" width="640" alt="Full layout, all metal layers"></p>

Cells grey, Metal0 (local interconnect) teal, Metal1 light grey, Metal2 orange, Metal3 red, Metal4 purple, vias white.

| Cells and Metal0 | Metal1 | Metal2 |
|---|---|---|
| <img src="docs/layout/layer_cells_M0.png" width="260" alt="Cells and Metal0"> | <img src="docs/layout/layer_M1.png" width="260" alt="Metal1"> | <img src="docs/layout/layer_M2.png" width="260" alt="Metal2"> |
| **Metal3** | **Metal4** | **Vias** |
| <img src="docs/layout/layer_M3.png" width="260" alt="Metal3"> | <img src="docs/layout/layer_M4.png" width="260" alt="Metal4"> | <img src="docs/layout/vias.png" width="260" alt="Vias"> |

Metal4 is the top metal in this layout. Metal0 is the local interconnect layer. The vias image shows Via1 to Via3 together, each drawn up
to 0.31 µm wider per side, because a via is too small to see at this scale.

### Power network

VPWR red, VGND blue. The Metal4 straps run vertically and feed the Metal1 rails of the cell rows through via stacks.

<p align="center"><img src="docs/layout/power.png" width="640" alt="Power network"></p>

The images are made with [`docs/layout/render_layout.py`](docs/layout/render_layout.py) (KLayout), with the project's logo added in the corner afterwards.

## Repository layout

```
src/                    the chip's RTL: exactly the files info.yaml lists (source_files)
  tt_um_Enjimneering_TTS.v   top module tt_um_enjimneering_tts_top
  config.json                LibreLane hardening configuration
info.yaml               Tiny Tapeout project description: top module, sources, tiles, pinout
test/                   cocotb tests on Icarus Verilog: the whole chip, and one per unit
scripts/                builds the VGA Playground file; helpers for test/run_tests
simulation/             the generated VGA Playground file (not committed; see its README)
fpga/nexys-a7/          the chip on a Digilent Nexys A7 board (Vivado)
docs/                   datasheet, architecture notes, bring-up plan, layout images
.github/workflows/      gds (harden, precheck, gate-level test, viewer), docs, test, simulation
```

## Run the tests

You need Python 3.11 or later and Icarus Verilog **12 or earlier**; version 13 rejects a signal used above its declaration, which this RTL does.

```bash
pip install -r test/requirements.txt
cd test
make                        # everything: the whole chip, then each unit
make TESTBENCH=ppu          # one unit: apu, collector, ppu, receiver, sync (or top)
```

More options are in [test/README.md](test/README.md). To build the VGA Playground file: `pip install pyyaml`, then `python3 scripts/buildsim.py`.

## Credits

James Ashie Kotey, Bowen Shi, Kwashie Andoh, Anubhav Avinash, Abdulatif Babli, Rupert Bowen, K Arjunan and Cameron Brizland, with the SHaRC team. Funded by RS Components.

The project began in 2024 as [Sheffield-TTX](https://github.com/Sheffield-Chip-Design-Team/Sheffield-TTX) (Tiny Tapeout 10). This repository restarted it in November 2025 for the SKY 25b shuttle, and its RTL supersedes the earlier version.

## Use it

Licensed under [Apache-2.0](LICENSE): free to use, change and build on, commercially too. Keep the licence and copyright notices, **credit SHaRC, and tell us what you made** on [LinkedIn](https://www.linkedin.com/company/sharc-sheffield/) or [Instagram](https://www.instagram.com/sharc_sheffield/). We would love to see it.

---

Part of **[SHaRC](https://sheffield-chip-design-team.github.io/SHaRC/)** (Sheffield Hardware and Reconfigurable Computing), the University of Sheffield's student-led chip design group. Made with [Tiny Tapeout](https://tinytapeout.com). · [Website](https://sheffield-chip-design-team.github.io/SHaRC/) · [LinkedIn](https://www.linkedin.com/company/sharc-sheffield/) · [Instagram](https://www.instagram.com/sharc_sheffield/)
