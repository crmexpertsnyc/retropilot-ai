; RetroPilot engine: platformer, version 1.5.0. Copyright (c) the RetroPilot authors, MIT license.
; Run and jump through levels of several screens on the Commodore 64: find the keys, reach the door. The screens change when
; the player walks out at the side, or the picture follows the player: "; if scroll" and "; if rooms" mark what only one of
; the two needs, "scroll.asm" has the rest. "model.py" moves in the same way, step by step: whoever
; changes the way things move here changes it there too.
; The part below "GENERATED" (settings, levels, art, music, texts) is written for each game from its design.
; Written for the assembler in app/library/asm6502.py; 64tass makes the same bytes from it.

; ---------------------------------------------------------------- memory
screen  = $0400
sprptr  = $07F8
tele    = $0340         ; what the game tells a tester (see README.md)
rooms   = $C200         ; the screens of this level, one page each: 20 by 11 cells. What was taken is gone here

hsbuf   = $CD00         ; the file with the high score, see disk.asm
hsok    = $CD20
hsdev   = $CD21
hsn     = $CD22
gamezp  = $CE00
kernzp  = $CF00
HSLEN   = 13

; enemies and moving platforms: six in a screen. x counts in steps of 2 dots, y is the line of the feet. Of a moving platform
; y is its upper edge; it is 24 steps wide, and exf of a lift belongs to y
; if scroll
; When the level scrolls, all enemies of the level are here and always move: x counts from the left edge of their screen
est     = $C900
ek      = $C920
exf     = $C940
ex      = $C960
ey      = $C980
eyb     = $C9A0
edir    = $C9C0
eat     = $C9E0
erm     = $CA00         ; their screen
elx     = $CA20         ; x as the player has it
evis    = $CA40         ; not 0: near enough for that
colchr  = $CA60         ; a column of the picture: characters and colors
colcol  = $CA80
; those in the picture, for the sprites
sst     = $C000
sk      = $C008
sxf     = $C010
sx      = $C018
sy      = $C020
sdir    = $C030
; else
est     = $C000         ; 0 none, 1 there, 2 and more: beaten, and how long that is still shown
ek      = $C008         ; 0 walker, 1 jumper, 2 flyer, 3 spiky, 4 a platform moving sideways, 5 a lift
exf     = $C010
ex      = $C018
ey      = $C020
eyb     = $C028         ; where a jumper stands and a flyer flies
edir    = $C030         ; 0 right, 1 left
eat     = $C038         ; its cell
elx     = ex            ; these names only differ in games that scroll
sst     = est
sk      = ek
sxf     = exf
sx      = ex
sy      = ey
sdir    = edir
fcell   = cell
; endif
; what the sprites show
shx     = $C040
shhi    = $C048
shy     = $C050
shp     = $C058
shc     = $C060
shon    = $C068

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
px      = $1B           ; the middle of the player, in steps of 2 dots
pxf     = $1C
py      = $1D           ; the line below the feet, 0 to 176
pyf     = $1E
vy      = $1F           ; with a sign
vyf     = $20
ground  = $21
jumping = $22           ; still going up because the button is held
jbuf    = $23           ; the button was pressed a moment ago
coyote  = $24           ; the ground ended a moment ago
face    = $25           ; 0 right, 1 left
walk    = $26
pdead   = $27
safe    = $28           ; nothing happens to the player for a moment
rm      = $29           ; the screen of the level
lastrm  = $2A
keys    = $2B           ; still to find
coins   = $2C           ; still there
got     = $2D           ; found in this game, for a tester
beaten  = $2E
nx      = $2F
nxf     = $30
oldy    = $31
enx     = $32           ; where the player came in
eny     = $33
enface  = $34
mstep   = $35
mtick   = $36
mlen    = $37
song    = $38
sfxt    = $39
sfxid   = $3A
sfxf    = $3B
mptr    = $3C           ; the cells of this screen
time    = $3E
ticks   = $3F
rtime   = $40           ; steps since the screen was entered
cellno  = $41
what    = $42
hiflag  = $43
runold  = $44
worst   = $45
pw      = $46
cyc     = $47
score   = $48           ; 6 digits
hiscore = $4E           ; 6 digits
num     = $54           ; 3 digits
drawn   = $57           ; this picture drew a whole screen: its time does not count
tile    = $58
probe   = $59
thtile  = $5A           ; where the tiles of this theme begin
thcol   = $5B           ; and its colors
dcol    = $5C
keepx   = $5D
late    = $5E           ; the time was over: begin the level again
allgot  = $5F           ; every coin was found
climb   = $60           ; on a ladder
ride    = $61           ; 0, or the number of the moving platform below the feet, from 1
atl     = $62           ; there is a ladder at the feet
wide    = $63           ; the sprites of double width
; the boss: it waits in the last screen and has sprite 7 for itself
bhp     = $64           ; hits it still takes; 0: beaten, or there is none
bon     = $65           ; it is in this screen
bx      = $66           ; as the enemies have them
bxf     = $67
by      = $68
byb     = $69
bdir    = $6A           ; 0 right, 1 left
bt      = $6B           ; 0 to 111 it walks, to 143 it warns, to 191 it leaps
bstun   = $6C           ; it was hit: for a moment nothing happens
bspeed  = $6D
bmax    = $6E           ; the hits at the beginning of the level
; if heroes
hero    = $8E           ; who plays
hcol    = $8F
herowait = $CD23        ; the pictures to the left are still to come
; endif
; if scroll
; only when the level scrolls. The player counts x from the left edge of the column "cam"
cam     = $70           ; the first column of blocks in the picture
camf    = $71           ; and how far that has gone out of it, 0 to 7 steps
camax   = $72
endx    = $73           ; how far the player can go
bufsel  = $74           ; the picture shown: 0 at $0400, 1 at $3400
prep    = $75           ; parts of the next picture that are ready: 2 is all of it
pdir    = $76           ; the side it is for: 0 right, 1 left
commit  = $77           ; 1, 2: show it now, it goes to the right, to the left
busy    = $78
fptr    = $79           ; the screen of an enemy
dptr    = $7B           ; the column that is drawn
half    = $7D
prow    = $7E
slot    = $7F
steps   = $80
moved   = $81
sp16    = $82           ; for the part below the numbers
sp18    = $83
split   = $84
cpc     = $85           ; where the player goes on: column
cprm    = $86           ; and screen
blx     = $87
bvx     = $88
bvis    = $89
colno   = $8A
bptr    = $8B           ; what is far away in a column
bdptr   = $90           ; and in this level
spback  = $92           ; the color behind everything
; else
blx     = bx
bvx     = bx
; endif
; if two
twop    = $93           ; two players take turns
who     = $94           ; whose turn it is: 0 or 1
resume  = $95           ; the level goes on where this player left it
picks   = $96           ; on the title: player 2 chooses now
firsthero = $97         ; who player 1 chose
; endif
; if throws
thx     = $98           ; what was thrown: x as the player has it, line, side, and how long it still flies; 0: nothing
thy     = $99
thd     = $9A
tht     = $9B
thrm    = $9C           ; the screen it is in
; endif

