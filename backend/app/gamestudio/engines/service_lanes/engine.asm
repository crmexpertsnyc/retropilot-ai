; RetroPilot engine: service lanes, version 1.4.0. Copyright (c) the RetroPilot authors, MIT license.
; A counter game for the Commodore 64: guests come closer in four lanes, the player hands things over and catches what
; comes back. The eight sprites are used again in every lane, so there can be 32. No interrupts.
; The part below "GENERATED" (settings, levels, art, music, texts) is written for each game from its design.
; Written for the assembler in app/library/asm6502.py; 64tass makes the same bytes from it.

; ---------------------------------------------------------------- memory
screen  = $0400
sprptr  = $07F8
tele    = $0340         ; what the game tells a tester (see README.md)

hsbuf   = $CD00         ; the file with the high score, see disk.asm
hsok    = $CD20
hsdev   = $CD21
hsn     = $CD22
gamezp  = $CE00
kernzp  = $CF00
HSLEN   = 13

; people: four for each lane. x counts in steps of 2 dots
cst     = $C000         ; 0 free, 1 comes, 2 leaves happy, 3 pushed back, 4 kept free for the boss, 5 the boss
cty     = $C010
cxf     = $C020
cx      = $C030
cneed   = $C040
ctm     = $C050
; things: three for each lane
ist     = $C060         ; 0 free, 1 on its way to a guest, 2 coming back, 3 a power-up
ixf     = $C070
ix      = $C080
; what the sprites show: eight for each lane
shx     = $C0A0
shp     = $C0C0
shc     = $C0E0
shen    = $C100
spdlo   = $C110         ; how fast each kind walks now
spdhi   = $C120
spgap   = $C130         ; pictures between two people
flying  = $C134         ; the demonstration: lanes where something is on its way
other   = $C140         ; the game of the player who waits, in the order of turnat
chcol   = $C180         ; the color of each character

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
px      = $1B
lane    = $1C
nlanes  = $1D
mvcd    = $1E
throwt  = $1F
tospawn = $20
spawntm = $21
pdead   = $22
why     = $23           ; what went wrong in this picture: 1 to 3
whylane = $24
combo   = $25
best    = $26
mult    = $27
sat     = $28           ; satisfaction in percent
perfect = $29
served  = $2A
caught  = $2B
lost    = $2C
levk    = $2D           ; level times 4 and times 8
levm    = $2E
ci      = $2F
ii      = $30
awn     = $31
aw1     = $32
aw2     = $33
mstep   = $35
mtick   = $36
mlen    = $37
song    = $38
sfxt    = $39
sfxid   = $3A
sfxf    = $3B
hiflag  = $43
runold  = $44
worst   = $45
pw      = $46
cyc     = $47
score   = $48           ; 6 digits
hiscore = $4E           ; 6 digits
cash    = $54           ; 4 digits: thousands
num     = $58           ; 3 digits
base    = $5B
kind    = $5C
left    = $5D           ; guests that were not served yet
boon    = $5E           ; the power-up that works now, 1 to 5
boleft  = $5F           ; how long still, in steps of 4 pictures
bokind  = $60           ; the one that is on its way
bonext  = $61
botm    = $62           ; until the next one comes
page    = $63           ; before a game: 0 title, 1 the power-ups, 2 the logo, 3 more people
paget   = $64
hz      = $65           ; what goes wrong now, 1 to 8
hzw     = $66           ; how long it is announced, in steps of 4 pictures
hzleft  = $67           ; how long it lasts
hztm    = $68           ; until the next one
hzlane  = $69
isboss  = $6A           ; a level with the boss: "left" is what it can still take
bosslot = $6B           ; its place among the people
bosstm  = $6C           ; until it goes to another lane
bosshit = $6D           ; it shakes
bonus   = $6E           ; a round between two levels: 1 catch, 2 hit, 3 find the other one, 4 the order
bncnt   = $6F           ; how many are still to come
bntm    = $70
bngot   = $71
bnlane  = $72
tour    = $73           ; endless play: which time round, 0 before the last level is won
demo    = $74           ; the C64 plays by itself
demotm  = $75
demolv  = $76
lvnum   = $77           ; the number of the level as it is shown
numtens = $78
numones = $79
twop    = $7A           ; two players take turns
who     = $7B           ; whose turn it is: 0 or 1
resume  = $7C           ; 0: the level begins, else how many were left in it, plus 1
trick   = $7D           ; what the boss leaves behind next: 0 one more guest, 1 a mix-up, 2 something to catch
tricktm = $7E           ; how long that is written there
LEAVER  = 4             ; kinds of people with ways of their own
LOYAL   = 5
GHOST   = 6
DODGER  = 8
RENEWAL = 9
NKINDS  = 10
BNCOUNT = 20
SBONUS  = 7
SBNOVER = 8
BOSSX   = 138

HOME    = 14            ; where the player stands
FAR     = 74            ; how far the player may go along the counter
LATE    = 27            ; a guest here has waited too long
DOOR    = 160
MOVERATE = 9

CSHIP   = 85            ; the character for a life
recell1 = screen+506    ; where the report writes its last four figures
recell2 = screen+586
recell3 = screen+666
recell4 = screen+746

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
clrram: STA cst,X
        STA cst+$100,X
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
        LDA #$08
        STA $D016
        LDA #$18                ; screen at $0400, characters at $2000
        STA $D018
        LDA #0
        STA $D021
        STA $D020
        STA $D015
        STA $D017
        STA $D01D
        STA $D01B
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
        LDA #HASLOGO
        BEQ main
        JSR golo

; ---------------------------------------------------------------- main loop
; The sprites of a lane are set in the gap above it. All other work begins below the gap above the last lane.
main:   JSR waitframe
        LDX #0
        JSR band
        LDX #1
ma1:    LDA $D012
        CMP bandat,X
        BCC ma1
        JSR band
        INX
        CPX #4
        BNE ma1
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
        LDA demo
        BEQ main4
        JSR demoplay
