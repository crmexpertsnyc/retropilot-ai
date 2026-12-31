; Two players take turns with one joystick: after a lost ship and after each level. Only games that want it get this part; it stands
; at the very end of the program, where there is room.
; Each has a level, ships, points and a weapon of his own. What belongs to the one who waits stands in "other".
turnat: .byte level,lives,score,score+1,score+2,score+3,score+4,score+5,kills,bdone,shield,weapon,dropcnt
        .byte resume,rwave,rcount,rboss
NTURN   = 17
plcol:  .byte SHIPCOL,SHIPCOL2

; Z clear: the other player still has ships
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
        STA resume
        STA rboss
        LDX #NTURN-1
tse1:   LDY turnat,X
        LDA $0000,Y
        STA other,X
        DEX
        BPL tse1
        RTS

; A ship is lost and there are more. Z set: the same player goes on, as he plays alone or nothing is left to do in this
; level. Otherwise it is kept what is left, and the other one plays.
passon: JSR waiting
        BEQ tpa9
        LDA #0
        STA rboss
        LDA bossst
        BEQ tpa2
        CMP #3                  ; he is just falling apart
        BEQ tpa9
        LDA bosshp
        STA rboss
        LDA #0
        STA tospawn
        BEQ tpa6
tpa2:   LDX #6                  ; who is on the screen comes again
        LDY #0
tpa3:   LDA est,X
        CMP #1
        BNE tpa4
        INY
tpa4:   DEX
        BNE tpa3
        TYA
        BEQ tpa5
        LDX tospawn
        BNE tpa5
        DEC wave                ; it was the last wave
tpa5:   CLC
        ADC tospawn
        STA tospawn
        BNE tpa6
        LDX level               ; nobody is left: is there still a boss?
        LDA lvboss,X
        BEQ tpa9
        LDA bossno
        BEQ tpa6
        LDA #0
tpa9:   RTS
tpa6:   LDA wave
        STA rwave
        LDA tospawn
        STA rcount
        LDA #1
        STA resume
        JSR swap
        JSR goready
        LDA #1
        RTS

; the level goes on where this player left it
goeson: LDA resume
        BEQ tgo1
        LDA rwave
        STA wave
        JSR setwave
        LDA rcount
        STA tospawn
        LDA #0
        STA resume
tgo1:   RTS

; a level is done
nextturn:
        JSR waiting
        BEQ tne1
        JSR swap
tne1:   JMP goready

; the first five letters of the screen say whose turn it is
whose:  LDA twop
        BEQ twh9
        LDX #THUDP1
        LDA who
        BEQ twh1
        INX
twh1:   JSR printall
        LDX #TPLAY1             ; and what stands above a level that begins
        LDA who
        BEQ twh2
        INX
twh2:   JMP print
twh9:   RTS

; the title: left and right choose
choose: LDA joyold
        EOR #$FF
        AND joy
        AND #12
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

; ---------------------------------------------------------------- the page after a game
; fire: the other one goes on, if somebody is left
afterend:
        JSR waiting
        BEQ taf1
        LDA #0
        STA lives
        JSR swap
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
        BEQ tbo1
        JSR swap                ; player 1 for a moment, so that his points stand in score
        JSR tbo1
        JMP swap
tbo1:   LDX #5
tbo2:   LDA score,X
        ORA #48
        STA screen+19*40+13,X
        LDA other+2,X
        ORA #48
        STA screen+19*40+32,X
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
; who goes on, instead of who has won
gooneon:
        JSR waiting
        BEQ twh9
        LDX #21
        JSR wiperow
        LDX #TNEXT2
        LDA who
        BEQ tbo5
        DEX
        BNE tbo5