WALL    = 1
THIN    = 2
SPIKES  = 3
COIN    = 4
KEYC    = 5
DOOR    = 6
SPRING  = 7
HEART   = 8
BWARN   = 112
BLEAP   = 144
BEND    = 192
LADDER  = 9
FOES    = 10
LIFTS   = 4             ; kinds from here on are moving platforms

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
clrram: STA est,X
        INX
        BNE clrram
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
        LDA #0
        STA $D020
        STA $D015
        STA $D01D
        STA $D01B
        LDA #$80                ; the boss is of double height
        STA $D017
        LDA #$FF
        STA $D01C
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
        LDX #4                  ; "RPGS", version 1
mark:   LDA mark1,X
        STA tele,X
        DEX
        BPL mark
        JSR gotitle

; ---------------------------------------------------------------- main loop
main:   JSR waitframe
        JSR putsprites
; if scroll
        JSR scrolled
; endif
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
; if scroll
        STA sprptr+$3000,X
; endif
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
        LDA wide
        STA $D01D
; if throws
        AND #$80                ; only the boss is of double height, not what flies in its sprite
        STA $D017
; endif
        RTS

runstate:
        LDX state
        LDA stlo,X
        STA tptr
        LDA sthi,X
        STA tptr+1
        JMP (tptr)
stlo:   .byte <dotitle,<doready,<doplay,<doclear,<doover,<doover,<dopause
sthi:   .byte >dotitle,>doready,>doplay,>doclear,>doover,>doover,>dopause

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
        LDA state               ; only while playing: drawing a screen takes longer and does no harm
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
        LDA got
        STA tele+17
        LDA beaten
        STA tele+18
        LDA worst
        STA tele+19
        LDA joy
        STA tele+20
        LDA px
        STA tele+21
        LDA py
        STA tele+22
        LDA rm
        STA tele+23
        RTS

; ---------------------------------------------------------------- screen
; include row

clear:
; if scroll
        JSR splitoff
; endif
        LDA #$18                ; characters at $2000, one color each
        STA $D018
        LDA #$08
        STA $D016
        LDX #0
        STX $D021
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
        STA wide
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

; A: a number. Gives three digits in num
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

; ---------------------------------------------------------------- the screens of a level
; A: x in steps, Y: line. Gives what is there in A and its number in Y. Keeps X. Below and above the screen there is nothing
cell:   LSR A
        LSR A
        LSR A
        STA tmp
        TYA
        LSR A
        LSR A
        LSR A
        LSR A
; if scroll
        CMP #11
        BCS ce9
        LDY tmp
        ADC col11,Y
        TAY
        LDA (mptr),Y
        RTS
ce9:    LDY #255
        LDA #0
        RTS
; else
        TAY
        LDA row20,Y
        CLC
        ADC tmp
        TAY
        LDA (mptr),Y
        RTS
; endif

; takes the screens of the level apart: two cells in a byte
unpack: LDX level
        LDA lvrooms,X
        STA lastrm
        DEC lastrm
        LDA lvdatlo,X
        STA tptr
        LDA lvdathi,X
        STA tptr+1
        LDA #0
        STA keys
        STA coins
        STA ptr
        STA tmp3
        LDA #>rooms
        STA ptr+1
un1:
; if rooms
        LDY #0
        LDA #0
un2:    STA (ptr),Y
        INY
        BNE un2
; endif
        LDX #0                  ; X: byte
un3:    STX tmp2
        TXA
        TAY
        LDA (tptr),Y
        PHA
        LSR A
        LSR A
        LSR A
        LSR A
        JSR uncell
        PLA
        AND #15
        JSR uncell2
        LDX tmp2
        INX
        CPX #110
        BNE un3
        LDA tptr
        CLC
        ADC #110
        STA tptr
        BCC un4
        INC tptr+1
un4:
; if scroll
        LDA ptr                 ; one screen right behind the other, column by column
        CLC
        ADC #220
        STA ptr
        BCC un5
        INC ptr+1
un5:
; else
        INC ptr+1
; endif
        INC tmp3
        LDA lastrm
        CMP tmp3
        BCS un1
        RTS
; A: what is in the first or the second cell of the byte tmp2
uncell: TAX
        LDA tmp2
        ASL A
        TAY
        TXA
        JMP uc1
uncell2:
        TAX
        LDA tmp2
        ASL A
        TAY
        INY
        TXA
uc1:    STA (ptr),Y
        CMP #KEYC
        BNE uc2
        INC keys
uc2:    CMP #COIN
        BNE uc3
        INC coins
uc3:    RTS

; if rooms
; shows the screen rm, and its enemies begin at their places
drawroom:
        LDA #1
        STA drawn
        LDA #0
        STA mptr
        STA rtime
        LDA rm
        CLC
        ADC #>rooms
        STA mptr+1
        LDX #7
        LDA #0
dr1:    STA est,X
        STA shon,X
        DEX
        BPL dr1
        STA bon
        LDX rm
        CPX lastrm
        BNE dr1a
        LDA bhp
        BEQ dr1a
        JSR addboss
dr1a:   LDY #0
dr2:    STY cellno
        JSR drawcell
        LDY cellno
        LDA (mptr),Y
        CMP #FOES
        BCC dr3
        JSR addfoe
dr3:    LDY cellno
        INY
        CPY #220
        BNE dr2
        LDX #24                 ; the last row goes on with the ground of the cells above it
        JSR setrow
        LDX #0
