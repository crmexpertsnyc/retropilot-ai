; RetroPilot engine: maze seen from inside, version 1.6.0. Copyright (c) the RetroPilot authors, MIT license.
; A maze of 16 by 16 cells on the Commodore 64: walk, shoot, find keys, open doors, reach the way out.
; One picture takes two to four pictures of the television. "tick" keeps the time, the music and the button in between.
; The part below "GENERATED" (settings, mazes, art, tables, music, texts) is written for each game from its design.
; Written for the assembler in app/library/asm6502.py; 64tass makes the same bytes from it.

; ---------------------------------------------------------------- memory
screen  = $4000         ; two screens in turn; texts use the first
screen2 = $4400
chars   = $4000         ; the program ends before this
; if two
other   = $03A0
twop    = $9E           ; two players
who     = $9F           ; whose turn it is: 0 or 1
; endif
tele    = $0340         ; what the game tells a tester (see README.md)
shx     = $0368         ; the sprites of the next picture
shy     = $0370
shhi    = $0378
shp     = $0380
shc     = $0388
shon    = $0390
shex    = $0398         ; twice as large
cmap    = $C000         ; the maze: 0 free, 1 to 4 walls, 5 to 7 doors, 8 the way out,
                        ; 9 to 12 hidden doors that look like the walls 1 to 4
occ     = $C100         ; cells an enemy stands in or walks to
okind   = $C200         ; enemies and things: what it is, 1 to 3 enemies
ost     = $C220         ; 0 gone, 1 waits, 2 is after you, 3 aims, 4 falls
oxl     = $C240         ; where, in 1/256 cells
oxh     = $C260
oyl     = $C280
oyh     = $C2A0
ohp     = $C2C0         ; hits it still takes
otim    = $C2E0
ocell   = $C300         ; its cell, or the one it walks to
omv     = $C320         ; it is on the way
opr     = $C340         ; how far, in 1/256
odr     = $C360
oseen   = $C380         ; not 0: in sight, and not behind a wall
ofl     = $C3A0         ; it was hit just now
cold    = $C400         ; how far the wall is in each column
oldc    = $C428         ; the color of each column: on the screen ...
newc    = $C450         ; ... and in the next picture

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
lives   = $1A
region  = $1B           ; the television is in the lower part of its picture
ela     = $1C           ; steps of time since the last picture
el      = $1D           ; ... that this picture works off
fireacc = $1E           ; the button was pressed in between
pics    = $1F           ; pictures drawn, for a tester
mx      = $20           ; the player: cell and 1/256
my      = $21
fx      = $22
fy      = $23
hdl     = $24           ; where the player looks, 512 steps
hdh     = $25
turn    = $26           ; how fast it turns
health  = $27
ammo    = $28
keys    = $29           ; 1 red, 2 blue
cool    = $2A           ; until the next shot
hurt    = $2B
msgt    = $2C           ; how long a message stays
aimed   = $2D           ; the enemy in the crosshair, 255 none
out     = $2E           ; 1: the way out was reached
kills   = $2F
done    = $30           ; levels finished in this game
regen   = $31
pcell   = $32
nobj    = $33
runold  = $34
mstep   = $35
mtick   = $36
mlen    = $37
song    = $38
sfxt    = $39
sfxid   = $3A
sfxf    = $3B
pw      = $3C
cyc     = $3D
rnd     = $3E
worst   = $3F           ; most steps of time for one picture
buf     = $40           ; the screen that is drawn on now
sxl     = $41           ; the ray, see render
sxh     = $42
syl     = $43
syh     = $44
dxl     = $45
dxh     = $46
dyl     = $47
dyh     = $48
bank    = $49
col     = $4A
p1l     = $4C
p1h     = $4E
p2l     = $50
p2h     = $52
quad    = $54
wal     = $55
nx      = $56
nfx     = $57
jv      = $58
vx      = $5A
vy      = $5B
tst     = $5C
dirn    = $5D
steps   = $5E
obj     = $5F           ; the object at work
amt     = $60
lgx     = $61
lgy     = $62
sgn     = $63
rell    = $64
relh    = $65
dep     = $66           ; how far, as a logarithm
cx      = $67           ; the middle on the screen, in pairs of dots, 96 is the middle
size    = $68
mask    = $69           ; the thirds of a sprite that are not behind a wall
nslot   = $6A
sob     = $6B           ; the three nearest: object ...
sdep    = $6E           ; ... distance ...
scx     = $71
smk     = $74
src     = $78
dst     = $7A
pic     = $7C
hud     = $7D           ; the numbers have changed
gems    = $7E
slot    = $7F
score   = $80           ; 6 digits
hiscore = $86           ; 6 digits
num     = $8C           ; 3 digits
dcx     = $8F
dcy     = $90
acx     = $91
acy     = $92
startc  = $93
hd0     = $94           ; where the player looked at first
flash   = $95
lkills  = $96           ; in this level
begin   = $97
aimdep  = $9A
way     = $98
wh      = $99
chief   = $9C           ; the boss of this maze, 255: none, or it is beaten
heavy   = $9D           ; 1: every hit counts twice
fast    = $9B           ; not 0: a processor with a speed register, and it runs at full speed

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
        LDA $DD00               ; the VIC looks at $4000 to $7FFF
        AND #$FC
        ORA #2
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
        JSR quick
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
        LDA #77
        STA rnd
        LDA #FIRSTLEVEL
        STA begin
        LDA #>sq1l
        STA p1l+1
        LDA #>sq1h
        STA p1h+1
        LDA #>sq2l
        STA p2l+1
        LDA #>sq2h
        STA p2h+1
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
        LDA #1                  ; that is below: on NTSC the work may last beyond the end of the picture
        STA region
        LDA state
        CMP #SPLAY
        BNE main1
        JSR flip
main1:  LDA ela
        CMP #7                  ; after a pause or a saved score, no jump
        BCC main2
        LDA #6
main2:  STA el
        CMP worst
        BCC main3
        LDX state
        CPX #SPLAY
        BNE main3
        STA worst
main3:  LDA #0
        STA ela
        JSR readjoy
        JSR runstate
        JSR telemetry
; the time goes on when the television begins a picture: wait for that here if it is about to
last:   JSR poll
        LDA region
        BEQ main
        LDA $D012
        CMP #FRAMELINE
        BCS last
        LDA $D011
        BMI last
        JSR poll                ; it may have begun just after the last look
        JMP main

nothing:
        RTI

waitframe:
wf1:    LDA $D012
        CMP #FRAMELINE
        BNE wf1
        RTS

; call this often: it sees when a new picture of the television has begun
poll:   LDA $D012
        BMI po1
        LDA $D011
        BMI po1
        LDA region
        BEQ po2
        LDA #0
        STA region
        JMP tick
po1:    LDA #1
        STA region
po2:    RTS

tick:   JSR music
        JSR sfxrun
        INC frame
        BNE ti1
        INC frameh
ti1:    LDA JOYPORT
        EOR #$FF
        AND #$10
        ORA fireacc
        STA fireacc
        LDA pal                 ; NTSC has 60 pictures a second: leave out every sixth step
        BNE ti2
        DEC skip
        BNE ti2
        LDA #6
        STA skip
        RTS