main4:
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

; X: lane. Keeps X
band:   LDA shen,X
        STA $D015
        LDA laney,X
        STA $D001
        STA $D003
        STA $D005
        STA $D007
        STA $D009
        STA $D00B
        STA $D00D
        STA $D00F
        STX base
        TXA
        ASL A
        ASL A
        ASL A
        ORA #7
        TAX
        LDY #14
ba1:    LDA shx,X
        ASL A
        STA $D000,Y
        ROL msb
        DEX
        DEY
        DEY
        BPL ba1
        LDA msb
        STA $D010
        INX
        LDY #0
ba2:    LDA shp,X
        STA sprptr,Y
        LDA shc,X
        STA $D027,Y
        INX
        INY
        CPY #8
        BNE ba2
        LDX base
        RTS

runstate:
        LDX state
        LDA stlo,X
        STA tptr
        LDA sthi,X
        STA tptr+1
        JMP (tptr)
stlo:   .byte <dotitle,<doready,<doplay,<doclear,<doover,<doover,<dopause,<dobonus,<dobnover
sthi:   .byte >dotitle,>doready,>doplay,>doclear,>doover,>doover,>dopause,>dobonus,>dobnover

; include input

random: LDA seed
        BEQ rnd1
        ASL A
        BEQ rnd2
        BCC rnd2
rnd1:   EOR #$1D
rnd2:   STA seed
        RTS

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
        ADC #126
        JMP tlset
tlntsc: ADC #101
        JMP tlset
tllate: SBC #FRAMELINE
        LSR A
        JMP tlset
tlhigh: LSR A                   ; lines 256 and up
        CLC
        ADC #98
tlset:  TAY
        LDA state               ; only while playing: drawing the room takes longer and does no harm
        CMP #SPLAY
        BEQ tl1
        CMP #SBONUS
        BNE tl2
tl1:    CPY worst
        BCC tl2
        STY worst
tl2:    LDA state
        STA tele+5
        LDA frame
        STA tele+6
        LDA frameh
        STA tele+7
        LDX lvnum
        BNE tl4
        INX
tl4:    STX tele+8
        LDA lives
        STA tele+9
        LDX #5
tl3:    LDA score,X
        STA tele+10,X
        DEX
        BPL tl3
        LDA pal
        STA tele+16
        LDA served
        STA tele+17
        LDA caught
        STA tele+18
        LDA worst
        STA tele+19
        LDA joy
        STA tele+20
        LDA lane
        STA tele+21
        LDA sat
        STA tele+22
        LDA lost
        STA tele+23
        RTS

; ---------------------------------------------------------------- screen
; include row

clear:  LDA #$18                ; as it was before the logo
        STA $D018
        LDX #0
        STX $D021
        STX $D020
        STX $D01D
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
; no sprites, no people, no things
empty:  LDA #0
        LDX #3
em1:    STA shen,X
        DEX
        BPL em1
        LDX #15
em2:    STA cst,X
        DEX
        BPL em2
        LDX #11
em3:    STA ist,X
        DEX
        BPL em3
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

; the room with its counters, colored for this level
room:   LDX #127
        LDA #1
ro1:    STA chcol,X
        DEX
        BPL ro1
        LDX level
        LDY lvtheme,X
        LDX #0
ro2:    LDA tilecol,Y
        STA chcol+96,X
        INY
        INX
        CPX #32
        BNE ro2
        LDX level               ; the backdrop of this level
        LDA lvsclo,X
        STA ptr
        LDA lvschi,X
        STA ptr+1
        LDY #127
ro7:    LDA (ptr),Y
        STA backdrop,Y
        DEY
        BPL ro7
        LDX #0
ro3:    LDY map,X
        TYA
        STA screen+120,X
        LDA chcol,Y
        STA $D800+120,X
        LDY map+200,X
        TYA
        STA screen+320,X
        LDA chcol,Y
        STA $D800+320,X
        LDY map+400,X
        TYA
        STA screen+520,X
        LDA chcol,Y
        STA $D800+520,X
        LDY map+600,X
        TYA
        STA screen+720,X
        LDA chcol,Y
        STA $D800+720,X
        INX
        CPX #200
        BNE ro3
        LDX #3                  ; counters that are not open on this level
ro4:    CPX nlanes
        BCC ro9
        STX tmp
        LDA lanerow,X
        TAX
        JSR setrow
        LDY #39
        LDA #11
ro5:    STA (cptr),Y
        DEY
        BPL ro5
        LDX tmp
        LDA lanerow,X
        TAX
        INX
        JSR setrow
        LDX #11
ro6:    TXA
        TAY
        INY
        INY
        LDA closed,X
        STA (ptr),Y
        LDA #12
        STA (cptr),Y
        DEX
        BPL ro6
        LDX tmp
        DEX
        BPL ro4
ro9:    RTS

hudtext:
        LDX #THUD
hu0:    JSR printall
        INX
        CPX #THUD+5
        BNE hu0
        LDA isboss
        BEQ hu1
        LDX #THITS
        JSR print
hu1:    JSR whose
        LDA #CSHIP
        STA screen+36
        LDA #10
        STA $D800+36
        LDA #37                 ; %
        STA screen+23
        LDX level               ; the name of the level
        LDA lvname,X
        TAX
        JMP printall

hud:    LDX #5
hud1:   LDA score,X
        ORA #48
        STA screen+6,X
        DEX
        BPL hud1
        LDA numtens
        STA screen+14
        LDA numones
        STA screen+15
        LDA sat
        JSR digits
        LDX #32
        LDA num
        BEQ hud2
        LDX #49
hud2:   STX screen+20
        LDA num+1
        ORA #48
        STA screen+21
        LDA num+2
        ORA #48
        STA screen+22
        LDA mult
        ORA #48
        STA screen+32
        LDA lives
        ORA #48
        STA screen+38
        LDA left
        JSR digits
        LDA num+1
        ORA #48
        STA screen+77
        LDA num+2
        ORA #48
        STA screen+78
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
        STA screen+381,X
        DEX
        BPL tt3
        JSR howmany
        LDX #0
        JSR setsong
        LDA #0
        STA page
        LDA #150                ; 12 seconds
        STA paget
        RTS

