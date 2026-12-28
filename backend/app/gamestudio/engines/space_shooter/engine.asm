; RetroPilot engine: space shooter, version 1.3.0. Copyright (c) the RetroPilot authors, MIT license.
; Vertical shooter for the Commodore 64: 8 sprites, character shots, smooth stars, SID music and effects.
; The part below "GENERATED" (settings, levels, art, music, texts) is written for each game from its design.
; It uses KERNAL routines only to read and write the high score on its own disk. Written for the assembler in app/library/asm6502.py;
; 64tass makes the same bytes from it.

; ---------------------------------------------------------------- memory
screen  = $0400
sprptr  = $07F8
tele    = $0340         ; what the game tells a tester (see README.md)

hsbuf   = $CD00         ; the file with the high score: "RPHS", the game's number, 6 digits, check
hsok    = $CD20         ; 1: the file was on the disk, so it may be written. 2: only read
hsdev   = $CD21
hsn     = $CD22
gamezp  = $CE00         ; the zero page of the game while the KERNAL works
kernzp  = $CF00         ; and that of the KERNAL while the game runs
HSLEN   = 13

; zero page. BASIC and the KERNAL are switched off, so all of it is free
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
seed    = $14
pal     = $15
skip    = $16
joy     = $17
joyold  = $18
level   = $19
lives   = $1A
pxf     = $1B
px      = $1C
pyf     = $1D
py      = $1E
pdead   = $1F
pinv    = $20
shield  = $21
weapon  = $22
firecd  = $23
tospawn = $24
spawntm = $25
firetm  = $26
esdly   = $27
pust    = $28
puty    = $29
pux     = $2A
puy     = $2B
dropcnt = $2C
bossst  = $2D
bosshp  = $2E
bossno  = $2F
bosstm  = $30
bossph  = $31
bx      = $32
by      = $33
bflash  = $34
mstep   = $35
mtick   = $36
mlen    = $37
song    = $38
sfxt    = $39
sfxid   = $3A
sfxf    = $3B
senab   = $3C
col     = $3D
row     = $3E
shotu   = $3F
shoty   = $40
kills   = $41
bdone   = $42
hiflag  = $43
runold  = $44
worst   = $45
pw      = $46
cyc     = $47
score   = $48           ; 6 digits
hiscore = $4E           ; 6 digits
sx      = $54           ; sprites as they will be shown: x in steps of 2 pixels
sy      = $5C
sp      = $64
sc      = $6C
est     = $74           ; enemies, with the number of their sprite (1 to 6)
ety     = $7C
ehp     = $84
eph     = $8C
ebx     = $94
eyf     = $9C
etm     = $A4
psc     = $AC           ; the player's shots: column, row (0: free)
psr     = $B4
esc     = $BC           ; enemy shots: column, half row (0: free), direction, steps for one column
esh     = $C2
esd     = $C8
esp     = $CE
esn     = $D4
stc     = $DA           ; stars: column
wave    = $EE           ; the wave that comes now
whold   = $EF           ; not 0: it waits until no enemy is left
wx      = $F0           ; where its next enemy starts, and the step to the one after
wstep   = $F1           ; $80: anywhere
str     = $0370         ; stars: row and phase
stp     = $0388

NPS     = 8
NES     = 6
NSTAR   = 20

; characters
CSTAR   = 64
CSHOT   = 80
CEUP    = 81
CEDN    = 82
CSHIP   = 85
CSHLD   = 86
CBARF   = 87
CBARE   = 88
CPOW    = 89
CLOGO   = 128

; states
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
        LDX #$10                ; clean variables
        LDA #0
clrzp:  STA $00,X
        INX
        CPX #$F2
        BNE clrzp
        LDX #0
clrtel: STA tele,X
        INX
        CPX #$60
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
        LDA #$08
        STA $D016
        LDA #$18                ; screen at $0400, characters at $2000
        STA $D018
        LDA #BGCOL
        STA $D021
        LDA #BORDER
        STA $D020
        LDA #$FF
        STA $D01C
        LDA #0
        STA $D015
        STA $D017
        STA $D01D
        LDA #$FE                ; all but the ship go behind the text
        STA $D01B
        LDA #MCOL1
        STA $D025
        LDA #MCOL2
        STA $D026
        LDA #6
        STA skip
        LDA #$A7
        STA seed
        LDX #5
hi1:    LDA hidef,X
        LDY hsok
        BEQ hi2
        LDA hsbuf+6,X
hi2:    STA hiscore,X
        DEX
        BPL hi1
        LDA #$52                ; "RPGS", version 1
        STA tele
        LDA #$50
        STA tele+1
        LDA #$47
        STA tele+2
        LDA #$53
        STA tele+3
        LDA #1
        STA tele+4
        JSR initstars
        JSR gotitle

; ---------------------------------------------------------------- main loop
main:   JSR waitframe
        JSR showsprites
        JSR music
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
main3:  JSR telemetry
        JMP main

nothing:
        RTI

waitframe:
wf1:    LDA $D012
        CMP #251
        BNE wf1
        RTS

runstate:
        LDX state
        LDA stlo,X
        STA tptr
        LDA sthi,X
        STA tptr+1
        JMP (tptr)
stlo:   .byte <dotitle,<doready,<doplay,<doclear,<doover,<dowin,<dopause
sthi:   .byte >dotitle,>doready,>doplay,>doclear,>doover,>dowin,>dopause

readjoy:
        LDA joy
        STA joyold
        LDA #$FF
        STA $DC00
        LDA JOYPORT
        EOR #$FF
        AND #$1F
        STA joy
        RTS

; fire was let go before and is pressed now: Z clear
newfire:
        LDA joyold
        EOR #$FF
        AND joy
        AND #$10
        RTS

; RUN/STOP was not pressed before and is now: Z clear
newstop:
        LDA #$7F
        STA $DC00
        LDA $DC01
        LDX #$FF
        STX $DC00
        EOR #$FF
        AND #$80
        TAX
        EOR runold
        STX runold
        AND runold
        RTS

showsprites:
        LDX #7
        LDY #14
