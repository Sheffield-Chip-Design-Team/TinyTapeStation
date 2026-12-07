// Collision Detection Unit
// Original Author: James Ashie Kotey
// Updated: Yousif Alani (fixed segment ordering, pipeline lag, stale state, sword idle check)

module CollisionDetector (
    input wire        clk,
    input wire        reset,
    input wire [7:0]  playerPos,
    input wire [7:0]  swordPos,
    input wire        attack_enable,
    input wire [7:0]  sheepPos,
    input wire [55:0] dragonSegmentPositions,
    input wire [6:0]  activeDragonSegments,
    output reg        playerDragonCollision,
    output reg        swordDragonCollision,
    output reg        sheepDragonCollision
);

    reg [2:0] segmentCounter;

    // Combinational selection for the current dragon segment (no 1-cycle pipeline lag)
    reg [7:0] currentSegmentPos;
    reg       currentSegmentActive;

    wire PlayerDragonCollisionFlag;
    wire SwordDragonCollisionFlag;
    wire SheepDragonCollisionFlag;

    // In PlayerLogic (Player.v), sword_position is 8'b1111_1111 when idle (not attacking)
    wire player_attacking = (swordPos != 8'b1111_1111);

    // Keep attack_enable connected without triggering unused-port lint warnings
    wire _unused_ok = &{1'b0, attack_enable};

    // Match dragonSegmentPositions packing in tt_um_Enjimneering_TTS.v:
    //   Dragon_1 (head) -> [55:48], enabled by activeDragonSegments[0]
    //   ...
    //   Dragon_7 (tail) -> [7:0],   enabled by activeDragonSegments[6]
    always @(*) begin
        case (segmentCounter)
            3'd0: begin
                currentSegmentPos    = dragonSegmentPositions[55:48];
                currentSegmentActive = activeDragonSegments[0];
            end
            3'd1: begin
                currentSegmentPos    = dragonSegmentPositions[47:40];
                currentSegmentActive = activeDragonSegments[1];
            end
            3'd2: begin
                currentSegmentPos    = dragonSegmentPositions[39:32];
                currentSegmentActive = activeDragonSegments[2];
            end
            3'd3: begin
                currentSegmentPos    = dragonSegmentPositions[31:24];
                currentSegmentActive = activeDragonSegments[3];
            end
            3'd4: begin
                currentSegmentPos    = dragonSegmentPositions[23:16];
                currentSegmentActive = activeDragonSegments[4];
            end
            3'd5: begin
                currentSegmentPos    = dragonSegmentPositions[15:8];
                currentSegmentActive = activeDragonSegments[5];
            end
            3'd6: begin
                currentSegmentPos    = dragonSegmentPositions[7:0];
                currentSegmentActive = activeDragonSegments[6];
            end
            default: begin
                currentSegmentPos    = 8'b1111_1111;
                currentSegmentActive = 1'b0;
            end
        endcase
    end

    // Compare player, sword, and sheep positions against the selected dragon segment
    Comparator dragonPlayer (
        .inA(playerPos),
        .inB(currentSegmentPos),
        .out(PlayerDragonCollisionFlag)
    );

    Comparator dragonSword (
        .inA(swordPos),
        .inB(currentSegmentPos),
        .out(SwordDragonCollisionFlag)
    );

    Comparator dragonSheep (
        .inA(sheepPos),
        .inB(currentSegmentPos),
        .out(SheepDragonCollisionFlag)
    );

    always @(posedge clk) begin
        if (reset) begin
            // Clear collision flags and restart segment scan at the end of each frame (vsync)
            segmentCounter        <= 3'd0;
            playerDragonCollision <= 1'b0;
            swordDragonCollision  <= 1'b0;
            sheepDragonCollision  <= 1'b0;
        end else begin
            // Only latch collisions when the current dragon segment is actually active
            if (currentSegmentActive) begin
                playerDragonCollision <= playerDragonCollision | PlayerDragonCollisionFlag;
                swordDragonCollision  <= swordDragonCollision  | (SwordDragonCollisionFlag & player_attacking);
                sheepDragonCollision  <= sheepDragonCollision  | SheepDragonCollisionFlag;
            end

            // Continuously wrap 0 -> 6 -> 0 so mid/late-frame updates are caught in the same frame
            if (segmentCounter == 3'd6) begin
                segmentCounter <= 3'd0;
            end else begin
                segmentCounter <= segmentCounter + 3'd1;
            end
        end
    end

endmodule

module Comparator (
    input wire [7:0] inA,
    input wire [7:0] inB,
    output wire out
);

    assign out = (inA == inB);

endmodule
