
; ---------------------------------------------------------------- more kinds of people
; Kinds 4 to 9: one that may walk away, one that comes back, one that is hard to see, one that wants three things, one that
; pays late, and the second visit of the one that comes back. This part stands behind the pictures, where there is more room.

; X: its place. It turns round when it was not served in time and nothing flies to it; no life is lost
vanish: LDA cx,X
        CMP #70
        BCS vn9
        LDY cslane,X
        LDA itemat,Y
        TAY
        LDA ist,Y
        CMP #1
        BEQ vn9
        LDA ist+1,Y
        CMP #1
        BEQ vn9
        LDA ist+2,Y
        CMP #1
        BEQ vn9
        LDA #2
        STA cst,X
        JSR sfx
        LDA isboss
        BNE vn9
        DEC left
vn9:    RTS

; X: its place. It is at the door on its way out
gone:   LDA isboss
        BEQ gn0
        LDA left                ; the boss is beaten: all go home
        BEQ gn8
gn0:    LDA hz                  ; those who leave come back: hazard 8
        CMP #8
        BNE gn5
        LDA hzw
        BNE gn5
        LDA cty,X
        CMP #LOYAL
        BEQ gn5
        CMP #DODGER
        BEQ gn5
        LDA left                ; the level is won
        BEQ gn8
        LDA isboss
        BNE gn4
        INC left
gn4:    LDA #1
        STA cst,X
        STA cneed,X
        LDA #0
        STA cxf,X
        BEQ gn1
gn5:    LDA cty,X
        CMP #LOYAL
        BNE gn2
        LDA #RENEWAL            ; round again, for more
        STA cty,X
        LDA #1
        STA cst,X
        STA cneed,X
        LDA #0
        STA cxf,X
gn1:    LDA #DOOR
        STA cx,X
        RTS
gn2:    CMP #DODGER
        BNE gn8
        LDY cslane,X            ; pays only now
        LDA itemat,Y
        TAY
        LDA ist,Y
        BEQ gn3
        INY
        LDA ist,Y
        BEQ gn3
        INY
        LDA ist,Y
        BEQ gn3
        LDA #170                ; no place for it now: waits at the door
        STA cx,X
        RTS
gn3:    LDA #2
        STA ist,Y
        LDA #0
        STA ixf,Y
        LDA #DOOR
        STA ix,Y
gn8:    LDA #0
        STA cst,X
        RTS

; X: the package, kind: who got it. What comes back, and who is done
given:  LDA #2
        LDY kind
        CPY #DODGER
        BNE gv1
        LDA #0
gv1:    STA ist,X
        INC served
        LDA isboss
        BNE gv9
        CPY #LOYAL              ; will come again
        BEQ gv9
        DEC left
gv9:    RTS

; X: its place. Carry is clear when nobody can see it now
unseen: LDA cst,X
        CMP #2
        BEQ us8
        LDA cx,X
        CMP #62
        BCS us1
us8:    SEC
        RTS
us1:    AND #16                 ; not seen for 32 dots, then seen for 32
        CMP #1
        LDA cx,X
        BCC us8
        CLC
        RTS

; the page about them: two in a row
gopeople:
        LDA #3
        STA page
        LDA #150
        STA paget
        JSR clear
        LDX #TPEOPLE
gp1:    JSR printall
        INX
        CPX #TPEOPLE+NPTEXT
        BNE gp1
        LDX #NPEOPLE-1
gp2:    LDY pplat,X
        LDA pplx,X
        STA shx,Y
        STX tmp
        STY base
        LDY pplk,X
        LDA typtr,Y
        LDX tycol,Y
        LDY base
        STA shp,Y
        TXA
        STA shc,Y
        LDX tmp
        DEX
        BPL gp2
        LDX #2
gp3:    LDA pplen,X
        STA shen,X
        DEX
        BPL gp3
        RTS

; ---------------------------------------------------------------- what goes wrong
; X: the hazard that begins now. Those that last need nothing here
hzbegin:
        CPX #4
        BNE hzb2
        LDA isboss
        BNE hzb1
        INC left                ; two more people
        INC left
