# SPDX-FileCopyrightText: © 2026 SHaRC - Yousif Alani
# SPDX-License-Identifier: Apache-2.0
#
# Directed unit tests for CollisionDetector (src/CollisionDetector.v).
# Each test targets one specific bug identified against the CollisionDetector
# microarchitecture specification ([BUG-1] through [BUG-4]).

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles, ReadOnly


def pack_dragon(d1, d2, d3, d4, d5, d6, d7):
    """Pack 7 dragon segment 8-bit positions {Dragon_1 .. Dragon_7} into a 56-bit bus.

    Matches tt_um_Enjimneering_TTS.v:
      Dragon_1 (head) -> bits [55:48]  (enabled by activeDragonSegments[0])
      Dragon_2        -> bits [47:40]  (enabled by activeDragonSegments[1])
      ...
      Dragon_7 (tail) -> bits [7:0]    (enabled by activeDragonSegments[6])
    """
    return (
        ((d1 & 0xFF) << 48)
        | ((d2 & 0xFF) << 40)
        | ((d3 & 0xFF) << 32)
        | ((d4 & 0xFF) << 24)
        | ((d5 & 0xFF) << 16)
        | ((d6 & 0xFF) << 8)
        | (d7 & 0xFF)
    )


async def setup_tb(dut):
    """Start 25 MHz clock (40 ns period) and set safe default inputs."""
    clock = Clock(dut.clk, 40, units="ns")
    cocotb.start_soon(clock.start())

    dut.reset.value = 1
    dut.playerPos.value = 0x13
    dut.swordPos.value = 0xFF  # IDLE_STATE sword position in Player.v
    dut.attack_enable.value = 1
    dut.sheepPos.value = 0xC3
    dut.dragonSegmentPositions.value = pack_dragon(
        0xFB, 0xFB, 0xFB, 0xFB, 0xFB, 0xFB, 0xFB
    )
    dut.activeDragonSegments.value = 0b0000111
    await ClockCycles(dut.clk, 2)


async def frame_reset(dut, cycles=2):
    """Pulse reset (simulating vsync between frames)."""
    dut.reset.value = 1
    await ClockCycles(dut.clk, cycles)
    dut.reset.value = 0


@cocotb.test()
async def test_bug1_segment_ordering(dut):
    """[TEST-1 / BUG-1] Dragon_1 (head) is in bits [55:48] and enabled by bit 0.

    With activeDragonSegments = 7'b000_0111 (Dragon_1..3 active, Dragon_4..7 inactive):
      - Player on Dragon_1 (0x22) MUST collide.
      - Player on inactive Dragon_6 (0x66) MUST NOT collide.
    """
    await setup_tb(dut)

    dut.activeDragonSegments.value = 0b0000111
    dut.dragonSegmentPositions.value = pack_dragon(
        0x22, 0x23, 0x24, 0x64, 0x65, 0x66, 0x77
    )
    dut.swordPos.value = 0xFF
    dut.sheepPos.value = 0xAA

    # Sub-check A: Player on active head (Dragon_1 = 0x22) -> must collide
    dut.playerPos.value = 0x22
    await frame_reset(dut)
    await ClockCycles(dut.clk, 12)
    await ReadOnly()
    assert int(dut.playerDragonCollision.value) == 1, (
        "[BUG-1] Expected playerDragonCollision=1 on active Dragon_1 ([55:48]=0x22), "
        f"got {int(dut.playerDragonCollision.value)}"
    )

    # Sub-check B: Player on inactive tail piece (Dragon_6 = 0x66) -> must NOT collide
    await ClockCycles(dut.clk, 1)
    dut.playerPos.value = 0x66
    await frame_reset(dut)
    await ClockCycles(dut.clk, 12)
    await ReadOnly()
    assert int(dut.playerDragonCollision.value) == 0, (
        "[BUG-1] Expected playerDragonCollision=0 on inactive Dragon_6 ([15:8]=0x66), "
        f"got {int(dut.playerDragonCollision.value)}"
    )


