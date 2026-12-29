; A puzzle with lamps, only for RetroPilot's tests, MIT license.
; It takes joystick, rows and texts from the shared parts, and nothing from another engine.
screen  = $0400
tele    = $0340
cells   = $C000         ; 25 lamps: 0 dark, 1 lit
ptr     = $02
cptr    = $04
tptr    = $06
tmp     = $0A
tmp2    = $0B
tmp3    = $0C
joy     = $17
joyold  = $18
runold  = $19
state   = $1A
level   = $1B
at      = $1C           ; the lamp with the pointer
pal     = $1D
deeds   = $1E
frame   = $1F
new     = $20
colx    = $21
coly    = $22

        * = $0801
        .byte $0B,$08,10,0,$9E,$32,$30,$36,$31,0,0,0    ; 10 SYS 2061
start:  SEI
        CLD
        LDX #$FF
        TXS
        STX $DC02
        LDA #0
        STA $DC03
        LDX #$17
st1:    STA tele,X
        DEX
        BPL st1
        LDX #$17
st2:    STA $0A,X
        DEX
        BPL st2
        STA $D020
        STA $D021
tv1:    LDA $D012               ; the last line tells the television standard
tv2:    CMP $D012
        BEQ tv2
        BMI tv1
        AND #3
        CMP #3
        BNE tv3
        INC pal
tv3:    LDX #4
st3:    LDA mark,X
        STA tele,X
        DEX
        BPL st3
        JSR title
main:   JSR waitframe
        INC frame
        JSR readjoy
        LDA joyold
        EOR #$FF
        AND joy
        STA new                 ; what is pressed now and was not before
        LDA state
        CMP #2
        BEQ mn1
        LDA new
        AND #16
        BEQ mn2
        LDA #0
        STA level
        STA deeds
        JSR board
        JMP mn2
mn1:    JSR play
mn2:    JSR report
        JMP main
mark:   .byte $52,$50,$47,$53,1
waitframe:
wf1:    LDA $D012
        CMP #FRAMELINE
        BNE wf1
        RTS

; include input

; include row

; include text

title:  LDA #0
        STA state
        JSR clear
        LDX #0
        JSR print
        LDX #1
        JSR print
        LDX #2
        JSR print
        LDX #3
        JMP print

clear:  LDX #24
cl1:    STX tmp
        JSR setrow
        LDY #39
        LDA #32
cl2:    STA (ptr),Y
        DEY
        BPL cl2
        LDX tmp
        DEX
        BPL cl1
        RTS

; the board of this level: all dark, then pressed as its maker said
board:  LDA #2
        STA state
        JSR clear
        LDX #24
        LDA #0
bd1:    STA cells,X
        DEX
        BPL bd1
        LDX level
        LDA bdlo,X
        STA tptr
        LDA bdhi,X
        STA tptr+1
        LDY #0
bd2:    LDA (tptr),Y
        BMI bd3
        STA at
        TYA
        PHA
        JSR press
        PLA
        TAY
        INY
        BNE bd2
bd3:    LDA level
        CLC
        ADC #5
        TAX
        JSR print
        LDA #0
        STA at
        JMP draw

; switches the lamp and its neighbors
press:  LDX at
        LDA column,X
        STA colx
        JSR flip
        LDA colx
        BEQ pr21
        DEX
        JSR flip
        INX
pr21:   LDA colx
        CMP #4
        BEQ pr22
        INX
        JSR flip
        DEX
pr22:   CPX #5
        BCC pr23
        LDA cells-5,X
        EOR #1
        STA cells-5,X
pr23:   CPX #20
        BCS pr24
        LDA cells+5,X
        EOR #1
        STA cells+5,X
pr24:   RTS
flip:   LDA cells,X
        EOR #1
        STA cells,X
        RTS

play:   LDA new
        BEQ pl9
        LDX at
        LSR A
        BCC pl1
        CPX #5
        BCC pl1
        PHA
        TXA
        SBC #5
        TAX
        PLA
pl1:    LSR A
        BCC pl2
        CPX #20
        BCS pl2
        PHA
        TXA
        ADC #5
        TAX
        PLA
pl2:    LSR A
        BCC pl3
        LDY column,X
        BEQ pl3
        DEX
pl3:    LSR A
        BCC pl4
        LDY column,X
        CPY #4
        BEQ pl4
        INX
pl4:    STX at
        LSR A
        BCC pl8
        JSR press
        INC deeds
        LDX #24
pl5:    LDA cells,X
        BNE pl8
        DEX
        BPL pl5
        INC level               ; all are dark
        LDA level
        CMP #NBOARDS
        BNE pl7
        LDA #5
        STA state
        JSR clear
        LDX #4
        JMP print
pl7:    JMP board
pl8:    JMP draw
pl9:    RTS

draw:   LDX #0
dr1:    STX tmp3
        LDA rowof,X
        STA coly
        LDA column,X
        STA tmp
        ASL A
        ADC tmp
        ADC #13
        STA colx
        LDA #11
        LDY cells,X
        BEQ dr2
        LDA #7
dr2:    STA tmp
        LDA #$A0
        CPX at
        BNE dr3
        LDA #$AA
dr3:    STA tmp2
        LDX coly
        JSR two
        LDX coly
        INX
        JSR two
        LDX tmp3
        INX
        CPX #25
        BNE dr1
        RTS
two:    JSR setrow
        LDY colx
        JSR tw1
        INY
tw1:    LDA tmp2
        STA (ptr),Y
        LDA tmp
        STA (cptr),Y
        RTS

report: LDA state
        STA tele+5
        LDA frame
        STA tele+6
        LDX level
        INX
        STX tele+8
        LDA pal
        STA tele+16
        LDA deeds
        STA tele+17
        LDA joy
        STA tele+20
        LDA at
        STA tele+21
        RTS
sfxsave: .byte 0
column: .byte 0,1,2,3,4,0,1,2,3,4,0,1,2,3,4,0,1,2,3,4,0,1,2,3,4
rowof:  .byte 6,6,6,6,6,9,9,9,9,9,12,12,12,12,12,15,15,15,15,15,18,18,18,18,18