ti2:    INC ela
        RTS

runstate:
        LDX state
        LDA stlo,X
        STA tptr
        LDA sthi,X
        STA tptr+1
        JMP (tptr)
stlo:   .byte <dotitle,<doready,<doplay,<doclear,<doend,<doend,<dopause
sthi:   .byte >dotitle,>doready,>doplay,>doclear,>doend,>doend,>dopause

; include input

telemetry:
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
te1:    LDA score,X
        STA tele+10,X
        DEX
        BPL te1
        LDA pal
        STA tele+16
        LDA kills
        STA tele+17
        LDA done
        STA tele+18
        LDA worst
        STA tele+19
        LDA joy
        STA tele+20
        LDA hdh                 ; how far it has turned: more is to the right
        LSR A
        LDA hdl
        ROR A
        SEC
        SBC hd0
        CLC
        ADC #128
        STA tele+21
        LDA health
        STA tele+22
        LDA ammo
        STA tele+23
        RTS

; ---------------------------------------------------------------- screen
; X: row. Sets ptr and cptr
setrow: LDA scrlo,X
        STA ptr
        STA cptr
        LDA scrhi,X
        STA ptr+1
        CLC
        ADC #$98                ; $4000 to $D800
        STA cptr+1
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

; the screen for texts
clear:  LDA #$04                ; characters at $5000, one color each
        STA $D018
        LDA #$08
        STA $D016
        LDA #0
        STA $D015
        STA $D020
        STA $D021
; both screens empty
wipe:   LDX #0
wi1:    LDA #32
        STA screen,X
        STA screen+$100,X
        STA screen+$200,X
        STA screen+$2E8,X
        STA screen2,X
        STA screen2+$100,X
        STA screen2+$200,X
        STA screen2+$2E8,X
        LDA #1
        STA $D800,X
        STA $D900,X
        STA $DA00,X
        STA $DAE8,X
        INX
        BNE wi1
nosprites:
        LDX #7
        LDA #0
ns1:    STA shon,X
        DEX
        BPL ns1
        RTS

; the text screen again on the second one, so that both show the same
twice:  LDX #0
tw1:    LDA screen,X
        STA screen2,X
        LDA screen+$100,X
        STA screen2+$100,X
        LDA screen+$200,X
        STA screen2+$200,X
        LDA screen+$2E8,X
        STA screen2+$2E8,X
        INX
        BNE tw1
        RTS

; A: a number up to 255. Gives three digits in num
digits: LDX #0
        STX num
        STX num+1
dg1:    CMP #100
        BCC dg2
        SBC #100
        INC num
        BNE dg1
dg2:    CMP #10
        BCC dg3
        SBC #10
        INC num+1
        BNE dg2
dg3:    STA num+2
        RTS

; ---------------------------------------------------------------- the numbers below the picture
showhud:
        LDA hud
        BNE sw1
        RTS
sw1:    LDA #0
        STA hud
        LDA health
        JSR digits
        LDY #2
        JSR put3
        LDA ammo
        JSR digits
        LDY #10
        JSR put3
        LDA lives
        ORA #48
        STA screen+HUDROW+26
        STA screen2+HUDROW+26
        LDX #5
sw2:    LDA score,X
        ORA #48
        STA screen+HUDROW+32,X
        STA screen2+HUDROW+32,X
        DEX
        BPL sw2
        LDX #3                  ; the keys: their words stand there, only the color changes
sw3:    LDA keys
        AND #2
        BEQ sw4
        LDA #14
        BNE sw5
sw4:    LDA #0
sw5:    STA $D800+HUDROW+20,X
        DEX
        BPL sw3
        LDX #2
sw6:    LDA keys
        AND #1
        BEQ sw7
        LDA #10
sw7:    AND #7                  ; one color: a number below 8
        STA $D800+HUDROW+16,X
        DEX
        BPL sw6
        LDX #3
sw8:    LDA $D800+HUDROW+20,X
        AND #7
        STA $D800+HUDROW+20,X
        DEX
        BPL sw8
        LDA health              ; the number turns red when there is little left
        CMP #30
        LDA #5
        BCS sw9
        LDA #2
sw9:    STA $D800+HUDROW+2
        STA $D800+HUDROW+3
        STA $D800+HUDROW+4
        RTS
put3:   LDX #0
pu1:    LDA num,X
        ORA #48
        STA screen+HUDROW,Y
        STA screen2+HUDROW,Y
        INY
        INX
        CPX #3
        BNE pu1
        RTS

; X: a text for the line above the picture, on both screens
message:
        TXA
        PHA
        JSR nomessage
        PLA
        TAX
        JSR print
        LDX #39
me1:    LDA screen,X
        STA screen2,X
        DEX
        BPL me1
        LDA #110
        STA msgt
        RTS
nomessage:
        LDX #39
        LDA #32
nm1:    STA screen,X
        STA screen2,X
        DEX
        BPL nm1
        RTS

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
        LDA fast
        BEQ tt4
        LDX #TFAST
        JSR print
tt4:
; if two
        JSR howmany
; endif
        LDX #0
        JMP setsong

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
dt4:
; if two
        JSR choose
; endif
        JSR newfire
        BNE newgame
        RTS

; ---------------------------------------------------------------- the way of a game
newgame:
        LDA frame
        ORA #1
        EOR rnd
        STA rnd
        LDX #5
        LDA #0
ng1:    STA score,X
        DEX
        BPL ng1
        STA done
        STA kills
        STA heavy
        LDA begin
        STA level
        LDA #NLIVES
        STA lives
        LDA #FIRSTAMMO
        STA ammo
        LDX #1
        JSR setsong
; if two
        JSR second
; endif
goready:
        LDA #SREADY
        STA state
        LDA #120
        STA timer
        JSR clear
        LDX #TREADY
        JSR print
; if two
        LDX #TTURN
        JSR whose
; endif
        LDX #TGOAL
        JSR print
        LDX level
        LDA lvname,X
        TAX
        JSR print
        LDX level
        LDA lvtens,X
        STA screen+NUMAT
        LDA lvones,X
        STA screen+NUMAT+1
        LDX level
        LDA lvhint,X
        TAX
        JMP print

doready:
        LDA timer
        BEQ dr1
        DEC timer
        CMP #100
        BCS dr2
        JSR newfire
        BNE dr1
dr2:    RTS
dr1:    JMP begins

; sets up the level and goes in
begins: LDX level
        LDA lvdatlo,X
        STA tptr
        LDA lvdathi,X
        STA tptr+1
        LDY #0
be1:    LDA (tptr),Y
        STA cmap,Y
        LDA #0
        STA occ,Y
        INY
        BNE be1
        LDX #31
be2:    STA ost,X
        STA omv,X
        STA oseen,X
        STA ofl,X
        STA otim,X
        STA opr,X
        DEX
        BPL be2
        INC tptr+1              ; behind the maze: how many things, then kind and cell of each
        LDA (tptr),Y
        STA nobj
        INY
        LDA #255
        STA chief
        LDX #0