shs1:   LDA sx,X
        ASL A
        STA $D000,Y
        ROL msb
        LDA sy,X
        STA $D001,Y
        LDA sp,X
        STA sprptr,X
        LDA sc,X
        STA $D027,X
        DEY
        DEY
        DEX
        BPL shs1
        LDA msb
        STA $D010
        LDA senab
        STA $D015
        RTS

random: LDA seed
        BEQ rnd1
        ASL A
        BEQ rnd2
        BCC rnd2
rnd1:   EOR #$1D
rnd2:   STA seed
        RTS

; how far the picture was when the work was done, in pairs of lines after line 251
telemetry:
        LDA $D011
        ASL A
        LDA $D012
        BCS tlhigh
        CMP #251
        BCS tllate
        ROR A                   ; carry is clear: line / 2
        LDX pal
        BEQ tlntsc
        CLC
        ADC #30
        JMP tlset
tlntsc: CLC
        ADC #6
        JMP tlset
tllate: SBC #251
        LSR A
        JMP tlset
tlhigh: LSR A                   ; lines 256 and up
        CLC
        ADC #2
tlset:  TAY
        LDA state               ; only while playing: clearing the screen takes longer and does no harm
        CMP #SPLAY
        BNE tl2
        TYA
        CMP worst
        BCC tl2
        STA worst
tl2:    LDA state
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
        LDA kills
        STA tele+17
        LDA bdone
        STA tele+18
        LDA worst
        STA tele+19
        LDA joy
        STA tele+20
        LDA px
        STA tele+21
        LDA bosshp
        STA tele+22
        LDA weapon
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
        ADC #$D4
        STA cptr+1
        RTS

clear:  LDX #0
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
        LDX #NPS-1
        LDA #0
clr2:   STA psr,X
        DEX
        BPL clr2
        LDX #NES-1
clr3:   STA esh,X
        DEX
        BPL clr3
        RTS

; X: number of the text
print:  LDA txlo,X
        STA tptr
        LDA txhi,X
        STA tptr+1
        LDA txcol,X
        STA tmp2
        LDA txat,X
        STA tmp3
        LDA txrow,X
        TAX
        JSR setrow
        LDA ptr
        CLC
        ADC tmp3
        STA ptr
        STA cptr
        BCC pr1
        INC ptr+1
        INC cptr+1
pr1:    LDY #0
pr2:    LDA (tptr),Y
        BEQ pr3
        STA (ptr),Y
        LDA tmp2
        STA (cptr),Y
        INY
        BNE pr2
pr3:    RTS

; X: row. Makes columns 4 to 35 empty
wiperow:
        JSR setrow
        LDY #35
        LDA #32
wr1:    STA (ptr),Y
        DEY
        CPY #3
        BNE wr1
        RTS

hud:    LDX #5
hud1:   LDA score,X
        ORA #48
        STA screen+6,X
        LDA hiscore,X
        ORA #48
        STA screen+16,X
        DEX
        BPL hud1
        LDX level
        LDA lvtens,X
        STA screen+27
        LDA lvones,X
        STA screen+28
        LDA weapon
        ORA #48
        STA screen+32
        LDA lives
        ORA #48
        STA screen+38
        LDA #32
        LDX shield
        BEQ hud2
        LDA #CSHLD
hud2:   STA screen+34
        RTS

initstars:
        LDX #NSTAR-1
ist1:   JSR random
        AND #31
        STA stc,X
        JSR random
        AND #7
        CLC
        ADC stc,X
        STA stc,X
        JSR random
        AND #15
        CLC
        ADC #3
        STA str,X
        JSR random
        AND #7
        STA stp,X
        DEX
        BPL ist1
        RTS

stars:  LDX #NSTAR-1
st1:    LDA frame
        AND stmask,X
        BNE st5
        STX tmp
        LDY stc,X
        LDA str,X
        TAX
        LDA scrlo,X
        STA ptr
        STA cptr
        LDA scrhi,X
        STA ptr+1
        CLC
        ADC #$D4
        STA cptr+1
        LDX tmp
        INC stp,X
        LDA stp,X
        CMP #8
        BCC st3
        LDA (ptr),Y             ; next row: take the star away here
        AND #$F8
        CMP #CSTAR
        BNE st2
        LDA #32
        STA (ptr),Y
st2:    LDA #0
        STA stp,X
        INC str,X
        LDA str,X
        CMP #25
        BCC st5
        LDA #2
        STA str,X
        JSR random
        AND #31
        STA stc,X
        LDA frame
        AND #7
        CLC
        ADC stc,X
        STA stc,X
        JMP st5
st3:    LDA (ptr),Y
        CMP #32
        BEQ st4
        AND #$F8
        CMP #CSTAR
        BNE st5
st4:    LDA stp,X
        ORA #CSTAR
        STA (ptr),Y
        LDA stcol,X
        STA (cptr),Y
st5:    DEX
        BPL st1
        RTS

; ---------------------------------------------------------------- title
gotitle:
        LDA #STITLE
        STA state
        LDA #0
        STA timer
        STA senab
        STA bossst
        JSR clear
        LDX #0
tt1:    TXA
        CLC
        ADC #CLOGO
        STA screen+164,X
        ADC #32
        STA screen+204,X
        CLC
        ADC #32
        STA screen+244,X
        CLC
        ADC #32
        STA screen+284,X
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
        STA screen+821,X
        DEX
        BPL tt3
        LDX #3                  ; the enemies and what they are worth
tt4:    LDA titlex,X
        STA sx,X
        LDA titley,X
        STA sy,X
        LDY ttype,X
        LDA typtr,Y
        STA sp,X
        LDA tycol,Y
        STA sc,X
        DEX
        BNE tt4
        LDA #$0E
        STA senab
        LDX #0
        JMP setsong

printall:
        TXA
        PHA
        JSR print
        PLA
        TAX
        RTS

dotitle:
        JSR stars
        LDA frame
        LSR A
        LSR A
        LSR A
        AND #7
        TAY                     ; colors run through the logo
        LDX #31