dr4:    TXA
        CLC
        ADC #200
        TAY
        LDA (mptr),Y
        LDY dtwice,X
        CMP #WALL
        BNE dr5
        LDA thtile
        CLC
        ADC #4                  ; the inside of the ground
        STA (ptr),Y
        INY
        ADC #1
        STA (ptr),Y
        STY tmp
        LDY thcol
        LDA thcols+1,Y
        LDY tmp
        STA (cptr),Y
        DEY
        STA (cptr),Y
        JMP dr6
dr5:    LDA #32
        STA (ptr),Y
        INY
        STA (ptr),Y
dr6:    INX
        CPX #20
        BNE dr4
        RTS

; endif
; A: kind and 10, cellno: where
addfoe: SEC
        SBC #FOES
        STA what
        LDX #0
af1:    LDA est,X
        BEQ af2
        INX
        CPX #NFOE
        BNE af1
        RTS
af2:    INC est,X
        LDA what
        STA ek,X
        LDA cellno
        STA eat,X
        LDY #0                  ; row and column
af3:    CMP #20
        BCC af4
        SBC #20
        INY
        BNE af3
af4:    ASL A
        ASL A
        ASL A
        ADC #4
        STA ex,X
        LDA #0
        STA exf,X
        TYA
        ASL A
        ASL A
        ASL A
        ASL A
        ADC #16
        LDY what
        CPY #LIFTS
        BCC af5
        SBC #16                 ; a platform: its upper edge. It begins to the right or up
af5:    STA ey,X
        STA eyb,X
        LDA #0
        CPY #LIFTS
        BCS af6
        TXA                     ; every other enemy begins to the left
        AND #1
af6:    STA edir,X
        RTS

; if rooms
; Y: a cell of this screen. Draws its four characters
drawcell:
        STY cellno
        LDA (mptr),Y
        CMP #WALL
        BNE dc1
        TYA                     ; ground: is there ground above it?
        SEC
        SBC #20
        BCC dc0
        TAY
        LDA (mptr),Y
        CMP #WALL
        BEQ dc0
        LDX #0
        BEQ dctheme
dc0:    LDX #1
        BNE dctheme
dc1:    CMP #THIN
        BNE dc2
        LDX #2
; X: one of the four tiles of the theme
dctheme:
        TXA
        CLC
        ADC thcol
        TAY
        LDA thcols,Y
        STA what
        TXA
        ASL A
        ASL A
        CLC
        ADC thtile
        JMP dcput
dc2:    BCC dc4                 ; nothing
        CMP #LADDER
        BNE dc2a
        LDA #11
        BNE dc3
dc2a:
        CMP #HEART+1
        BCS dc4
        CMP #DOOR
        BNE dc3
        LDA keys
        ORA bhp
        BNE dc2b
        LDA #9                  ; the open door
        BNE dc3
dc2b:   LDA #DOOR
dc3:    TAX
        LDA tilecol,X
        STA what
        LDA tileat,X
        JMP dcput
dc4:    TYA                     ; nothing: perhaps the upper part of a door, or something far away
        CLC
        ADC #20
        CMP #220
        BCS dc5
        TAY
        LDA (mptr),Y
        CMP #DOOR
        BNE dc5
        LDA #10
        BNE dc3
dc5:    LDA rm
        ASL A
        ASL A
        ASL A
        ADC rm
        ADC cellno
        ADC level
        TAY
        LDX #3
        LDA fartab,Y
        BNE dctheme
        LDA #32
        STA tile
        LDA #0
        STA dcol
        BEQ dcput2
dcput:  STA tile
        LDA #1
        STA dcol
dcput2: LDA cellno              ; its place: row times 2 and 2, column times 2
        LDX #0
dq1:    CMP #20
        BCC dq2
        SBC #20
        INX
        BNE dq1
dq2:    ASL A
        STA tmp
        TXA
        ASL A
        TAX
        INX
        INX
        LDA scrlo,X
        CLC
        ADC tmp
        STA ptr
        STA cptr
        LDA scrhi,X
        ADC #0
        STA ptr+1
        ADC #$D4
        STA cptr+1
        LDY #0
        JSR dqpair
        LDY #40
dqpair: LDA tile
        STA (ptr),Y
        CLC
        ADC dcol
        STA tile
        LDA what
        STA (cptr),Y
        INY
        LDA tile
        STA (ptr),Y
        CLC
        ADC dcol
        STA tile
        LDA what
        STA (cptr),Y
        RTS

; endif
; ---------------------------------------------------------------- the line with the numbers
hudtext:
        LDX #THUD
ht1:    JSR printall
        INX
        CPX #THUD+NHUD
        BNE ht1
; if two
        JSR whose
; endif
        LDX level
        LDA lvtens,X
        STA screen+17
        LDA lvones,X
        STA screen+18
        LDA #45
        STA screen+19
levelname:
        LDX #1
        JSR wipeall
        LDX level
        LDA lvname,X
        TAX
        JMP print

hud:
; if scroll
        LDA busy                ; the colors have just moved: the numbers can wait for the next picture
        BNE hu5
; endif
        LDX #5
hu1:    LDA score,X
        ORA #48
        STA screen+7,X
        DEX
        BPL hu1
        LDA rm
        CLC
        ADC #49
        STA screen+20
        LDA keys
        ORA #48
        STA screen+27
        LDA lives
        ORA #48
        STA screen+39
        LDA time
        JSR digits
        LDX #2
hu2:    LDA num,X
        ORA #48
        STA screen+34,X
        DEX
        BPL hu2
        LDA bmax                ; the hits of the boss, as long as it is there
        BEQ hu5
        LDX #0
hu3:    LDY #32
        LDA bon
        BEQ hu4
        CPX bhp
        BCS hu4
        LDY #85
hu4:    TYA
        STA screen+73,X
        LDA #7
        STA $D800+73,X
        INX
        CPX #6
        BNE hu3
hu5:    RTS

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
        STA screen+381,X
        DEX
        BPL tt3
; if heroes
        JSR heroshow
; endif
; if two
        LDA #0
        STA picks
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
        LDX #4                  ; the player and the four enemies
