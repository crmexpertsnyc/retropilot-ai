; RetroPilot engine: racing from above, version 1.3.0. Copyright (c) the RetroPilot authors, MIT license.
; A road that scrolls down the whole picture on the Commodore 64: laps, up to six rivals, oil, ice, boosts, trees and water.
; "model.py" has the same rules, number for number: whoever changes one changes the other too.
; The part below "GENERATED" (settings, tracks, art, music, texts) is written for each game from its design.
; Written for the assembler in app/library/asm6502.py; 64tass makes the same bytes from it.
;
; The picture: 22 rows of the road in one of two screens, $0400 or $3400. Moving inside a row is done by the VIC, and when a
; row is full the other screen is shown, which was made one row further before. All of the road has the same color memory,
; so nothing of it has to be copied. An interrupt at line 221 shows the numbers below, from the screen at $3000: its first
; row is solid, and the cars go behind it. The copying loops come from "roll.py".

; ---------------------------------------------------------------- memory
screen  = $0400
sprptr  = $07F8
; if two
other   = $03A0
twop    = $72           ; two players
who     = $73           ; whose turn it is: 0 or 1
; endif
; if fuel
tank    = $74           ; rows the fuel still lasts, and how many a full tank does: 0 for a track without fuel
full    = $75
low     = $76
; endif
; if shots
ammo    = $77           ; shots left in this race
shotx   = $78           ; the one that flies: place across, and how far before the car. 0: none
shoty   = $79
trig    = $7A           ; the button in the step before
; endif
tele    = $0340         ; what the game tells a tester (see README.md)
shx     = $0368         ; the sprites of the next picture
shy     = $0370
shhi    = $0378
shp     = $0380
shc     = $0388
shon    = $0390
panel   = $3000         ; the screen with the numbers
backdrop = panel        ; what the game may draw itself, for the quick check
backdropsize = $800
rx      = $CC00         ; the rivals: place across, in pairs of dots
rrow    = $CC08         ; the row of the track
rsub    = $CC10         ; and the dots in it
rfrac   = $CC18
rdl     = $CC20         ; the way since the start, in dots
rdh     = $CC28
rlane   = $CC30         ; how far beside the line it drives
rspl    = $CC38
rsph    = $CC40
rlap    = $CC48
rwait   = $CC50
joylog  = $CC80         ; the joystick of the last 64 steps, for a tester

hsbuf   = $CD00         ; the file with the high score, see disk.asm
hsok    = $CD20
hsdev   = $CD21
hsn     = $CD22
gamezp  = $CE00
kernzp  = $CF00
HSLEN   = 13

ptr     = $02
cptr    = $04
tptr    = $06
m1ptr   = $08
m2ptr   = $0A
tmp     = $0C
tmp2    = $0D
tmp3    = $0E
msb     = $0F
frame   = $10
frameh  = $11
state   = $12
timer   = $13
pal     = $15
skip    = $16
joy     = $17
joyold  = $18
level   = $19
begin   = $1A           ; the track a game starts with, chosen on the title
px      = $1B           ; the player: place across in pairs of dots, and 256ths
pxf     = $1C
vxl     = $1D           ; how fast it goes sideways
vxh     = $1E
spl     = $1F           ; speed in 256ths of a dot
sph     = $20
frac    = $21
distl   = $22           ; the way since the start, in dots
disth   = $23
row     = $24           ; the row of the track
sub     = $25           ; and the dots in it
lap     = $26
boost   = $27
spin    = $28
crash   = $29
safe    = $2A
crashes = $2B
splash  = $2C           ; it was water
nrows   = $2D
laps    = $2E
nriv    = $2F
place   = $30
lives   = $31
done    = $32           ; tracks finished well enough
rtime   = $33           ; steps of play, for a tester
runold  = $34
mstep   = $35
mtick   = $36
mlen    = $37
song    = $38
sfxt    = $39
sfxid   = $3A
sfxf    = $3B
on      = $3C           ; what is below the car
topl    = $3D
toph    = $3E
worst   = $3F
drawn   = $40           ; this picture drew much: its time does not count
pw      = $41
cyc     = $42
walk    = $43
rowp    = $44           ; the cells of the player's row
map     = $46           ; the cells of the track
lnp     = $48           ; the line of the rivals
score   = $4A           ; 6 digits
hiscore = $50           ; 6 digits
num     = $56           ; 3 digits
newp    = $59           ; the cells of the next row to come
nrow    = $5B
nhalf   = $5C           ; 0 its lower half, 1 the upper one
buf     = $5D           ; the screen that is shown
flip    = $5E           ; the other screen has to be made
split   = $5F           ; the road is shown, with the numbers below
s11     = $60           ; for the interrupt: how the road is shown
s18     = $61
back    = $62
shade   = $63
msgt    = $64           ; how long the message below stays
tenth   = $65           ; the time: a counter, tenths, seconds, tens of them, minutes
clock   = $66
wantl   = $6A
wanth   = $6B
grip    = $6C
rel     = $6D
relh    = $6E
failed  = $6F
ended   = $70           ; the race is over, the car rolls on
rdone   = $71           ; the same as rtime when a step is over, for a tester

ROAD    = 1
ICE     = 2
OIL     = 3
PAD     = 4
FUEL    = 5
TREE    = 6
WATER   = 8

STITLE  = 0
SREADY  = 1
SPLAY   = 2
SCLEAR  = 3
SOVER   = 4
SWIN    = 5
SPAUSE  = 6

; ---------------------------------------------------------------- start
        * = $0801
        .byte $0B,$08,10,0,$9E,$32,$30,$36,$31,0,0,0    ; 10 SYS 2061

start:  JSR hsload
        SEI
        CLD
        LDX #$FF
        TXS
        LDA #$35                ; RAM instead of BASIC and KERNAL, input/output stays
        STA $01
        LDA #<nothing
        STA $FFFA
        STA $FFFE
        LDA #>nothing
        STA $FFFB
        STA $FFFF
        LDA #$7F
        STA $DC0D
        STA $DD0D
        LDA $DC0D
        LDA $DD0D
        LDA #0
        STA $D01A
        LDA #$FF
        STA $D019
        STA $DC02
        STA $DC00
        LDA #0
        STA $DC03
        LDA $DD00
        ORA #3
        STA $DD00
        LDX #2                  ; clean variables
        LDA #0
