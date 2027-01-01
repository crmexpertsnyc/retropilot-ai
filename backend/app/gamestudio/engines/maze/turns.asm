; Two players take turns with one joystick: after each life and after each maze. Only games that want it get this part. Each has
; a maze, lives, shots and points of their own. What belongs to the one who waits stands in "other".
turnat: .byte level,lives,score,score+1,score+2,score+3,score+4,score+5,done,kills,heavy,ammo
NTURN   = 12

; Z clear: the other player still has lives
waiting:
        LDA twop
        BEQ twa1
        LDA other+1
twa1:   RTS

swap:   LDX #NTURN-1
tsw1:   LDY turnat,X
        LDA $0000,Y
        PHA
        LDA other,X
        STA $0000,Y
        PLA
        STA other,X
        DEX
        BPL tsw1
        LDA who
        EOR #1
        STA who
        RTS

; a new game: both begin alike
second: LDA #0
        STA who
        LDX #NTURN-1
tse1:   LDY turnat,X
        LDA $0000,Y
        STA other,X
        DEX
        BPL tse1
        RTS

; a life is lost or a maze is finished
nextturn:
        JSR waiting
        BEQ tne1
        JSR swap
tne1:   JMP goready

; X: the text for player 1, the one for player 2 comes behind it. Only when two play
whose:  LDA twop
        BEQ twh9
        LDA who
        BEQ twh1
        INX
twh1:   JMP print
twh9:   RTS

; the title: up and down choose
choose: LDA joyold
        EOR #$FF
        AND joy
        AND #3
        BEQ twh9
        LDA twop
        EOR #1
        STA twop
        LDA #0
        JSR sfx
howmany:
        LDX #18
        JSR wiperow
        LDX #TONE
        LDA twop
        BEQ tho1
        INX
tho1:   JMP print

; ---------------------------------------------------------------- the page after a game
; fire: the other one goes on, if somebody is left
afterend:
        JSR waiting
        BEQ taf1
        LDA #0
        STA lives
        JSR swap
        LDX #1
        JSR setsong
        JMP goready
taf1:   LDA #0
        STA begin
        JMP gotitle

; both scores, and what comes now
bothends:
        LDA twop
        BEQ twh9
        LDX #TBOTH
        JSR printall
        INX
        JSR printall
        LDA who
        BNE tbo0
        JSR tbo1
        JMP tbo6
tbo0:   JSR swap                ; player 1 for a moment, so that those points stand in score
        JSR tbo1
        JSR swap
        JMP tbo6
tbo1:   LDX #5
tbo2:   LDA score,X
        ORA #48
        STA screen+13*40+20,X
        LDA other+2,X
        ORA #48
        STA screen+14*40+20,X
        DEX
        BPL tbo2
        LDX #0
tbo3:   LDA score,X
        CMP other+2,X
        BNE tbo4
        INX
        CPX #6
        BNE tbo3
        LDX #TDRAW
        JMP print
tbo4:   LDX #TWON1
        BCS tbo5
        INX
tbo5:   JMP print
tbo6:   JSR waiting             ; who goes on, instead of who has won
        BEQ tbo9
        LDX #21
        JSR wiperow
        LDX #TNEXT2
        LDA who
        BEQ tbo5
        DEX
        BNE tbo5
tbo9:   RTS
