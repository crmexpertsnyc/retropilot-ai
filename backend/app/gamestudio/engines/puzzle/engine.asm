; RetroPilot engine: board puzzle, version 1.3.0. Copyright (c) the RetroPilot authors, MIT license.
; Boards of 20 by 11 cells on the Commodore 64: slide over ice, push crates onto plates, find every gem, reach the way out.
; Each move can be taken back. "model.py" has the same rules: whoever changes one changes the other too.
; The part below "GENERATED" (settings, boards, art, music, texts) is written for each game from its design.
; Written for the assembler in app/library/asm6502.py; 64tass makes the same bytes from it.

; ---------------------------------------------------------------- memory
screen  = $0400
sprptr  = $07F8
tele    = $0340         ; what the game tells a tester (see README.md)
shx     = $0368         ; the sprites of the next picture
shy     = $0370
shhi    = $0378
shp     = $0380
shc     = $0388
shon    = $0390
cells   = $C000         ; the board: what lies on the ground, and 128 for a crate
logat   = $C100         ; what was changed, to take it back: the cell ...
logwas  = $C500         ; ... and what was there. 255 as the cell: a move begins, the player stood there
LOGTOP  = 4             ; pages in each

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
begin   = $1A           ; the board a game starts with, chosen on the title
place   = $1B           ; the cell of the player
way     = $1C           ; 0 up, 1 down, 2 left, 3 right
face    = $1D
crate   = $1E           ; the cell of the crate that moves
pfrom   = $1F
cfrom   = $20
pon     = $21           ; the player is on the way
con     = $22           ; the crate is on the way
busy    = $23           ; a move is not over
prog    = $24           ; how many dots of 16 are done
pace    = $25
gems    = $26           ; still to find
plates  = $27           ; still without a crate
gshow   = $28           ; the gates are drawn: 0 closed, 1 open
eshow   = $29           ; the way out is
rept    = $2A           ; pictures until a held button takes back one more
movesl  = $2B
movesh  = $2C
lnl     = $2D           ; what is in the log
lnh     = $2E
undone  = $2F           ; moves taken back, for a tester
done    = $30           ; boards finished in this game
stars   = $31
to      = $32
rtime   = $33           ; steps of play, for a tester
runold  = $34
mstep   = $35
mtick   = $36
mlen    = $37
song    = $38
sfxt    = $39
sfxid   = $3A
sfxf    = $3B
cellno  = $3C
char    = $3D
what    = $3E
worst   = $3F
drawn   = $40           ; this picture drew much: its time does not count
pw      = $41
cyc     = $42
walk    = $43
opens   = $44
lgp     = $46           ; into the log
lgp2    = $48
score   = $4A           ; 6 digits
hiscore = $50           ; 6 digits
num     = $56           ; 3 digits
opos    = $59           ; how far a sprite is from its cell
tmin    = $5A           ; the clock: minutes, tens of seconds, seconds
tten    = $5B
tone    = $5C
tframe  = $5D           ; steps until the next second
foes    = $5F           ; enemies that still have to go
fcell   = $60
fto     = $61
fway    = $62
caught  = $63           ; pictures until the move is taken back
foeat   = $03A0         ; their cells
pads    = $5E           ; the cells of the two teleporters, EOR: with one of them it gives the other

FLOOR   = 0
WALL    = 1
ICE     = 2
PLATE   = 3
HOLE    = 4
CRACK   = 5
GATE    = 6
WAYOUT  = 7
ARROWS  = 8
GEM     = 12
ICEGEM  = 13
VOID    = 14
PAD     = 15
ENEMY   = 16            ; to 19: one that goes up, down, left, right next
OPENGATE = 20           ; only for drawing
OPENEXIT = 21
CRATES  = 22
INSIDE  = 23            ; a wall with a wall below it

STITLE  = 0
SREADY  = 1
SPLAY   = 2
SCLEAR  = 3
STIMEUP = 4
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
        JSR putsprites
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
stlo:   .byte <dotitle,<doready,<doplay,<doclear,<dotimeup,<dowin,<dopause
sthi:   .byte >dotitle,>doready,>doplay,>doclear,>dotimeup,>dowin,>dopause

; include input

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
        LDA #1                  ; there are no lives to lose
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
        LDA undone
        STA tele+18
        LDA worst
        STA tele+19
        LDA joy
        STA tele+20
        LDX face                ; 0 left, 1 up or down, 2 right
        LDA facex,X
        STA tele+21
        LDA place
        STA tele+22
        LDA movesl
        STA tele+23
        RTS