clrzp:  STA $00,X
        INX
        CPX #$F2
        BNE clrzp
        LDX #$60
clrtel: STA tele-1,X
        DEX
        BNE clrtel
        LDX #$18
clrsid: STA $D400,X
        DEX
        BPL clrsid
        LDA #$0F
        STA $D418
; the last raster line tells the television standard: 311 for PAL, 262 or 261 for NTSC
tv1:    LDA $D012
tv2:    CMP $D012
        BEQ tv2
        BMI tv1
        AND #3
        CMP #3
        BNE tv3
        INC pal
tv3:    LDA #$1B
        STA $D011
        LDA #0
        STA $D020
        STA $D021
        STA $D015
        STA $D01D
        STA $D017
        STA $D01B
        LDA #$FF
        STA $D01C
        LDA #MCOL1
        STA $D025
        LDA #MCOL2
        STA $D026
        LDA #6
        STA skip
        LDA #FIRSTLEVEL
        STA begin
        LDX #5
hi1:    LDA hidef,X
        LDY hsok
        BEQ hi2
        LDA hsbuf+6,X
hi2:    STA hiscore,X
        DEX
        BPL hi1
        LDX #4                  ; "RPGS", version 1
mark:   LDA mark1,X
        STA tele,X
        DEX
        BPL mark
        JSR gotitle

; ---------------------------------------------------------------- main loop
main:   JSR waitframe
        JSR showroad
        JSR putsprites
        LDA flip
        BEQ main0
        JSR nextrow
main0:  JSR music
        JSR sfxrun
        INC frame
        BNE main1
        INC frameh
main1:  LDA pal                 ; NTSC has 60 pictures a second: leave out every sixth step
        BNE main2
        DEC skip
        BNE main2
        LDA #6
        STA skip
        JMP main3
main2:  JSR readjoy
        JSR runstate
        JSR motor
main3:  JSR telemetry
        JMP main

nothing:
        RTI

waitframe:
wf1:    LDA $D012
        CMP #FRAMELINE
        BNE wf1
        RTS

putsprites:
        LDX #7
        LDY #14
ps1:    LDA shx,X
        STA $D000,Y
        LDA shy,X
        STA $D001,Y
        LDA shhi,X
        LSR A
        ROL msb
        LDA shp,X
        STA sprptr,X
        STA $37F8,X
        STA $33F8,X
        LDA shc,X
        STA $D027,X
        DEY
        DEY
        DEX
        BPL ps1
        LDA msb
        STA $D010
        LDX #7
ps2:    LDA shon,X
        LSR A
        ROL msb
        DEX
        BPL ps2
        LDA msb
        STA $D015
        RTS

runstate:
        LDX state
        LDA stlo,X
        STA tptr
        LDA sthi,X
        STA tptr+1
        JMP (tptr)
stlo:   .byte <dotitle,<doready,<doplay,<doclear,<dowin,<dowin,<dopause
sthi:   .byte >dotitle,>doready,>doplay,>doclear,>dowin,>dowin,>dopause

; include input

; ---------------------------------------------------------------- the road
; what the VIC shows from now on. Below the picture
showroad:
        LDA split
        BEQ sh9
        LDA distl
        AND #7
        ORA #$10                ; 24 rows: the border hides where the road comes in
        STA s11
        STA $D011
        LDX buf
        LDA sh18s,X
        STA s18
        STA $D018
        LDA back
        STA $D021
        LDA shade
        STA $D023
        LDA #0
        STA $D01B
sh9:    RTS
sh18s:  .byte $1E,$DE

; line 221: from line 223 on the rows with the numbers. That works for each of the eight places the road can be at
beam:   PHA
        LDA #$17
        STA $D011
        LDA #$CE
        STA $D018
bm1:    LDA $D012
        CMP #223
        BCC bm1
        LDA #INK                ; the letters are holes in black rows, so the cars can go behind them
        STA $D021
        LDA #$FF
        STA $D01B
        LDA #0
        STA $D023
        LDA #248
        STA $D012
        LDA #<beam2
        STA $FFFE
        LDA #>beam2
        STA $FFFF
        ASL $D019
        PLA
        RTI

; line 248: the road again
beam2:  PHA
        LDA s11
        STA $D011
        LDA s18
        STA $D018
        LDA back
        STA $D021
        LDA shade
        STA $D023
        LDA #0
        STA $D01B
        LDA #221
        STA $D012
        LDA #<beam
        STA $FFFE
        LDA #>beam
        STA $FFFF
        ASL $D019
        PLA
        RTI

roadoff:
        SEI
        LDA #0
        STA $D01A
        STA split
        STA $D01B
        STA flip
        LDA #$1B
        STA $D011
        RTS

roadon: LDA #1
        STA split
        JSR showroad
        LDA #<beam
        STA $FFFE
        LDA #>beam
        STA $FFFF
        LDA #221
        STA $D012
        LDA #$FF
        STA $D019
        LDA #1
        STA $D01A
        CLI
        RTS

; makes the hidden screen: what is shown now, one row further down, and a new row above
nextrow:
        LDA #0
        STA flip
        LDA nhalf
        ASL A
        ORA buf
        TAX
        LDA rowlo,X
        STA tptr
        LDA rowhi,X
        STA tptr+1
        LDA buf
        BNE nx1
        JSR copy0
        JMP nx2
nx1:    JSR copy1
nx2:    JSR newrow
        LDA nhalf
        EOR #1
        STA nhalf
        BNE nx9
        INC nrow
        LDA newp
        CLC
        ADC #20
        STA newp
        BCC nx3
        INC newp+1
nx3:    LDA nrow
        CMP nrows
        BNE nx9
        LDA #0
        STA nrow
        LDA map
        STA newp
        LDA map+1
        STA newp+1
nx9:    RTS
newrow: JMP (tptr)