; the power-ups and what they do
gohelp: LDA #1
        STA page
        LDA #150
        STA paget
        JSR clear
        LDX #THELP
gh1:    JSR printall
        INX
        CPX #THELP+22
        BNE gh1
        RTS

; the logo has its own characters
golo:   LDA #$0B                ; dark until it is drawn
        STA $D011
        JSR clear
        LDA #2
        STA page
        LDA #75
        STA paget
        LDA #LOGO018
        STA $D018
        LDA #LOGOBG
        STA $D021
        STA $D020
        LDA #<LOGOAT
        STA ptr
        LDA #>LOGOAT
        STA ptr+1
        LDA #<logomap
        LDX #>logomap
        JSR unpack
        LDA #<LOGOAT
        STA ptr
        LDA #>LOGOAT
        CLC
        ADC #$D4
        STA ptr+1
        LDA #<logocells
        LDX #>logocells
        JSR unpack
        LDX #TLOGO
        JSR print
        LDA #$1B
        STA $D011
        RTS

; A, X: pairs of a number and a byte that comes so many times; 0 is the end. ptr: where to
unpack: STA tptr
        STX tptr+1
un1:    LDY #0
        LDA (tptr),Y
        BEQ un5
        TAX
        INY
        LDA (tptr),Y
        DEY
un2:    STA (ptr),Y
        INC ptr
        BNE un3
        INC ptr+1
un3:    DEX
        BNE un2
        LDA tptr
        CLC
        ADC #2
        STA tptr
        BCC un1
        INC tptr+1
        BNE un1
un5:    RTS

dotitle:
        LDA frame
        AND #3
        BNE dt0
        DEC paget
        BNE dt0
        JSR nextpage
dt0:    LDA page
        BEQ dt00
        JMP dt4
dt00:   LDA frame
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
        LDX #3                  ; up to four kinds in the third band
dt2:    LDA titlex,X
        STA shx+16,X
        LDA frame
        LSR A
        LSR A
        LSR A
        AND #1
        LDY titlek,X
        CLC
        ADC typtr,Y
        STA shp+16,X
        LDA tycol,Y
        STA shc+16,X
        DEX
        BPL dt2
        LDA #TITLEWHO
        STA shen+2
        JSR show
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
dt4:    JSR choose
        JSR newfire
        BEQ dt5
        LDA frame
        EOR seed
        STA seed
        JMP newgame
dt5:    RTS

; how it goes, in the last band: a guest comes, gets something, and something comes back
show:   LDA #HOME
        STA shx+24
        LDA #PCOL
        STA shc+24
        STA shc+26
        LDA tycol
        STA shc+25
        LDY #3
        LDX #SPPLAYER
        LDA frame
        CMP #88
        BCC sh1
        CMP #100
        BCS sh1
        INX
sh1:    STX shp+24
        CMP #120
        BCS sh4
        LSR A
        EOR #$FF                ; the guest comes: 150 - frame / 2
        SEC
        ADC #150
        STA shx+25
        LDA frame
        LSR A
        LSR A
        LSR A
        AND #1
        CLC
        ADC typtr
        STA shp+25
        LDA frame
        CMP #88
        BCC sh9
        SBC #76                 ; the package: 24 + 2 * (frame - 88)
        ASL A
        STA shx+26
        LDA #SPGIVE
        STA shp+26
        LDA #GIVECOL
        STA shc+26
        LDY #7
        BNE sh9
sh4:    SBC #30                 ; and leaves: 90 + frame - 120
        CMP #164
        BCS sh5
        STA shx+25
        LDA frame
        LSR A
        LSR A
        AND #1
        CLC
        ADC typtr
        ADC #2
        STA shp+25
        LDY #3
        BNE sh6
sh5:    LDY #1
sh6:    LDA frame
        CMP #186
        BCS sh9
        EOR #$FF                ; the answer: 210 - frame
        SEC
        ADC #210
        STA shx+26
        LDA #SPGET
        STA shp+26
        LDA #GETCOL
        STA shc+26
        TYA
        ORA #4
        TAY
sh9:    STY shen+3
        RTS

; ---------------------------------------------------------------- game flow
newgame:
        JSR zerogame
        JSR second
        JMP goready
zerogame:
        LDX #5
        LDA #0
ng1:    STA score,X
        DEX
        BPL ng1
        LDX #3
ng2:    STA cash,X
        DEX
        BPL ng2
        STA served
        STA caught
        STA lost
        STA combo
        STA best
        STA hiflag
        STA tour
        STA demo
        STA who
        STA resume
        LDA #1
        STA mult
        LDA #80
        STA sat
        LDA #FIRSTLEVEL         ; not 0 only in a copy made to try one level
        STA level
        LDA #NLIVES
        STA lives
        RTS
goready:
        LDA #SREADY
        STA state
        LDA #110
        STA timer
        JSR clear
        LDX level
        LDA lvlanes,X
        STA nlanes
        LDA lvcount,X
        STA tospawn
        STA left
        LDA lvboss,X
        STA isboss
        LDA #1
        STA perfect
        STA spawntm
        JSR goeson
        LDX level
        TXA
        ASL A
        ASL A
        STA levk
        ASL A
        STA levm
        LDA #0
        STA pdead
        STA why
        STA throwt
        STA mvcd
        STA lane
        LDA #HOME
        STA px
        JSR setspeed
        JSR fresh
        JSR room
        JSR hudtext
        JSR readytext
        LDX #1
        JMP setsong

doready:
        JSR moveplayer
        JSR hud
        JSR setsprites
        DEC timer
        BNE dr1
        LDX #2
        JSR wipeall
        LDA #SPLAY
        STA state
        LDA isboss
        BEQ dr1
        LDX #TBOSS
        JMP print