; ---------------------------------------------------------------- screen
; include row

clear:  LDA #$18                ; characters at $2000, one color each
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

; X: row
wipeall:
        JSR setrow
        LDY #39
        LDA #32
wa1:    STA (ptr),Y
        DEY
        BPL wa1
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

; Y: a cell. Draws its four characters. Keeps Y
drawcell:
        STY cellno
        LDX cells,Y
        TXA
        BPL dc1
        LDX #15                 ; a crate, and its color (8 and more: four colors) says whether it stands on a plate
        CMP #128+PLATE
        BNE dc0
        LDX #13
dc0:    STX what
        LDX #CRATES
        BNE dc6
dc1:    CPX #WALL
        BNE dc2
        TYA                     ; is there a wall below it?
        CLC
        ADC #20
        BCS dc4
        CMP #220
        BCS dc4
        TAY
        LDA cells,Y
        CMP #WALL
        BNE dc4
        LDX #INSIDE
        BNE dc4
dc2:    CPX #GATE
        BNE dc3
        LDA gshow
        BEQ dc4
        LDX #OPENGATE
        BNE dc4
dc3:    CPX #WAYOUT
        BNE dc4
        LDA eshow
        BEQ dc4
        LDX #OPENEXIT
dc4:    LDA tilecol,X
        STA what
        LDY level
        CPX #WALL
        BEQ dc5
        CPX #INSIDE
        BNE dc6
dc5:    LDA lvwall,Y
        STA what
        LDA lvlook,Y            ; front and top of each look, eight characters
        ASL A
        ASL A
        ASL A
        ADC #FIRSTWALL
        CPX #INSIDE
        BNE dc8
        ADC #3                  ; and the carry
        BNE dc8
dc6:    CPX #FLOOR
        BNE dc7
        LDY level
        LDA lvlook,Y
        ASL A
        ASL A
        ADC #FIRSTTILE
        BNE dc8
dc7:    LDA tileat,X
dc8:    STA char
        LDY cellno
        LDA celllo,Y
        STA ptr
        STA cptr
        LDA cellhi,Y
        STA ptr+1
        CLC
        ADC #$D4
        STA cptr+1
        LDX char
        LDY #0
        TXA
        STA (ptr),Y
        INY
        INX
        TXA
        STA (ptr),Y
        INX
        LDY #40
        TXA
        STA (ptr),Y
        INY
        INX
        TXA
        STA (ptr),Y
        LDA what
        STA (cptr),Y
        DEY
        STA (cptr),Y
        LDY #1
        STA (cptr),Y
        DEY
        STA (cptr),Y
        LDY cellno
        RTS

; ---------------------------------------------------------------- the line with the numbers
hudtext:
        LDX #THUD
ht1:    JSR printall
        INX
        CPX #THUD+NHUD
        BNE ht1
        LDX level
        LDA lvtens,X
        STA screen+7
        LDA lvones,X
        STA screen+8
        LDA lvpar,X
        LDY #0
        JSR digits
        LDX #2
ht2:    LDA num,X
        ORA #48
        STA screen+27,X
        DEX
        BPL ht2
        LDX #1
        JSR wipeall
        LDX level
        LDA lvname,X
        TAX
        JSR print
        LDX level
        LDA lvhint,X
        TAX
        JMP print

hud:    LDA movesl
        LDY movesh
        CPY #3                  ; it stops at 999
        BCC hu2
        BNE hu1
        CMP #$E8
        BCC hu2
hu1:    LDA #$E7
        LDY #3
hu2:    JSR digits
        LDX #2
hu3:    LDA num,X
        ORA #48
        STA screen+17,X
        DEX
        BPL hu3
        LDA gems
        CLC
        ADC plates
        LDY #0
        JSR digits
        LDA num+1
        ORA #48
        STA screen+37
        LDA num+2
        ORA #48
        STA screen+38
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
        LDX #0
        STX walk
        JSR setsong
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
        INC walk                ; somebody pushes a crate past
        LDA walk
        CLC
        ADC #24
        LDY #0
        BCC dt2
        INY