; how far the picture was when the work was done, in pairs of lines after FRAMELINE
telemetry:
        LDA $D011
        ASL A
        LDA $D012
        BCS tlhigh
        CMP #FRAMELINE
        BCS tllate
        LSR A                   ; the next picture has begun
        CLC
        LDX pal
        BEQ tlntsc
        ADC #30
        JMP tlset
tlntsc: ADC #6
        JMP tlset
tllate: SBC #FRAMELINE
        LSR A
        JMP tlset
tlhigh: LSR A                   ; lines 256 and up
        CLC
        ADC #2
tlset:  TAY
        LDA state
        CMP #SPLAY
        BNE tl2
        LDA drawn
        BNE tl2
        CPY worst
        BCC tl2
        STY worst
tl2:    LDA #0
        STA drawn
        LDA state
        STA tele+5
        LDA frame
        STA tele+6
        LDA frameh
        STA tele+7
        LDX level
        INX
        STX tele+8
        LDA lives
        STA tele+9
        LDX #5
tl3:    LDA score,X
        STA tele+10,X
        DEX
        BPL tl3
        LDA pal
        STA tele+16
        LDA done
        STA tele+17
        LDA crashes
        STA tele+18
        LDA worst
        STA tele+19
        LDA joy
        STA tele+20
        LDA px
        STA tele+21
        LDA place
        STA tele+22
        LDA lap
        STA tele+23
        RTS

; ---------------------------------------------------------------- screen
; include row

clear:  JSR roadoff
        STA drawn
        LDA #0
        STA $D021
        LDA #$18                ; characters at $2000, one color each
        STA $D018
        LDA #$08
        STA $D016
wipe:   LDX #0
clr1:   LDA #32
        STA screen,X
        STA screen+$100,X
        STA screen+$200,X
        STA screen+$2E8,X
        LDA #1
        STA $D800,X
        STA $D900,X
        STA $DA00,X
        STA $DAE8,X
        INX
        BNE clr1
        LDX #7
        LDA #0
clr2:   STA shon,X
        DEX
        BPL clr2
        LDA #1
        STA drawn
        RTS

; include text

; as print, but keeps X
printall:
        TXA
        PHA
        JSR print
        PLA
        TAX
        RTS

; A, Y: low and high byte of a number up to 999. Gives three digits in num
digits: STA tmp
        STY tmp2
        LDX #0
        STX num
        STX num+1
dg1:    LDA tmp                 ; hundreds
        SEC
        SBC #100
        TAY
        LDA tmp2
        SBC #0
        BCC dg2
        STA tmp2
        STY tmp
        INC num
        BNE dg1
dg2:    LDA tmp
dg3:    CMP #10
        BCC dg4
        SBC #10
        INC num+1
        BNE dg3
dg4:    STA num+2
        RTS

; ---------------------------------------------------------------- the rows with the numbers
; X: message. Stands in the last row for a while
say:    LDA msglo,X
        STA tptr
        LDA msghi,X
        STA tptr+1
        LDY #39
sy1:    LDA (tptr),Y
        STA panel+920,Y
        DEY
        BPL sy1
        LDA #90
        STA msgt
        RTS

; the last row as it usually is
plain:  LDX #39
pl1:    LDA panels+80,X
        STA panel+920,X
        DEX
        BPL pl1
        LDX #5
pl2:    LDA score,X
        ORA #48
        STA panel+927,X
        DEX
        BPL pl2
        LDA lives
        ORA #48
        STA PTRIES
; if fuel
        LDA full                ; a track without fuel does not speak of it
        BNE pl3
        LDX #7
        LDA #32
pl4:    STA PFUEL-5,X
        DEX
        BPL pl4
pl3:
; endif
; if two
        JMP label
; else
        RTS
; endif

setpanel:
        LDX #119
sp1:    LDA panels,X
        STA panel+840,X
        DEX
        BPL sp1
        LDX #79
        LDA #0
sp2:    STA $D800+880,X
        DEX
        BPL sp2
        LDA nriv
        CLC
        ADC #49
        STA PPLACE+2
        LDA laps
        ORA #48
        STA PLAP+2
        JMP plain

numbers:
        LDA place
        ORA #48
        STA PPLACE
        LDA lap
        CMP laps
        BCC nu1
        LDA laps
        SBC #1
nu1:    CLC
        ADC #49
        STA PLAP
        LDA clock+3
        ORA #48
        STA PTIME
        LDA clock+2
        ORA #48
        STA PTIME+2
        LDA clock+1
        ORA #48
        STA PTIME+3
        LDA clock
        ORA #48
        STA PTIME+5
; if shots
        LDA ammo
        ORA #48
        STA PSHOTS
; endif
        LDA msgt
        BEQ nu3
        DEC msgt
        BNE nu9
        JSR plain
nu3:    LDA frame               ; the speed, not in every picture
        AND #3
        BNE nu9
        LDA sph
        STA tmp
        LDA spl
        LSR tmp
        ROR A
        LSR tmp
        ROR A
        LSR tmp
        ROR A
        STA tmp2                ; an eighth and a sixteenth: 192 is the top speed without a boost
        LSR A
        CLC
        ADC tmp2
        LDY #0
        BCC nu4
        INY
nu4:    JSR digits
        LDX #2
nu5:    LDA num,X
        ORA #48
        STA PSPEED,X
        DEX
        BPL nu5
; if fuel
        LDA full
        BEQ nu9
        LDA tank
        LDY #0
        JSR digits
        LDX #2
nu6:    LDA num,X
        ORA #48
        STA PFUEL,X
        DEX
        BPL nu6
; endif
nu9:    RTS

; how many are in front
count:  LDY #1
        LDX nriv
co1:    DEX
        BMI co9
        LDA distl
        CMP rdl,X
        LDA disth
        SBC rdh,X
        BCS co1
        INY
        BNE co1
co9:    STY place
        RTS

ticks:  INC tenth
        LDA tenth
        CMP #5
        BNE ti9
        LDA #0
        STA tenth
        LDX #0