hzb1:   INC tospawn
        INC tospawn
        LDA #1
        STA spawntm
        RTS
hzb2:   CPX #5
        BEQ lure
        CPX #6
        BNE hzb9
        LDX #15                 ; who is still far away wants one more thing
hzb3:   LDA cst,X
        CMP #1
        BNE hzb4
        LDA cx,X
        CMP #80
        BCC hzb4
        LDA cneed,X
        CMP #3
        BCS hzb4
        INC cneed,X
hzb4:   DEX
        BPL hzb3
hzb9:   RTS

; A: thousands. Half of it, rounded up, while everybody hurries. Keeps X and Y
lean:   PHA
        LDA hz
        CMP #3
        BNE le1
        LDA hzw
        BNE le1
        PLA
        LSR
        ADC #0
        RTS
le1:    PLA
        RTS

; the one farthest away goes to somebody else, if nothing flies in that lane. That costs no life
lure:   LDA #0
        STA tmp
        LDA #$FF
        STA tmp2
        LDX #15
lu1:    LDA cst,X
        CMP #1
        BNE lu2
        LDA cty,X
        CMP #DODGER
        BEQ lu2
        LDY cslane,X
        LDA itemat,Y
        TAY
        LDA ist,Y
        CMP #1
        BEQ lu2
        LDA ist+1,Y
        CMP #1
        BEQ lu2
        LDA ist+2,Y
        CMP #1
        BEQ lu2
        LDA cx,X
        CMP tmp
        BCC lu2
        STA tmp
        STX tmp2
lu2:    DEX
        BPL lu1
        LDX tmp2
        BMI hzb9
        LDA #2
        STA cst,X
        LDA cty,X
        CMP #LOYAL              ; will come again anyway
        BEQ hzb9
        LDA isboss
        BNE hzb9
        LDA left
        BEQ hzb9
        DEC left
        RTS

; ---------------------------------------------------------------- endless play
; After the last level is won, fire goes on with the first one again: everybody an eighth faster in every round.
; tour: which round this is, 0 before the last level is won.

; the speeds of this level in this round, and its number
setspeed:
        LDX level
        LDA lvgap,X
        STA spgap
        LDA lvat,X
        TAY
        LDX #0
ss1:    LDA lvsplo,Y
        STA spdlo,X
        LDA lvsphi,Y
        STA spdhi,X
        INY
        INX
        CPX #NKINDS
        BNE ss1
        LDA level
        STA lvnum
        LDY tour
        BEQ ss4
ss2:    LDA lvnum
        CLC
        ADC #NLEVELS
        CMP #98
        BCC ss3
        LDA #98                 ; 99 is the highest number shown
ss3:    STA lvnum
        CPY #7                  ; from the sixth round on it stays as it is
        BCS ss5
        JSR faster
ss5:    DEY
        BNE ss2
ss4:    INC lvnum
        LDA lvnum
        JSR digits
        LDA num+1
        ORA #48
        STA numtens
        LDA num+2
        ORA #48
        STA numones
        RTS

; keeps Y
faster: LDX #NKINDS-1
fa1:    LDA spdhi,X
        LSR A
        STA tmp
        LDA spdlo,X
        ROR A
        LSR tmp
        ROR A
        LSR tmp
        ROR A
        CLC
        ADC spdlo,X
        STA spdlo,X
        LDA spdhi,X
        ADC tmp
        STA spdhi,X
        DEX
        BPL fa1
        LDA spgap
        LSR A
        LSR A
        LSR A
        EOR #$FF
        SEC
        ADC spgap
        STA spgap
        RTS

; there is no level after this one
lastdone:
        LDA tour
        BNE ld1
        JMP gowin
ld1:    CMP #99
        BCS ld2
        INC tour
ld2:    LDA #0
        STA level
        JMP nextturn

; fire on the page after a game
afterend:
        LDA #ENDLESSON
        BEQ ae1
        LDA state
        CMP #SWIN
        BNE ae1
        INC tour
        LDA #0
        STA level
        JMP nextturn
ae1:    JSR waiting
        BEQ ae2
        LDA #0                  ; this player is done, the other one is not
        STA lives
        JSR swap
        JMP goready