dt2:    STA shx
        TYA
        STA shhi
        LDA shx
        CLC
        ADC #18
        STA shx+1
        LDA shhi
        ADC #0
        STA shhi+1
        LDA #186
        STA shy
        STA shy+1
        LDA walk
        LSR A
        LSR A
        LSR A
        AND #1
        CLC
        ADC #SPSIDE
        STA shp
        LDA #SPCRATE
        STA shp+1
        LDA #PCOL
        STA shc
        LDA #7
        STA shc+1
        LDA #1
        STA shon
        STA shon+1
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
dt9:    JSR newfire
        BNE newgame
        RTS

; ---------------------------------------------------------------- the way of a game
newgame:
        LDX #5
        LDA #0
ng1:    STA score,X
        DEX
        BPL ng1
        STA done
        STA undone
        LDA begin
        STA level
        LDX #1
        JSR setsong
goready:
        LDA #SREADY
        STA state
        LDA #100
        STA timer
        JSR wipe
        LDA #$1E                ; characters at $3800, some of them in four colors
        STA $D018
        LDA #$18
        STA $D016
        LDX level
        LDA lvfloor,X
        STA $D022
        LDA lvlight,X
        STA $D023
        JSR hudtext
        JSR setboard
        JMP hud

; the board of this level as its maker drew it
setboard:
        LDX level
        LDA lvdatlo,X
        STA tptr
        LDA lvdathi,X
        STA tptr+1
        LDY #0
sb1:    LDA (tptr),Y
        STA cells,Y
        INY
        CPY #220
        BNE sb1
        LDA lvstart,X
        STA place
        LDA lvmin,X
        STA tmin
        LDA lvten,X
        STA tten
        LDA lvsec,X
        STA tone
        LDA #50
        STA tframe
        JSR showclock
        LDA #0
        STA busy
        STA caught
        STA pon
        STA con
        STA movesl
        STA movesh
        STA lnl
        STA lnh
        STA gshow
        STA eshow
        LDA #1
        STA face
        STA drawn
        LDA #50                 ; the button that began the game takes nothing back
        STA rept
        JSR count
        JSR lampset
        LDY #0
sb2:    JSR drawcell
        INY
        CPY #220
        BNE sb2
        JMP setsprites

; gems to find and plates without a crate
count:  LDX #0
        STX gems
        STX plates
        STX pads
        LDY #220
co1:    LDA cells-1,Y
        CMP #PAD
        BNE co0
        TYA
        TAX
        DEX
        TXA
        EOR pads
        STA pads
        JMP co4
co0:
        CMP #PLATE
        BEQ co3
        CMP #GEM
        BEQ co2
        CMP #ICEGEM
        BNE co4
co2:    INC gems
        BNE co4
co3:    INC plates
co4:    DEY
        BNE co1
        RTS

; how gates and the way out have to look now
lampset:
        LDX #0
        LDA plates
        BNE la1
        INX
la1:    STX gshow
        LDX #0
        LDA plates
        ORA gems
        BNE la2
        INX
la2:    STX eshow
        RTS

; draws gates and the way out again when that has changed
lamps:  LDA gshow
        ASL A
        ORA eshow
        STA opens
        JSR lampset
        LDA gshow
        ASL A
        ORA eshow
        CMP opens
        BEQ la9
        BCC la3
        LDA #4
        JSR sfx
la3:    LDY #219
la4:    LDA cells,Y
        CMP #GATE
        BEQ la5
        CMP #WAYOUT
        BNE la6
la5:    JSR drawcell
la6:    DEY
        CPY #255
        BNE la4
la9:    RTS

doready:
        JSR setsprites
        LDA joyold              ; the stick or the button begins at once
        EOR #$FF
        AND joy
        BNE rd1
        DEC timer
        BNE rd2
rd1:    LDA #SPLAY
        STA state
        LDA joy
        AND #16
        BNE rd2
        JMP doplay
rd2:    RTS

doplay: JSR newstop
        BEQ dp0
        LDA #SPAUSE
        STA state
        LDX #1
        JSR wipeall
        LDX #TPAUSE
        JMP print
dp0:    INC rtime
        LDA caught
        BEQ dp11
        DEC caught
        BNE dp10
        JMP freed
dp11:
        JSR ticking
        LDA state
        CMP #SPLAY
        BNE dp10
        LDA busy
        BEQ dp1
        JSR moving
        LDA busy
        BNE dp9
        LDA state
        CMP #SPLAY
        BNE dp8