dr1:    RTS

doplay: JSR newstop
        BEQ dp0
        LDA #SPAUSE
        STA state
        LDX #TPAUSE
        JMP print
dp0:    LDA pdead
        BEQ dp1
        JMP trouble
dp1:    JSR moveplayer
        JSR throw
        JSR spawn
        JSR boosts
        JSR hazards
        JSR boss
        JSR movepeople
        JSR movethings
        LDA why
        BEQ dp2
        JSR oops
dp2:    JSR hud
        JSR setsprites
        LDA pdead
        ORA left
        BNE dp9
        LDX #11                 ; everybody was served: is anything still on its way?
dp3:    LDA ist,X
        BEQ dp5
        CMP #3
        BNE dp9
dp5:
        DEX
        BPL dp3
        LDX #15
dp4:    LDA cst,X
        BNE dp9
        DEX
        BPL dp4
        JMP goclear
dp9:    RTS

; something went wrong: say what, and show where
oops:   LDA boon
        CMP #5
        BNE oo0
        LDA #0                  ; this mistake is free
        STA why
        JSR noboost
        JSR pushall
        LDA #11
        JSR sfx
        LDX #2
        JMP wipeall
oo0:    LDA #110
        STA pdead
        DEC lives
        INC lost
        LDA #0
        STA combo
        STA perfect
        LDA #1
        STA mult
        LDA sat
        SEC
        SBC #15
        BCS oo1
        LDA #0
oo1:    STA sat
        LDX #2
        JSR wipeall
        LDA why
        CLC
        ADC #TWHY-1
        TAX
        JSR print
        LDA #6
        JMP sfx

trouble:
        DEC pdead
        BEQ tr3
        LDA pdead               ; the counter flashes
        AND #7
        BNE tr2
        LDX whylane
        LDA lanerow,X
        TAX
        JSR setrow
        LDY #39
        LDX #2
        LDA pdead
        AND #8
        BEQ tr1
        LDX #7
tr1:    TXA
        STA (cptr),Y
        DEY
        BPL tr1
tr2:    JSR hud
        JMP setsprites
tr3:    LDA #0
        STA why
        LDA lives
        BNE tr4
        JMP goover
tr4:    JSR waiting             ; the turn of the other player
        BEQ tr5
        JMP passon
tr5:    LDA left                ; those who were not served come again
        STA tospawn
        JSR empty
        JSR fresh
        LDA #50
        STA spawntm
        LDA #HOME
        STA px
        JSR room
        LDX #2
        JMP wipeall

goclear:
        LDA #SCLEAR
        STA state
        LDA #250
        STA timer
        LDA sat                 ; 100 points for each 10 percent
        JSR digits
        LDA num
        BEQ gc1
        LDA #1
        LDY #2
        JSR points
gc1:    LDA num+1
        BEQ gc2
        LDY #3
        JSR points
gc2:    LDA perfect
        BEQ gc3
        LDA #5
        LDY #2
        JSR points
gc3:    LDA #5
        JSR sfx
        JSR clear
        LDX #TCLEAR
        JSR printall
        LDX level
        LDA lvname,X
        TAX
        JSR printall
        LDA perfect
        BEQ report
        LDX #TPERFECT
        JSR print

; the figures of the game so far
report: LDX #TREPORT
re1:    JSR printall
        INX
        CPX #TREPORT+6
        BNE re1
        LDX #5
re2:    LDA score,X
        ORA #48
        STA screen+8*40+26,X
        DEX
        BPL re2
        LDX #3
re3:    LDA cash,X
        ORA #48
        STA screen+10*40+26,X
        DEX
        BPL re3
        LDX #3
re4:    LDA nulls,X
        STA screen+10*40+30,X
        LDA #7
        STA $D800+10*40+30,X
        DEX
        BPL re4
        LDX #0
re5:    LDY recell,X
        LDA $00,Y
        STX tmp
        JSR digits
        LDX tmp
        LDA relo,X
        STA ptr
        LDA rehi,X
        STA ptr+1
        LDY #2
re6:    LDA num,Y
        ORA #48
        STA (ptr),Y
        DEY
        BPL re6
        INX
        CPX #4
        BNE re5
        LDA #37                 ; %
        STA screen+18*40+29
        RTS
recell: .byte served,caught,best,sat
relo:   .byte <recell1,<recell2,<recell3,<recell4
rehi:   .byte >recell1,>recell2,>recell3,>recell4
nulls:  .byte 44,48,48,48

doclear:
        LDA timer
        CMP #200                ; not at once: somebody may still be hitting the button
        BCS dc1
        JSR newfire
        BNE dc2
dc1:    DEC timer
        BNE dc3
dc2:    LDX level
        CPX #NLEVELS-1
        BEQ nextlevel
        LDA lvbonus,X
        BEQ nextlevel
        JMP gobonus
nextlevel:
        INC level
        LDA level
        CMP #NLEVELS
        BEQ nl1
        JMP nextturn
nl1:    JMP lastdone
dc3:    RTS

gowin:  DEC level
        LDA #SWIN
        STA state
        JSR clear
        LDX #TWIN
gw1:    JSR printall
        INX
        CPX #TWIN+NWIN
        BNE gw1
        LDA #ENDLESSON
        BEQ gw2
        LDX #TMORE
        JSR print
gw2:    LDX #0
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
        JSR report
        LDX #TRANK
        JSR printall
        JSR rank
        TXA
        CLC
        ADC #TRANKS
        TAX
        JSR print
        LDX #TEND
ge0:    CPX #TEND+NEND
        BEQ ge5
        JSR printall
        INX
        BNE ge0
ge5:    JSR bothends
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

; X: the rank, from the score in steps of 5000
rank:   LDA #0
        LDX score
        BEQ rk2
rk1:    CLC
        ADC #20
        DEX
        BNE rk1
rk2:    LDY score+1
        BEQ rk4
rk3:    CLC
        ADC #2
        DEY
        BNE rk3