ae2:    JMP gotitle

; what a level says at its start
readytext:
        LDA demo
        BEQ rt1
        LDX #TDEMO
        JSR print
        JMP rt3
rt1:    LDA twop
        BEQ rt3
        LDX #TPLAY1
        LDA who
        BEQ rt4
        LDX #TPLAY2
rt4:    JMP print
rt3:    LDX #TREADY
        LDA tour
        BEQ rt2
        LDX #TROUND
        JSR print
        LDA tour
        JSR digits
        LDA num+1
        ORA #48
        STA screen+2*40+ROUNDAT
        LDA num+2
        ORA #48
        STA screen+2*40+ROUNDAT+1
        RTS
rt2:    JMP print

; ---------------------------------------------------------------- two players
; They take turns with one joystick: after a lost life, and after each level. Each has a level, lives, points and figures of
; his own. What belongs to the one who waits stands in "other".
turnat: .byte level,lives,resume,combo,best,mult,sat,served,caught,lost,hiflag,tour
        .byte score,score+1,score+2,score+3,score+4,score+5,cash,cash+1,cash+2,cash+3
NTURN   = 22
plcol:  .byte PCOL,PCOL2

; Z clear: the other player still has lives
waiting:
        LDA demo
        BNE wtg1
        LDA twop
        BEQ wtg2
        LDA other+1
        RTS
wtg1:   LDA #0
wtg2:   RTS

swap:   LDX #NTURN-1
swp1:   LDY turnat,X
        LDA $0000,Y
        PHA
        LDA other,X
        STA $0000,Y
        PLA
        STA other,X
        DEX
        BPL swp1
        LDA who
        EOR #1
        STA who
        RTS

; a new game: both begin alike
second: LDX #NTURN-1
sec1:   LDY turnat,X
        LDA $0000,Y
        STA other,X
        DEX
        BPL sec1
        RTS

; a life is lost: this level goes on later with those who are left
passon: LDA left
        CLC
        ADC #1
        STA resume
        JSR swap
        JMP goready

; a level is done
nextturn:
        JSR waiting
        BEQ nxt1
        JSR swap
nxt1:   JMP goready

; the level goes on where this player left it
goeson: LDA resume
        BEQ gso1
        SEC
        SBC #1
        STA left
        STA tospawn
        LDA #0
        STA resume
        STA perfect
gso1:   RTS

; the first five letters of the screen say whose turn it is
whose:  LDA demo
        BNE whs9
        LDA twop
        BEQ whs9
        LDX #THUDP1
        LDA who
        BEQ whs1
        LDX #THUDP2
whs1:   JMP printall
whs9:   RTS

; the title: left and right choose
choose: LDA #TWOON
        BEQ whs9
        LDA page
        BNE whs9
        LDA joyold
        EOR #$FF
        AND joy
        AND #12
        BEQ whs9
        LDA twop
        EOR #1
        STA twop
        LDA #150                ; the page stays for a while
        STA paget
        LDA #0
        JSR sfx
howmany:
        LDA #TWOON
        BEQ whs9
        LDX #TONE
        LDA twop
        BEQ hmy1
        LDX #TTWO
hmy1:   JMP print

; the page after a game: both scores, and what comes now
bothends:
        LDA twop
        BEQ whs9
        LDX #TBOTH
        JSR printall
        LDX #TBOTH2
        JSR printall
        LDX #5
bth1:   LDA who
        BNE bth2
        LDA score,X
        LDY other+12,X
        JMP bth3
bth2:   LDA other+12,X
        LDY score,X
bth3:   ORA #48
        STA screen+13,X
        TYA
        ORA #48
        STA screen+32,X
        DEX
        BPL bth1
        JSR waiting
        BEQ bth4
        LDX #TNEXT2             ; the other one goes on
        LDA who
        BEQ bth5
        LDX #TNEXT1
bth5:   JMP print
bth4:   LDA state
        CMP #SWIN
        BNE bth6
        LDA #ENDLESSON
        BNE bth9                 ; this one goes on