dt1:    LDA logocol,Y
        STA $D800+164,X
        LDA logocol+1,Y
        STA $D800+204,X
        LDA logocol+2,Y
        STA $D800+244,X
        LDA logocol+3,Y
        STA $D800+284,X
        DEX
        BPL dt1
        LDX #3
dt2:    LDY ttype,X
        LDA frame
        LSR A
        LSR A
        LSR A
        AND #1
        CLC
        ADC typtr,Y
        STA sp,X
        DEX
        BNE dt2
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
dt4:    JSR newfire
        BEQ dt5
        LDA frame
        EOR seed
        STA seed
        JMP newgame
dt5:    RTS

; ---------------------------------------------------------------- game flow
newgame:
        LDX #5
        LDA #0
ng1:    STA score,X
        DEX
        BPL ng1
        STA kills
        STA bdone
        STA shield
        STA hiflag
        LDA #FIRSTLEVEL         ; not 0 only in a copy made to try one level
        STA level
        LDA #1
        STA weapon
        LDA #NLIVES
        STA lives
        LDA #DROPEVERY
        STA dropcnt
goready:
        LDA #SREADY
        STA state
        LDA #100
        STA timer
        JSR clear
        LDX #THUD
        JSR printall
        INX
        JSR printall
        INX
        JSR printall
        LDA #CSHIP
        STA screen+37
        LDA #CPOW
        STA screen+31
        LDA #5
        STA $D800+37
        LDA #7
        STA $D800+31
        LDA #3
        STA $D800+34
        LDX #7
        LDA #0
gr1:    STA est,X
        DEX
        BPL gr1
        STA pust
        STA bossst
        STA bossno
        STA pdead
        STA bosshp
        LDX level
        LDA lvfirst,X
        STA wave
        JSR setwave
        LDX level
        LDA lvfire,X
        STA firetm
        LDA #1
        STA esdly
        JSR putplayer
        LDX #TREADY
        JSR printall
        INX
        JSR print
        LDX level
        LDA lvtens,X
        STA screen+462
        LDA lvones,X
        STA screen+463
        LDX #1
        JMP setsong

putplayer:
        LDA #86
        STA px
        LDA #190                ; not at the bottom, so that down can be felt at once
        STA py
        LDA #0
        STA pxf
        STA pyf
        LDA #100
        STA pinv
        RTS

doready:
        JSR stars
        JSR moveplayer
        JSR hud
        JSR setsprites
        DEC timer
        BNE dr1
        LDX #11
        JSR wiperow
        LDX #13
        JSR wiperow
        LDA #SPLAY
        STA state
dr1:    RTS

doplay: JSR newstop
        BEQ dp0
        LDA #SPAUSE
        STA state
        LDX #TPAUSE
        JMP print
dp0:    JSR stars
        LDA pdead
        BEQ dp1
        DEC pdead
        BNE dp2
        LDA lives
        BEQ dpover
        JSR putplayer
        JMP dp2
dpover: JMP goover
dp1:    JSR moveplayer
        JSR shoot
dp2:    JSR moveshots
        JSR spawn
        JSR moveenemies
        JSR enemyfire
        JSR moveeshots
        JSR movepower
        JSR boss
        JSR touch
        JSR hud
        JSR setsprites
        LDA tospawn             ; is the level done?
        ORA bossst
        ORA pdead
        BNE dp4
        LDX #6
dp3:    LDA est,X
        BNE dp4
        DEX
        BNE dp3
        LDX level
        LDA lvboss,X
        BEQ dpdone
        LDA bossno              ; the boss of this level comes once
        BNE dpdone
        JMP goboss
dpdone: LDA #0
        STA bossno
        LDA #SCLEAR
        STA state
        LDA #110
        STA timer
        LDA #1                  ; 1000 points for the level
        LDY #2
        JSR points
        LDX #TCLEAR
        JSR print
        LDA #5
        JMP sfx
dp4:    RTS

doclear:
        JSR stars
        JSR moveplayer
        JSR moveshots
        JSR moveeshots
        JSR movepower
        JSR touch
        JSR hud
        JSR setsprites
        DEC timer
        BNE dc1
        INC level
        LDA level
        CMP #NLEVELS
        BEQ gowin
        JMP goready
dc1:    RTS

gowin:  DEC level
        LDA #SWIN
        STA state
        LDX #TWIN
        JSR printall
        INX
        JSR print
        LDA #0
        STA senab
        LDX #0
        JSR setsong
        JMP goend
goover: LDA #SOVER
        STA state
        LDX #TOVER
        JSR print
        JSR silence
goend:  LDA #200
        STA timer
        LDX #0                  ; a new high score?
ge1:    LDA score,X
        CMP hiscore,X
        BCC ge3
        BNE ge2
        INX
        CPX #6
        BNE ge1
        RTS
ge2:    LDX #5
ge4:    LDA score,X
        STA hiscore,X
        DEX
        BPL ge4
        LDX #THIGH
        JSR print
        JMP hssave
ge3:    RTS

doover:
dowin:  JSR stars
        JSR moveshots
        JSR moveeshots
        LDA state
        CMP #SOVER
        BNE do1
        JSR moveenemies
        JSR setsprites
do1:    JSR hud
        LDA timer
        BEQ do2
        DEC timer
        CMP #140
        BCS do3
do2:    JSR newfire
        BNE do4
        LDA timer
        BNE do3
        LDA frame
        BNE do3
do4:    JMP gotitle
do3:    RTS

dopause:
        JSR newstop
        BNE dz1
        JSR newfire
        BNE dz1
        RTS
dz1:    LDA #SPLAY
        STA state
        LDA #8
        STA firecd
        LDX #11
        JMP wiperow

; ---------------------------------------------------------------- the player
moveplayer:
        LDA joy
        LSR A
        BCC mp1
        LDA pyf
        SEC
        SBC #PVLO
        STA pyf
        LDA py
        SBC #PVHI
        CMP #110
        BCS mp0
        LDA #110
mp0:    STA py
mp1:    LDA joy
        AND #2
        BEQ mp3
        LDA pyf
        CLC
        ADC #PVLO
        STA pyf
        LDA py
        ADC #PVHI
        CMP #228
        BCC mp2
        LDA #228