be3:    CPX nobj
        BEQ be5
        LDA (tptr),Y
        CMP #9                  ; the boss is a warden that takes more
        BNE be10
        STX chief
        LDA #3
        BNE be8
be10:   BCC be8
        LDA #9                  ; the heavy blaster
be8:    STA okind,X
        INY
        LDA (tptr),Y
        STA ocell,X
        INY
        STY tmp
        TAY
        AND #15
        STA oxh,X
        TYA
        LSR A
        LSR A
        LSR A
        LSR A
        STA oyh,X
        LDA #128
        STA oxl,X
        STA oyl,X
        LDA #1
        STA ost,X
        LDA okind,X
        CMP #4
        BCS be4
        STY tmp2
        TAY
        LDA ehits,Y
        CPX chief
        BNE be9
        LDA #BOSSHITS
be9:    STA ohp,X
        LDY tmp2
        LDA #1
        STA occ,Y
be4:    LDY tmp
        INX
        BNE be3
be5:    LDX level
        LDA lvstart,X
        STA pcell
        AND #15
        STA mx
        LDA lvstart,X
        LSR A
        LSR A
        LSR A
        LSR A
        STA my
        LDA lvhead,X
        STA hd0
        ASL A
        STA hdl
        LDA #0
        ROL A
        STA hdh
        LDA #128
        STA fx
        STA fy
        LDA #100
        STA health
        LDA ammo
        CMP #LEASTAMMO
        BCS be6
        LDA #LEASTAMMO
        STA ammo
be6:    LDA #0
        STA keys
        STA hurt
        STA out
        STA turn
        STA gems
        STA lkills
        STA fireacc
        STA nslot
        STA ela
        LDA #20                 ; the button that began the level is not a shot
        STA cool
        LDA #255
        STA aimed
        LDA #SPLAY
        STA state
        JSR wipe
        LDX #THUD
be7:    JSR printall
        INX
        CPX #THUD+NHUD
        BNE be7
        LDX level
        LDA lvname2,X
        TAX
        JSR print
; if two
        LDX #TTAG
        JSR whose
; endif
        JSR twice
        LDX #TGO
        JSR message
; the colors of this level, and an empty picture on both screens
showview:
        LDX level
        LDA lvceil,X
        STA $D021
        LDA lvfloor,X
        STA $D022
        LDA lvshade,X
        STA $D023
        LDX #39
sv1:    LDA #255
        STA oldc,X
        LDA #8
        STA newc,X
        DEX
        BPL sv1
        LDA #64                 ; the ceiling
        JSR fill
        JSR nosprites
        LDA #$18
        STA $D016
        LDA #1
        STA hud
        STA buf
        LDA #$02
        STA $D018
        LDA #0
        STA $D015
        RTS

; A: a character for the whole view
fill:   LDX #0
fl1:    STA screen+40,X
        STA screen+240,X
        STA screen+440,X
        STA screen+560,X
        STA screen2+40,X
        STA screen2+240,X
        STA screen2+440,X
        STA screen2+560,X
        INX
        CPX #200
        BNE fl1
        RTS

; ---------------------------------------------------------------- a picture that is ready is shown
flip:   LDA buf
        BEQ fp1
        LDA #$02                ; the first screen is drawn on next
        BNE fp2
fp1:    LDA #$12
fp2:    EOR #$10
        STA $D018
        LDA buf
        EOR #1
        STA buf
        LDX #7
        LDY #14
fp3:    LDA shx,X
        STA $D000,Y
        LDA shy,X
        STA $D001,Y
        LDA shhi,X
        LSR A
        ROL msb
        LDA shp,X
        STA screen+$3F8,X
        STA screen2+$3F8,X
        LDA shc,X
        STA $D027,X
        DEY
        DEY
        DEX
        BPL fp3
        LDA msb
        STA $D010
        LDX #7
fp4:    LDA shon,X
        LSR A
        ROL msb
        DEX
        BPL fp4
        LDA msb
        STA $D015
        LDX #7
fp5:    LDA shex,X
        LSR A
        ROL msb
        DEX
        BPL fp5
        LDA msb
        STA $D01D
        STA $D017
        LDA hurt
        BEQ fp6
        LDA #2
fp6:    STA $D020
        LDX #39                 ; columns that have another color now
fp7:    LDA newc,X
        CMP oldc,X
        BEQ fp8
        STA oldc,X
        STA $D828,X
        STA $D850,X
        STA $D878,X
        STA $D8A0,X
        STA $D8C8,X
        STA $D8F0,X
        STA $D918,X
        STA $D940,X
        STA $D968,X
        STA $D990,X
        STA $D9B8,X
        STA $D9E0,X
        STA $DA08,X
        STA $DA30,X
        STA $DA58,X
        STA $DA80,X
        STA $DAA8,X
        STA $DAD0,X
fp8:    DEX
        BPL fp7
        RTS

; ---------------------------------------------------------------- playing
doplay: JSR newstop
        BEQ dy1
        JMP gopause
dy1:    INC pics
        LDA cool                ; clocks
        JSR less
        STA cool
        LDA hurt
        JSR less
        STA hurt
        LDA flash
        JSR less
        STA flash
        LDA msgt
        BEQ dy2
        JSR less
        STA msgt
        BNE dy2
        JSR nomessage
dy2:    LDA ammo                ; the last shots come back by themselves
        CMP #LOWAMMO
        BCS dy3
        LDA regen
        CLC
        ADC el
        STA regen
        CMP #100
        BCC dy3
        LDA #0
        STA regen
        INC ammo
        INC hud
dy3:    JSR walk
        LDA out
        BEQ dy4
        JMP goclear
dy4:    JSR collect
        JSR shoot
        JSR enemies
        LDA health
        BNE dy5
        JMP golost
dy5:    JSR poll
        JSR render
        JSR objects
        JSR weapon
        JMP showhud

; A less the time of this picture, not below 0
less:   SEC
        SBC el
        BCS le1
        LDA #0
le1:    RTS

; a level lost, or the game
golost: LDA #7
        JSR sfx
        DEC lives
        BEQ gl1
        LDA #0
        STA heavy
        LDA #FIRSTAMMO
        STA ammo
; if two
        JMP nextturn
; else
        JMP goready
; endif
gl1:    LDA #SOVER
        STA state
        JSR clear
        LDX #TOVER
        JSR print
        JMP goend

gopause:
        LDA #SPAUSE
        STA state
        LDA #0
        STA $D015
        STA $D020
        STA $D021
        LDX #TPAUSE
        JSR message
        LDA #32
        JSR fill
        LDX #0                  ; the maze from above
        STX tmp3
gp1:    LDA #<screen+40+12
        STA ptr
        STA cptr
        LDA #>screen            ; row 1 is on the same page
        STA ptr+1
        LDY tmp3                ; 40 for each row
        BEQ gp3
gp2:    LDA ptr
        CLC
        ADC #40
        STA ptr
        STA cptr
        BCC gp9
        INC ptr+1
gp9:    DEY
        BNE gp2
gp3:    LDA ptr+1
        CLC
        ADC #$98
        STA cptr+1
        LDY #0