rk4:    LDY score+2
        CPY #5
        BCC rk5
        CLC
        ADC #1
rk5:    LDX #5
rk6:    CMP rankat,X
        BCS rk7
        DEX
        BNE rk6
rk7:    RTS

doover: LDA timer
        BEQ do2
        DEC timer
        CMP #190
        BCS do3
do2:    JSR newfire
        BEQ do5
        JMP afterend
do5:
        LDA timer
        BNE do3
        LDA frame
        BNE do3
        LDA frameh
        AND #1
        BNE do3
        JSR waiting             ; somebody is not done yet
        BNE do3
        JMP gotitle
do3:    RTS

dopause:
        JSR newstop
        BNE dz1
        JSR newfire
        BNE dz1
        RTS
dz1:    LDX #SPLAY
        LDA bonus
        BEQ dz3
        LDX #SBONUS
dz3:    STX state
        LDA joy                 ; this button press throws nothing
        STA joyold
        LDX #2
        JSR wipeall
        LDA bonus               ; what was under PAUSE
        BEQ dz4
        JMP bnname
dz4:    LDX boon
        BNE boname
        LDA hz
        BEQ dz9
        CLC
        ADC #TWARN-1
        LDX hzw
        BNE dz2
        ADC #THAZ-TWARN
dz2:    TAX
        JMP print
dz9:    RTS

; X: a power-up. Its name and what it does
boname: TXA
        CLC
        ADC #TBOOST-1
        TAX
        JMP print

; X: row
wipeall:
        JSR setrow
        LDY #39
        LDA #32
wa1:    STA (ptr),Y
        DEY
        BPL wa1
        RTS

; ---------------------------------------------------------------- the player
moveplayer:
        LDA joy
        AND #3
        BNE mp1
        STA mvcd                ; let go: the next push counts at once
        BEQ mp5
mp1:    LDX mvcd
        BEQ mp2
        DEC mvcd
        JMP mp5
mp2:    LDX #MOVERATE
        STX mvcd
        LSR A
        BCC mp3
        LDX lane                ; up, and round from the first to the last
        DEX
        BPL mp4
        LDX nlanes
        DEX
        JMP mp4
mp3:    LDX lane
        INX
        CPX nlanes
        BCC mp4
        LDX #0
mp4:    STX lane
        LDA #HOME
        STA px
        LDA #0
        JSR sfx
mp5:    LDA joy
        AND #8
        BEQ mp6
        LDA px
        CMP #FAR
        BCS mp7
        INC px
        INC px
mp7:    RTS
mp6:    LDA joy
        AND #4
        BEQ mp7
        LDA px
        CMP #HOME+1
        BCC mp7
        DEC px
        DEC px
        RTS

; one press, one package: holding the button does nothing more
throw:  LDA throwt
        BEQ th1
        DEC throwt
th1:    JSR newfire
        BEQ th9
        LDA lane
        JSR stopped
        BNE th3
        LDA #2                  ; this counter stands still
        JMP sfx
th3:    LDY lane
        LDX itemat,Y
        LDA ist,X
        BEQ th2
        INX
        LDA ist,X
        BEQ th2
        INX
        LDA ist,X
        BNE th9
th2:    LDA #1
        STA ist,X
        LDA #0
        STA ixf,X
        LDA px
        CLC
        ADC #8
        STA ix,X
        LDA #8
        STA throwt
        LDA #1
        JMP sfx
th9:    RTS

; ---------------------------------------------------------------- what goes wrong
; the start of a level, and after a mistake
fresh:  JSR nohaz
        LDA isboss
        BNE fsh1
        JMP noboost
fsh1:   LDA #$80                ; sprite 7 is the boss: twice as wide
        STA $D01D
        LDA #0
        STA bosshit
        STA tricktm
        LDA #4                  ; the last place in each lane is for it
        STA cst+3
        STA cst+7
        STA cst+11
        STA cst+15
        LDX #7
        JSR bossin
        JMP noboost

nohaz:  LDA #0
        STA hz
        STA hzleft
        LDA #125
        STA hztm
hz9:    RTS

hazards:
        LDA frame
        AND #3
        BNE hz9
        LDA hz
        BNE hz3
        LDA left                ; not for the last ones, and never together with a power-up
        CMP #3
        BCC hz9
        LDA boon
        ORA bokind
        BNE hz9
        DEC hztm
        BNE hz9
        JSR random
        AND #3
        ORA levk
        TAX
        LDA lvhaz,X
        BEQ nohaz
        STA hz
        JSR random
        AND #3
        CMP nlanes
        BCC hz2
        LDA #1
hz2:    STA hzlane
        LDA #45
        STA hzw
        LDX #2
        JSR wipeall
        LDA hz
        CLC
        ADC #TWARN-1
        TAX
        JSR print
        LDA #12
        JMP sfx
hz3:    LDA hzw
        BEQ hz6
        JSR hzflash
        DEC hzw
        BNE hz9
        LDX hz                  ; now it begins
        LDA hzticks-1,X
        STA hzleft
        JSR hzbegin
        LDX #2
        JSR wipeall
        LDA hz
        CLC
        ADC #THAZ-1
        TAX
        JMP print
hz6:    JSR hzflash
        DEC hzleft
        BNE hz8
        JSR nohaz
        JSR hzlight
        LDX #2
        JMP wipeall
hz8:    RTS

; the counter that stops blinks while that is announced, and is dark while it stands still
hzflash:
        LDA hz
        CMP #1
        BNE hz8
        LDA hzw
        BEQ hzdark
        AND #4
        BEQ hzlight
hzdark: LDA #11
        BNE hzpaint
hzlight:
        LDA chcol+96
hzpaint:
        STA tmp
        LDX hzlane
        LDA lanerow,X
        TAX
        JSR setrow
        LDY #39
        LDA tmp
hzp1:   STA (cptr),Y
        DEY
        BPL hzp1
        RTS