dp1:    LDA joy                 ; the button takes back a move, held it goes on
        AND #16
        BEQ dp4
        LDA joyold
        AND #16
        BEQ dp2
        DEC rept
        BNE dp9
        LDA #5
        BNE dp3
dp2:    LDA #20
dp3:    STA rept
        JSR undo
        JMP dp9
dp4:    LDA joyold              ; a new direction counts more than one that is held
        EOR #$FF
        AND joy
        AND #15
        BNE dp5
        LDA joy
        AND #15
        BEQ dp9
dp5:    LDX #0
dp6:    LSR A
        BCS dp7
        INX
        BNE dp6
dp7:    STX way
        STX face
        JSR push
dp9:    JSR setsprites
        JMP hud
dp8:    RTS
dp10:   RTS

dopause:
        JSR newstop
        BNE dz1
        LDA joyold
        EOR #$FF
        AND joy
        TAY
        AND #16
        BNE dz1
        TYA
        LSR A
        BCS dz2                 ; up: this board again
        LSR A
        BCS dz3                 ; down: the title
        RTS
dz1:    LDA #SPLAY
        STA state
        LDA #50                 ; this button press takes nothing back
        STA rept
        LDX #1
        JSR wipeall
        LDX level
        LDA lvname,X
        TAX
        JSR print
        JMP showclock
dz2:    JMP goready
dz3:    JSR record
        JMP gotitle

; ---------------------------------------------------------------- the clock
; 50 steps are a second, also in NTSC
ticking:
        LDA #CLOCK
        BEQ ti9
        DEC tframe
        BNE ti9
        LDA #50
        STA tframe
        DEC tone
        BPL ti1
        LDA #9
        STA tone
        DEC tten
        BPL ti1
        LDA #5
        STA tten
        DEC tmin
ti1:    LDA tmin
        ORA tten
        BNE showclock
        LDA tone
        BEQ timeup
        LDA #0                  ; the last ten seconds can be heard
        JSR sfx
showclock:
        LDA #CLOCK
        BEQ ti9
        LDA tmin
        ORA #48
        STA screen+75
        LDA #58
        STA screen+76
        LDA tten
        ORA #48
        STA screen+77
        LDA tone
        ORA #48
        STA screen+78
        LDX #7
        LDA tmin
        ORA tten
        BNE sh1
        LDX #2
sh1:    STX $D800+75
        STX $D800+76
        STX $D800+77
        STX $D800+78
ti9:    RTS

timeup: LDA #STIMEUP
        STA state
        LDA #120
        STA timer
        LDX #1
        JSR wipeall
        LDX #TTIME
        JSR print
        LDA #6
        JMP sfx

; the board from its beginning. Nothing else is lost
dotimeup:
        LDA timer
        CMP #100                ; not at once: somebody may still be hitting the button
        BCS tu1
        JSR newfire
        BNE tu2
tu1:    DEC timer
        BNE ti9
tu2:    JMP goready

; ---------------------------------------------------------------- the rules
; the player wants to go to the next cell this way
push:   LDX way
        LDA place
        CLC
        ADC delta,X
        STA to
        TAY
        LDA cells,Y
        BPL pu2
        TYA                     ; a crate: what is behind it?
        STA crate
        CLC
        ADC delta,X
        TAY
        LDA cells,Y
        JSR carries
        BCC pu8
        JSR logmove
        JSR cratestep
        LDA #2
        JSR sfx
        JMP pu3
pu2:    JSR walks
        BCC pu8
        JSR logmove
        LDA #0
        JSR sfx
pu3:    JSR playerstep
        LDA #1
        STA busy
        LDA #2
        STA pace
        LDA #0
        STA prog
        INC movesl
        BNE pu9
        INC movesh
        RTS
pu8:    LDA joyold              ; blocked. It sounds once
        EOR #$FF
        AND joy
        AND #15
        BEQ pu9
        LDA #6
        JSR sfx
pu9:    RTS

; A: what is in a cell. Carry: the player can step on it, going this way. Keeps Y
walks:  CMP #128
        BCS wk0
        TAX
        LDA enter,X
        BEQ wk1
        BMI wk2
        CMP #1
        BEQ wk0
        SEC                     ; 2 to 5: arrows
        SBC #2
        CMP way
        BEQ wk1
wk0:    CLC
        RTS
wk2:    LDA plates              ; a gate
        BNE wk0
wk1:    SEC
        RTS

