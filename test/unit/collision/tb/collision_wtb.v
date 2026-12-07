`default_nettype none
`timescale 1ns / 1ns

/*
  Wrapper testbench for CollisionDetector.
  Instantiates CollisionDetector with clean signals driven by cocotb (test_collision.py)
  and dumps a VCD waveform file for inspection in GTKWave or Surfer.
*/

module collision_tb ();

  // Inputs to CollisionDetector
  reg        clk;
  reg        reset;
  reg [7:0]  playerPos;
  reg [7:0]  swordPos;
  reg        attack_enable;
  reg [7:0]  sheepPos;
  reg [55:0] dragonSegmentPositions;
  reg [6:0]  activeDragonSegments;

  // Outputs from CollisionDetector
  wire       playerDragonCollision;
  wire       swordDragonCollision;
  wire       sheepDragonCollision;

  CollisionDetector uut (
      .clk(clk),
      .reset(reset),
      .playerPos(playerPos),
      .swordPos(swordPos),
      .attack_enable(attack_enable),
      .sheepPos(sheepPos),
      .dragonSegmentPositions(dragonSegmentPositions),
      .activeDragonSegments(activeDragonSegments),
      .playerDragonCollision(playerDragonCollision),
      .swordDragonCollision(swordDragonCollision),
      .sheepDragonCollision(sheepDragonCollision)
  );

  initial begin
    $dumpfile("collision.vcd");
    $dumpvars(0, collision_tb);
    #1;
  end

endmodule