ti1:    INC clock,X
        LDA clock,X
        CMP most,X
        BNE ti9
        LDA #0
        STA clock,X
        INX
        CPX #4
        BNE ti1
ti9:    RTS
most:   .byte 10,10,6,10

; the motor, when no other sound needs the voice
motor:  LDA #SOUNDON
        BEQ mo9
        LDA split
        BEQ mo9
        LDA sfxt
        BNE mo9
        LDA state
        CMP #SPAUSE
        BEQ mo8
        LDA crash
        BNE mo8
        LDA sph
        ASL A
        ADC #3
        STA $D40F
        LDA spl
        STA $D40E
        LDA #0
        STA $D413
        LDA #$30
        STA $D414
        LDA #$21
        STA $D412
        RTS
mo8:    LDA #$20
        STA $D412
mo9:    RTS

; ---------------------------------------------------------------- title
gotitle:
        LDA #STITLE
        STA state
        JSR clear
        LDX #0
tt1:    TXA
        CLC
        ADC #128
        STA screen+124,X
        ADC #32
        STA screen+164,X
        CLC
        ADC #32
        STA screen+204,X
        CLC
        ADC #32
        STA screen+244,X
        INX
        CPX #32
        BNE tt1
        LDX #0
tt2:    JSR printall
        INX
        CPX #NTITLE
        BNE tt2
        LDX #5
tt3:    LDA hiscore,X
        ORA #48
        STA screen+421,X
        DEX
        BPL tt3
        LDX #0
        STX walk
        JSR setsong
; if two
        JSR howmany
; endif
showbegin:
        LDX begin
        LDA lvtens,X
        STA screen+582
        LDA lvones,X
        STA screen+583
        RTS

dotitle:
        LDA frame
        LSR A
        LSR A
        LSR A
        AND #7
        TAY                     ; colors run through the logo
        LDX #31
dt1:    LDA logocol,Y
        STA $D800+124,X
        LDA logocol+1,Y
        STA $D800+164,X
        LDA logocol+2,Y
        STA $D800+204,X
        LDA logocol+3,Y
        STA $D800+244,X
        DEX
        BPL dt1
        INC walk                ; two cars, one behind the other
        LDX #1
dt2:    LDA walk
        CLC
        ADC cars,X
        ASL A
        STA shx,X
        LDA #0
        ROL A
        STA shhi,X
        LDA #186
        STA shy,X
        LDA #1
        STA shon,X
        DEX
        BPL dt2
        LDA #SPSIDE
        STA shp
        STA shp+1
        LDA #PCOL
        STA shc
        LDA #RIVALCOL
        STA shc+1
        LDA frame               ; "press fire" goes on and off
        AND #31
        BNE dt3
        LDX #TFIRE
        JSR print
        JMP dt4
dt3:    CMP #22
        BNE dt4
        LDX #TFIREROW
        JSR wiperow
dt4:    LDA joyold              ; left and right: where to begin
        EOR #$FF
        AND joy
        LSR A
        LSR A
        LSR A
        BCC dt6
        LDX begin
        BNE dt5
        LDX #NLEVELS
dt5:    DEX
        STX begin
        JMP dt8
dt6:    LSR A
        BCC dt9
        LDX begin
        INX
        CPX #NLEVELS
        BNE dt7
        LDX #0
dt7:    STX begin
dt8:    LDA #0
        JSR sfx
        JSR showbegin
; if two
dt9:    JSR choose
        JSR newfire
; else
dt9:    JSR newfire
; endif
        BNE newgame
        RTS

cars:   .byte 0,20

; ---------------------------------------------------------------- the way of a game
newgame:
        LDX #5
        LDA #0
ng1:    STA score,X
        DEX
        BPL ng1
        STA done
        STA crashes
        LDA #TRIES
        STA lives
        LDA begin
        STA level
        LDX #1
        JSR setsong
; if two
        JSR second
; endif
goready:
        JSR clear
        LDA #SREADY
        STA state
        LDA #0
        STA $D011               ; nothing is shown while the road is made
        LDA #190
        STA timer
        LDX level
        LDA lvback,X
        STA back
        LDA lvshade,X
        STA shade
        LDA lvroad,X
        STA $D022
        LDA lvlight,X           ; one color for all of the road
        LDX #0
gr1:    STA $D800,X
        STA $D900,X
        STA $DA00,X
        STA $DA70,X
        INX
        BNE gr1
        JSR settrack
        LDA #$18
        STA $D016
        JSR setpanel
        LDX level
        LDA lvname,X
        TAX
        JSR say
; if two
        JSR whose
; endif
        JSR count
        JSR numbers
        JSR setsprites
        LDA #1
        STA drawn
        JMP roadon

; the track, everybody at the start, and the road in both screens
settrack:
        LDX level
        LDA lvrows,X
        STA nrows
        LDA lvlaps,X
        STA laps
        LDA lvriv,X
        STA nriv
; if fuel
        LDA lvtank,X
        STA full
        STA tank
        LSR A
        LSR A
        STA low
; endif
; if shots
        LDA #NSHOTS
        STA ammo
        LDA #16                 ; the button that began the race does not count
        STA trig
        LDA #0
        STA shoty
; endif
        LDA lvmaplo,X
        STA map
        STA rowp
        LDA lvmaphi,X
        STA map+1
        STA rowp+1
        LDA lvlnlo,X
        STA lnp
        LDA lvlnhi,X
        STA lnp+1
        LDX #row-pxf            ; the player stands on the line
        LDA #0
se1:    STA pxf,X
        DEX
        BPL se1
        STA sub
        STA lap
        STA boost
        STA spin
        STA crash
        STA safe
        STA ended
        STA buf
        STA tenth
        LDX #3
se2:    STA clock,X
        DEX
        BPL se2
        TAY
        LDA (lnp),Y
        STA px
        LDX nrows               ; the road is made from two rows before the line
        DEX
        DEX
        STX nrow
        LDY level
        LDA lvendlo,Y
        STA newp
        LDA lvendhi,Y
        STA newp+1
        LDA #1
        STA nhalf
        LDA #22
        STA timer