; A: what is in a cell. Carry: a crate can go there
carries:
        CMP #FLOOR
        BEQ wk1
        CMP #ICE
        BEQ wk1
        CMP #PLATE
        BEQ wk1
        CMP #HOLE
        BEQ wk1
        CLC
        RTS

; the crate goes one cell on. The picture follows
cratestep:
        LDX way
        LDY crate
        STY cfrom
        LDA cells,Y
        AND #127
        CMP #PLATE
        BNE cs1
        INC plates
cs1:    JSR setcell
        JSR drawcell
        LDX way
        TYA
        CLC
        ADC delta,X
        STA crate
        TAY
        LDA cells,Y
        CMP #HOLE
        BNE cs2
        LDA #FLOOR              ; it fills the hole
        BEQ cs4
cs2:    CMP #PLATE
        BNE cs3
        DEC plates
cs3:    ORA #128
cs4:    JSR setcell
        LDA #1
        STA con
        RTS

; the player goes one cell on, and what was cracked breaks behind them
playerstep:
        LDY place
        STY pfrom
        LDA cells,Y
        CMP #CRACK
        BNE sp1
        LDA #HOLE
        JSR setcell
        JSR drawcell
sp1:    LDX way
        LDA place
        CLC
        ADC delta,X
        STA place
        TAY
        LDA cells,Y
        CMP #GEM
        BEQ sp2
        CMP #ICEGEM
        BNE sp4
        LDA #ICE
        BNE sp3
sp2:    LDA #FLOOR
sp3:    JSR setcell
        DEC gems
        LDA #1
        JSR sfx
sp4:    LDA #1
        STA pon
        RTS

; the picture between two cells, and what comes after the second one
moving: INC walk
        LDA prog
        CLC
        ADC pace
        STA prog
        CMP #16
        BCS mo1
        RTS
mo1:    LDA pon
        BEQ mo2
        LDY place
        JSR drawcell
mo2:    LDA con
        BEQ mo5
        LDY crate
        JSR drawcell
        LDA cells,Y
        BPL mo3                 ; it fell into the hole
        CMP #128+PLATE
        BEQ mo3
        CMP #128+ICE
        BNE mo4
        LDX way                 ; on ice it goes on
        TYA
        CLC
        ADC delta,X
        TAY
        LDA cells,Y
        JSR carries
        BCC mo4
        JSR cratestep
        JMP mo5
mo3:    LDA #3
        JSR sfx
mo4:    LDA #0
        STA con
mo5:    JSR lamps
        LDA pon
        BEQ mo7
        LDY place
        LDA cells,Y
        CMP #ICE
        BNE mo8
        LDX way
        TYA
        CLC
        ADC delta,X
        TAY
        LDA cells,Y
        JSR walks
        BCC mo6
        JSR playerstep
        JMP mo7
mo8:    CMP #PAD                ; on a teleporter: now they stand on the other one
        BNE mo6
        TYA
        EOR pads
        STA place
        LDA #4
        JSR sfx
mo6:    LDA #0
        STA pon
mo7:    LDA #0
        STA prog
        LDA #4                  ; sliding is faster
        STA pace
        LDA pon
        ORA con
        STA busy
        BNE mo9
        LDY place
        LDA cells,Y
        CMP #WAYOUT
        BNE mo10
        LDA plates
        ORA gems
        BNE mo10
        JMP goclear
mo10:   LDA #ENEMIES
        BNE patrol
mo9:    RTS

; everything has come to rest: now each enemy goes one cell on, over floor only. Where it can't, it turns round and goes the
; other way, if it can. The first cell of the board comes first, as in model.py
patrol: LDX #0
        LDY #219
pa1:    LDA cells,Y
        CMP #ENEMY
        BCC pa2
        CMP #ENEMY+4
        BCS pa2
        TYA
        STA foeat,X
        INX
pa2:    DEY
        CPY #255
        BNE pa1
        STX foes
pa3:    DEC foes
        BMI pa4
        LDX foes
        LDY foeat,X
        STY fcell
        LDA cells,Y
        AND #3
        JSR foestep
        BCS pa3
        LDA fway
        EOR #1
        JSR foestep
        JMP pa3
pa4:    LDY place
        LDA cells,Y
        CMP #ENEMY
        BCC pa5
        CMP #ENEMY+4
        BCS pa5
        LDA #60                 ; it got the player
        STA caught
        STA busy
        LDX #1
        JSR wipeall
        LDX #TCAUGHT
        JSR print
        LDA #6
        JSR sfx