gp4:    LDA cmap,X
        STY tmp
        TAY
        LDA mapcol,Y
        STA tmp2
        LDA mapchr,Y
        CPX pcell
        BNE gp5
        LDA #1
        STA tmp2
        LDA #42                 ; you
gp5:    LDY tmp
        STA (ptr),Y
        LDA tmp2
        STA (cptr),Y
        INX
        INY
        CPY #16
        BNE gp4
        INC tmp3
        LDA tmp3
        CMP #16
        BNE gp1
        LDA #$02                ; the first screen, which has the map
        STA $D018
        RTS

dopause:
        JSR newstop
        BNE dz1
        JSR newfire
        BNE dz1
        LDA joy
        AND #2
        BEQ dz2
        JMP gotitle
dz2:    RTS
dz1:    LDA #SPLAY
        STA state
        LDA #0
        STA fireacc
        STA ela
        LDA #15
        STA cool
        LDX #39
        LDA #1
dz3:    STA $D800,X
        DEX
        BPL dz3
        JSR nomessage
        JMP showview

goclear:
        LDA #10
        JSR sfx
        LDA #SCLEAR
        STA state
        INC done
        JSR clear
        LDX #2                  ; 1,000 points, and 10 for each point of health
        LDA #1
        JSR points
        LDA health
        JSR digits
        LDX #4
        LDA num+2
        JSR points
        LDX #3
        LDA num+1
        JSR points
        LDX #2
        LDA num
        JSR points
        LDX #TCLEAR
gc1:    JSR printall
        INX
        CPX #TCLEAR+NCLEAR
        BNE gc1
        LDA lkills
        JSR digits
        LDX #1
gc2:    LDA num+1,X
        ORA #48
        STA screen+CLEARAT,X
        DEX
        BPL gc2
        LDA gems
        JSR digits
        LDX #1
gc3:    LDA num+1,X
        ORA #48
        STA screen+CLEARAT+80,X
        DEX
        BPL gc3
        LDX #5
gc4:    LDA score,X
        ORA #48
        STA screen+CLEARAT+160,X
        DEX
        BPL gc4
        LDA #250
        STA timer
        RTS

doclear:
        DEC timer
        BEQ cl1
        LDA timer
        CMP #200
        BCS cl2
        JSR newfire
        BNE cl1
cl2:    RTS
cl1:    INC level
        LDA level
        CMP #NLEVELS
        BEQ gowin
; if two
        JMP nextturn
; else
        JMP goready
; endif

gowin:  DEC level
        LDA #SWIN
        STA state
        JSR clear
        LDX #TWIN
gw1:    JSR printall
        INX
        CPX #TWIN+NWIN
        BNE gw1
goend:  LDX #0
        JSR setsong
        LDA #250
        STA timer
        LDX #TSCORE
        JSR print
        LDX #5
ge0:    LDA score,X
        ORA #48
        STA screen+540,X
        DEX
        BPL ge0
; if two
        JSR bothends
; endif
        LDX #0                  ; a new high score?
ge1:    LDA score,X
        CMP hiscore,X
        BCC ge3
        BNE ge2
        INX
        CPX #6
        BNE ge1
ge3:    RTS
ge2:    LDX #5
ge4:    LDA score,X
        STA hiscore,X
        DEX
        BPL ge4
        LDX #THIGH
        JSR print
        JSR slow
        JSR hssave
; A C64 Ultimate whose menu lets programs choose the speed has it in $D031: 0 to 15 in the low half, 15 the fastest.
; Every other C64 reads $FF there, and nothing changes. The time of the game comes from the television, so only
; the picture gets smoother. The upper half belongs to the owner's settings and stays.
quick:  LDA $D031
        CMP #$FF
        BEQ qu1
        ORA #$0F
        STA $D031
        LDA $D031               ; only if it can be read again
        CMP #$FF
        BEQ qu2                 ; 15 and everything else set as well: that is the register too
        AND #$0F
        CMP #$0F
        BNE qu1
qu2:    LDA #1
        STA fast
qu1:    RTS
; the cable to the drive needs the usual speed
slow:   LDA fast
        BEQ qu1
        LDA $D031
        AND #$F0
        STA $D031
        RTS

doend:  LDA timer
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
        AND #1
        BNE ov3
; if two
ov4:    JMP afterend
; else
ov4:    LDA #0
        STA begin
        JMP gotitle
; endif
ov3:    RTS

; X: a digit of the score, 0 to 5, A: how much it grows, up to 9
points: CLC
        ADC score,X
        CMP #10
        BCC pt1
        SBC #10
        STA score,X
        LDA #1
        DEX
        BPL points
        RTS
pt1:    STA score,X
        INC hud
        RTS

; ---------------------------------------------------------------- the player
walk:   LDA el
        STA steps
        LDA joy                 ; it turns slowly at first, to aim
        AND #12
        BNE wk1
        STA turn
        BEQ wk3
wk1:    LDA turn
        CMP #4
        BEQ wk2
        LDA el                  ; with 50 pictures a second, only at every second one
        CMP #2
        BCS wk4
        LDA frame
        LSR A
        BCS wk2
wk4:    INC turn
wk2:    LDA joy
wk3:    LDA steps
        BEQ wk9
        JSR move
        DEC steps
        LDA out
        BEQ wk3
wk9:    LDA my
        ASL A
        ASL A
        ASL A
        ASL A
        ORA mx
        STA pcell
        RTS

move:   LDA joy
; if side
        AND #2                  ; down with left or right: a step to that side
        BEQ mv0
        LDA joy
        AND #12
        BEQ mv0
        LDA hdh
        LSR A
        LDA hdl
        ROR A
        TAX
        LDA #0                  ; when it turns again, slowly at first
        STA turn
        LDA joy
        AND #8
        BEQ ms1
        TXA
        CLC
        ADC #64
        JMP ms2
ms1:    TXA
        SEC
        SBC #64
ms2:    TAX
        JMP mv4
mv0:    LDA joy
; endif
        AND #4
        BEQ mv1
        LDA hdl
        SEC
        SBC turn
        STA hdl
        LDA hdh
        SBC #0
        AND #1
        STA hdh
mv1:    LDA joy
        AND #8
        BEQ mv2
        LDA hdl
        CLC
        ADC turn
        STA hdl
        LDA hdh
        ADC #0
        AND #1
        STA hdh
mv2:    LDA hdh                 ; the way it looks in 256 steps
        LSR A
        LDA hdl
        ROR A
        TAX
        LDA joy
        AND #1
        BNE mv4
        LDA joy
        AND #2
        BNE mv3
        RTS
mv3:    TXA                     ; back: the other way
        EOR #$80
        TAX
mv4:    LDA cosw,X
        STA vx
        TXA
        SEC
        SBC #64
        TAX
        LDA cosw,X              ; the sine
        STA vy
        LDA mx
        STA nx
        LDA fx
        STA nfx
        LDA vx
        JSR addw
        LDA my                  ; may the player go there?
        STA tmp
        LDA tst
        STA tmp2
        JSR free
        BNE mv5
        LDA nx
        STA mx
        LDA nfx
        STA fx
        JMP mv7