se3:    JSR nextrow
        LDA buf
        EOR #1
        STA buf
        DEC timer
        BNE se3
        JSR nextrow
        LDA #190
        STA timer
        LDX #0                  ; the rivals, each a little faster than the one behind it
se4:    LDY level
        LDA lvspl,Y
        CLC
        ADC faster,X
        STA rspl,X
        LDA lvsph,Y
        ADC #0
        STA rsph,X
        LDA grid,X
        STA rdl,X
        LSR A
        LSR A
        LSR A
        LSR A
        STA rrow,X
        TAY
        LDA grid,X
        AND #15
        STA rsub,X
        LDA lanes,X
        STA rlane,X
        CLC
        ADC (lnp),Y
        STA rx,X
        LDA #0
        STA rdh,X
        STA rfrac,X
        STA rlap,X
        STA rwait,X
        INX
        CPX nriv
        BNE se4
        RTS
faster: .byte 0,12,24,36,48,60
grid:   .byte 30,60,90,120,150,180
lanes:  .byte 248,8,0,8,248,0

doready:
        DEC timer
        BEQ rd3
        LDA timer
        CMP #120
        BCC rd1
        JSR newfire             ; the name can be cut short
        BEQ rd1
        LDA #120
        STA timer
rd1:
; if two
        LDX level
        LDA lvname,X
        TAX
        LDA timer
        CMP #170
        BEQ rd5
; endif
        LDX #M3
        LDA timer
        CMP #119
        BEQ rd2
        INX
        CMP #79
        BEQ rd2
        INX
        CMP #39
        BNE rd4
rd2:    JSR say
        LDA #6
        JSR sfx
rd4:    JMP setsprites
; if two
rd5:    JSR say
        JMP setsprites
; endif
rd3:    LDA #SPLAY
        STA state
        LDX #MGO
        JSR say
        LDA #4
        JSR sfx
        JMP setsprites

doplay: JSR newstop
        BEQ dp0
        LDA #SPAUSE
        STA state
        LDX #MPAUSE
        JMP say
dp0:    INC rtime
        LDA rtime
        AND #63
        TAX
        LDA joy
        STA joylog,X
        JSR ticks
        JSR step
        LDA lap
        CMP laps
        BEQ goend
        JSR rivals
; if shots
        JSR shoot
; endif
        LDA rtime
        STA rdone
        JSR count
        JSR numbers
        JMP setsprites

dopause:
        LDA joyold
        EOR #$FF
        AND joy
        TAY
        AND #16
        BNE dz1
        TYA
        AND #2
        BNE dz3                 ; down: the title
        JSR newstop
        BNE dz1
        RTS
dz1:    LDA #SPLAY
        STA state
        LDA #1
        STA msgt
        RTS
dz3:    JSR clear
; if two
        JSR bothrecord
; else
        JSR record
; endif
        JMP gotitle

; over the line for the last time
goend:  JSR count
        LDA #SCLEAR
        STA state
; if shots
        LDA #0
        STA shoty
; endif
        LDA #1
        STA ended
        LDA #100
        STA timer
        LDX #0
        LDY level
        LDA lvgoal,Y
        CMP place
        BCS ge1
        INX
ge1:    STX failed
        LDA place
        CLC
        ADC #MPLACE
        TAX
        DEX
        JSR say
        LDA #110
        STA msgt
        LDA #3
        LDX failed
        BEQ ge2
        DEC lives
        JMP ge5
ge2:    INC done
        LDX place               ; points, in hundreds
        LDA points-1,X
        TAY
ge3:    LDX #3
ge4:    INC score,X
        LDA score,X
        CMP #10
        BNE ge6
        LDA #0
        STA score,X
        DEX
        BPL ge4
ge6:    DEY
        BNE ge3
        LDA #5
ge5:    JSR sfx
        JSR numbers
        JMP setsprites

; first the car rolls on, then the result is shown
doclear:
        LDA ended
        BEQ dc3
        JSR rollon
        JSR rivals
        JSR numbers
        JSR setsprites
        DEC timer
        BNE dc9
        JMP result
dc3:    LDA timer
        CMP #238                ; not at once: somebody may still be hitting the button
        BCS dc4
        JSR newfire
        BNE dc5
dc4:    LDA frame               ; time to read
        AND #1
        BNE dc9
        DEC timer
        BNE dc9
dc5:    LDA failed
        BEQ dc6
        LDA lives
        BNE dc7
        JMP goover
dc6:    INC level
        LDA level
        CMP #NLEVELS
        BNE dc7
        JMP gowin
; if two
dc7:    JMP nextturn
; else
dc7:    JMP goready
; endif
dc9:    RTS

result: LDA #0
        STA ended
        LDA #250
        STA timer
        JSR clear
        LDX level
        LDA lvtitle,X
        TAX
        JSR print
        LDA place
        CLC
        ADC #TPLACE-1
        TAX
        JSR print
        LDX #TTIME
        JSR print
        LDX #TSCORE
        JSR print
        LDA clock+3
        ORA #48
        STA screen+582
        LDA clock+2
        ORA #48
        STA screen+584
        LDA clock+1
        ORA #48
        STA screen+585
        LDA clock
        ORA #48
        STA screen+587
        LDA #58
        STA screen+583
        LDA #46
        STA screen+586
        LDX #5
re6:    LDA score,X
        ORA #48
        STA screen+662,X
        DEX
        BPL re6
        LDX #TGOOD
        LDA failed
        BEQ re8
        LDX #TAGAIN
        LDA lives
        BNE re7
        LDX #TLOST
re7:    TXA
        PHA
        LDX level               ; how many of them go on
        LDA lvneed,X
        TAX
        JSR print
        PLA
        TAX
re8:    JSR print
        LDX #TFIRE
        JSR print
; if two
        LDX who
        LDA plcol,X
; else
        LDA #PCOL
; endif
        STA shc
        LDA #SPCAR
        STA shp
        LDA #172
        STA shx
        LDA #0
        STA shhi
        LDA #110
        STA shy
        LDA #1
        STA shon
        RTS