dt2:    LDA titlex,X
        STA shx,X
        LDA titlehi,X
        STA shhi,X
        LDA #176
        STA shy,X
        LDA frame
        LSR A
        LSR A
        LSR A
        AND #1
        CLC
        ADC titlesp,X
        STA shp,X
        LDA titlecol,X
        STA shc,X
        LDA titleon,X
        STA shon,X
        DEX
        BPL dt2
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
; if heroes
        JSR heropick
; endif
; if two
        JSR choose
        JSR fired
; else
        JSR newfire
; endif
        BNE newgame
        RTS

; ---------------------------------------------------------------- the way of a game
newgame:
; if heroes
        JSR heroleft
; endif
        LDX #5
        LDA #0
ng1:    STA score,X
        DEX
        BPL ng1
        STA got
        STA beaten
        LDA #FIRSTLEVEL         ; not 0 only in a copy made to try one level
        STA level
        LDA #NLIVES
        STA lives
; if two
        JSR deal
; endif
goready:
; if moves
        JSR moveready
; endif
        LDA #SREADY
        STA state
        LDA #100
        STA timer
        JSR clear
        LDA #$1E                ; characters at $3800, some of them in four colors
        STA $D018
        LDA #$18
        STA $D016
        LDX level
        LDA lvtheme,X           ; 0, 1, 2 ...
        TAY
        LDA thback,Y
        STA $D021
        LDA thmc1,Y
        STA $D022
        LDA thmc2,Y
        STA $D023
        TYA
        ASL A
        ASL A
        STA thcol
        ASL A
        ASL A
        CLC
        ADC #FIRSTTHEME
        STA thtile
        JSR unpack
        LDX level
        LDA lvbosshp,X
        STA bhp
        STA bmax
        LDA lvbosssp,X
        STA bspeed
        LDA #0
        STA allgot
; if secrets
        STA secf
        STA insec
; endif
; if two
        JSR goeson
; else
        JSR fromstart
; endif
; if scroll
        JSR spliton
; endif
        JSR hudtext
        JSR hud
        LDX #1
        JSR wipeall
; if two
        JSR ready
; else
        LDX #TREADY
        JSR print
; endif
        JSR setsprites
        LDX #1
        JMP setsong

; to the beginning of the level, with all the time
fromstart:
        LDX level
        LDA lvtime,X
        STA time
        LDA #50
        STA ticks
        LDA #0
        STA late
        STA rm
        STA enface
; if scroll
        STA cprm
        LDA lvstartx,X
        PHA
        LSR A
        LSR A
        LSR A
        STA cpc
        PLA
        AND #7
        STA enx
; else
        LDA lvstartx,X
        STA enx
; endif
        LDA lvstarty,X
        STA eny
; to the place where the player came into this screen
again:
; if scroll
        JSR setcam
; else
        LDA enx
        STA px
; endif
        LDA eny
        STA py
        LDA enface
        STA face
        LDA #0
        STA pxf
        STA pyf
        STA vy
        STA vyf
        STA ground
        STA jumping
        STA jbuf
        STA coyote
        STA walk
        STA pdead
        STA climb
        STA ride
        LDA #75
        STA safe
; if throws
        JMP noshot
; else
        JMP drawroom
; endif

doready:
        LDA joyold              ; the stick or the button begins at once
        EOR #$FF
        AND joy
        BNE rd1
        DEC timer
        BNE rd2
rd1:    LDA #SPLAY
        STA state
        JSR levelname
rd2:    JMP setsprites

doplay: JSR newstop
        BEQ dp0
        LDA #SPAUSE
        STA state
        LDX #1
        JSR wipeall
        LDX #TPAUSE
        JMP print
dp0:    LDA pdead
        BEQ dp1
        JMP trouble
dp1:    JSR clock
        INC rtime
; if secrets
        JSR dosecret
        BCC dp7
        JMP dp3
dp7:
; endif
; if moves
        JSR domove
; endif
        JSR jump
        JSR climber
        BCS dp6
        JSR sideways
        LDA drawn               ; a new screen: go on with the next picture
        BNE dp3
        LDA climb
        BEQ dp5
        JSR inladder            ; went off the ladder at its side?
        BEQ dp6
        LDA #0
        STA climb
dp5:    JSR updown
dp6:
; if moves
        JSR halted
        BCS dp8
; endif
        JSR movefoes
        JSR moveboss
dp8:
; if scroll
        JSR locate
; endif
        JSR touch
        LDA state
        CMP #SPLAY
        BNE dp4
; if throws
        JSR shots
; else
        JSR meet
; endif
        JSR meetboss
        LDA safe
        BEQ dp3
        DEC safe
dp3:    JSR hud
; if scroll
        JSR camera
; endif
        JMP setsprites
dp4:    RTS

; one second less every 50 steps
clock:
; if secrets
        LDA insec
        BNE ck9
; endif
        DEC ticks
        BNE ck9
        LDA #50
        STA ticks
        DEC time
        BNE ck9
        INC late
        LDX #1
        JSR wipeall
        LDX #TLATE
        JSR print
        JMP lose
ck9:    RTS

; the player loses a life
oops:   LDA safe
        BNE ck9
lose:   LDA pdead
        BNE ck9
        LDA #70
        STA pdead
        DEC lives
        LDA #$FC                ; a last jump
        STA vy
        LDA #0
        STA vyf
        LDA #6
        JMP sfx

trouble:
        DEC pdead
        BEQ tb2
        LDA pyf                 ; up, and then out of the picture
        CLC
        ADC vyf
        STA pyf
        LDA py
        ADC vy
        CMP #200
        BCS tb1
        STA py
tb1:    LDA vyf
        CLC
        ADC #GRAV
        STA vyf
        BCC tb3
        INC vy
tb3:    JSR hud
        JMP setsprites
tb2:    LDA lives
        BNE tb4
        JMP goover
tb4:
; if two
        JSR waiting             ; the turn of the other player
        BEQ tb7
        JMP passon
tb7:
; endif
           LDA late
        BEQ tb5
        JSR fromstart
        JMP tb6
tb5:    JSR again
tb6:    JSR levelname
        JMP setsprites

; the door
goclear:
        LDA #SCLEAR
        STA state
        LDA #250
        STA timer
        LDA time                ; 10 points for each second
        JSR digits
        LDA num
        LDY #2
        JSR points
        LDA num+1
        LDY #3
        JSR points
        LDA num+2
        LDY #4
        JSR points
        LDA coins
        BNE gc1
        LDA #5
        LDY #2
        JSR points