bth6:   LDX #0
bth7:   LDA score,X
        CMP other+12,X
        BNE bth8
        INX
        CPX #6
        BNE bth7
        LDX #TDRAW
        JMP print
bth8:   LDA #0
        ROL A                   ; 1: the one who just played has more
        EOR who
        TAY
        LDX #TWON2
        CPY #0
        BEQ bth10
        LDX #TWON1
bth10:  JMP print
bth9:   RTS

; ---------------------------------------------------------------- the demonstration
; Between the pages before a game the C64 plays for half a minute. Fire starts a real game at once. No high score is kept.
nextpage:
        LDA page
        BNE nx1
        LDA #PEOPLEON
        BEQ nx2
        JMP gopeople
nx1:    CMP #3
        BNE nx3
nx2:    LDA #BOOSTSON
        BEQ nx4
        JMP gohelp
nx3:    CMP #1
        BNE nx6
nx4:    LDA #DEMOON
        BEQ nx5
        JMP godemo
nx5:    LDA #HASLOGO
        BEQ nx6
        JMP golo
nx6:    LDA page
        BEQ nx7
        JMP gotitle
nx7:    RTS

godemo: JSR zerogame
        LDA #1
        STA demo
        LDA demolv
        STA level
        CLC
        ADC #1
        CMP #NDEMO
        BCC gd1
        LDA #0
gd1:    STA demolv
        LDA #190
        STA demotm
        JMP goready

demoend:
        LDA #0
        STA demo
        STA joy
        LDA #HASLOGO
        BNE dx1
        JMP gotitle
dx1:    LDA #STITLE
        STA state
        LDX #0
        JSR setsong
        JMP golo

; joy holds what the real joystick does; what the player in the machine does takes its place
demoplay:
        LDA joy
        AND #16
        BEQ de1
        LDA frame
        EOR seed
        STA seed
        JMP newgame
de1:    STA joy
        LDA frame
        AND #7
        BNE de2
        DEC demotm
        BEQ demoend
de2:    LDA state
        CMP #SREADY
        BEQ de9
        CMP #SCLEAR
        BNE de3
        LDA timer               ; the report can be read for three seconds
        CMP #100
        BCC demoend
de9:    RTS
de3:    CMP #SPLAY
        BNE demoend
        LDA pdead
        BEQ de4
        CMP #2
        BCS de9
        LDA lives               ; that was the last life
        BEQ demoend
        RTS

; tmp3: how soon it has to be done, aw1: in which lane, aw2: 1 for sending
de4:    LDA #0
        LDX #3
de5:    STA flying,X
        DEX
        BPL de5
        LDA #255
        STA tmp3
        LDX #11
dq1:    LDA ist,X
        BEQ dq3
        LDY itlane,X
        CMP #1
        BNE dq2
        STA flying,Y
        BEQ dq3
dq2:    LDA ix,X
        SEC
        SBC #HOME+10
        BCS dq4
        LDA #0
dq4:    CMP tmp3
        BCS dq3
        STA tmp3
        STY aw1
        LDA #0
        STA aw2
dq3:    DEX
        BPL dq1
        LDX #15
dw1:    LDA cst,X
        AND #1
        BEQ dw3
        LDY cslane,X
        LDA flying,Y
        BNE dw3
        LDA cx,X
        SEC
        SBC #LATE
        BCS dw2
        LDA #0
dw2:    ASL A
        BCC dw4
        LDA #254
dw4:    CMP tmp3
        BCS dw3
        STA tmp3
        STY aw1
        LDA #1
        STA aw2
dw3:    DEX
        BPL dw1
        LDA tmp3
        CMP #255
        BEQ ds9
        LDA aw1
        SEC
        SBC lane
        BEQ ds5
        BCS ds1
        ADC nlanes
ds1:    ASL A                   ; the shorter way round
        CMP nlanes
        BCC ds2
        BEQ ds2
        LDA #1
        BNE ds3
ds2:    LDA #2
ds3:    STA joy
ds9:    RTS
ds5:    LDA aw2
        BEQ ds9
        LDA joyold              ; let go between two
        AND #16
        EOR #16
        STA joy
        RTS