goover: LDA #SOVER
        STA state
        JSR clear
        LDX #TOVER
        JSR print
        JMP ending
gowin:  DEC level
        LDA #SWIN
        STA state
        JSR clear
        LDX #TWIN
gw1:    JSR printall
        INX
        CPX #TWIN+NWIN
        BNE gw1
ending: LDX #0
        JSR setsong
        LDA #250
        STA timer
        LDX #TSCORE
        JSR print
        LDX #5
en0:    LDA score,X
        ORA #48
        STA screen+662,X
        DEX
        BPL en0
; if two
        JSR bothends
; endif
        JSR better
        BCC en1
        LDX #THIGH
        JSR print
en1:    JMP record

; carry: this is a new high score
better: LDX #0
be1:    LDA score,X
        CMP hiscore,X
        BCC be2
        BNE be2                 ; the carry is set
        INX
        CPX #6
        BNE be1
        CLC
be2:    RTS

record: JSR better
        BCC be2
        LDX #5
rc1:    LDA score,X
        STA hiscore,X
        DEX
        BPL rc1
        JMP hssave

dowin:  LDA timer
        BEQ ov2
        DEC timer
        CMP #190
        BCS ov3
ov2:    JSR newfire
        BNE ov4
        LDA timer
        BNE ov3
; if two
        JSR waiting             ; the other one is asked with this page: it stays until fire
        BNE ov3
; endif
        LDA frame
        BNE ov3
        LDA frameh
        AND #3
        BNE ov3
; if two
ov4:    JMP afterend
; else
ov4:    JMP gotitle
; endif
ov3:    RTS

; ---------------------------------------------------------------- the rules
; the player's car, one step
step:   LDA crash
        BEQ st1
        DEC crash
        BNE st9
        JSR toline              ; back on the road
        LDA #NSAFE
        STA safe
st9:    RTS
st1:    LDA safe
        BEQ st2
        DEC safe
        JMP drive
st2:    LDA rowp                ; what is before the wheels?
        STA ptr
        LDA rowp+1
        STA ptr+1
        LDA sub
        CMP #8
        BCC st4
        LDA row
        CLC
        ADC #1
        CMP nrows
        BNE st3
        LDA map
        STA ptr
        LDA map+1
        STA ptr+1
        JMP st4
st3:    LDA ptr
        CLC
        ADC #20
        STA ptr
        BCC st4
        INC ptr+1
st4:    LDA px
        SEC
        SBC #3
        JSR kind
        CMP #TREE
        BCS st5
        LDA px
        CLC
        ADC #3
        JSR kind
        CMP #TREE
        BCC drive
st5:    LDX #0
        CMP #WATER
        BNE st6
        INX
st6:    STX splash
        LDA #NCRASH
        STA crash
        LDA #0
        STA boost
        STA spin
        STA spl
        STA sph
        INC crashes
        LDA #3
        JMP sfx

; A: place across. Gives what is in this cell of the row at ptr
kind:   LSR A
        LSR A
        LSR A
        TAY
        LDA (ptr),Y
        TAX
        LDA tkind,X
        RTS

drive:  LDA rowp
        STA ptr
        LDA rowp+1
        STA ptr+1
        LDA px
        JSR kind
        STA on
        CMP #OIL
        BNE dr1
        LDA spin
        ORA safe
        BNE dr1
        LDA #NSPIN
        STA spin
        LDA #1
        JSR sfx
dr1:    LDA on
        CMP #PAD
        BNE dr2
        LDA boost
        BNE dr0
        LDA #2
        JSR sfx
dr0:    LDA #NBOOST
        STA boost
dr2:
; if fuel
        LDA on
        CMP #FUEL
        BNE dr2b
        LDA tank                ; not much is missing: no sound
        CLC
        ADC #4
        CMP full
        BCS dr2a
        LDA #2
        JSR sfx
dr2a:   LDA full
        STA tank
dr2b:
; endif
        LDA boost
        BEQ dr3
        DEC boost
dr3:    LDA on                  ; how fast it can be here
        BEQ dr5
        CMP #TREE
        BCS dr5
; if fuel
        LDA full                ; an empty tank: it only crawls
        BEQ dr4
        LDA tank
        ORA boost
        BEQ dr5
dr4:
; endif
        LDX #<NTOP
        LDY #>NTOP
        LDA boost
        BEQ dr6
        LDX #<NFAST
        LDY #>NFAST
        BNE dr6
dr5:    LDX #<NSLOW
        LDY #>NSLOW
dr6:    STX topl
        STY toph
        LDA spin
        BEQ dr7
        DEC spin
        LDA sph
        BEQ steer
        LDX #NDRAG
        JSR slower
        JMP steer
dr7:    LDA topl
        CMP spl
        LDA toph
        SBC sph
        BCS dr8
        LDX #NLESS               ; too fast for this
        JSR slower
        LDA spl
        CMP topl
        LDA sph
        SBC toph
        BCS steer
        JMP attop
dr8:    LDA joy
        AND #2
        BEQ dr9
        LDX #NBRAKE
        JSR slower
        JMP steer
dr9:    LDX #NPUSH
        LDA boost
        BNE dr10
        LDX #NACC
        LDA joy
; if shots
        AND #1                  ; the button is for something else
; else
        AND #17
; endif
        BNE dr10
        LDX #NDRAG
        JSR slower
        JMP steer
dr10:   TXA
        CLC
        ADC spl
        STA spl
        BCC dr11
        INC sph
dr11:   LDA topl
        CMP spl
        LDA toph
        SBC sph
        BCS steer
attop:  LDA topl
        STA spl
        LDA toph
        STA sph

steer:  LDA spin
        BEQ sr0
        JMP sideways
sr0:    LDA spl                 ; the faster, the more it steers
        ASL A
        LDA sph
        ROL A
        TAX
        LDA joy
        AND #4
        BEQ st10
        LDA #0                  ; to the left
        SEC
        SBC sidel,X
        STA wantl
        LDA #0
        SBC sideh,X
        STA wanth
        JMP st12