; A: lane. Z is set when it stands still. Keeps X and Y
stopped:
        CMP hzlane
        BNE st9
        LDA hz
        CMP #1
        BNE st9
        LDA hzw
st9:    RTS

; ---------------------------------------------------------------- the boss
; X: its place among the people
bossin: STX bosslot
        LDA #5
        STA cst,X
        LDA #BOSSX
        STA cx,X
        LDA #1
        STA cneed,X
        LDA #0
        STA cty,X
        LDA #220
        STA bosstm
bs9:    RTS

boss0:  LDA left
        BEQ bs9
        LDA bosshit
        BEQ bs1
        DEC bosshit
bs1:    LDA bosstm
        BEQ bs2
        DEC bosstm
        BNE bs9
bs2:    LDX bosslot             ; it waits for what flies to it
        LDY cslane,X
        TYA
        JSR stopped
        BEQ bs9
        LDX itemat,Y
        LDY #3
bs3:    LDA ist,X
        CMP #1
        BEQ bs9
        INX
        DEY
        BNE bs3
        JSR random
        AND #3
        CMP nlanes
        BCS bs9
        ASL A
        ASL A
        ORA #3
        CMP bosslot
        BEQ bs9
        TAY
        JMP leave

; a package hit it. ii: the package
hitboss:
        LDX ii
        LDA #0
        STA ist,X
        LDA #20
        STA bosshit
        LDA bosstm              ; it does not stay long after that
        CMP #60
        BCC hb1
        LDA #60
        STA bosstm
hb1:    LDA #13
        JSR sfx
        LDA #0
        LDY #5
        JSR success
        DEC left
        BNE hb9
        LDA #0                  ; it is done: all go home happy
        STA tospawn
        LDX #11
hb2:    STA ist,X
        DEX
        BPL hb2
        LDX #15
hb3:    LDA cst,X
        BEQ hb5
        CMP #4
        BCC hb4
        LDA #0
        BEQ hb6
hb4:    LDA #2
hb6:    STA cst,X
hb5:    DEX
        BPL hb3
        JSR nohaz
        JSR hzlight
        JSR noboost
        LDX #2
        JSR wipeall
        LDX #TBOSSWIN
        JSR print
        LDA #1                  ; 10000 points
        LDY #1
        JMP points
hb9:    RTS

; A: 4 or 5. X: its place
drawboss:
        BEQ bsd9
        LDA #SPBOSS
        LDY bosshit
        BEQ sp3c
        LDA #SPBOSS+1
sp3c:   LDY csshow,X
        STA shp,Y
        LDA bosshit
        AND #2
        CLC
        ADC cx,X
        STA shx,Y
        LDA bosshit
        AND #4
        BEQ sp3b
        LDA #1
        BNE sp3d
sp3b:   LDA #BOSSCOL
sp3d:   STA shc,Y
        LDY cslane,X
        LDA shen,Y
        ORA csbit,X
        STA shen,Y
bsd9:   RTS

; ---------------------------------------------------------------- power-ups
noboost:
        LDA #0
        STA boon
        STA boleft
        STA bokind
        LDA #90
        STA botm
bo9:    RTS

boosts: LDA #BOOSTSON
        BEQ bo9
        LDA frame
        AND #3
        BNE bo9
        LDA boleft
        BEQ bo1
        DEC boleft
        BNE bo1
        LDA #0                  ; it is over
        STA boon
        LDX #2
        JSR wipeall
bo1:    LDA left                ; not for the last ones: it would come too late
        CMP #3
        BCC bo9
        LDA bokind
        ORA hz
        BNE bo9
        DEC botm
        BNE bo9
        JSR random
        AND #3
        TAY
        CPY nlanes
        BCC bo2
        LDY #0
bo2:    LDX itemat,Y            ; a free place in this lane
        LDA #3
        STA tmp
bo3:    LDA ist,X
        BEQ bo4
        INX
        DEC tmp
        BNE bo3
        LDA #10                 ; none: look again soon
        STA botm
        RTS
bo4:    LDA #3
        STA ist,X
        LDA #0
        STA ixf,X
        LDA #DOOR
        STA ix,X
        LDY bonext              ; one after the other, so all are seen
        INY
        STY bokind
        CPY #5
        BCC bo5
        LDY #0
bo5:    STY bonext
        LDA #130
        STA botm
        RTS

gotboost:
        LDX #2
        JSR wipeall
        LDX bokind
        STX boon
        LDA boticks-1,X
        STA boleft
        JSR boname
        LDA boon
        CLC
        ADC #6
        JSR sfx
        LDA #0
        STA bokind
        LDA boon
        CMP #3
        BNE pu9
        LDA #100
        STA sat
        LDA isboss              ; and the boss takes a hit, but not the last one
        BEQ pushall
        LDA left
        CMP #2
        BCC pushall
        DEC left
        LDA #20
        STA bosshit

; everybody goes back a good way
pushall:
        LDX #15
pu1:    LDA cst,X
        CMP #1
        BNE pu2
        LDA #3
        STA cst,X
        LDA #40
        STA ctm,X
pu2:    DEX
        BPL pu1
pu9:    RTS

; ---------------------------------------------------------------- people
spawn:  LDA tospawn
        BEQ sw9
        DEC spawntm
        BNE sw9
        LDA spgap
        STA spawntm
        JSR random
        EOR frame
        AND #3
        TAY
        LDA #4
        STA tmp3
sw1:    CPY nlanes              ; an open lane with room, and nobody at its door
        BCS sw5
        LDX custat,Y
        LDA #$FF
        STA tmp2
        LDA #4
        STA tmp
sw2:    LDA cst,X
        BNE sw3
        STX tmp2
        BEQ sw4
sw3:    LDA cx,X
        CMP #142
        BCS sw5
sw4:    INX
        DEC tmp
        BNE sw2
        LDX tmp2
        BPL sw6
sw5:    INY
        TYA
        AND #3
        TAY
        DEC tmp3
        BNE sw1
        LDA #12                 ; no place now: look again soon
        STA spawntm