mp2:    STA py
mp3:    LDA joy
        AND #4
        BEQ mp5
        LDA pxf
        SEC
        SBC #PHLO
        STA pxf
        LDA px
        SBC #PHHI
        CMP #12
        BCS mp4
        LDA #12
mp4:    STA px
mp5:    LDA joy
        AND #8
        BEQ mp7
        LDA pxf
        CLC
        ADC #PHLO
        STA pxf
        LDA px
        ADC #PHHI
        CMP #160
        BCC mp6
        LDA #160
mp6:    STA px
mp7:    LDA pinv
        BEQ mp8
        DEC pinv
mp8:    RTS

shoot:  LDA firecd
        BEQ sh1
        DEC firecd
        RTS
sh1:    LDA joy
        AND #$10
        BEQ sh9
        LDA #FIRERATE
        STA firecd
        LDA px                  ; column = (x - 6) / 4, row = (y - 50) / 8
        SEC
        SBC #6
        LSR A
        LSR A
        STA col
        LDA py
        SEC
        SBC #54
        LSR A
        LSR A
        LSR A
        STA row
        LDA weapon
        CMP #2
        BEQ sh2
        LDA col
        JSR addshot
        LDA weapon
        CMP #3
        BCC sh8
sh2:    LDX col
        BEQ sh3
        DEX
        TXA
        JSR addshot
sh3:    LDA col
        CMP #39
        BCS sh8
        ADC #1
        JSR addshot
sh8:    LDA #1
        JMP sfx
sh9:    RTS

addshot:
        LDX #NPS-1
as1:    LDY psr,X
        BEQ as2
        DEX
        BPL as1
        RTS
as2:    STA psc,X
        LDA row
        STA psr,X
        RTS

moveshots:
        LDX #NPS-1
ms1:    LDA psr,X
        BNE ms2
ms9:    DEX
        BPL ms1
        RTS
ms2:    STX tmp
        LDY psc,X
        TAX
        JSR setrow
        LDA (ptr),Y
        CMP #CSHOT
        BNE ms3
        LDA #32
        STA (ptr),Y
ms3:    LDX tmp
        DEC psr,X
        LDA psr,X
        CMP #2
        BCS ms4
ms5:    LDA #0
        STA psr,X
        JMP ms9
ms4:    ASL A                   ; where it is as a sprite would see it
        ASL A
        ASL A
        ADC #44
        STA shoty
        TYA
        ASL A
        ASL A
        ADC #8
        STA shotu
        JSR hitenemy
        LDX tmp
        BCS ms5
        LDY psc,X
        LDA psr,X
        TAX
        JSR setrow
        LDA #CSHOT
        STA (ptr),Y
        LDA #SHOTCOL
        STA (cptr),Y
        LDX tmp
        JMP ms9

; does the shot at shotu, shoty hit something? Carry set: yes
hitenemy:
        LDA bossst
        CMP #2
        BNE he0
        LDA shotu
        SEC
        SBC bx
        CLC
        ADC #6
        CMP #24
        BCS he7
        LDA shoty
        CLC
        ADC #10
        SEC
        SBC by
        CMP #40
        BCS he7
        LDA #3
        STA bflash
        LDA #3
        JSR sfx
        DEC bosshp
        BNE he6
        LDA #3
        STA bossst
        LDA #120
        STA bosstm
        INC bdone
        LDA #5
        LDY #2
        JSR points
        LDA #6
        JSR sfx
he6:    SEC
        RTS
he7:    CLC
        RTS
he0:    LDX #6
he1:    LDA est,X
        CMP #1
        BNE he2
        LDA shotu
        SEC
        SBC sx,X
        CLC
        ADC #7
        CMP #15
        BCS he2
        LDA shoty
        SEC
        SBC sy,X
        CLC
        ADC #12
        CMP #25
        BCC he3
he2:    DEX
        BNE he1
        CLC
        RTS
he3:    DEC ehp,X
        BEQ he4
        LDA #3
        STA etm,X
        LDA #3
        JSR sfx
        SEC
        RTS
he4:    JSR killenemy
        SEC
        RTS

; X: enemy. Points, bang, and now and then something useful
killenemy:
        LDA #2
        STA est,X
        LDA #0
        STA etm,X
        INC kills
        LDY ety,X
        LDA tyscore,Y
        PHA
        LDA tyspos,Y
        TAY
        PLA
        JSR points
        LDA #4
        JSR sfx
        LDA pust
        BNE ke9
        DEC dropcnt
        BNE ke9
        LDA #DROPEVERY
        STA dropcnt
        LDA sx,X
        STA pux
        LDA sy,X
        STA puy
        LDA #1
        STA pust
        JSR random
        AND #7
        TAY
        LDA putab,Y
        STA puty
ke9:    RTS

; A: digit to add, Y: which digit (0 is the largest). Keeps X
points: STX tmp3
        LDX score+1
        STX tmp2
        CLC
        ADC score,Y
pt1:    CMP #10
        BCC pt2
        SBC #10
        STA score,Y
        DEY
        BMI pt3
        LDA score,Y
        ADC #0                  ; carry is set
        JMP pt1
pt2:    STA score,Y
pt3:    LDA score+1             ; a ship for every 10000 points
        CMP tmp2
        BEQ pt4
        LDA #EXTRALIFE
        BEQ pt4
        JSR oneup
pt4:    LDX tmp3
        RTS

oneup:  LDA lives
        CMP #9
        BCS ou1
        INC lives
ou1:    RTS

; ---------------------------------------------------------------- enemies
spawn:  LDA tospawn
        BEQ sw9
        DEC spawntm
        BNE sw9
        LDA whold
        BEQ sw0
        LDX #6
swh:    LDA est,X
        BNE swfull
        DEX
        BNE swh
        STA whold
sw0:    LDX #6
sw1:    LDA est,X
        BEQ sw2
        DEX
        BNE sw1
swfull: LDA #1                  ; no sprite is free: look again next time
        STA spawntm