st10:   LDA joy
        AND #8
        BEQ st11
        LDA sidel,X
        STA wantl
        LDA sideh,X
        STA wanth
        JMP st12
st11:   STA wantl
        STA wanth
st12:   LDX #NGRIP
        LDA on
        CMP #ICE
        BNE st13
        LDX #NSLIP
st13:   STX grip
        LDA vxl                 ; smaller than wanted?
        CMP wantl
        LDA vxh
        SBC wanth
        BVC st14
        EOR #$80
st14:   BPL st16
        LDA vxl
        CLC
        ADC grip
        STA vxl
        BCC st15
        INC vxh
st15:   LDA wantl
        CMP vxl
        LDA wanth
        SBC vxh
        JMP st18
st16:   LDA vxl
        SEC
        SBC grip
        STA vxl
        BCS st17
        DEC vxh
st17:   LDA vxl
        CMP wantl
        LDA vxh
        SBC wanth
st18:   BVC st19
        EOR #$80
st19:   BPL sideways
        LDA wantl               ; that was too much
        STA vxl
        LDA wanth
        STA vxh
sideways:
        LDA pxf
        CLC
        ADC vxl
        STA pxf
        LDA px
        ADC vxh
        STA px
        CMP #NLOW
        BCS sd1
        LDA #NLOW
        BNE sd2
sd1:    CMP #NHIGH
        BCC forward
        LDA #NHIGH
sd2:    STA px
        LDA #0
        STA pxf
        STA vxl
        STA vxh

; the car goes on as fast as it is
forward:
        LDA frac
        CLC
        ADC spl
        STA frac
        LDA sph
        ADC #0
        STA tmp                 ; whole dots
        LDA distl
        AND #7
        CLC
        ADC tmp
        CMP #8
        BCC fo1
        LDA buf                 ; a row further: the other screen
        EOR #1
        STA buf
        LDA #1
        STA flip
fo1:    LDA distl
        CLC
        ADC tmp
        STA distl
        BCC fo2
        INC disth
fo2:    LDA sub
        CLC
        ADC tmp
        CMP #16
        BCC fo4
        SBC #16
        INC row
        TAX
        LDA rowp
        CLC
        ADC #20
        STA rowp
        BCC fo3
        INC rowp+1
fo3:    LDA row
        CMP nrows
        BNE fo5
        LDA #0
        STA row
        LDA map
        STA rowp
        LDA map+1
        STA rowp+1
        INC lap
        TXA
        PHA
        LDX lap
        INX
        CPX laps
        BNE fo6
        LDX #MLAST
        JSR say
fo6:    PLA
        TAX
; if fuel
fo5:    LDA ended
        BNE fo8
        LDA tank                ; a row costs one
        BEQ fo8
        DEC tank
        LDY #MDRY
        LDA tank
        BEQ fo7
        CMP low                 ; a quarter is left
        BNE fo8
        LDY #MLOW
fo7:    TXA
        PHA
        TYA
        TAX
        JSR say
        LDA #1
        JSR sfx
        PLA
        TAX
fo8:    TXA
; else
fo5:    TXA
; endif
fo4:    STA sub
        RTS

; X: by how much. Not below 0
slower: STX tmp
        LDA spl
        SEC
        SBC tmp
        STA spl
        LDA sph
        SBC #0
        STA sph
        BCS sl9
        LDA #0
        STA spl
        STA sph
sl9:    RTS

toline: LDY row
        LDA (lnp),Y
        STA px
        LDA #0
        STA pxf
        STA vxl
        STA vxh
        STA spl
        STA sph
        RTS

; behind the finish: slowly on, back to the line
rollon: LDA #0
        STA spin
        STA boost
        STA crash
        LDA sph
        CMP #2
        BCC ro1
        LDX #8
        JSR slower
ro1:    LDY row
        LDA (lnp),Y
        CMP px
        BEQ ro3
        BCS ro2
        DEC px
        DEC px
ro2:    INC px
ro3:    JMP forward

; ---------------------------------------------------------------- the rivals, one step
rivals: LDX #0
ri0:    JSR rival
        INX
        CPX nriv
        BNE ri0
        RTS

rival:  LDA ended
        BNE rv1
        LDA rlap,X              ; behind the finish they stop
        CMP laps
        BNE rv1
        LDA rrow,X
        CMP #NREST
        BCC rv1
        RTS
rv1:    LDA rwait,X
        BEQ rv2
        DEC rwait,X
        JMP rv5
rv2:    LDA rfrac,X
        CLC
        ADC rspl,X
        STA rfrac,X
        LDA rsph,X
        ADC #0
        STA tmp
        CLC
        ADC rdl,X
        STA rdl,X
        BCC rv3
        INC rdh,X
rv3:    LDA rsub,X
        CLC
        ADC tmp
        CMP #16
        BCC rv4
        SBC #16
        INC rrow,X
        TAY
        LDA rrow,X
        CMP nrows
        BNE rv6
        LDA #0
        STA rrow,X
        INC rlap,X
rv6:    TYA
rv4:    STA rsub,X
rv5:    LDY rrow,X              ; to its place beside the line
        LDA (lnp),Y
        CLC
        ADC rlane,X
        SEC
        SBC rx,X
        BEQ rv9
        BCC rv7
        LDY #1
        CMP #5
        BCC rv8
        INY
        BNE rv8
rv7:    LDY #255
        CMP #252
        BCS rv8
        DEY
rv8:    TYA
        CLC
        ADC rx,X
        STA rx,X
rv9:    LDA crash               ; does it touch the player?
        ORA safe
        ORA ended
        BNE rv99
        LDA rdl,X
        SEC
        SBC distl
        STA rel
        LDA rdh,X
        SBC disth
        STA relh
        BEQ rv10
        CMP #255
        BNE rv99
        LDA rel
        CMP #237
        BCC rv99
        BCS rv11
rv10:   LDA rel
        CMP #20
        BCS rv99
rv11:   LDY #0                  ; 1: the player is left of it
        LDA px
        SEC
        SBC rx,X
        BCS rv12
        EOR #$FF
        ADC #1
        INY