gc1:    LDA #5
        JSR sfx
; if quiz
        LDA #0
        STA qst
; endif
; if pages
        LDA #0
        STA pgst
; endif
; if moves
        LDA #0
        STA mvd
; endif
        JSR clear
        LDX #TCLEAR
        JSR printall
        LDX level
        LDA lvname,X
        TAX
        JSR printall
; if lessons
        LDX level               ; what this level teaches
        LDA lsat,X
        TAX
gl1:    LDY level
        TXA
        CMP lsend,Y
        BEQ gl2
        JSR printall
        INX
        BNE gl1
gl2:
; endif
        LDX #TTIME
        JSR print
        LDX #2
gc2:    LDA num,X
        ORA #48
        STA screen+461,X
        DEX
        BPL gc2
        LDA coins
        BNE gc3
        LDX #TALL
        JMP print
gc3:    JSR digits
        LDX #TLEFT
        JSR print
        LDX #1
gc4:    LDA num+1,X
        ORA #48
        STA screen+542,X
        DEX
        BPL gc4
        RTS

doclear:
; if pages
        LDA pgst
        BEQ cl7
        JMP dopage
cl7:
; endif
; if quiz
        LDA qst
        BEQ cl5
        JMP doquiz
cl5:
; endif
        LDA timer
        CMP #200                ; not at once: somebody may still be hitting the button
        BCS cl1
        JSR newfire
        BNE cl2
cl1:
; if lessons
        LDA frame               ; time to read
        AND #1
        BNE cl3
; endif
        DEC timer
        BNE cl3
cl2:
; if pages
        LDX level
        LDA pghi,X
        BEQ afterpage
        JMP gopage
afterpage:
; endif
; if quiz
        LDX level
        LDA qzright,X           ; 255: nothing is asked here
        BMI onward
        JMP goquiz
; endif
onward: INC level
        LDA level
        CMP #NLEVELS
        BEQ gowin
; if two
        JMP nextturn
; else
        JMP goready
; endif
cl3:    RTS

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
        JMP goend
goover: LDA #SOVER
        STA state
        JSR clear
        LDX #TOVER
        JSR print
        JSR silence
goend:  LDA #250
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
        JMP hssave

doover: LDA timer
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
        AND #1
        BNE ov3
; if two
        JSR waiting             ; somebody is not done yet
        BNE ov3
ov4:    JMP afterend
; else
ov4:    JMP gotitle
; endif
ov3:    RTS

dopause:
        JSR newstop
        BNE dz1
        JSR newfire
        BNE dz1
        RTS
dz1:    LDX #SPLAY
        STX state
        LDA joy                 ; this button press is not a jump
        STA joyold
        JMP levelname

; ---------------------------------------------------------------- the player
; up or the button. It may come a moment too early or too late
jump:   LDA #0
        STA atl
        JSR inladder
        BNE ju0
        INC atl
ju0:    LDA joyold
        EOR #$FF
        AND joy
        AND #$11
        BEQ ju1
        LDY atl                 ; at a ladder up climbs, only the button jumps
        BEQ ju2
        AND #$10
        BEQ ju1
ju2:    LDA #5
        STA jbuf
ju1:    LDA jbuf
        BEQ ju9
        DEC jbuf
        LDA ground
        ORA coyote
        ORA climb
        BEQ ju9
        LDA #JUMPHI
        STA vy
        LDA #JUMPLO
        STA vyf
        LDA #0
        STA jbuf
        STA ground
        STA coyote
        STA climb
        STA ride
        LDA #1
        STA jumping
        JMP sfx
ju9:    RTS

; Z: there is a ladder at the feet
inladder:
        LDY py
        DEY
        LDA px
        JSR cell
        CMP #LADDER
        RTS

; up and down a ladder, one line in a step. Carry: that was the whole step
climber:
        LDA vy                  ; not while going up in a jump
        BMI la9
        LDA joy
        LSR A
        BCC la3
        LDA atl
        BEQ la3
        JSR center
        LDA py
        SEC
        SBC #19
        JSR headat
        BCS la1
        DEC py
la1:    JSR inladder
        BEQ la2
        LDA #0                  ; the upper end: stand on it
        STA climb
        INC ground
        SEC
        RTS
la2:    LDA #1
        STA climb
        SEC
        RTS
la3:    LDA joy
        AND #2
        BEQ la9
        LDA ground
        ORA climb
        BEQ la9
        LDY py
        LDA px
        JSR cell
        CMP #LADDER
        BNE la4
        JSR center
        INC py
        JMP la2
la4:    LDA climb               ; the lower end
        BEQ la9
        LDA #0
        STA climb
        INC ground
la9:    CLC
        RTS

; one step nearer to the middle of the ladder, and nothing else moves the player
center: LDA px
        AND #$F8
        ORA #4
        CMP px
        BEQ ce2
        BCS ce1
        DEC px
        BCC ce2
ce1:    INC px
ce2:    INC walk
        LDA #0
        STA pxf
        STA pyf
        STA vy
        STA vyf
        STA ground
        STA jumping
        STA jbuf
        STA coyote
        STA ride
        RTS

sideways:
        LDA joy
        AND #$0C
        BNE sw1
        STA walk
sw9:    RTS
sw1:    INC walk
        AND #8
        BEQ swleft
        LDA #0
        STA face
        LDA pxf
        CLC
        ADC #WALKLO
        STA nxf
        LDA px
        ADC #0
        STA nx
; if scroll
        CMP endx
        BCS sw9
; else
        CMP #158
        BCC sw2
        LDA rm
        CMP lastrm
        BEQ sw9
        INC rm                  ; out at the right side
        LDA #3
        JMP enter
; endif
sw2:    ADC #2
        JSR wallat
        BCS sw9
sw3:    LDA nx
        STA px
        LDA nxf
        STA pxf
        RTS
swleft: LDA #1
        STA face
        LDA pxf
        SEC
        SBC #WALKLO
        STA nxf
        LDA px
        SBC #0
        STA nx
        CMP #3
        BCS sw4
; if scroll
        RTS
; else
        LDA rm
        BEQ sw9
        DEC rm
        LDA #157
        JMP enter
; endif
sw4:    SBC #3
        JSR wallat
        BCC sw3
        RTS