@cocotb.test()
async def test_bug2_checksegment_pipeline_lag(dut):
    """[TEST-2 / BUG-2] activeDragonSegments[0] must gate Dragon_1 only, with no 1-cycle lag.

    With activeDragonSegments = 7'b000_0001 (ONLY Dragon_1 active):
      - Player on Dragon_1 (0x33) MUST collide.
      - Player on Dragon_2 (0x44, inactive) MUST NOT collide.
    """
    await setup_tb(dut)

    dut.activeDragonSegments.value = 0b0000001
    dut.dragonSegmentPositions.value = pack_dragon(
        0x33, 0x44, 0x45, 0x46, 0x47, 0x48, 0x49
    )
    dut.swordPos.value = 0xFF
    dut.sheepPos.value = 0xAA

    # Sub-check A: Active Dragon_1 must trigger collision
    dut.playerPos.value = 0x33
    await frame_reset(dut)
    await ClockCycles(dut.clk, 12)
    await ReadOnly()
    assert int(dut.playerDragonCollision.value) == 1, (
        "[BUG-2] Expected playerDragonCollision=1 when only Dragon_1 is active, "
        f"got {int(dut.playerDragonCollision.value)}"
    )

    # Sub-check B: Inactive Dragon_2 must NOT inherit Dragon_1's active bit (1-cycle lag)
    await ClockCycles(dut.clk, 1)
    dut.playerPos.value = 0x44
    await frame_reset(dut)
    await ClockCycles(dut.clk, 12)
    await ReadOnly()
    assert int(dut.playerDragonCollision.value) == 0, (
        "[BUG-2] Expected playerDragonCollision=0 on inactive Dragon_2 (0x44), "
        f"got {int(dut.playerDragonCollision.value)} (checksegment 1-cycle lag)"
    )


@cocotb.test()
async def test_bug3_stale_segment_after_reset(dut):
    """[TEST-3 / BUG-3] Reset and inactive segments must never leave stale coordinates colliding.

    Frame 1: Trigger a valid collision at 0x55 (all segments active).
    Frame 2: Pulse reset (vsync), disable all dragon segments (7'b000_0000), keep player at 0x55.
    Expected: playerDragonCollision stays 0 on EVERY cycle of Frame 2.
    """
    await setup_tb(dut)

    dut.activeDragonSegments.value = 0b1111111
    dut.dragonSegmentPositions.value = pack_dragon(
        0x55, 0x55, 0x55, 0x55, 0x55, 0x55, 0x55
    )
    dut.playerPos.value = 0x55
    dut.swordPos.value = 0xFF
    dut.sheepPos.value = 0xAA

    # Frame 1: confirm collision latches when dragon is active
    await frame_reset(dut)
    await ClockCycles(dut.clk, 12)
    await ReadOnly()
    assert int(dut.playerDragonCollision.value) == 1, (
        "Sanity check failed: Frame 1 collision did not latch when all segments were active"
    )

    # Frame 2: reset, then set activeDragonSegments = 0 (no active segments)
    await ClockCycles(dut.clk, 1)
    dut.activeDragonSegments.value = 0b0000000
    await frame_reset(dut)

    for cycle in range(1, 13):
        await ClockCycles(dut.clk, 1)
        await ReadOnly()
        assert int(dut.playerDragonCollision.value) == 0, (
            f"[BUG-3] False playerDragonCollision=1 on cycle {cycle} after reset "
            "with activeDragonSegments=0 (stale dragonSegment not cleared)"
        )


@cocotb.test()
async def test_bug4_sword_idle_and_origin(dut):
    """[TEST-4 / BUG-4] Sword idle sentinel is 8'hFF (not 8'h00).

    Sub-check A: swordPos = 8'hFF (idle) must NOT trigger swordDragonCollision.
    Sub-check B: swordPos = 8'h00 (valid attack on tile 0,0) MUST trigger swordDragonCollision.
    """
    await setup_tb(dut)

    dut.activeDragonSegments.value = 0b1111111
    dut.playerPos.value = 0x11
    dut.sheepPos.value = 0x22

    # Sub-check A: Idle sword (0xFF) must never register a hit even if bus holds 0xFF
    dut.dragonSegmentPositions.value = pack_dragon(
        0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF
    )
    dut.swordPos.value = 0xFF
    await frame_reset(dut)
    await ClockCycles(dut.clk, 12)
    await ReadOnly()
    assert int(dut.swordDragonCollision.value) == 0, (
        "[BUG-4] Expected swordDragonCollision=0 when sword is idle (swordPos=0xFF), "
        f"got {int(dut.swordDragonCollision.value)}"
    )

    # Sub-check B: Active sword at origin tile (0,0) = 0x00 must register a hit
    await ClockCycles(dut.clk, 1)
    dut.dragonSegmentPositions.value = pack_dragon(
        0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00
    )
    dut.swordPos.value = 0x00
    await frame_reset(dut)
    await ClockCycles(dut.clk, 12)
    await ReadOnly()
    assert int(dut.swordDragonCollision.value) == 1, (
        "[BUG-4] Expected swordDragonCollision=1 when attacking dragon at tile (0,0)=0x00, "
        f"got {int(dut.swordDragonCollision.value)}"
    )