rv12:   CMP #8
        BCS rv99
        LDA #0
        JSR sfx
        LDA relh
        BNE rv15
        LDA rsph,X              ; it is in front: that costs speed
        SEC
        SBC #1
        STA tmp
        LDA rspl,X
        CMP spl
        LDA tmp
        SBC sph
        BCS rv13
        LDA rspl,X
        STA spl
        LDA tmp
        STA sph
rv13:   LDA knockl,Y
        STA vxl
        LDA knockh,Y
        STA vxh
rv99:   RTS
rv15:   LDA #NWAIT               ; it is behind: it waits and goes to the other side
        STA rwait,X
        LDA aside,Y
        STA rlane,X
        RTS
knockl: .byte <NKNOCK,<NKNOCKM
knockh: .byte >NKNOCK,>NKNOCKM
aside:  .byte 248,8

; if shots
; ---------------------------------------------------------------- the shot, one step
shoot:  LDA trig
        EOR #$FF
        AND joy
        AND #16
        TAY                     ; the button goes down now
        LDA joy
        AND #16
        STA trig
        LDA shoty
        BNE sht2
        TYA
        BEQ sht9
        LDA crash
        ORA spin
        BNE sht9
        LDA ammo
        BEQ sht9
        DEC ammo
        LDA px
        STA shotx
        LDA #14
        STA shoty
        LDA #7
        JMP sfx
sht2:    CLC
        ADC #NFLY
        CMP #154
        BCC sht3
        LDA #0                  ; out of sight
sht3:    STA shoty
        BEQ sht9
        LDX #0
sht4:    LDA rdl,X
        SEC
        SBC distl
        STA rel
        LDA rdh,X
        SBC disth
        BNE sht6
        LDA rel                 ; a car is as long as 20 dots
        SEC
        SBC shoty
        CLC
        ADC #14
        CMP #28
        BCS sht6
        LDA rx,X                ; and 9 pairs of dots wide
        SEC
        SBC shotx
        CLC
        ADC #8
        CMP #17
        BCS sht6
        LDA #NHIT
        STA rwait,X
        LDA #0
        STA shoty
        LDA #3
        JMP sfx
sht6:    INX
        CPX nriv
        BNE sht4
sht9:    RTS

; endif
; ---------------------------------------------------------------- what the sprites show
; 0: smoke, water or fire, 1: the player, 2 to 7: the rivals
setsprites:
        LDA #0
        STA shon
        LDA px
        LDX #1
        JSR across
        LDA pxf                 ; half of a pair of dots
        ASL A
        LDA shx+1
        ADC #0
        STA shx+1
        BCC ss0
        INC shhi+1
ss0:    LDA #188
        STA shy+1
; if two
        LDX who
        LDA plcol,X
; else
        LDA #PCOL
; endif
        STA shc+1
        LDX #0
        LDA spin
        ORA crash
        BEQ ss1
        LSR A
        LSR A
        AND #7
        TAX
        LDA turns,X
        BNE ss3
ss1:    LDA #SPCAR
        LDY vxh
        BMI ss2
        BNE ss4
        LDY vxl
        CPY #$60
        BCC ss3
ss4:    LDA #SPTILT
        BNE ss3
ss2:    CPY #255
        BNE ss5
        LDY vxl
        CPY #$A0
        BCS ss3
ss5:    LDA #SPTILTL
ss3:    STA shp+1
        LDX #1
        LDA safe                ; it blinks as long as nothing can happen to it
        AND #4
        BEQ ss6
        DEX
ss6:    STX shon+1
        LDA crash
        BEQ ss8
        LDY #SPSPLASH
        LDX splash
        BNE ss7
        LDY #SPSMOKE
        AND #8
        BEQ ss7
        INY
ss7:    STY shp
        LDA #15
        LDY splash
        BEQ ss71
        LDA shade
ss71:   LDY #188
        BNE ss9
ss8:
; if shots
        LDA shoty               ; a shot is more important than the flame of a boost
        BEQ ss8b
        LDA #188
        SEC
        SBC shoty
        STA shy
        LDA #SPSHOT
        STA shp
        LDA #7
        STA shc
        LDA #1
        STA shon
        LDA shotx
        LDX #0
        JSR across
        JMP ss10
ss8b:
; endif
        LDA boost
        BEQ ss10
        AND #2
        BEQ ss10
        LDA #SPFLAME
        STA shp
        LDA #7
        LDY #208
ss9:    STA shc
        STY shy
        LDA shx+1
        STA shx
        LDA shhi+1
        STA shhi
        LDA #1
        STA shon
ss10:   LDX #0
ss11:   LDA #0
        STA shon+2,X
        CPX nriv
        BCS ss15
        LDA rdl,X
        SEC
        SBC distl
        STA rel
        LDA rdh,X
        SBC disth
        BEQ ss12
        CMP #255
        BNE ss15
        LDA rel
        CMP #220
        BCC ss15
        BCS ss13
ss12:   LDA rel
        CMP #154
        BCS ss15
ss13:   LDA #188
        SEC
        SBC rel
        STA shy+2,X
        LDA rvcol,X
        STA shc+2,X
        LDA rvpic,X
        STA shp+2,X
; if shots
        LDA rwait,X             ; hit: it turns on the spot
        CMP #NWAIT+1
        BCC ss14
        LSR A
        LSR A
        AND #7
        TAY
        LDA turns,Y
        STA shp+2,X
ss14:
; endif
        INC shon+2,X
        TXA
        TAY
        LDA rx,X
        INX
        INX
        JSR across
        TYA
        TAX
ss15:   INX
        CPX #6
        BNE ss11
        RTS

; A: place across, X: sprite
across: ASL A
        STA shx,X
        LDA #0
        ROL A
        STA shhi,X
        LDA shx,X
        CLC
        ADC #12
        STA shx,X
        BCC ac9
        INC shhi,X
ac9:    RTS

mark1:  .byte $52,$50,$47,$53,1

; ---------------------------------------------------------------- sound
; include sound

; ---------------------------------------------------------------- the high score on disk
; include disk

; ---------------------------------------------------------------- GENERATED