sw9:    RTS
sw6:    JSR random
        AND #7
        ORA levm
        TAY
        LDA lvmix,Y
        STA cty,X
        TAY
        LDA tyneed,Y
        STA cneed,X
        LDA #1
        STA cst,X
        LDA #0
        STA cxf,X
        LDA #DOOR
        STA cx,X
        LDA isboss              ; with the boss there is no end of them
        BNE sw8
        DEC tospawn
sw8:    RTS

movepeople:
        LDX #15
mc1:    LDA cst,X
        BEQ mc9
        CMP #4
        BCS mc9
        CMP #1
        BEQ mcwalk
        CMP #2
        BEQ mcleave
        INC cx,X                ; pushed back, but not out of the door
        LDA cx,X
        CMP #DOOR-6
        BCC mc2
        LDA #DOOR-6
        STA cx,X
mc2:    DEC ctm,X
        BNE mc9
        LDA #1
        STA cst,X
        BNE mc9
mcleave:
        INC cx,X
        INC cx,X
        LDA cx,X
        CMP #172
        BCC mc9
        JSR gone
        JMP mc9
mcwalk: LDA boon                ; slowly now: every other picture
        CMP #2
        BNE mcw1
        LDA frame
        LSR A
        BCS mc9
mcw1:   LDA cslane,X
        JSR stopped
        BEQ mc9
        JSR mcstep
        LDA hz                  ; in a hurry: every other picture two steps
        CMP #3
        BNE mcw2
        LDA hzw
        BNE mcw2
        LDA frame
        LSR A
        BCC mcw2
        JSR mcstep
mcw2:   LDA cty,X
        CMP #LEAVER
        BNE mcw3
        JSR vanish
mcw3:   LDA cx,X
        CMP #LATE
        BCS mc9
        LDA #1
        STA why
        LDA cslane,X
        STA whylane
mc9:    DEX
        BMI mc10
        JMP mc1
mc10:   RTS
mcstep: LDA cty,X
        TAY
        LDA cxf,X
        SEC
        SBC spdlo,Y
        STA cxf,X
        LDA cx,X
        SBC spdhi,Y
        STA cx,X
        RTS

; ---------------------------------------------------------------- things
movethings:
        LDX #11
mi1:    LDA ist,X
        BEQ mi9
        LDA itlane,X
        JSR stopped
        BEQ mi9
        LDA ist,X
        CMP #1
        BNE miback
        LDA hz                  ; slow packages: every other picture
        CMP #2
        BNE mi0
        LDA hzw
        BNE mi0
        LDA frame
        LSR A
        BCS mi9
mi0:
        LDA ixf,X
        CLC
        ADC #GVLO
        STA ixf,X
        LDA ix,X
        ADC #GVHI
        STA ix,X
        CMP #DOOR+2
        BCC mi2
        LDA #0                  ; nobody wanted it
        STA ist,X
        LDA #2
        JMP miwrong
mi2:    LDY itlane,X
        LDA custat,Y
        TAY
        LDA #4
        STA tmp
mi3:    LDA cst,Y
        AND #1                  ; coming or pushed back
        BEQ mi4
        LDA ix,X
        SEC
        SBC cx,Y
        CLC
        ADC #8
        CMP #16
        BCC mihit
mi4:    INY
        DEC tmp
        BNE mi3
mi9:    DEX
        BPL mi1
        RTS
mihit:  STX ii
        STY ci
        JSR serve
        LDX ii
        JMP mi9
miback: LDA hz                  ; nothing comes back now
        CMP #7
        BNE mib1
        LDA hzw
        BEQ mi9
mib1:   LDY level
        LDA ixf,X
        SEC
        SBC lvgtlo,Y
        STA ixf,X
        LDA ix,X
        SBC lvgthi,Y
        STA ix,X
        LDY itlane,X
        CPY lane
        BNE mi5
        LDA px
        CLC
        ADC #10
        CMP ix,X
        BCC mi9
mi6:    STX ii
        LDA ist,X
        TAY
        LDA #0
        STA ist,X
        CPY #3
        BEQ mi7
        JSR catch
        JMP mi8
mi7:    JSR gotboost
mi8:    LDX ii
        JMP mi9
mi5:    LDA ix,X
        CMP #HOME
        BCC mi10
        JMP mi9
mi10:   LDA ist,X
        CMP #3
        BEQ mi11
        LDA boon                ; the helper catches it
        CMP #4
        BEQ mi6
        LDA #0
        STA ist,X
        LDA #3
miwrong:
        STA why
        LDA itlane,X
        STA whylane
        JMP mi9
mi11:   LDA #0                  ; a power-up nobody took does no harm
        STA ist,X
        STA bokind
        JMP mi9

; ii: the package, ci: the guest who gets it
serve:  LDA bonus
        BEQ sv00
        JMP bnhit
sv00:   LDX ci
        LDA cst,X
        CMP #5
        BNE sv0
        JMP hitboss
sv0:
        LDY cty,X
        STY kind
        DEC cneed,X
        BEQ sv1
        LDA #3                  ; wants more: goes back a little
        STA cst,X
        LDA #16
        STA ctm,X
        LDX ii
        LDA #0
        STA ist,X
        LDA #3
        JSR sfx
        LDA #0
        LDY #1
        JMP success
sv1:    LDA #2
        STA cst,X
        LDA cx,X
        SEC                     ; the answer starts beside the guest, not in front
        SBC #10
        LDX ii
        STA ix,X
        JSR given
        LDX kind                ; money
        LDY #3
        LDA tycash,X
        JSR lean
sv2:    CLC
        ADC cash,Y
        CMP #10
        BCC sv3
        SBC #10
        STA cash,Y
        LDA #1
        DEY
        BPL sv2
        BMI sv4
sv3:    STA cash,Y
sv4:    LDA sat
        CLC
        ADC #3
        CMP #100
        BCC sv5
        LDA #100