; if rooms
; A: where the player comes into the screen rm
enter:  STA px
        STA enx
        LDA #0
        STA pxf
        STA climb
        STA ride
        LDA face
        STA enface
        JSR drawroom
en1:    LDA px                  ; never into the ground
        JSR wallat
        BCC en2
        LDA py
        AND #$F0
        SEC
        SBC #16
        STA py
        CMP #17
        BCS en1
en2:    LDA py
        STA eny
        RTS

; endif
; A: x. Carry: there is ground anywhere beside the body
wallat: STA probe
        LDY py
        DEY
        JSR cell
        CMP #WALL
        BEQ wt1
        LDA py
        SEC
        SBC #9
        TAY
        LDA probe
        JSR cell
        CMP #WALL
        BEQ wt1
        LDA py
        SEC
        SBC #17
        TAY
        LDA probe
        JSR cell
        CMP #WALL
        BEQ wt1
        CLC
        RTS
wt1:    SEC
        RTS

; A: line. Carry: there is ground at the head
headat: STA probe
        TAY
        LDA px
        SEC
        SBC #3
        JSR cell
        CMP #WALL
        BEQ wt1
        LDY probe
        LDA px
        CLC
        ADC #2
        JSR cell
        CMP #WALL
        BEQ wt1
        CLC
        RTS

; carry: there is something to stand on below the feet
support:
        LDA px
        SEC
        SBC #3
        JSR floor
        BCS su2
        LDA px
        CLC
        ADC #2
; A: x. Carry: ground, a platform or the upper end of a ladder
floor:  LDY py
        JSR cell
        BEQ su1
        CMP #THIN+1
        BCC su3
        CMP #LADDER
        BNE su1
; if scroll
        LDA py
        CMP #16
        BCC su3
        DEY
; else
        CPY #20
        BCC su3
        TYA
        SBC #20
        TAY
; endif
        LDA (mptr),Y
        CMP #LADDER
        BEQ su1
su3:    SEC
su2:    RTS
su1:    CLC
        RTS

; carry clear: the player is above or below the moving platform X
over:   LDA px
        SEC
        SBC elx,X
        BCS ov1
        EOR #$FF
        ADC #1
ov1:    CMP #15
        RTS

updown: LDA coyote
        BEQ ud0
        DEC coyote
ud0:    LDA ground
        BEQ air
        LDA ride
        BEQ ud2
        LDA py                  ; a lift between two rows of blocks: only that counts
        AND #15
        BNE ud3
ud2:    JSR support
        BCC ud3
        LDA #0
        STA ride
        RTS
ud3:    LDX ride
        BEQ ud1
        DEX
        JSR over
        BCS ud1
        RTS
ud1:    LDA #0
        STA ride
        STA ground
        STA vy
        STA vyf
        LDA #4
        STA coyote
air:    LDA vyf
        CLC
        ADC #GRAV
        STA vyf
        BCC ai1
        INC vy
ai1:    LDA vy
        BMI ai2
        CMP #4                  ; not faster than 4 lines
        BCC ai3
        LDA #4
        STA vy
        LDA #0
        STA vyf
        BEQ ai3
ai2:    LDY jumping             ; the button was let go: a small jump
        BEQ ai3
        CMP #$FE
        BCS ai3
        LDA joy
        AND #$11
        BNE ai3
        STA jumping
        STA vyf
        LDA #$FE
        STA vy
ai3:    LDA py
        STA oldy
        LDA pyf
        CLC
        ADC vyf
        STA pyf
        LDA py
        ADC vy
        STA py
        LDA vy
        BPL falling
        LDA py                  ; up. Not out at the top
        CMP #200
        BCC ai4
        LDA #0
        STA py
        BEQ ai6
ai4:    SEC
        SBC #18
        JSR headat
        BCS ai5
        RTS
ai5:    LDA py                  ; the head hits the ground above
        SEC
        SBC #18
        AND #$F0
        CLC
        ADC #34
        STA py
ai6:    LDA #0
        STA pyf
        STA vy
        STA vyf
        STA jumping
        RTS
falling:
        LDA py
        CMP #190
        BCC fa1
        LDA #0                  ; into a hole: also without luck
        STA safe
        JMP oops
fa1:    AND #$F0
        CMP oldy
        BCC fa3
        JSR support
        BCC fa3
        LDA py
        AND #$F0
fa2:    STA py
        LDA #1
        STA ground
        LDA #0
        STA pyf
        STA vy
        STA vyf
        STA jumping
        RTS
fa3:    LDX #NFOE-1                  ; or on a moving platform
fa4:    LDA est,X
        BEQ fa5
        LDA ek,X
        CMP #LIFTS
        BCC fa5
; if scroll
        LDA evis,X
        BEQ fa5
; endif
        LDA ey,X                ; its edge is between the old line and the new one
        CMP oldy
        BCC fa5
        CMP py
        BEQ fa6
        BCS fa5
fa6:    JSR over
        BCS fa5
        LDA ey,X
        STX ride
        INC ride
        BNE fa2
fa5:    DEX
        BPL fa4
        RTS

; ---------------------------------------------------------------- what the player touches
touch:  LDX #3
to1:    LDA py
        SEC
        SBC toucy,X
        CMP #176
        BCS to7
        STA probe
        TAY
        LDA px
        CLC
        ADC toucx,X
        JSR cell
        CMP #SPIKES
        BCC to7
        CMP #HEART+1
        BCC to9
to7:    JMP to8
to9:    STX keepx
        STY cellno
        CMP #COIN
        BNE to2
        INC got
        DEC coins
        LDA #1                  ; 100 points
        LDY #3
        JSR points
        LDA #1
        JMP take
to2:    CMP #KEYC
        BNE to3
        INC got
        DEC keys
        LDA #5
        LDY #3
        JSR points
        LDA #4
        JSR take
        LDA keys
        BNE to8
        JMP opendoor
to3:    CMP #HEART
        BNE to4
        JSR onemore
        LDA #5
        JMP take
to4:    CMP #DOOR
        BNE to5
        LDA keys
        ORA bhp
        ORA pdead
        BNE to8
        LDA ground
        BEQ to8
        JMP goclear