pa5:    RTS

; A: the way. Carry: it went there
foestep:
        STA fway
        TAX
        LDA fcell
        CLC
        ADC delta,X
        TAY
        LDA cells,Y
        BNE fs1                 ; only floor is 0
        STY fto
        LDY fcell
        LDA #FLOOR
        JSR setcell
        JSR drawcell
        LDY fto
        LDA fway
        ORA #ENEMY
        JSR setcell
        JSR drawcell
        SEC
        RTS
fs1:    CLC
        RTS

; the move that went wrong is taken back
freed:  LDA #0
        STA busy
        LDA #50                 ; the button, if it is held, takes back no more
        STA rept
        LDX #1
        JSR wipeall
        LDX level
        LDA lvname,X
        TAX
        JSR print
        JSR showclock
        JSR undo
        JSR setsprites
        JMP hud

; ---------------------------------------------------------------- taking back
; A: new, Y: cell. Notes what was there. Keeps Y
setcell:
        STA what
        LDA cells,Y
        STA tmp
        LDA what
        STA cells,Y
        TYA
        LDX tmp
; A: cell or 255, X: what was there
logput: PHA
        JSR logptr
        TXA
        STY tmp
        LDY #0
        STA (lgp2),Y
        PLA
        STA (lgp),Y
        INC lnl
        BNE lp1
        INC lnh
lp1:    LDY tmp
        RTS

; a move begins. When the log is nearly full, what is older is forgotten
logmove:
        LDA lnh
        CMP #LOGTOP-1
        BCC lm1
        LDA lnl
        CMP #150
        BCC lm1
        LDA #0
        STA lnl
        STA lnh
lm1:    LDX place
        LDA #255
        BNE logput

; where the next note goes
logptr: LDA lnl
        STA lgp
        STA lgp2
        LDA lnh
        CLC
        ADC #>logat
        STA lgp+1
        LDA lnh
        CLC
        ADC #>logwas
        STA lgp2+1
        RTS

undo:   LDA lnl
        ORA lnh
        BNE un1
        LDA #6
        JMP sfx
un1:    LDA lnl
        BNE un2
        DEC lnh
un2:    DEC lnl
        JSR logptr
        LDY #0
        LDA (lgp2),Y
        STA tmp
        LDA (lgp),Y
        TAY
        LDA tmp
        CPY #255
        BEQ un3
        STA cells,Y
        JSR drawcell
        JMP un1
un3:    STA place
        INC undone
        LDA movesl
        BNE un4
        DEC movesh
un4:    DEC movesl
        LDA #1
        STA drawn
        STA face
        JSR count
        JSR lamps
        LDA #0
        JMP sfx

; ---------------------------------------------------------------- the end of a board
goclear:
        LDA #SCLEAR
        STA state
        LDA #250
        STA timer
        INC done
        LDX #1                  ; one star, two when it was nearly the shortest way, three when it was
        LDY level
        LDA movesh
        BNE gc2
        LDA lvtwo,Y
        CMP movesl
        BCC gc2
        INX
        LDA lvpar,Y
        CMP movesl
        BCC gc2
        INX
gc2:    STX stars
        LDX #2                  ; a thousand points for each
        LDA stars
        CLC
        ADC score+2
gc3:    CMP #10
        BCC gc4
        SBC #10
        STA score,X
        DEX
        LDA score,X
        ADC #0                  ; carry is set
        JMP gc3
gc4:    STA score,X
        LDA #5
        JSR sfx
        JSR clear
        LDX #TCLEAR
        JSR printall
        LDX level
        LDA lvname,X
        TAX
        JSR print
        LDX #TMOVES
        JSR print
        LDX #TBEST
        JSR print
        LDA movesl
        LDY movesh
        JSR digits
        LDX #2
gc5:    LDA num,X
        ORA #48
        STA screen+503,X
        DEX
        BPL gc5
        LDX level
        LDA lvpar,X
        LDY #0
        JSR digits
        LDX #2
gc6:    LDA num,X
        ORA #48
        STA screen+583,X
        DEX
        BPL gc6
        LDX #0                  ; the stars, twice as wide as a letter
gc7:    LDY #11
        CPX stars
        BCS gc8
        LDY #7