mv5:    JSR touch
mv7:    LDA my
        STA nx
        LDA fy
        STA nfx
        LDA vy
        JSR addw
        LDA tst
        STA tmp
        LDA mx
        STA tmp2
        JSR free
        BNE mv6
        LDA nx
        STA my
        LDA nfx
        STA fy
        RTS
mv6:    JMP touch

addw:   STA dirn
        CMP #$80
        BCS ad1
        CLC
        ADC nfx
        STA nfx
        BCC ahead
        INC nx
        JMP ahead
ad1:    CLC
        ADC nfx
        STA nfx
        BCS ahead
        DEC nx
; the cell to test: a third of a cell further on in the same direction
ahead:  LDA nx
        STA tst
        LDA dirn
        BMI ah1
        LDA nfx
        CMP #176
        BCC ah2
        INC tst
ah2:    RTS
ah1:    LDA nfx
        CMP #80
        BCS ah2
        DEC tst
        RTS
free:   LDA tmp
        ASL A
        ASL A
        ASL A
        ASL A
        ORA tmp2
        TAX
        LDA cmap,X
        BNE taken
        LDA occ,X               ; where a machine stands it is like a wall
taken:  RTS

; X: the cell the player walks against, A: what is there
touch:  CMP #5
        BCC tc9
        BEQ tc3
        CMP #8
        BEQ tc4
        BCS tc6
        CMP #7
        BEQ tc2
        LDA keys
        AND #1
        BNE tc3
        LDX #TRED
        BNE tc5
tc2:    LDA keys
        AND #2
        BNE tc3
        LDX #TBLUE
tc5:    LDA msgt                ; not again and again
        CMP #60
        BCS tc9
        LDA #2
        JSR sfx
        JMP message
tc3:    LDA #0                  ; the door is open from now on
        STA cmap,X
        LDA #8
        JMP sfx
tc4:    LDX #TSHUT
        LDA chief
        BPL tc5
        LDA #1
        STA out
tc9:    RTS
tc6:    LDA #0                  ; it only looked like a wall
        STA cmap,X
        LDX #3                  ; 500
        LDA #5
        JSR points
        LDA #1
        STA hud
        LDA #5
        JSR sfx
        LDX #THIDDEN
        JMP message

; what lies in the cell of the player
collect:
        LDX nobj
co1:    DEX
        BPL co2
        RTS
co2:    LDA ost,X
        BEQ co1
        LDA ocell,X
        CMP pcell
        BNE co1
        LDA okind,X
        CMP #4
        BCC co1
        BEQ cogem
        CMP #5
        BEQ comed
        CMP #6
        BEQ coamm
        CMP #9
        BEQ coheavy
        SEC
        SBC #6                  ; keys, 7 and 8: bits 1 and 2
        ORA keys
        STA keys
        LDA #0
        STA ost,X
        LDA okind,X
        CMP #7
        BNE co3
        LDX #TGOTRED
        BNE co4
co3:    LDX #TGOTBLUE
co4:    LDA #5
        JSR sfx
        LDA #1
        STA hud
        JMP message
cogem:  LDA #0
        STA ost,X
        INC gems
        LDX #4                  ; 250
        LDA #5
        JSR points
        LDX #3
        LDA #2
        JSR points
        JMP co6
comed:  LDA health
        CMP #100
        BEQ co1                 ; it stays until it is of use
        CLC
        ADC #25
        CMP #101
        BCC co5
        LDA #100
co5:    STA health
        LDA #0
        STA ost,X
        JMP co6
coamm:  LDA ammo
        CMP #90
        BCS co9
        ADC #10
        STA ammo
        LDA #0
        STA ost,X
co6:    LDA #1
        STA hud
        LDA #4
        JMP sfx
co9:    RTS
; the heavy blaster, and ten shots. It is kept until a life is lost
coheavy:
        LDA #1
        STA heavy
        STA hud
        LDA #0
        STA ost,X
        LDA ammo
        CLC
        ADC #10
        CMP #91
        BCC co7
        LDA #90
co7:    STA ammo
        LDA #5
        JSR sfx
        LDX #THEAVY
        JMP message

; ---------------------------------------------------------------- shooting
shoot:  LDA cool
        BNE shno
        LDA joy
        ORA fireacc
        AND #$10
        BEQ shno
        LDA #0
        STA fireacc
        LDA #SHOTTIME
        STA cool
        LDA ammo
        BNE sh1
        LDA #2
        JMP sfx
shno:   RTS
sh1:    DEC ammo
        INC hud
        LDA #6
        STA flash
        LDA #1
        JSR sfx
        LDX aimed
        BMI shno
        LDA ost,X
        BEQ shno
        CMP #4
        BEQ shno
        LDA #6
        STA ofl,X
        JSR harm
        LDA heavy
        BEQ sh5
        LDA ohp,X
        BEQ sh5
        JSR harm
sh5:    CPX chief
        BNE sh3
        LDA ohp,X
        BEQ sh2
        LDA #3                  ; nothing spoils its aim
        JMP sfx
sh3:    LDA ohp,X
        BEQ sh2
        LDA #2                  ; a hit spoils its aim
        STA ost,X
        LDA #25
        STA otim,X
        LDA #3
        JMP sfx
sh2:    LDA #4
        STA ost,X
        LDA #35
        STA otim,X
        LDA #0
        STA omv,X
        LDY ocell,X
        STA occ,Y
        INC kills
        INC lkills
        CPX chief
        BNE sh4
        LDA #255                ; the way out is free
        STA chief
        LDX #2                  ; 2,000
        LDA #2
        JSR points
        LDA #10
        JSR sfx
        LDX #TFREE
        JMP message
sh4:    LDA okind,X
        TAY
        LDA epoints,Y
        LDX #3
        JSR points
        LDA #9
        JMP sfx

; one hit. Keeps X
harm:   DEC ohp,X
        CPX chief
        BEQ bosshit
        RTS

; the boss was hit. With half of its strength gone it wakes all others. X: the boss, before and after
bosshit:
        JSR bar
        LDX aimed
        LDA ohp,X
        CMP #BOSSHITS/2
        BNE bh9
        LDX nobj
bh1:    DEX
        BMI bh3
        LDA okind,X
        CMP #4
        BCS bh1
        LDA ost,X
        CMP #1
        BNE bh1
        LDA #2
        STA ost,X
        BNE bh1
bh3:    LDX #TCALL
        JSR message
        LDX aimed
bh9:    RTS

; a star in the last line for each hit the boss still takes. X: the boss
bar:    LDA ohp,X
        STA tmp
        LDX #BOSSHITS-1
ba1:    LDY #32
        CPX tmp
        BCS ba2
        LDY #42
ba2:    TYA
        STA screen+BARAT,X
        STA screen2+BARAT,X
        LDA #7
        STA $D800+BARAT,X
        DEX
        BPL ba1
        RTS

; ---------------------------------------------------------------- the enemies
enemies:
        LDA rnd                 ; dice
        ASL A
        BCC en0
        EOR #$1D
en0:    STA rnd
        LDX nobj
en1:    DEX
        BPL en2
        RTS