sw9:    RTS
sw2:    LDY wave
        LDA wvgap,Y
        STA spawntm
        JSR random              ; one of the four kinds in the wave's mix
        AND #3
        TAY
        STY tmp
        LDY wave
        LDA wvmix,Y
        LDY tmp
        BEQ sw4
sw3:    LSR A
        LSR A
        DEY
        BNE sw3
sw4:    AND #3
        STA ety,X
        TAY
        LDA tyhp,Y
        STA ehp,X
        LDA #1
        STA est,X
        LDA #0
        STA etm,X
        STA eyf,X
        STA sp,X
        LDA #30
        STA sy,X
        LDA wstep
        CMP #$80
        BEQ sw5
        LDA #0                  ; a formation: all swing in the same way
        STA eph,X
        LDA wx
        STA ebx,X
        STA sx,X
        JSR nextx
        JMP sw6
sw5:    JSR random
        STA eph,X
        AND tyrand,Y
        CLC
        ADC tybase,Y
        STA ebx,X
        STA sx,X
sw6:    DEC tospawn
        BNE sw7
        INC wave                ; the wave is complete
        LDX level
        LDA wave
        CMP lvfirst+1,X
        BCC setwave
        RTS
sw7:    LDA spawntm             ; 0: all of them at once
        BNE sw8
        JMP sw0
sw8:    RTS

; makes the wave with the number in wave ready
setwave:
        LDY wave
        LDA wvcount,Y
        AND #$7F
        STA tospawn
        LDA wvcount,Y
        AND #$80
        STA whold
        LDA wvwait,Y
        STA spawntm
        LDA wvx,Y
        STA wx
        LDA wvstep,Y
        STA wstep
        RTS

; one step to the side; at the rim it turns round
nextx:  LDY wave
        LDA wx
        CLC
        ADC wstep
        BIT wstep
        BMI nx1
        BCS nx2                 ; past 255
        CMP wvhi,Y
        BCC nx3
        BEQ nx3
        BCS nx2
nx1:    BCC nx2                 ; below 0
        CMP wvlo,Y
        BCS nx3
nx2:    LDA #0
        SEC
        SBC wstep
        STA wstep
        CLC
        ADC wx
nx3:    STA wx
        RTS

moveenemies:
        LDX #6
me1:    LDA est,X
        BEQ me9
        CMP #2
        BEQ mebang
        LDY ety,X
        LDA eyf,X               ; down: the level's speed and that of its kind
        CLC
        ADC tysplo,Y
        STA eyf,X
        LDA sy,X
        ADC tysphi,Y
        STA sy,X
        LDY level
        LDA eyf,X
        CLC
        ADC lvsplo,Y
        STA eyf,X
        LDA sy,X
        ADC lvsphi,Y
        STA sy,X
        CMP #251
        BCC me2
        LDA #0                  ; it got away
        STA est,X
me9:    DEX
        BNE me1
        RTS
mebang: INC etm,X
        LDA etm,X
        CMP #16
        BCS me3
        LSR A
        LSR A
        CLC
        ADC #SPBANG
        STA sp,X
        LDA #7
        STA sc,X
        JMP me9
me3:    LDA #0
        STA est,X
        JMP me9
me2:    LDY ety,X
        LDA eph,X
        CLC
        ADC tyturn,Y
        STA eph,X
        LDA tymove,Y
        BEQ mesmall
        CMP #1
        BEQ mewide
        LDA frame               ; hunter: goes to where the player is
        AND #1
        BNE me6
        LDA ebx,X
        CMP px
        BEQ me6
        BCC me4
        DEC ebx,X
        JMP me6
me4:    INC ebx,X
me6:    LDA ebx,X
        JMP me5
mesmall:
        LDY eph,X
        LDA sinsmall,Y
        CLC
        ADC ebx,X
        JMP me5
mewide: LDY eph,X
        LDA sinwide,Y
        CLC
        ADC ebx,X
me5:    STA sx,X
        LDY ety,X
        LDA frame
        LSR A
        LSR A
        LSR A
        AND #1
        CLC
        ADC typtr,Y
        STA sp,X
        LDA etm,X
        BEQ me7
        DEC etm,X
        LDA #1
        STA sc,X
        JMP me9
me7:    LDA tycol,Y
        STA sc,X
        JMP me9

enemyfire:
        LDA pdead
        BNE ef9
        DEC firetm
        BNE ef9
        LDY level
        LDA lvfire,Y
        STA firetm
        JSR random
        AND #3
        TAX
        INX
        LDY #6
ef1:    LDA est,X               ; the next enemy that is high enough
        CMP #1
        BNE ef2
        LDA sy,X
        CMP #56
        BCC ef2
        CMP #170
        BCC ef3
ef2:    INX
        CPX #7
        BCC ef4
        LDX #1
ef4:    DEY
        BNE ef1
ef9:    RTS
ef3:    LDA sx,X
        STA shotu
        LDA sy,X
        STA shoty
        JSR aim