to5:    CPX #2                  ; the rest only counts at the feet
        BCS to8
        LDY probe
        CMP #SPIKES
        BNE to6
        TYA
        AND #15
        CMP #4
        BCC to8
        JSR oops
        JMP to8
to6:    LDA vy                  ; a spring
        BMI to8
        TYA
        AND #15
        CMP #8
        BCC to8
        LDA #SPRINGHI
        STA vy
        LDA #SPRINGLO
        STA vyf
        LDA #0
        STA ground
        STA jumping
        STA coyote
        STA climb
        STA ride
        LDA #2
        JMP sfx
to8:    DEX
        BMI toa
        JMP to1
toa:    RTS
; A: sound. The cell is empty from now on
take:   JSR sfx
        LDY cellno
        LDA #0
        STA (mptr),Y
        JSR drawcell
        LDX keepx
        RTS

; the last key: the door opens, if it is in this screen
opendoor:
        LDA bhp
        BEQ od0
        LDX #1
        JSR wipeall
        LDX #TBOSS
        JMP print
od0:    LDX #1
        JSR wipeall
        LDX #TOPEN
        JSR print
; if scroll
        LDY #230
; else
        LDY #219
; endif
od1:    LDA (mptr),Y
        CMP #DOOR
        BNE od2
        JSR drawcell
        LDY cellno
od2:    DEY
        CPY #255
        BNE od1
        RTS

onemore:
        LDA lives
        CMP #9
        BCS om1
        INC lives
om1:    RTS

; ---------------------------------------------------------------- enemies
movefoes:
        LDX #NFOE-1
mf1:    LDA est,X
        BEQ mf0
        CMP #1
        BEQ mf2
        DEC est,X               ; beaten: gone after a moment
        LDA est,X
        CMP #1
        BNE mf0
        DEC est,X
mf0:    JMP mf8
mf2:    LDY ek,X
        CPY #1
        BNE mf6
        JMP mfjump
mf6:    CPY #LIFTS
        BCC mf7
; if scroll
        JSR foeroom
        LDY ek,X
        CPY #LIFTS
; endif
        JMP mflift
mf7:
        LDA level               ; how fast this kind is in this level
        ASL A
        ASL A
        STA tmp
        TYA
        CLC
        ADC tmp
        TAY
        LDA edir,X
        BNE mf3
        LDA exf,X
        CLC
        ADC lvspeed,Y
        STA exf,X
        BCC mf5
        INC ex,X
        LDA ex,X
        CLC
        ADC #4
        CMP #160
        BCS mfturn
        BCC mf4
mf3:    LDA exf,X
        SEC
        SBC lvspeed,Y
        STA exf,X
        BCS mf5
        DEC ex,X
        LDA ex,X
        SEC
        SBC #5
        BCC mfturn
mf4:    STA probe
; if scroll
        JSR foeroom             ; only now: an enemy far away costs little
; endif
        LDY eyb,X
        DEY
        JSR fcell
        CMP #WALL
        BEQ mfturn
        LDA ek,X
        CMP #2
        BEQ mf5
        LDY eyb,X               ; the others stay on their ground
        LDA probe
        JSR fcell
        BEQ mfturn
        CMP #THIN+1
        BCC mf5
        CMP #LADDER
        BEQ mf5
mfturn: LDA edir,X
        EOR #1
        STA edir,X
mf5:    LDA ek,X
        CMP #2
        BNE mf8
        LDA rtime               ; a flyer goes up and down a little
        AND #63
        TAY
        LDA eyb,X
        SEC
        SBC bob,Y
        STA ey,X
mf8:    DEX
        BMI mf9
        JMP mf1
mf9:    RTS
mfjump: LDA rtime
        AND #127
        TAY
        LDA eyb,X
        SEC
        SBC hop,Y
        STA ey,X
        JMP mf8

; Z here: a platform that moves sideways, and takes the player along
mflift: BNE mfvert
        JSR riding
        BNE ml3
        LDA edir,X
        BNE ml1
        LDA pxf
        CLC
        ADC #LIFTX
        STA nxf
        LDA px
        ADC #0
        STA nx
; if scroll
        CMP endx
; else
        CMP #158
; endif
        BCS ml3
        ADC #2
        BNE ml2
ml1:    LDA pxf
        SEC
        SBC #LIFTX
        STA nxf
        LDA px
        SBC #0
        STA nx
        CMP #3
        BCC ml3
        SBC #3
ml2:    JSR wallat
        BCS ml3
        JSR sw3
ml3:    LDA edir,X
        BNE ml4
        LDA exf,X
        CLC
        ADC #LIFTX
        STA exf,X
        BCC ml6
        INC ex,X
        LDA ex,X
        CLC
        ADC #12
        CMP #160
        BCS mlturn
        BCC ml5
ml4:    LDA exf,X
        SEC
        SBC #LIFTX
        STA exf,X
        BCS ml6
        DEC ex,X
        LDA ex,X
        SEC
        SBC #13
        BCC mlturn
ml5:    LDY ey,X
        STY probe
        JSR solid
        BCC ml6
mlturn: JMP mfturn
ml6:    JMP mf8

; a lift
mfvert: LDA edir,X
        BNE mv1
        LDA exf,X
        SEC
        SBC #LIFTY
        STA exf,X
        BCS ml6
        DEC ey,X
        LDA ey,X
        CMP #33
        BCC mv2
        SBC #19                 ; there has to be room for the player above it
        JMP mv3
mv1:    LDA exf,X
        CLC
        ADC #LIFTY
        STA exf,X
        BCC ml6
        INC ey,X
        LDA ey,X
        CMP #160
        BCS mv2
        ADC #8
mv3:    JSR solid3
        BCC mv4
mv2:    LDA edir,X
        EOR #1
        STA edir,X
mv4:    JSR riding
        BNE ml6
        LDA ey,X
        SEC
        SBC #18
        JSR headat
        BCS mv5
        LDA ey,X
        STA py
        JMP mf8
mv5:    LDA #0                  ; ground above the head: the lift goes on without the player
        STA ride
        STA ground
        JMP mf8

; Z: the player stands on the moving platform X
riding: TXA
        CLC
        ADC #1
        CMP ride
        RTS

; A: line. Carry: there is anything solid there, as wide as the lift X
solid3: STA probe
        LDA ex,X
        SEC
        SBC #12
        JSR solid
        BCS so9
        LDA ex,X
        JSR solid
        BCS so9
        LDA ex,X
        CLC
        ADC #11