sv5:    STA sat
        LDA #4
        JSR sfx
        LDX kind
        LDY tyhund,X
        LDA tythou,X
        JMP success

catch:  LDA bonus
        BEQ ca1
        JMP bncatch
ca1:    INC caught
        LDA #5
        JSR sfx
        LDA #0
        LDY #5

; A, Y: thousands and hundreds of points. Each success in a row counts for the multiplier
success:
        STA aw1
        STY aw2
        LDA combo
        CMP #99
        BCS su1
        INC combo
su1:    LDA combo
        CMP best
        BCC su2
        STA best
su2:    LDX #1
        CMP #5
        BCC su3
        INX
        CMP #10
        BCC su3
        INX
        CMP #20
        BCC su3
        INX
        CMP #30
        BCC su3
        INX
su3:    STX mult
        LDA boon                ; double points
        CMP #1
        BNE su7
        TXA
        ASL A
        TAX
su7:    STX awn
su4:    LDA aw1
        BEQ su5
        LDY #2
        JSR points
su5:    LDA aw2
        BEQ su6
        LDY #3
        JSR points
su6:    DEC awn
        BNE su4
        RTS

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
        BMI pt5
        LDA score,Y
        ADC #0                  ; carry is set
        JMP pt1
pt2:    STA score,Y
pt3:    LDA score+1             ; one more life for every 100000 points
        CMP tmp2
        BEQ pt4
        CMP #0
        BNE pt4
        LDA #EXTRALIFE
        BEQ pt4
        LDA lives
        CMP #9
        BCS pt4
        INC lives
pt4:    LDX tmp3
        RTS
pt5:    LDY #5                  ; it stays at 999999
        LDA #9
pt6:    STA score,Y
        DEY
        BPL pt6
        BMI pt3

; ---------------------------------------------------------------- what the sprites show
setsprites:
        LDA #0
        STA shen
        STA shen+1
        STA shen+2
        STA shen+3
        LDX lane
        LDY laneat,X            ; the player
        LDA px
        STA shx,Y
        LDX who
        LDA plcol,X
        STA shc,Y
        LDA #SPPLAYER
        LDX throwt
        BEQ sp1
        LDA #SPPLAYER+1
sp1:    STA shp,Y
        LDX lane
        LDA #1
        STA shen,X
        LDA pdead               ; after a mistake the player blinks
        AND #4
        BEQ sp2
        LDA #0
        STA shen,X
sp2:    LDX #15
sp3:    LDA cst,X
        BEQ sp9
        CMP #4
        BCC sp3a
        JSR drawboss
        JMP sp9
sp3a:   LDA cty,X
        CMP #GHOST
        BNE sp3e
        JSR unseen
        BCC sp9
sp3e:   LDY csshow,X
        LDA cx,X
        STA shx,Y
        STY base
        LSR A                   ; legs move with the way they went
        LSR A
        AND #1
        STA tmp
        LDA cst,X
        LDY cty,X
        CMP #2
        BNE sp4
        LDA typtr,Y
        CLC
        ADC #2
        JMP sp5
sp4:    LDA typtr,Y
        CLC
sp5:    ADC tmp
        STA tmp
        LDA cx,X                ; close to the player: white and own color in turn
        CMP #62
        LDA tycol,Y
        BCS sp6
        STA tmp2
        LDA frame
        AND #8
        BEQ sp7
        LDA #1
        BNE sp6
sp7:    LDA tmp2
sp6:    LDY base
        STA shc,Y
        LDA tmp
        STA shp,Y
        LDY cslane,X
        LDA shen,Y
        ORA csbit,X
        STA shen,Y
sp9:    DEX
        BMI sp10
        JMP sp3
sp10:
        LDX #11
si1:    LDA ist,X
        BEQ si9
        LDY itshow,X
        CMP #1
        BNE si2
        LDA #GIVECOL
        STA shc,Y
        LDA #SPGIVE
        BNE si3
si2:    CMP #3
        BNE si5
        STX tmp                 ; a power-up: white and its own color in turn
        LDX bokind
        LDA frame
        AND #8
        BEQ si4
        LDA #1
        BNE si6
si4:    LDA bocol-1,X
si6:    STA shc,Y
        TXA
        CLC
        ADC #SPBOOST-1
        LDX tmp
        JMP si3
si5:    LDA #GETCOL
        STA shc,Y
        LDA frame
        LSR A
        LSR A
        LSR A
        AND #1
        CLC
        ADC #SPGET
si3:    STA shp,Y
        LDA ix,X
        STA shx,Y
        LDY itlane,X
        LDA shen,Y
        ORA itbit,X
        STA shen,Y
si9:    DEX
        BPL si1
        RTS

bandat: .byte FRAMELINE,FRAMELINE+40,FRAMELINE+80,FRAMELINE+120
laney:  .byte 77,117,157,197
laneat: .byte 0,8,16,24
custat: .byte 0,4,8,12
itemat: .byte 0,3,6,9
cslane: .byte 0,0,0,0,1,1,1,1,2,2,2,2,3,3,3,3
csshow: .byte 4,5,6,7,12,13,14,15,20,21,22,23,28,29,30,31
csbit:  .byte 16,32,64,128,16,32,64,128,16,32,64,128,16,32,64,128
itlane: .byte 0,0,0,1,1,1,2,2,2,3,3,3
itshow: .byte 1,2,3,9,10,11,17,18,19,25,26,27
itbit:  .byte 2,4,8,2,4,8,2,4,8,2,4,8
lanerow: .byte 6,11,16,21
closed: .byte 32,3,12,15,19,5,4,32,32,32,32,32
bocol:  .byte 7,3,14,13,10
boticks: .byte 125,125,35,150,250
hzticks: .byte 75,100,75,30,30,30,50,100
mark1:  .byte $52,$50,$47,$53,1

; ---------------------------------------------------------------- sound
; include sound

; ---------------------------------------------------------------- the high score on disk
; include disk

; ---------------------------------------------------------------- GENERATED
