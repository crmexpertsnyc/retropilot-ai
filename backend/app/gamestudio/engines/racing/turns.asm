; Two players take turns with one joystick, one race each. Only games that want it get this part. Each has a track, tries and
; points of his own, and a car of another color. What belongs to the one who waits stands in "other".
turnat: .byte level,lives,score,score+1,score+2,score+3,score+4,score+5,done,crashes
NTURN   = 10
plcol:  .byte PCOL,PCOL2

; Z clear: the other player still has tries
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

; a race is over
nextturn:
        JSR waiting
        BEQ tne1
        JSR swap
tne1:   JMP goready

; before a race: first who drives, then the name of the track
whose:  LDA twop
        BEQ twh9
        LDA #240
        STA timer
        LDX #MTURN1
        LDA who
        BEQ twh1
        INX
twh1:   JMP say
twh9:   RTS
; what stands before the points in the last row
label:  LDA twop
        BEQ twh9
        LDX #4
tla1:   LDA plr,X
        STA panel+921,X
        DEX
        BPL tla1
        LDA who
        CLC
        ADC #49
        STA panel+925
        RTS
plr:    .byte 16,12,18,32,49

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
        LDX #TONE
        LDA twop
        BEQ tho1
        INX
tho1:   JMP print

; the game is left: the points of both count
bothrecord:
        JSR record
        LDA twop
        BEQ twh9
        JSR swap
        JMP record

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
taf1:   JMP gotitle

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
tbo0:   JSR swap                ; player 1 for a moment, so that his points stand in score
        JSR tbo1
        JSR swap
        JMP tbo6
tbo1:   LDX #5
tbo2:   LDA score,X
        ORA #48
        STA screen+14*40+22,X
        LDA other+2,X
        ORA #48
        STA screen+16*40+22,X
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
        LDX #22
        JSR wiperow
        LDX #TNEXT2
        LDA who
        BEQ tbo5
        DEX
        BNE tbo5
tbo9:   RTS