en2:    LDA okind,X
        CMP #4
        BCS en1
        LDA ost,X
        BEQ en1
        LDA ofl,X
        JSR less
        STA ofl,X
        LDA otim,X
        JSR less
        STA otim,X
        STX obj
        JSR enemy
        LDX obj
        JMP en1

enemy:  LDY okind,X
        LDA ost,X
        CMP #2
        BEQ aw0
        CMP #3
        BNE eg1
        JMP aiming
eg1:    CMP #4
        BEQ fallen
        LDA oseen,X             ; it waits until it sees you, or you stand next to it
        BNE wakes
        JSR where
        LDA acx
        CLC
        ADC acy
        CMP #2
        BCS eg9
wakes:  LDA #2
        STA ost,X
        CPX chief
        BNE wkn
        JSR bar
        LDX #TBOSS
        JSR message
        LDA #9
        JSR sfx
        LDX obj
        LDY okind,X
wkn:
        LDA eaim,Y
        STA otim,X
eg9:    RTS
fallen: LDA otim,X
        BNE eg9
        STA ost,X
        RTS

; it is after the player
aw0:    LDA omv,X
        BNE aw8
        JMP aw3
aw8:
        LDA #0                  ; on the way to the next cell
        STY tmp
        LDY el
        BEQ eg9
        STY tmp2
        LDY tmp
aw1:    CLC
        ADC espeed,Y
        DEC tmp2
        BNE aw1
        STA amt
        CLC
        ADC opr,X
        BCS aw2
        STA opr,X
        LDA odr,X
        BEQ go0
        CMP #1
        BEQ go1
        CMP #2
        BEQ go2
        LDA oyl,X               ; up
        SEC
        SBC amt
        STA oyl,X
        BCS eg9
        DEC oyh,X
        RTS
go0:    LDA oxl,X
        CLC
        ADC amt
        STA oxl,X
        BCC eg9
        INC oxh,X
        RTS
go1:    LDA oxl,X
        SEC
        SBC amt
        STA oxl,X
        BCS go9
        DEC oxh,X
go9:    RTS
go2:    LDA oyl,X
        CLC
        ADC amt
        STA oyl,X
        BCC go9
        INC oyh,X
        RTS
aw2:    LDA #0                  ; it is there
        STA omv,X
        STA opr,X
        LDA #128
        STA oxl,X
        STA oyl,X
        LDA ocell,X
        AND #15
        STA oxh,X
        LDA ocell,X
        LSR A
        LSR A
        LSR A
        LSR A
        STA oyh,X
        RTS

aw3:    JSR where
        LDA acx                 ; next to the player: it hits
        CLC
        ADC acy
        CMP #2
        BCS aw4
        LDA otim,X
        BNE go9
        LDA ewait,Y
        STA otim,X
        LDA etouch,Y
        JMP wound
aw4:    LDA oseen,X
        BEQ aw5
        LDA eshot,Y
        BEQ aw5
        LDA otim,X
        BNE aw5
        LDA #3
        STA ost,X
        LDA eaim,Y
        STA otim,X
        RTS
aw5:    LDA acx                 ; the longer way first
        CMP acy
        BCC aw6
        JSR tryx
        BCS go9
        JSR tryy
        BCS go9
        BCC aw7
aw6:    JSR tryy
        BCS aw10
        JSR tryx
        BCC aw7
aw10:   RTS
aw7:    LDA rnd                 ; no way: anywhere
        EOR obj
        AND #3
        JMP try

aiming: LDA otim,X
        BNE aw10
        LDA #2
        STA ost,X
        LDA rnd
        AND #31
        ADC ewait,Y
        STA otim,X
        LDA oseen,X
        BEQ aw10
        LDA #6
        JSR sfx
        LDA eshot,Y

; A: how much health this costs
wound:  STA tmp
        LDA health
        SEC
        SBC tmp
        BCS wo1
        LDA #0
wo1:    STA health
        LDA #8
        STA hurt
        LDA #1
        STA hud
        LDA #7
        JMP sfx

; how many cells to the player: dcx, dcy with a sign, acx, acy without
where:  LDA ocell,X
        AND #15
        STA tmp
        LDA mx
        SEC
        SBC tmp
        STA dcx
        BPL wh1
        EOR #255
        CLC
        ADC #1
wh1:    STA acx
        LDA ocell,X
        LSR A
        LSR A
        LSR A
        LSR A
        STA tmp
        LDA my
        SEC
        SBC tmp
        STA dcy
        BPL wh2
        EOR #255
        CLC
        ADC #1
wh2:    STA acy
        RTS

; carry: it goes
tryx:   LDA dcx
        BEQ ty9
        ASL A
        LDA #0
        ROL A
        JMP try
tryy:   LDA dcy
        BEQ ty9
        ASL A
        LDA #1
        ROL A
try:    STA way
        TAY
        LDA ocell,X
        CLC
        ADC wayadd,Y
        TAY
        LDA cmap,Y
        ORA occ,Y
        BNE ty9
        CPY pcell
        BEQ ty9
        LDA #1
        STA occ,Y
        STA omv,X
        TYA
        PHA
        LDY ocell,X
        LDA #0
        STA occ,Y
        STA opr,X
        PLA
        STA ocell,X
        LDA way
        STA odr,X
        SEC
        RTS
ty9:    CLC
        RTS
wayadd: .byte 1,255,16,240

; ---------------------------------------------------------------- the walls: one ray for each column
render: LDX #39
rn1:    STX col
        LDA hdl
        CLC
        ADC angl,X
        TAY
        LDA hdh
        ADC angh,X
        AND #1
        BEQ rnlo
        LDA dxtl+256,Y
        STA dxl
        LDA dxth+256,Y
        STA dxh
        LDA dytl+256,Y
        STA dyl
        LDA dyth+256,Y
        STA dyh
        CPY #128                ; third and fourth quarter
        LDA #2
        ADC #0
        BNE rnq
rnlo:   LDA dxtl,Y
        STA dxl
        LDA dxth,Y
        STA dxh
        LDA dytl,Y
        STA dyl
        LDA dyth,Y
        STA dyh
        CPY #128
        LDA #0
        ADC #0
rnq:    STA quad
        TAX
        LDA fx                  ; to the next line of the grid: a product from squares
        EOR xinv,X
        STA p1l
        STA p1h
        EOR #$FF
        STA p2l
        STA p2h
        LDY dxl
        LDA (p1l),Y
        SEC
        SBC (p2l),Y
        LDA (p1h),Y
        SBC (p2h),Y
        STA tmp
        LDY dxh
        LDA (p1l),Y
        SEC
        SBC (p2l),Y
        STA sxl
        LDA (p1h),Y
        SBC (p2h),Y
        STA sxh
        LDA sxl
        CLC
        ADC tmp
        STA sxl
        BCC rn2
        INC sxh