; A: x, probe: line
solid:  LDY probe
        JSR fcell
        BEQ so1
        CMP #THIN+1
        BCC so2
        CMP #LADDER
        BEQ so2
so1:    CLC
        RTS
so2:    SEC
so9:    RTS

; does the player meet one?
meet:   LDX #NFOE-1
me1:    LDA est,X
        CMP #1
        BNE me8
        LDA ek,X
        CMP #LIFTS
        BCS me8
; if scroll
        LDA evis,X
        BEQ me8
; endif
        LDA px
        SEC
        SBC elx,X
        BCS me2
        EOR #$FF
        ADC #1
me2:    CMP #5
        BCS me8
        LDA ey,X                ; how far the feet are above its feet
        SEC
        SBC py
        BCS me3
        CMP #$EF                ; or below: up to 17 lines
        BCC me8
        BCS mehit
me3:    CMP #14
        BCS me8
        CMP #4
        BCC mehit
        LDA ground
        ORA climb
        BNE mehit
        LDY vy
        BMI mehit
        LDY ek,X
        CPY #3                  ; nobody jumps on spikes
        BEQ mehit
        LDA #20
        STA est,X
        INC beaten
; if scroll
        JSR foeroom
        LDY eat,X
        LDA #0
        STA (fptr),Y
; else
        LDY eat,X
        LDA #0
        STA (mptr),Y
; endif
        LDA #2                  ; 200 points, and up again
        LDY #3
        JSR points
        LDA #JUMPHI+1
        STA vy
        LDA #0
        STA vyf
        LDA #1
        STA jumping
        LDA #3
        JMP sfx
mehit:  JMP oops
me8:    DEX
        BPL me1
        RTS

; ---------------------------------------------------------------- points
; A: 0 to 9, Y: digit. Keeps X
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
pt3:    LDA score+1             ; one more life for every 10000 points
        CMP tmp2
        BEQ pt4
        LDA #EXTRALIFE
        BEQ pt4
        JSR onemore
pt4:    LDX tmp3
        RTS

; ---------------------------------------------------------------- what the sprites show
setsprites:
        LDA px
; if scroll
        CLC
        ADC #16
        SEC
        SBC camf
; endif
        LDY pxf
        LDX #0
        JSR sprx
        LDA py
        CLC
        ADC #45
        STA shy
; if heroes
        LDA hcol
; else
        LDA #PCOL
; endif
        STA shc
        LDA #1
        STA shon
        LDA pdead
        BNE ss5
        LDA safe                ; it blinks as long as nothing can happen
        AND #4
        BEQ ss1
        DEC shon
ss1:    LDA climb
        BEQ ss1b
        LDA walk
        AND #8
        BEQ ss1a
        LDA #SPLEFT
ss1a:   CLC
        ADC #SPCLIMB
        BNE ss6
ss1b:   LDA ground
        BEQ ss2
        LDA walk
        BEQ ss3
        LSR A
        LSR A
        AND #3
        TAY
        LDA walkpic,Y
        BPL ss3
ss2:    LDA #3
ss3:    LDY face
        BEQ ss4
        CLC
        ADC #SPLEFT
ss4:    CLC
        ADC #SPHERO
        BNE ss6
ss5:    LDA #SPHERO+4
ss6:    STA shp
        LDA #0
        STA wide
        LDX #6
sf1b:   LDA sst-1,X
        BNE sf2b
        STA shon,X
        BEQ sf7b
sf2b:   LDA sk-1,X
        CMP #LIFTS
        BCS sflift
        LDA sx-1,X
        LDY sxf-1,X
        JSR sprx
        LDA sy-1,X
        CLC
        ADC #45
        STA shy,X
        LDY sk-1,X
        LDA foecol,Y
        STA shc,X
        LDA #1
        STA shon,X
        LDA sst-1,X
        CMP #1
        BEQ sf3b
        LDA #SPPUFF
        BNE sf6b
sf3b:   LDA rtime
        LSR A
        LSR A
        LSR A
        AND #1
        CLC
        ADC foepic,Y
        LDY sdir-1,X
        BEQ sf6b
        CLC
        ADC #SPLEFT
sf6b:   STA shp,X
sf7b:   DEX
        BNE sf1b
; if throws
        JMP shotpic
; else
        JMP bosspic
; endif
sflift: BNE sl1                 ; a platform of double width; exf of a lift is not for x
        LDY sxf-1,X
        JMP sl2
sl1:    LDY #0
sl2:    LDA sx-1,X
; if scroll
        SEC
        SBC #6
        BCS sl3a
        LDA #0                  ; out at the left
        STA shon,X
        JMP sf7b
sl3a:   JSR sprx
; else
        JSR sprx
        LDA shx,X
        SEC
        SBC #12
        STA shx,X
        BCS sl3
        DEC shhi,X
; endif
sl3:    LDA sy-1,X
        CLC
        ADC #66
        STA shy,X
        LDA #LIFTCOL
        STA shc,X
        LDA #SPLIFT
        STA shp,X
        LDA #1
        STA shon,X
        LDA bits,X
        ORA wide
        STA wide
        BNE sf7b

; if rooms
; A, Y: x in steps and its fraction. X: sprite. The left edge is 6 steps before the middle
sprx:   STA tmp
        TYA
        ASL A
        LDA tmp
        ROL A
        STA tmp
        LDA #0
        ROL A
        STA shhi,X
        LDA tmp
        CLC
        ADC #12
        STA shx,X
        BCC sx1
        INC shhi,X
sx1:    RTS

; endif
walkpic:
        .byte 1,0,2,0
toucx:  .byte $FE,1,$FE,1
toucy:  .byte 2,2,14,14
bits:   .byte 1,2,4,8,16,32,64,128
row20:  .byte 0,20,40,60,80,100,120,140,160,180,200,220,220,220,220,220
dtwice: .byte 0,2,4,6,8,10,12,14,16,18,20,22,24,26,28,30,32,34,36,38
mark1:  .byte $52,$50,$47,$53,1

; ---------------------------------------------------------------- sound
; include sound

; ---------------------------------------------------------------- the high score on disk
; include disk

; ---------------------------------------------------------------- GENERATED