gc8:    TXA
        PHA
        STY tmp
        ASL A
        ASL A
        TAY
        LDX #0
gc9:    LDA starch,X
        STA screen+735,Y
        LDA starch+2,X
        STA screen+775,Y
        LDA tmp
        STA $D800+735,Y
        STA $D800+775,Y
        INY
        INX
        CPX #2
        BNE gc9
        PLA
        TAX
        INX
        CPX #3
        BNE gc7
        JMP cheer

doclear:
        LDA joy                 ; they look where the stick points
        AND #15
        BEQ cl0
        LDX #255
cl4:    INX
        LSR A
        BCC cl4
        STX face
cl0:    JSR cheer
        LDA timer
        CMP #238                ; not at once: somebody may still be hitting the button
        BCS cl1
        JSR newfire
        BNE cl2
cl1:    LDA frame               ; time to read
        AND #1
        BNE cl3
        DEC timer
        BNE cl3
cl2:    INC level
        LDA level
        CMP #NLEVELS
        BEQ gowin
        JMP goready
cl3:    RTS

; the player jumps for joy
cheer:  LDA frame
        LSR A
        LSR A
        AND #7
        TAY
        LDA hop,Y
        CLC
        ADC #100
        STA shy
        LDA #172
        STA shx
        LDA #0
        STA shhi
        LDA #SPHAPPY
        STA shp
        LDA #PCOL
        STA shc
        LDA #1
        STA shon
        RTS

gowin:  DEC level
        LDA #SWIN
        STA state
        JSR clear
        LDX #TWIN
gw1:    JSR printall
        INX
        CPX #TWIN+NWIN
        BNE gw1
        LDX #0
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
        JSR better
        BCC ge1
        LDX #THIGH
        JSR print
ge1:    JMP record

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
        LDA frame
        BNE ov3
        LDA frameh
        AND #3
        BNE ov3
ov4:    LDA #0
        STA begin
        JMP gotitle
ov3:    RTS

; ---------------------------------------------------------------- what the sprites show
setsprites:
        LDX #0                  ; the player
        LDY place
        LDA pon
        JSR spot
        LDA pon
        BEQ se2
        LDY place               ; sliding, nobody walks
        LDA pace
        CMP #4
        BEQ se2
        LDA prog
        AND #8
        BEQ se2
        LDA #1
se2:    LDX face
        CLC
        ADC facepic,X
        STA shp
        LDA #PCOL
        STA shc
        LDA #1
        STA shon
        LDA con
        STA shon+1
        BEQ se9
        LDX #1                  ; the crate
        LDY crate
        JSR spot
        LDA #SPCRATE
        STA shp+1
        LDA #7
        STA shc+1
se9:    RTS

; X: sprite, Y: its cell, A: not 0 while it is still on the way there
spot:   STA opos
        CMP #0
        BEQ so2
        LDA #16
        SEC
        SBC prog
        STA opos
so2:    LDA cellx,Y
        STA shx,X
        LDA cellxh,Y
        STA shhi,X
        LDA celly,Y
        STA shy,X
        LDY opos
        BEQ so9
        LDA way
        BNE so3
        LDA shy,X               ; up: it comes from below
        CLC
        ADC opos
        STA shy,X
so9:    RTS
so3:    CMP #1
        BNE so4
        LDA shy,X
        SEC
        SBC opos
        STA shy,X
        RTS
so4:    CMP #2
        BNE so5
        LDA shx,X
        CLC
        ADC opos
        STA shx,X
        BCC so9
        INC shhi,X
        RTS
so5:    LDA shx,X
        SEC
        SBC opos
        STA shx,X
        BCS so9
        DEC shhi,X
        RTS

delta:  .byte 236,20,255,1
facex:  .byte 1,1,0,2
facepic:
        .byte SPUP,SPDOWN,SPSIDE+NPICS,SPSIDE
; 0 can be entered, 1 not, 2 to 5 only this way, 255 when all plates are down
enter:  .byte 0,1,0,0,1,0,255,0,2,3,4,5,0,0,1,0,1,1,1,1
hop:    .byte 0,252,249,247,246,247,249,252
starch: .byte 90,91,92,93
mark1:  .byte $52,$50,$47,$53,1

; ---------------------------------------------------------------- sound
; include sound

; ---------------------------------------------------------------- the high score on disk
; include disk

; ---------------------------------------------------------------- GENERATED