rn2:    LDA fy
        EOR yinv,X
        STA p1l
        STA p1h
        EOR #$FF
        STA p2l
        STA p2h
        LDY dyl
        LDA (p1l),Y
        SEC
        SBC (p2l),Y
        LDA (p1h),Y
        SBC (p2h),Y
        STA tmp
        LDY dyh
        LDA (p1l),Y
        SEC
        SBC (p2l),Y
        STA syl
        LDA (p1h),Y
        SBC (p2h),Y
        STA syh
        LDA syl
        CLC
        ADC tmp
        STA syl
        BCC rn3
        INC syh
rn3:    LDA jlo,X
        STA jv
        LDA jhi,X
        STA jv+1
        LDX pcell
        JMP (jv)
xinv:   .byte 255,0,0,255
yinv:   .byte 255,255,0,0
jlo:    .byte <dda0,<dda1,<dda2,<dda3
jhi:    .byte >dda0,>dda1,>dda2,>dda3
; <DDA>
hitx:   STA wal
        LDA #64
        STA bank
        LDA sxl
        LDY sxh
        JMP high
hity:   STA wal
        LDA #96
        STA bank
        LDA syl
        LDY syh
; A, Y: how far, along the ray
high:   JSR log
        LDX col
        SEC
        SBC lc,X
        BCS hg4
        LDA #0
hg4:    STA cold,X
        TAY
        LDA hgt,Y
        TAY
        LDA wal
        CMP #5
        BCS hg6
hg3:    CPY #14                 ; far away: darker
        BCS hg7
        LDA bank
        ADC #32
        BNE hg8
hg2:    SBC #8                  ; a hidden door looks like the wall it is in
        STA wal
        BNE hg3
hg6:    CMP #9
        BCS hg2
        CMP #8                  ; doors and the way out have their own pattern
        LDA #160
        BCC hg8
        LDA #192
hg8:    STA bank
hg7:    STY tmp
        LDY wal
        LDA wcol,Y
        STA newc,X
        LDY tmp
        LDA buf
        BNE hg9
        JSR draw0
        JMP hg5
hg9:    JSR draw1
hg5:    JSR poll
        LDX col
        DEX
        BMI rn9
        JMP rn1
rn9:    RTS

; A, Y: low and high byte of a distance in 1/256 cells. Gives 24 times its logarithm in A
log:    CPY #2
        BCS lg1
        STA tmp
        TYA
        LSR A
        LDA tmp
        ROR A
        TAY
        LDA logb,Y
        RTS
lg1:    STA tmp
        CPY #16
        BCS lg2
        TYA
        ASL A
        ASL A
        ASL A
        ASL A
        STA tmp2
        LDA tmp
        LSR A
        LSR A
        LSR A
        LSR A
        ORA tmp2
        TAY
        LDA loga,Y
        RTS
lg2:    LDA #255
        TAY
        LDA loga,Y
        RTS
; <DRAW>

; ---------------------------------------------------------------- enemies and things in the picture
objects:
        LDA #0
        STA nslot
        LDX #2
ob1:    LDA #255
        STA sdep,X
        DEX
        BPL ob1
        STA aimed
        LDX nobj
ob2:    DEX
        BMI ob4
        LDA #0
        STA oseen,X
        LDA ost,X
        BEQ ob2
        STX obj
        JSR project
        LDX obj
        TXA
        AND #7
        BNE ob2
        JSR poll
        LDX obj
        JMP ob2
ob4:    LDA #0                  ; draw the nearest three
        STA slot
ob5:    JSR drawobj
        JSR poll
        INC slot
        LDA slot
        CMP #3
        BNE ob5
        RTS

; X: object. Where it is seen from the player; the nearest three get a place
project:
        LDY #0
        LDA oxl,X
        SEC
        SBC fx
        STA tmp3
        LDA oxh,X
        SBC mx
        BCS pj1
        LDY #1                  ; to the left on the map
        STA tmp2
        LDA #0
        SEC
        SBC tmp3
        STA tmp3
        LDA #0
        SBC tmp2
pj1:    STY sgn
        TAY
        LDA tmp3
        JSR log
        STA lgx
        LDY #0
        LDA oyl,X
        SEC
        SBC fy
        STA tmp3
        LDA oyh,X
        SBC my
        BCS pj2
        LDY #2
        STA tmp2
        LDA #0
        SEC
        SBC tmp3
        STA tmp3
        LDA #0
        SBC tmp2
pj2:    PHA
        TYA
        ORA sgn
        STA sgn
        PLA
        TAY
        LDA tmp3
        JSR log
        STA lgy
        SEC
        SBC lgx
        BCS pj3
        EOR #255                ; more in x: the angle from the axis
        ADC #1
        TAY
        LDA lgx
        CLC
        ADC lcm,Y
        STA dep
        LDA atn,Y
        JMP pj4
pj3:    TAY                     ; more in y
        LDA lgy
        CLC
        ADC lcm,Y
        STA dep
        LDA #128
        SEC
        SBC atn,Y
; A: the angle from the axis, 0 to 128. The whole circle has 512 steps
pj4:    LDY sgn
        BEQ pj6                 ; right and down on the map
        CPY #3
        BEQ pj5
        EOR #255                ; 256 less the angle, or 512 less
        CLC
        ADC #1
        BNE pj7
        CPY #1                  ; it was 0: 256 and 512
        BNE pj6
        LDY #1
        BNE pj8
pj7:    CPY #1
        BNE pj5
pj6:    LDY #0
        BEQ pj8
pj5:    LDY #1
pj8:    SEC                     ; as the player sees it
        SBC hdl
        STA rell
        TYA
        SBC hdh
        AND #1
        BEQ pj9
        LDA #0                  ; to the left
        SEC
        SBC rell
        CMP #57
        BCS pj0
        LDY #1
        BNE pj10
pj9:    LDA rell
        CMP #57
        BCS pj0
        LDY #0
pj10:   STY sgn
        TAY
        LDA dep                 ; how far ahead, as the walls are measured
        SEC
        SBC lcr,Y
        BCS pj11
        LDA #0
pj11:   CMP #TOONEAR
        BCC pj0
        STA dep
        LDA sgn
        BEQ pj12
        LDA #96
        SEC
        SBC tanp,Y
        JMP pj13
pj0:    RTS
pj12:   LDA #96
        CLC
        ADC tanp,Y
pj13:   STA cx
        LDY dep
        LDA osz,Y
        STA size
        TAY                     ; which thirds of it are not behind a wall?
        LDA #0
        STA mask
        LDA cx
        SEC
        SBC third,Y
        JSR inview
        LDA cx
        JSR inview
        LDY size
        LDA cx
        CLC
        ADC third,Y
        JSR inview
        LDA mask
        BEQ pj0
        LDX obj
        STA oseen,X
        LDA okind,X             ; an enemy in the middle can be hit
        CMP #4
        BCS pj15
        LDA ost,X
        CMP #4
        BEQ pj15
        LDA mask
        AND #2
        BEQ pj15
        LDA cx
        SEC
        SBC #96
        BCS pj14
        EOR #255
        ADC #1
pj14:   LDY size
        CMP aimw,Y
        BCS pj15
        LDA aimed               ; the nearest of them
        BMI pj16
        LDA dep
        CMP aimdep
        BCS pj15
pj16:   LDA dep
        STA aimdep
        LDA obj
        STA aimed