; A: direction (0, 1 or 255), tmp3: half rows for one column, from shotu, shoty (a sprite's corner)
addeshot:
        STA tmp2
        LDX #NES-1
ae1:    LDA esh,X
        BEQ ae2
        DEX
        BPL ae1
        RTS
ae2:    LDA tmp2
        STA esd,X
        LDA tmp3
        STA esp,X
        STA esn,X
        LDA shotu
        SEC
        SBC #6
        BCC ae9
        LSR A
        LSR A
        CMP #40
        BCS ae9
        STA esc,X
        LDA shoty               ; half row = (y - 50 + 16) / 4
        SEC
        SBC #34
        LSR A
        LSR A
        STA esh,X
        LDA #2
        JMP sfx
ae9:    RTS

; shotu: where from. A: direction to the player, tmp3: how slanted
aim:    LDA #3
        STA tmp3
        LDA px
        SEC
        SBC shotu
        BCS aim2
        EOR #$FF
        ADC #1
        CMP #12
        BCC aim0
        CMP #44
        BCC aim1
        DEC tmp3
        DEC tmp3
aim1:   LDA #255
        RTS
aim2:   CMP #12
        BCC aim0
        CMP #44
        BCC aim3
        DEC tmp3
        DEC tmp3
aim3:   LDA #1
        RTS
aim0:   LDA #0
        RTS

moveeshots:
        DEC esdly
        BNE mv9
        LDY level
        LDA lvesd,Y
        STA esdly
        LDX #NES-1
mv1:    LDA esh,X
        BEQ mv8
        STX tmp
        LSR A
        LDY esc,X
        TAX
        JSR setrow
        LDA (ptr),Y
        CMP #CEUP
        BEQ mv2
        CMP #CEDN
        BNE mv3
mv2:    LDA #32
        STA (ptr),Y
mv3:    LDX tmp
        LDA esd,X
        BEQ mv5
        DEC esn,X
        BNE mv5
        LDA esp,X
        STA esn,X
        LDA esc,X
        CLC
        ADC esd,X
        CMP #40
        BCS mvgone
        STA esc,X
mv5:    INC esh,X
        LDA esh,X
        CMP #50
        BCS mvgone
        LSR A
        LDY esc,X
        TAX
        LDA #CEUP
        ADC #0                  ; carry: lower half
        STA tmp2
        JSR setrow
        LDA tmp2
        STA (ptr),Y
        LDA #ESHOTCOL
        STA (cptr),Y
        LDX tmp
        JMP mv8
mvgone: LDA #0
        STA esh,X
mv8:    DEX
        BPL mv1
mv9:    RTS

; ---------------------------------------------------------------- useful things
movepower:
        LDA pust
        BEQ mw9
        INC puy
        LDA puy
        CMP #251
        BCC mw1
        LDA #0
        STA pust
        RTS
mw1:    LDA px
        SEC
        SBC pux
        CLC
        ADC #10
        CMP #21
        BCS mw9
        LDA py
        SEC
        SBC puy
        CLC
        ADC #16
        CMP #33
        BCS mw9
        LDA pdead
        BNE mw9
        STA pust
        LDA #2                  ; 200 points
        LDY #3
        JSR points
        LDA #5
        JSR sfx
        LDA puty
        BNE mw2
        LDA weapon              ; 0: a stronger weapon
        CMP #MAXWEAPON
        BCS mw9
        INC weapon
        RTS
mw2:    CMP #1
        BNE mw3
        STA shield              ; 1: a shield
        RTS
mw3:    CMP #2
        BNE mw4
        JMP oneup               ; 2: a ship
mw4:    LDX #6                  ; 3: a bomb
mw5:    LDA est,X
        CMP #1
        BNE mw6
        JSR killenemy
mw6:    DEX
        BNE mw5
mw9:    RTS

; ---------------------------------------------------------------- boss
goboss: LDY level               ; the sprites 1 to 4 are his
        LDA lvboss,Y
        STA bossno
        TAY
        LDA bohp-1,Y
        STA bosshp
        LDA #1
        STA bossst
        LDA #0
        STA bossph
        STA bflash
        LDA #74
        STA bx
        LDA #10
        STA by
        LDA #60
        STA bosstm
        LDX #TWARN
        JSR print
        LDX #2
        JSR setsong
        LDA #6
        JMP sfx

boss:   LDA bossst
        BNE bo1
        RTS
bo1:    CMP #2
        BEQ bofight
        CMP #3
        BEQ bobang
        LDA frame               ; he comes in from above
        AND #1
        BNE bo2
        INC by
        LDA by
        CMP #84
        BCC bo2
        LDA #2
        STA bossst
        LDX #11
        JSR wiperow
        JSR bossbar
bo2:    RTS

bobang: DEC bosstm
        BEQ bo3
        LDA bosstm
        AND #15
        BNE bo2
        LDA #4
        JMP sfx
bo3:    LDA #0
        STA bossst
        LDX #1
        JMP wiperow

bofight:
        LDA bossph
        LDY bossno
        CLC
        ADC boturn-1,Y
        STA bossph
        TAY
        LDA sinwide,Y
        CLC
        ADC #74
        STA bx
        LDA bossph
        ASL A
        TAY
        LDA sinsmall,Y
        CLC
        ADC #84
        STA by
        LDA bflash
        BEQ bo4
        DEC bflash
        JSR bossbar
bo4:    LDA pdead
        BNE bo2
        DEC bosstm
        BNE bo2
        LDY bossno
        LDA borate-1,Y
        STA bosstm
        LDA bx
        CLC
        ADC #6
        STA shotu
        LDA by
        CLC
        ADC #22
        STA shoty
        LDY bossno
        LDA bostyle-1,Y
        BEQ bo5
        LDA #3                  ; a fan of three
        STA tmp3
        LDA #1
        JSR addeshot
        LDA #255
        JSR addeshot
        LDA #0
        JMP addeshot
bo5:    JSR aim                 ; one, at the player
        JMP addeshot

; 20 characters in row 1: what the boss can still take
bossbar:
        LDY bossno
        LDA #0
        STA tmp2
        LDX #0
bb1:    LDA tmp2
        CMP bosshp
        LDA #CBARF
        BCC bb2
        LDA #CBARE
bb2:    STA screen+50,X
        LDA #2
        STA $D800+50,X
        LDA tmp2
        CLC
        ADC bostep-1,Y
        STA tmp2
        INX
        CPX #20
        BNE bb1
        RTS

; ---------------------------------------------------------------- is the player hit?
touch:  LDA pdead
        ORA pinv
        BEQ to0
        RTS
to0:
        LDX #NES-1
to1:    LDA esh,X
        BEQ to2
        ASL A
        ASL A
        ADC #50
        SEC
        SBC py
        CMP #17
        BCS to2
        LDA esc,X
        ASL A
        ASL A
        ADC #8
        SEC
        SBC px
        CLC
        ADC #4
        CMP #9
        BCS to2
        LDY esc,X               ; take the shot off the screen
        LDA esh,X
        LSR A
        STX tmp
        TAX
        JSR setrow
        LDA #32
        STA (ptr),Y
        LDX tmp
        LDA #0
        STA esh,X
        JMP hurt
to2:    DEX
        BPL to1
        LDX #6
to3:    LDA est,X
        CMP #1
        BNE to4
        LDA sx,X
        SEC
        SBC px
        CLC
        ADC #8
        CMP #17
        BCS to4
        LDA sy,X
        SEC
        SBC py
        CLC
        ADC #13
        CMP #27
        BCS to4
        JSR killenemy
        JMP hurt
to4:    DEX
        BNE to3
        LDA bossst
        CMP #2
        BNE to9
        LDA px
        SEC
        SBC bx
        CLC
        ADC #8
        CMP #28
        BCS to9
        LDA py
        SEC
        SBC by
        CMP #38
        BCS to9
        JMP hurt
to9:    RTS

hurt:   LDA shield
        BEQ hu1
        LDA #0
        STA shield
        LDA #50
        STA pinv
        LDA #3
        JMP sfx
hu1:    LDA #70
        STA pdead
        LDA #1
        STA weapon
        DEC lives
        LDA #6
        JMP sfx

; ---------------------------------------------------------------- what the sprites show
setsprites:
        LDA #0
        STA senab
        LDA px
        STA sx
        LDA py
        STA sy
        LDA pdead
        BEQ ss1
        CMP #38
        BCC ss4
        SEC
        SBC #38
        LSR A
        LSR A
        LSR A
        EOR #3
        CLC
        ADC #SPBANG
        STA sp
        LDA #10
        STA sc
        BNE ss3
ss1:    LDA frame
        LSR A
        LSR A
        AND #1
        CLC
        ADC #SPSHIP
        STA sp
        LDA #SHIPCOL
        LDX shield
        BEQ ss2
        LDA #3
ss2:    STA sc
        LDA pinv
        AND #4
        BNE ss4
ss3:    INC senab
ss4:    LDA pust
        BEQ ss5
        LDA pux
        STA sx+7
        LDA puy
        STA sy+7
        LDA puty
        CLC
        ADC #SPPOW
        STA sp+7
        LDX puty
        LDA pucol,X
        STA sc+7
        LDA senab
        ORA #$80
        STA senab
ss5:    LDA bossst
        BNE ssboss
        LDX #6
ss6:    LDA est,X
        BEQ ss7
        LDA senab
        ORA bits,X
        STA senab
ss7:    DEX
        BNE ss6
        RTS
ssboss: LDA bx
        STA sx+1
        STA sx+3
        CLC
        ADC #12
        STA sx+2
        STA sx+4
        LDA by
        STA sy+1
        STA sy+2
        CLC
        ADC #21
        STA sy+3
        STA sy+4
        LDY bossno
        LDA boptr-1,Y
        LDX #1
ss8:    STA sp,X
        CLC
        ADC #1
        INX
        CPX #5
        BNE ss8
        LDA bocol-1,Y
        LDX bflash
        BEQ ss9
        LDA #1
ss9:    LDX #4
ss10:   STA sc,X
        DEX
        BNE ss10
        LDA bossst
        CMP #3
        BNE ss12
        LDA bosstm              ; bangs all over him
        AND #7
        TAX
        LSR A
        CLC
        ADC #SPBANG
        STA tmp
        LDA bosstm
        LSR A
        LSR A
        LSR A
        AND #3
        TAX
        INX
        LDA tmp
        STA sp,X
        LDA #7
        STA sc,X
ss12:   LDA senab
        ORA #$1E
        STA senab
        RTS

; ---------------------------------------------------------------- sound
; X: song
setsong:
        LDA #MUSICON
        BEQ silence
        STX song
        LDA #0
        STA mstep
        LDA #1
        STA mtick
        LDA songlen,X
        STA mlen
        LDA so1lo,X
        STA m1ptr
        LDA so1hi,X
        STA m1ptr+1
        LDA so2lo,X
        STA m2ptr
        LDA so2hi,X
        STA m2ptr+1
        LDA #LEADAD
        STA $D405
        LDA #LEADSR
        STA $D406
        LDA #BASSAD
        STA $D40C
        LDA #BASSSR
        STA $D40D
        LDA #4
        STA $D40A
        RTS
silence:
        LDA #0
        STA mlen
        STA $D404
        STA $D40B
        RTS

music:  LDA mlen
        BEQ mu9
        LDA pw                  ; the width of the lead's wave wanders
        CLC
        ADC #24
        STA pw
        STA $D402
        BCC mu0
        INC cyc
mu0:    LDA cyc
        AND #3
        CLC
        ADC #6
        STA $D403
        DEC mtick
        BNE mu9
        LDX song
        LDA songtempo,X
        STA mtick
        LDY mstep
        LDA (m1ptr),Y
        BEQ mu1
        TAX
        JSR freq
        STA $D401
        LDA tmp
        STA $D400
        LDA #$40
        STA $D404
        LDA #$41
        STA $D404
        BNE mu2
mu1:    LDA #$40
        STA $D404
mu2:    LDA (m2ptr),Y
        BEQ mu3
        TAX
        JSR freq
        STA $D408
        LDA tmp
        STA $D407
        LDA #$20
        STA $D40B
        LDA #$21
        STA $D40B
mu3:    LDA sfxt                ; a light tick on the off beat when nothing else uses the voice
        BNE mu4
        TYA
        AND #3
        CMP #2
        BNE mu4
        LDA #0
        JSR sfx
mu4:    INC mstep
        LDA mstep
        CMP mlen
        BNE mu9
        LDA #0
        STA mstep
mu9:    RTS

; X: note. A: high byte, tmp: low byte, for this television standard. Keeps Y
freq:   LDA pal
        BEQ fr1
        LDA fpallo,X
        STA tmp
        LDA fpalhi,X
        RTS
fr1:    LDA fntslo,X
        STA tmp
        LDA fntshi,X
        RTS

; A: effect. A higher number may cut off a lower one. Keeps X and Y
sfx:    STA tmp2
        LDA #SOUNDON
        BEQ sf9
        LDA sfxt
        BEQ sf1
        LDA tmp2
        CMP sfxid
        BCC sf9
sf1:    STX sfxsave
        LDX tmp2
        STX sfxid
        LDA sflen,X
        STA sfxt
        LDA sfstart,X
        STA sfxf
        STA $D40F
        LDA sfad,X
        STA $D413
        LDA sfsr,X
        STA $D414
        LDA #0
        STA $D40E
        LDA #8
        STA $D411
        LDA sfwave,X
        STA $D412
        ORA #1
        STA $D412
        LDX sfxsave
sf9:    RTS
sfxsave:
        .byte 0

sfxrun: LDA sfxt
        BEQ sr9
        LDX sfxid
        DEC sfxt
        BNE sr1
        LDA sfwave,X
        STA $D412
        RTS
sr1:    LDA sfxf
        CLC
        ADC sfstep,X
        STA sfxf
        STA $D40F
sr9:    RTS

bits:   .byte 1,2,4,8,16,32,64,128

; ---------------------------------------------------------------- the high score on disk
; Only a disk that has this game's own file is ever written to. Started without a drive, the score lasts until switched off.
hsload: LDA #0
        STA hsok
        LDA $BA                 ; the drive the game came from
        STA hsdev
        CMP #8
        BCC hl0
        CMP #31
        BCC hl5
hl0:    JMP hl9
hl5:    LDA #HSREND-hsname
        LDX #<hsname
        LDY #>hsname
        JSR hsopen
        BCS hl3
        LDX #2
        JSR $FFC6               ; read from file 2
        BCS hl3
        LDY #0
hl1:    STY hsn
        JSR $FFCF
        LDY hsn
        STA hsbuf,Y
        INY
        STY hsn
        JSR $FFB7               ; not 0 behind the last byte, or if something is wrong
        LDY hsn
        CMP #0
        BNE hl2
        CPY #HSLEN
        BNE hl1
hl2:    CPY #HSLEN
        BNE hl3
        LDX #5                  ; is it a file of this game?
hl4:    LDA hsbuf,X
        CMP hsid,X
        BNE hl3
        LDA hsbuf+6,X
        CMP #10
        BCS hl3
        DEX
        BPL hl4
        JSR hssum
        CMP hsbuf+12
        BNE hl3
        INC hsok
        LDA $E4B9               ; "OR": the free Open ROMs KERNAL. Writing a file stops it for good (seen in VICE)
        CMP #$4F
        BNE hl3
        LDA $E4BA
        CMP #$52
        BNE hl3
        INC hsok
hl3:    JSR hsclose
        JSR hsstat
hl9:    LDX #2                  ; the KERNAL gets its zero page back when it has to save
hl8:    LDA $00,X
        STA kernzp,X
        INX
        BNE hl8
        LDA #<nothing           ; RESTORE does nothing, also while the KERNAL works
        STA $0318
        LDA #>nothing
        STA $0319
        RTS

hssave: LDA hsok
        CMP #1
        BEQ hs0
        RTS
hs0:    LDX #TSAVE
        JSR print
        LDX #5
hs1:    LDA hiscore,X
        STA hsbuf+6,X
        DEX
        BPL hs1
        JSR hssum
        STA hsbuf+12
        LDA #0
        STA $D015               ; sprites would disturb the timing on the cable
        STA $D418
        LDX #2
hs2:    LDA $00,X
        STA gamezp,X
        LDA kernzp,X
        STA $00,X
        INX
        BNE hs2
        LDA #$37
        STA $01
        LDA #15                 ; delete the old file
        LDX hsdev
        TAY
        JSR $FFBA
        LDA #HSDEND-hsdel
        LDX #<hsdel
        LDY #>hsdel
        JSR $FFBD
        JSR $FFC0
        PHP
        LDA #15
        JSR $FFC3
        PLP
        BCS hs5                 ; the drive is gone
        LDA #HSWEND-hswname
        LDX #<hswname
        LDY #>hswname
        JSR hsopen
        BCS hs4
        LDX #2
        JSR $FFC9               ; write to file 2
        BCS hs4
        LDY #0
hs3:    STY hsn
        LDA hsbuf,Y
        JSR $FFD2
        LDY hsn
        INY
        CPY #HSLEN
        BNE hs3
hs4:    JSR hsclose
        JSR hsstat
hs5:    SEI
        LDA #$35
        STA $01
        LDX #2
hs6:    LDA $00,X
        STA kernzp,X
        LDA gamezp,X
        STA $00,X
        INX
        BNE hs6
        LDA #$0F
        STA $D418
        LDX #TSAVEROW
        JMP wiperow

; opens file 2. A, X, Y: length and address of the name
hsopen: PHA
        TXA
        PHA
        TYA
        PHA
        LDA #2
        LDX hsdev
        TAY
        JSR $FFBA
        PLA
        TAY
        PLA
        TAX
        PLA
        JSR $FFBD
        JMP $FFC0

hsclose:
        JSR $FFCC
        LDA #2
        JMP $FFC3

; reads the drive's message, which also stops its light from blinking
hsstat: LDA #15
        LDX hsdev
        TAY
        JSR $FFBA
        LDA #0
        JSR $FFBD
        JSR $FFC0
        BCS hx2
        LDX #15
        JSR $FFC6
        BCS hx2
        LDA #64                 ; never longer than this
        STA hsn
hx1:    JSR $FFCF
        JSR $FFB7
        CMP #0
        BNE hx2
        DEC hsn
        BNE hx1
hx2:    JSR $FFCC
        LDA #15
        JMP $FFC3

hssum:  LDX #11
        LDA #$5A
        CLC
hsum1:  ADC hsbuf,X
        DEX
        BPL hsum1
        RTS

hsdel:  .byte $53,$3A,$48,$49,$53,$43,$4F,$52,$45                    ; "S:HISCORE"
HSDEND:
hsname: .byte $48,$49,$53,$43,$4F,$52,$45,$2C,$53,$2C,$52            ; "HISCORE,S,R"
HSREND:
hswname:
        .byte $48,$49,$53,$43,$4F,$52,$45,$2C,$53,$2C,$57            ; "HISCORE,S,W"
HSWEND:

; ---------------------------------------------------------------- GENERATED