; the nearest three, in order
pj15:   LDX #2
        LDA dep
        CMP sdep+2
        BCS pj19
pj17:   CPX #0
        BEQ pj18
        CMP sdep-1,X
        BCS pj18
        LDY sdep-1,X
        STY sdep,X
        LDY sob-1,X
        STY sob,X
        LDY scx-1,X
        STY scx,X
        LDY smk-1,X
        STY smk,X
        DEX
        BPL pj17
pj18:   STA sdep,X
        LDA obj
        STA sob,X
        LDA cx
        STA scx,X
        LDA mask
        STA smk,X
pj19:   RTS

; A: a place from the left in pairs of dots, 16 is the left side. Shifts into mask whether dep is before the wall there
inview: SEC
        SBC #16
        CMP #160
        BCS iv1
        LSR A
        LSR A
        TAX
        LDA dep
        CMP cold,X
        ROL mask
        LDA mask
        EOR #1
        STA mask
        RTS
iv1:    ASL mask
        RTS

; one of the nearest three: two sprites, 2 and 3 for the first
drawobj:
        LDA slot
        ASL A
        TAX
        LDA #0
        STA shon+2,X
        STA shon+3,X
        LDY slot
        LDA sdep,Y
        CMP #255
        BNE do1
        RTS
do1:    STA dep
        LDA scx,Y
        STA cx
        LDA smk,Y
        STA mask
        LDX sob,Y
        LDY dep
        LDA osz,Y
        STA size
        LDA okind,X
        CMP #4
        BCS do6
        TAY
        LDA ost,X
        CMP #4
        BEQ do5
        CMP #3
        BNE do2
        LDA aimpic,Y
        BNE do4
do2:    LDA omv,X               ; its steps
        BEQ do3
        LDA frame
        AND #8
        BEQ do3
        LDA runpic,Y
        BNE do4
do3:    LDA manpic,Y
do4:    LDY size
        CLC
        ADC manoff,Y
        STA pic
        LDA two,Y
        STA obj                 ; 1: two sprites, one above the other
        LDY okind,X
        JMP do7
do5:    LDA fallpic,Y
        LDY size
        CLC
        ADC thingoff,Y
        STA pic
        LDA #0
        STA obj
        LDY okind,X
        JMP do7
do6:    TAY
        LDA thpic-4,Y
        LDY size
        CLC
        ADC thingoff,Y
        STA pic
        LDA #0
        STA obj
        LDY okind,X
do7:    LDA ocol-1,Y
        CPX chief
        BNE do11
        LDA #BOSSCOL
do11:   STA amt
        LDA ofl,X               ; hit: white
        BEQ do8
        LDA #1
        STA amt
do8:    LDA slot
        ASL A
        TAX
        LDY dep                 ; its feet are where the wall would end
        LDA hgt,Y
        CLC
        ADC #130
        LDY size
        SEC
        SBC high21,Y
        LDY obj
        BEQ do9
        STA shy+3,X             ; the lower half first
        LDY size
        SEC
        SBC high21,Y
do9:    STA shy+2,X
        JSR doplace
        INX
        LDA obj
        BEQ do10
        JSR doplace
        LDA slot
        ASL A
        TAX
        INC pic
        INX
        JSR dopic
        DEC pic
        LDA slot
        ASL A
        TAX
        JMP dopic
do10:   DEX

; X: sprite, less 2. The picture pic, or only the thirds of it that are not behind a wall
dopic:  LDA mask
        CMP #7
        BNE dp1
        LDA pic
        STA shp+2,X
        RTS
dp1:    LDY buf
        TXA
        CLC
        ADC bufpic,Y
        STA shp+2,X
        LDY #0
        STY dst
        LSR A                   ; its address: 64 times the number, in the bank at $4000
        ROR dst
        LSR A
        ROR dst
        ORA #$40
        STA dst+1
        LDA pic
        STY src
        LSR A
        ROR src
        LSR A
        ROR src
        ORA #$40
        STA src+1
        LDA mask
        AND #4
        BNE dp2
        JSR none
        JMP dp3
dp2:    JSR copy
dp3:    LDY #1
        LDA mask
        AND #2
        BNE dp4
        JSR none
        JMP dp5
dp4:    JSR copy
dp5:    LDY #2
        LDA mask
        LSR A
        BCS copy
none:   LDA #0
no1:    STA (dst),Y
        INY
        INY
        INY
        CPY #63
        BCC no1
        RTS
copy:   LDA (src),Y
        STA (dst),Y
        INY
        INY
        INY
        CPY #63
        BCC copy
        RTS

; X: sprite, less 2. From left to right, its size and its color
doplace:
        LDY size
        LDA wide2,Y
        STA shex+2,X
        LDA #1
        STA shon+2,X
        LDA amt
        STA shc+2,X
        LDA cx                  ; twice cx, less 20 or 32
        ASL A
        STA shx+2,X
        LDA #0
        ROL A
        STA shhi+2,X
        LDA shx+2,X
        SEC
        SBC left2,Y
        STA shx+2,X
        LDA shhi+2,X
        SBC #0
        STA shhi+2,X
        BPL dq1
        LDA #1                  ; out at the left: x goes on with the end of the line
        STA shhi+2,X
        LDA pal                 ; PAL has 504 places in a line
        BEQ dq1
        LDA shx+2,X
        SEC
        SBC #8
        STA shx+2,X
dq1:    RTS
bufpic: .byte SPBUF,SPBUF+6

; what the player holds, and where a shot goes
weapon: LDA #1
        STA shon
        STA shon+1
        STA shex
        LDA #160
        STA shx
        LDA #0
        STA shhi
        STA shhi+1
        STA shex+1
        LDA #GUNCOL
        STA shc
        LDA #164
        STA shy
        LDA #SPGUN
        STA shp
        LDA heavy
        BEQ wp4
        LDA #HEAVYCOL
        STA shc
        LDA #SPHEAVY
        STA shp
wp4:
        LDA joy                 ; it moves a little with the steps
        AND #3
        BEQ wp1
        LDA frame
        LSR A
        LSR A
        AND #7
        TAY
        LDA sway,Y
        CLC
        ADC shx
        STA shx
        LDA bobs,Y
        CLC
        ADC shy
        STA shy
wp1:    LDA #172
        STA shx+1
        LDA flash
        BEQ wp2
        LDA #168                ; the shot: it is pushed back, and there is light in front
        STA shy
        LDA #148
        STA shy+1
        LDA #7
        STA shc+1
        LDA #SPFLASH
        STA shp+1
        RTS
wp2:    LDA #120
        STA shy+1
        LDA #SPCROSS
        STA shp+1
        LDX #15                 ; the cross turns red when a shot would hit
        LDA aimed
        BMI wp3
        LDX #10
wp3:    STX shc+1
        RTS
sway:   .byte 0,2,4,2,0,254,252,254
bobs:   .byte 0,2,0,2,0,2,0,2
mark1:  .byte $52,$50,$47,$53,1

; ---------------------------------------------------------------- sound
; include sound

; ---------------------------------------------------------------- the high score on disk
; include disk

; ---------------------------------------------------------------- GENERATED
