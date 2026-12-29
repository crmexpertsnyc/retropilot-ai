; RetroPilot engine: point-and-click adventure, version 0.1.0. Copyright (c) the RetroPilot authors, MIT license.
; Rooms, verbs, things, people and conversations on the Commodore 64. No interrupts. What happens is not in this file: it follows
; from chains of rules that "__init__.py" writes below "GENERATED" from the design; "model.py" plays the same chains in Python.
; Written for the assembler in app/library/asm6502.py; 64tass makes the same bytes from it.

; ---------------------------------------------------------------- memory
screen  = $0400
sprptr  = $07F8
tele    = $0340         ; what the game tells a tester (see README.md)
mailno  = $0360         ; a pointer from outside: when this number changes, its place counts
mailx   = $0361         ; 0 to 159
maily   = $0362         ; 0 to 199
mailhit = $0363         ; when this number changes, the button was pressed
mailok  = $0364         ; "P": this program reads the four bytes above
backdrop = $3B00        ; the tiles of a room are put here

; people: 0 the player, 1 and 2 others in the room
aon     = $C000
ax      = $C004         ; the middle, in steps of 2 dots
ay      = $C008         ; the line below the feet, 0 to 128
aface   = $C00C         ; 0 right, 1 left, 2 to the front
atop    = $C010         ; pictures
abot    = $C014
acol1   = $C018
acol2   = $C01C
athing  = $C020
abeh    = $C024         ; behind the scenery
awalk   = $C028
order   = $C02C
; what the sprites show
shx     = $C040
shhi    = $C048
shy     = $C050
shp     = $C058
shc     = $C060
shon    = $C068
chlist  = $C070         ; answers that can be given
invlist = $C080         ; what is carried
loccol  = $CA00         ; colors of the tiles of this room, 4 each
vars    = $C100
now     = $C200         ; the blocks of the room as they should be
shown   = $C300         ; and as they are on the screen
dirs    = $C400         ; for each step of the floor: which way leads to the goal
queue   = $C500
codebuf = $C700         ; a code as numbers from 0 to 31
inbuf   = $C740         ; the one that is entered
sav     = $C800         ; what a code holds: the room, then the variables
walkmap = $C600         ; 0 blocked, 1 floor, 2 floor behind the scenery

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
rm      = $19
cx      = $1A           ; the pointer, in steps of 2 dots
cy      = $1B           ; and in lines
held    = $1C           ; how long the joystick was held
hit     = $1D           ; the button was pressed now
mode    = $1E
sptr    = $20           ; the script that runs
nptr    = $22           ; the part of the conversation
cond    = $24           ; a chain of rules
textp   = $26           ; the text that is read
verb    = $2A           ; the chosen verb, $FF: none
firstt  = $2B           ; the first of two things
hover   = $2C           ; the thing below the pointer
hverb   = $2D           ; the verb below the pointer, $FF: none
hrow    = $2E
hcol    = $2F
pverb   = $30           ; what will be done
pa      = $31
pb      = $32
pcell   = $33           ; where the player stands
goal    = $34
gface   = $35
after   = $36           ; when the way is done: 0 nothing, 1 do it, 2 go on with the script
wcnt    = $37           ; steps left to the next cell
wdir    = $38
search  = $39           ; the way is looked for
qhead   = $3A
qtail   = $3B
mstep   = $3C
mtick   = $3D
mlen    = $3E
song    = $3F
sfxt    = $40
sfxid   = $41
sfxf    = $42
pw      = $43
cyc     = $44
runold  = $45
worst   = $46
drawn   = $47
rtime   = $48
nchoice = $49
txafter = $4A           ; after a text: 0 go on, 1 the answers
invn    = $4B
invtop  = $4C
dirty   = $4D
seenv   = $4E           ; what the sentence line shows: verb, first, thing
seena   = $4F
seenh   = $50
col     = $51
row     = $52
cnt     = $53
ending  = $54
deeds   = $55           ; for a tester: how many things were done
mailold = $56
hitold  = $57
keyold  = $58
who     = $59
hintno  = $5A           ; the hint that was given last, and how far
hintat  = $5B
okr     = $5C           ; free to the right, left, below, above
okl     = $5D
okd     = $5E
oku     = $5F
gap     = $65           ; 1: an empty row between the answers
near    = $60
crc     = $66           ; codes: the check
crch    = $67
bitv    = $68           ; the letter that is made, and how many bits it still needs
bitn    = $69
cpos    = $6A           ; its place
rdv     = $6B           ; the letter that is read, its bits, its place
rdn     = $6C
rdp     = $6D
field   = $6E
typed   = $6F           ; letters of a code that were entered
wrong   = $70           ; 1: the code did not fit
sum     = $71
sumh    = $72
best    = $61
paint   = $62
hiverb  = $63
hiline  = $64

VNONE   = $FF
VWALK   = 0
VLOOK   = 1
VUSE    = 3
VGIVE   = 7
VHINT   = 10
VMENU   = 11

MCMD    = 0
MWALK   = 1
MTEXT   = 2
MCHOICE = 3
MWAIT   = 4
MGO     = 5             ; the script goes on in the next step

STITLE  = 0
SREADY  = 1
SPLAY   = 2
SWIN    = 5
SPAUSE  = 6
SCODE   = 7
SENTER  = 8

; ---------------------------------------------------------------- start
        * = $0801
        .byte $0B,$08,10,0,$9E,$32,$30,$36,$31,0,0,0    ; 10 SYS 2061

start:  SEI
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
clrram: STA aon,X
        STA vars,X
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
        STA $D021
        STA $D015
        STA $D01D
        STA $D01B
        STA $D017
        LDA #$FE                ; the pointer is drawn finely, people in several colors
        STA $D01C
        LDA #MCOL1
        STA $D025
        LDA #MCOL2
        STA $D026
        LDA #6
        STA skip
        LDX #4                  ; "RPGS", version 1
mark:   LDA mark1,X
        STA tele,X
        DEX
        BPL mark
        LDA #'P'
        STA mailok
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
        JSR readmail
        JSR runstate
        INC rtime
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
        LDA abeh+3
        STA $D01B
        RTS

runstate:
        LDX state
        LDA stlo,X
        STA tptr
        LDA sthi,X
        STA tptr+1
        JMP (tptr)
stlo:   .byte <dotitle,<dotitle,<doplay,<dotitle,<dotitle,<dowin,<dopause,<docode,<doenter
sthi:   .byte >dotitle,>dotitle,>doplay,>dotitle,>dotitle,>dowin,>dopause,>docode,>doenter
mark1:  .byte $52,$50,$47,$53,1

; include input

; the button, and a pointer from outside
readmail:
        LDA #0
        STA hit
        JSR newfire
        BEQ rm1
        INC hit
rm1:    LDA mailno
        CMP mailold
        BEQ rm2
        STA mailold
        LDA mailx
        CMP #160
        BCS rm2
        STA cx
        LDA maily
        CMP #200
        BCS rm2
        STA cy
rm2:    LDA mailhit
        CMP hitold
        BEQ rm3
        STA hitold
        INC hit
rm3:    RTS

; the joystick moves the pointer: slowly at first, then faster
movecur:
        LDA joy
        AND #$0F
        BNE mc1
        STA held
        RTS
mc1:    LDX held
        CPX #8
        BCS mc2
        INC held
mc2:    LDY #1
        CPX #8
        BCC mc3
        LDY #2
mc3:    STY tmp
        LDA joy
        AND #8
        BEQ mc4
        LDA cx
        CLC
        ADC tmp
        CMP #158
        BCC mc3a
        LDA #158
mc3a:   STA cx
mc4:    LDA joy
        AND #4
        BEQ mc5
        LDA cx
        SEC
        SBC tmp
        BCS mc4a
        LDA #0
mc4a:   STA cx
mc5:    ASL tmp
        LDA joy
        AND #2
        BEQ mc6
        LDA cy
        CLC
        ADC tmp
        CMP #198
        BCC mc5a
        LDA #198
mc5a:   STA cy
mc6:    LDA joy
        AND #1
        BEQ mc7
        LDA cy
        SEC
        SBC tmp
        BCS mc6a
        LDA #0
mc6a:   STA cy
mc7:    RTS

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
        LDA state               ; only while playing: drawing a room takes longer and does no harm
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
        LDX rm
        INX
        STX tele+8
        LDA mode
        STA tele+9
        LDA pal
        STA tele+16
        LDA deeds
        STA tele+17
        LDA ending
        STA tele+18
        LDA worst
        STA tele+19
        LDA joy
        STA tele+20
        LDA cx                  ; what the joystick moves
        STA tele+21
        LDA ax
        STA tele+22
        LDA pcell
        STA tele+23
        RTS

; ---------------------------------------------------------------- screen
; include row

; everything empty, X: 0 title, 1 room
clear:  LDA vicmem,X
        STA $D018
        LDA vicmode,X
        STA $D016
        LDX #0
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
        INC drawn
        RTS
vicmem: .byte $18,$1E
vicmode:
        .byte $08,$18

; include text

; X: row. Makes the whole row empty
wipeall:
        JSR setrow
        LDY #39
        LDA #32
wa1:    STA (ptr),Y
        DEY
        BPL wa1
        RTS

; the lower part of the screen
wipepanel:
        LDX #17
wp1:    STX tmp3
        JSR wipeall
        LDX tmp3
        INX
        CPX #25
        BNE wp1
        INC drawn
        RTS

; a text at tptr from Y on in the row of ptr, color paint. Ends at 0. Gives the next column in Y
puts:   STY tmp3
        LDY #0
pu1:    LDA (tptr),Y
        BEQ pu2
        STY tmp2
        LDY tmp3
        STA (ptr),Y
        LDA paint
        STA (cptr),Y
        INC tmp3
        LDY tmp2
        INY
        BNE pu1
pu2:    LDY tmp3
        RTS

; X: thing. Its name to tptr
nameof: LDA thnmlo,X
        STA tptr
        LDA thnmhi,X
        STA tptr+1
        RTS
; X: verb, the same
verbof: LDA vnmlo,X
        STA tptr
        LDA vnmhi,X
        STA tptr+1
        RTS

; ---------------------------------------------------------------- title
gotitle:
        LDX #0
        JSR clear
        LDA #STITLE
        STA state
        LDX #0
gt1:    LDA logochr,X
        STA screen+164,X
        LDA logochr+32,X
        STA screen+204,X
        LDA logochr+64,X
        STA screen+244,X
        LDA logochr+96,X
        STA screen+284,X
        LDA LOGO0
        STA $D8A4,X
        LDA LOGO1
        STA $D8CC,X
        LDA LOGO2
        STA $D8F4,X
        LDA LOGO3
        STA $D91C,X
        INX
        CPX #32
        BNE gt1
        LDX #0
gt2:    TXA
        PHA
        JSR print
        PLA
        TAX
        INX
        CPX #NTITLE
        BNE gt2
        LDX #2                  ; who plays along
gt3:    LDA titleon,X
        STA aon,X
        LDA titlex,X
        STA ax,X
        LDA #124
        STA ay,X
        LDA #2
        STA aface,X
        LDA titletop,X
        STA atop,X
        LDA titlebot,X
        STA abot,X
        LDA titlec1,X
        STA acol1,X
        LDA titlec2,X
        STA acol2,X
        LDA #0
        STA abeh,X
        STA awalk,X
        DEX
        BPL gt3
        LDX #0
        JMP setsong

dotitle:
        JSR people
        LDA hit
        BEQ dt9
        JSR forget
        LDX #1
        JSR clear
        LDA #<startscr
        STA sptr
        LDA #>startscr
        STA sptr+1
        LDA #MGO
        STA mode
        JMP begin

; everything as in a new game
forget: LDX #0
fg1:    LDA varinit,X
        STA vars,X
        INX
        CPX #NVARS
        BNE fg1
        LDA #0
        STA invtop
        STA deeds
        STA ending
        STA aon
        STA aon+1
        STA aon+2
        STA worst
        STA hintat
        STA wcnt
        STA search
        STA firstt
        LDA #VNONE
        STA hintno
        STA verb
        LDA #80
        STA cx
        LDA #100
        STA cy
dt9:    RTS
begin:  LDA #SPLAY
        STA state
        LDX #1
        JMP setsong

; ---------------------------------------------------------------- playing
doplay: JSR movecur
        JSR newstop
        BEQ pl1
        LDA mode
        CMP #MCMD
        BNE pl1
        JMP gopause
pl1:    LDX mode
        LDA modelo,X
        STA tptr
        LDA modehi,X
        STA tptr+1
        JSR pljump
        JSR people
        JMP pointer
pljump: JMP (tptr)
modelo: .byte <docmd,<dowalk,<dotext,<dochoice,<dowait,<script
modehi: .byte >docmd,>dowalk,>dotext,>dochoice,>dowait,>script

docmd:  JSR keys
        JSR look
        JSR telline
        LDA hit
        BEQ dc9
        JMP click
dc9:    RTS

dowait: DEC timer
        BNE dc9
        JMP script

; ---- what is below the pointer: hover, hverb
look:   LDA #0
        STA hover
        LDA #VNONE
        STA hverb
        LDA cx
        LSR A
        LSR A
        STA hcol
        LDA cy
        LSR A
        LSR A
        LSR A
        STA hrow
        CMP #16
        BCS lkpan
        LDX #2                  ; people first
lk1:    LDA aon,X
        BEQ lk2
        LDA cx
        SEC
        SBC ax,X
        CLC
        ADC #6
        CMP #13
        BCS lk2
        LDA ay,X
        SEC
        SBC cy
        BCC lk2
        CMP #42
        BCS lk2
        LDA athing,X
        STA hover
        RTS
lk2:    DEX
        BNE lk1
        LDX rm
        LDA rmhitlo,X
        STA ptr
        LDA rmhithi,X
        STA ptr+1
lk3:    LDY #0
        LDA (ptr),Y
        BEQ lk9
        TAX
        INY
        LDA hcol
        CMP (ptr),Y
        BCC lk5
        INY
        LDA hrow
        CMP (ptr),Y
        BCC lk5
        INY
        LDA hcol
        CMP (ptr),Y
        BCS lk5
        INY
        LDA hrow
        CMP (ptr),Y
        BCS lk5
        JSR visible
        BEQ lk5
        STX hover
        RTS
lk5:    LDA ptr
        CLC
        ADC #5
        STA ptr
        BCC lk3
        INC ptr+1
        BNE lk3
lkpan:  SBC #18
        BCC lk9
        STA tmp                 ; rows below the first one
        LDA hcol
        CMP #28
        BCS lkinv
        LDX #0                  ; the verbs: 9 columns, 2 rows
lk6:    CMP #10
        BCC lk7
        SBC #9
        INX
        BNE lk6
lk7:    CPX #3
        BCS lk9
        STX tmp2
        LDA tmp
        LSR A
        TAX
        LDA times3,X
        CLC
        ADC tmp2
        TAX
        LDA verbat,X
        STA hverb
lk9:    RTS
lkinv:  LDA tmp
        CMP #6
        BCS lk9                 ; the row with MORE
        ADC invtop
        CMP invn
        BCS lk9
        TAX
        LDA invlist,X
        STA hover
        RTS
times3: .byte 0,3,6,9
verbat: .byte 1,2,3,4,5,6,7,8,9,0,10,11

; X: thing. Can it be seen here? Z set: no. Keeps X
visible:
        LDY thvar,X
        LDA thtype,X
        CMP #1
        BNE vi1
        LDA vars,Y              ; an item lies in the room
        CMP #2
        BEQ vi2
        LDA #0
        RTS
vi1:    LDA vars,Y
        RTS
vi2:    LDA #1
        RTS

; ---- the line with the sentence
telline:
        LDA verb
        CMP seenv
        BNE tn1
        LDA firstt
        CMP seena
        BNE tn1
        LDA hover
        CMP seenh
        BNE tn1
        JMP verbcol
tn1:    LDA verb
        STA seenv
        LDA firstt
        STA seena
        LDA hover
        STA seenh
        LDX #16
        JSR wipeall
        LDA #7
        STA paint
        LDX verb
        BPL tn2
        LDX hover               ; no verb was chosen: what a click would do
        BEQ tn9
        LDA thdef,X
        TAX
tn2:    STX tmp
        JSR verbof
        LDY #1
        JSR puts
        INY
        LDX firstt
        BEQ tn4
        JSR nameof
        JSR puts
        INY
        LDX #VWITH
        LDA verb
        CMP #VGIVE
        BNE tn3
        INX
tn3:    JSR verbof
        JSR puts
        INY
tn4:    LDX hover
        BEQ tn9
        JSR nameof
        JSR puts
tn9:    LDA #$FE
        STA hiverb
        LDX #11
tn9a:   TXA
        PHA
        LDA #3
        JSR colorverb
        PLA
        TAX
        DEX
        BPL tn9a
verbcol:
        LDA hverb               ; the verb below the pointer in another color
        CMP hiverb
        BEQ vc9
        PHA
        LDX hiverb
        LDA #3
        JSR colorverb
        PLA
        STA hiverb
        TAX
        LDA #7
        JSR colorverb
        LDX verb
        LDA #1
colorverb:
        CPX #12
        BCS vc9
        STA paint
        LDA vrow,X
        STA tmp
        LDA vcol,X
        STA tmp2
        LDX tmp
        JSR setrow
        LDY tmp2
        LDX #8
        LDA paint
vc1:    STA (cptr),Y
        INY
        DEX
        BNE vc1
vc9:    RTS
vrow:   .byte 24,18,18,18,20,20,20,22,22,22,24,24
vcol:   .byte 1,1,10,19,1,10,19,1,10,19,10,19

; ---- the verbs and what is carried
panel:  JSR wipepanel
        LDX #11
pn1:    TXA
        PHA
        LDA vrow,X
        TAX
        JSR setrow
        LDA #3
        STA paint
        PLA
        PHA
        TAX
        JSR verbof
        LDY vcol,X
        JSR puts
        PLA
        TAX
        DEX
        BPL pn1
        LDA #$FE
        STA hiverb
        STA seenv
; fall through: the list of things
inventory:
        LDX #0
        STX invn
        LDX #1
in1:    CPX #NTHINGS+1
        BCS in3
        LDA thtype,X
        CMP #1
        BNE in2
        LDY thvar,X
        LDA vars,Y
        CMP #1
        BNE in2
        LDY invn
        TXA
        STA invlist,Y
        INC invn
in2:    INX
        BNE in1
in3:    LDA invtop
        CMP invn
        BCC in4
        LDA #0
        STA invtop
in4:    LDA #0
        STA cnt
in5:    LDA cnt
        CLC
        ADC #18
        TAX
        JSR setrow
        LDY #39
        LDA #32
in6:    STA (ptr),Y
        DEY
        CPY #28
        BCS in6
        LDA cnt
        CLC
        ADC invtop
        CMP invn
        BCS in7
        TAX
        LDA invlist,X
        TAX
        JSR nameof
        LDA #1
        STA paint
        LDY #28
        JSR puts
in7:    INC cnt
        LDA cnt
        CMP #6
        BNE in5
        LDA invn
        CMP #7
        BCC in9
        LDX #24
        JSR setrow
        LDX #VMORE
        JSR verbof
        LDA #3
        STA paint
        LDY #28
        JSR puts
in9:    RTS

; ---- keys for the verbs
keys:   LDA joy                 ; both ports share their lines with the keyboard
        BNE ke9
        LDX #11
ke1:    LDA keyrow,X
        STA $DC00
        LDA $DC01
        AND keybit,X
        BEQ ke2
        DEX
        BPL ke1
        LDA #$FF
        STA $DC00
        STA keyold
        RTS
ke2:    LDA #$FF
        STA $DC00
        CPX keyold
        BEQ ke9
        STX keyold
        TXA
        JMP setverb
ke9:    RTS
keyrow: .byte $FD,$DF,$DF,$F7,$FB,$EF,$FB,$F7,$FD,$F7,$F7,$EF   ; W L P U T O C G S Y H M
keybit: .byte $02,$04,$02,$40,$40,$40,$10,$04,$20,$02,$20,$10

; ---------------------------------------------------------------- the button
click:  LDA hrow
        CMP #16
        BCC ckroom
        LDA hverb
        CMP #VNONE
        BNE setverb
        LDA hover
        BNE command
        LDA hcol                ; MORE
        CMP #28
        BCC ck9
        LDA hrow
        CMP #24
        BNE ck9
        LDA invtop
        CLC
        ADC #6
        STA invtop
        JMP inventory
ckroom: LDA hover
        BNE command
        LDA #VNONE              ; the floor: go there
        STA verb
        LDA #0
        STA firstt
        STA after
        JSR nearest
        LDA #3
        STA gface
        JMP walkto
ck9:    RTS

setverb:
        CMP #VHINT
        BNE sv1
        JMP givehint
sv1:    CMP #VMENU
        BNE sv2
        JMP gopause
sv2:    STA verb
        LDA #0
        STA firstt
        RTS

; A: the thing that was clicked
command:
        STA tmp
        LDX tmp
        LDY verb
        BPL cm1
        LDA thdef,X
        TAY
cm1:    STY tmp2
        LDA firstt
        BEQ cm2
        CMP tmp                 ; with itself: leave it
        BEQ cm8
        STA pa
        STX pb
        JMP cm6
cm2:    STX pa
        LDA #0
        STA pb
        CPY #VUSE
        BEQ cm3
        CPY #VGIVE
        BNE cm6
cm3:    LDA thtype,X            ; something carried needs a second thing
        CMP #1
        BNE cm6
        LDA thalone,X
        BNE cm6
        LDY thvar,X
        LDA vars,Y
        CMP #1
        BNE cm6
        STX firstt
        LDA tmp2
        STA verb
        RTS
cm6:    LDA tmp2
        STA pverb
        JSR nocmd
        LDA pverb
        CMP #VLOOK
        BEQ cmdo
        LDX pb                  ; go to the second thing, else to the first
        BEQ cm7
        JSR faraway
        BCS cmfar
        LDX pa
        JSR faraway
        BCS cmfar
        LDX pb
        JSR carried
        BNE cmgo
cm7:    LDX pa
        JSR faraway
        BCS cmfar
        LDX pa
        JSR carried
        BEQ cmdo
cmgo:   LDA thstand,X
        STA goal
        LDA thface,X
        STA gface
        LDA #1
        STA after
        JMP walkto
cm8:
nocmd:  LDA #VNONE
        STA verb
        LDA #0
        STA firstt
        RTS
cmfar:  LDA #<farscr
        STA sptr
        LDA #>farscr
        STA sptr+1
        JMP script

; X: thing. Z set: it is carried. Keeps X
carried:
        LDA thtype,X
        CMP #1
        BNE ca1
        LDY thvar,X
        LDA vars,Y
        CMP #1
        RTS
ca1:    LDA #1
        RTS

; X: thing. C set: nobody can stand near it
faraway:
        JSR carried
        BEQ fa1
        LDA thstand,X
        CMP #$FF
        RTS
fa1:    CLC
        RTS

; ---- do it: the first rule that fits, else the line of the verb
cmdo:   INC deeds
        LDX pa
        LDA thrulo,X
        STA cond
        LDA thruhi,X
        STA cond+1
        LDY #0
cd1:    LDA (cond),Y            ; the length of this rule; 0: the last one was before
        BEQ cd5
        INY
        LDA (cond),Y
        CMP pverb
        BNE cd2
        INY
        LDA (cond),Y
        CMP pb
        BNE cd2
        LDA #3
        JSR holds
        BCS cd8
cd2:    JSR nextrule
        JMP cd1
cd5:    LDX pverb
        LDA dflo,X
        STA sptr
        LDA dfhi,X
        STA sptr+1
        JMP script
cd8:    JMP script

; cond: a rule. To the next one. Gives Y=0
nextrule:
        LDY #0
        LDA (cond),Y
        CLC
        ADC cond
        STA cond
        BCC nr1
        INC cond+1
nr1:    RTS

; A: where the conditions begin behind cond. C set: all are true, and sptr stands behind them
holds:  TAY
ho1:    LDA (cond),Y
        BEQ ho8
        STA tmp
        INY
        LDA (cond),Y
        TAX
        LDA vars,X
        INY
        CMP (cond),Y            ; C: not less, Z: equal
        PHP
        INY
        LDX tmp
        DEX
        BEQ hoeq
        DEX
        BEQ hone
        DEX
        BEQ hoge
        PLP                     ; less
        BCC ho1
        CLC
        RTS
hoeq:   PLP
        BEQ ho1
        CLC
        RTS
hone:   PLP
        BNE ho1
        CLC
        RTS
hoge:   PLP
        BCS ho1
        RTS
ho8:    TYA
        SEC
        ADC cond
        STA sptr
        LDA cond+1
        ADC #0
        STA sptr+1
        SEC
        RTS

; ---------------------------------------------------------------- scripts
; the next byte of the script
fetch:  LDY #0
        LDA (sptr),Y
        INC sptr
        BNE fe1
        INC sptr+1
fe1:    CMP #0
        RTS

script: JSR fetch
        TAX
        LDA oplo,X
        STA tptr
        LDA ophi,X
        STA tptr+1
        JMP (tptr)
oplo:   .byte <opend,<opset,<opadd,<opsay,<optalk,<opgo,<opfin,<opsound,<opwait,<opwalk,<ophint
ophi:   .byte >opend,>opset,>opadd,>opsay,>optalk,>opgo,>opfin,>opsound,>opwait,>opwalk,>ophint

opend:  LDA #MCMD
        STA mode
        JSR update
        JMP panel

; show what changed
update: LDA dirty
        BEQ up9
        LDA #0
        STA dirty
        JSR setactors
        JMP refresh
up9:    RTS

opset:  JSR fetch
        TAX
        JSR fetch
        STA vars,X
        INC dirty
        JMP script

opadd:  JSR fetch
        TAX
        JSR fetch
        CLC
        BMI oa1
        ADC vars,X
        CMP #100
        BCC oa2
        LDA #99
        BNE oa2
oa1:    ADC vars,X
        BCS oa2
        LDA #0
oa2:    STA vars,X
        JMP script

opsay:  JSR fetch
        STA who
        JSR fetch
        STA textp
        JSR fetch
        STA textp+1
        LDA #0
        STA txafter
saypage:
        JSR update
        JSR wipepanel
        LDX #16
        JSR wipeall
        LDX who
        BEQ sy1
        LDX #17                 ; who speaks
        JSR setrow
        LDX who
        JSR nameof
        LDA #7
        STA paint
        LDY #1
        JSR puts
        LDA #58
        STA (ptr),Y
        LDA paint
        STA (cptr),Y
sy1:    LDX #18
        JSR textpage
        LDX #24
        JSR setrow
        LDX #VFIRE
        JSR verbof
        LDA #3
        STA paint
        LDY #30
        JSR puts
        LDA #MTEXT
        STA mode
        RTS

; a page of the text at textp, from row X on. textp is behind it then; A: 0 when the text is over
textpage:
        STX row
        LDA #1
        STA paint
tp1:    LDX row
        JSR setrow
        LDX #1
tp2:    LDY #0
        LDA (textp),Y
        BEQ tp9
        INC textp
        BNE tp3
        INC textp+1
tp3:    CMP #$FE
        BEQ tp5
        CMP #$FF
        BEQ tp9
        STA tmp
        TXA
        TAY
        LDA tmp
        STA (ptr),Y
        LDA paint
        STA (cptr),Y
        INX
        BNE tp2
tp5:    INC row
        BNE tp1
tp9:    RTS

dotext: LDA hit
        BEQ dx9
        LDY #0
        LDA (textp),Y
        BEQ dx1
        JMP saypage
dx1:    LDA txafter
        BEQ dx2
        JMP answers
dx2:    JMP script
dx9:    RTS

opsound:
        JSR fetch
        JSR sfx
        JMP script

opwait: JSR update
        JSR fetch
        STA timer
        LDA #MWAIT
        STA mode
        RTS

opwalk: JSR update
        JSR fetch
        STA goal
        JSR fetch
        STA gface
        LDA #2
        STA after
        JMP walkto

opgo:   JSR fetch
        STA rm
        JSR fetch
        STA pcell
        JSR fetch
        STA aface
        LDX rm
        LDA rmseen,X
        TAX
        LDA #1
        STA vars,X
        STA aon
        JSR loadroom
        LDX rm                  ; what happens when somebody comes in
        LDA rmentlo,X
        STA cond
        LDA rmenthi,X
        STA cond+1
        LDY #0
og1:    LDA (cond),Y
        BEQ og3
        LDA #1
        JSR holds
        BCS og2
        JSR nextrule
        JMP og1
og3:    JMP opend
og2:    LDA #MGO
        STA mode
        RTS

opfin:  JSR fetch
        STA ending
        JSR fetch
        STA textp
        JSR fetch
        STA textp+1
        LDX #0
        JSR clear
        LDA #0
        STA aon
        STA aon+1
        STA aon+2
        JSR people              ; nobody stands on the text, also after a pause in a script
        LDX #5
        JSR textpage            ; the title of the ending
        LDX #9
        JSR textpage
        LDX #NTITLE
        JSR print
        LDA #SWIN
        STA state
        LDX #0
        JMP setsong

dowin:  LDX #0
        STX shon
        LDA hit
        BEQ dw9
        JMP gotitle
dw9:    RTS

; hints: the first one that fits now, and more of it each time
givehint:
        LDA #<hintscr
        STA cond
        LDA #>hintscr
        STA cond+1
        LDY #0
gh1:    LDA (cond),Y
        BEQ gh9
        LDA #1
        JSR holds
        BCS gh2
        JSR nextrule
        JMP gh1
gh2:    JMP script
gh9:    LDA #<nohint
        STA sptr
        LDA #>nohint
        STA sptr+1
        JMP script

; number of the hint, how many lines, and the lines
ophint: JSR fetch
        CMP hintno
        BEQ oh1
        STA hintno
        LDA #0
        STA hintat
        BEQ oh2
oh1:    INC hintat
oh2:    JSR fetch
        STA tmp
        LDA hintat
        CMP tmp
        BCC oh3
        LDA tmp
        SBC #1
        STA hintat
oh3:    ASL A
        TAY
        LDA (sptr),Y
        STA textp
        INY
        LDA (sptr),Y
        STA textp+1
        LDA #0
        STA who
        STA txafter
        LDA #<endscr
        STA sptr
        LDA #>endscr
        STA sptr+1
        JMP saypage

; ---------------------------------------------------------------- conversations
optalk: JSR fetch
        STA nptr
        JSR fetch
        STA nptr+1
        LDY #0
        LDA (nptr),Y
        STA who
        INY
        LDA (nptr),Y
        STA textp
        INY
        LDA (nptr),Y
        STA textp+1
        BEQ answers
        LDA #1
        STA txafter
        JMP saypage

; the answers that can be given now
answers:
        JSR update
        LDY #3
        LDA (nptr),Y
        STA cnt
        BNE an1
        JMP opend
an1:    LDX #0
        CMP #4
        BCS an1a
        INX
an1a:   STX gap
        JSR wipepanel
        LDA #0
        STA nchoice
        STA col                 ; the answer that is looked at
an2:    LDA col
        ASL A
        CLC
        ADC #4
        TAY
        LDA (nptr),Y
        STA cond
        INY
        LDA (nptr),Y
        STA cond+1
        LDA #0
        JSR holds
        BCC an4
        LDY #0                  ; behind the conditions stands the text
        LDA (sptr),Y
        STA tptr
        INY
        LDA (sptr),Y
        STA tptr+1
        LDA nchoice
        JSR rowof
        LDA #3
        STA paint
        LDY #2
        JSR puts
        LDX nchoice
        LDA col
        STA chlist,X
        INC nchoice
an4:    INC col
        LDA col
        CMP cnt
        BNE an2
        LDA nchoice
        BNE an5
        JMP opend
an5:    LDA #$FE
        STA hiline
        LDA #MCHOICE
        STA mode
        RTS

dochoice:
        JSR linerow
        LDA hit
        BEQ dh9
        LDX hiline
        CPX nchoice
        BCS dh9
        LDA chlist,X
        ASL A
        CLC
        ADC #4
        TAY
        LDA (nptr),Y
        STA cond
        INY
        LDA (nptr),Y
        STA cond+1
        LDA #0
        JSR holds
        INC deeds
        JSR fetch               ; over the text
        JSR fetch
        JMP script
dh9:    RTS

; the line below the pointer gets another color and a sign; hiline: its number
linerow:
        LDA cy
        LSR A
        LSR A
        LSR A
        SEC
        SBC #18
        LDX gap
        BEQ lr0
        CMP #6
        BCS lr0
        LSR A
lr0:    CMP nchoice
        BCC lr1
        LDA #$FF
lr1:    CMP hiline
        BEQ lr9
        PHA
        LDA #3
        LDY #32
        JSR colorline
        PLA
        STA hiline
        LDA #1
        LDY #42                 ; a star before it
colorline:
        STA paint
        STY tmp
        LDA hiline
        CMP nchoice
        BCS lr9
        JSR rowof
        LDY #0
        LDA tmp
        STA (ptr),Y
        LDY #39
        LDA paint
lr2:    STA (cptr),Y
        DEY
        BPL lr2
lr9:    RTS

; A: number of an answer. ptr and cptr to its row
rowof:  LDX gap
        BEQ ro1
        ASL A
ro1:    CLC
        ADC #18
        TAX
        JMP setrow

; ---------------------------------------------------------------- pause
gopause:
        LDA #SPAUSE
        STA state
        LDA #MENUGAP
        STA gap
        JSR wipepanel
        LDX #16
        JSR wipeall
        LDX #0
gp1:    TXA
        PHA
        JSR rowof
        PLA
        PHA
        CLC
        ADC #VMENU1
        TAX
        JSR verbof
        LDA #3
        STA paint
        LDY #2
        JSR puts
        PLA
        TAX
        INX
        CPX #MENUN
        BNE gp1
        STX nchoice
        LDA #$FE
        STA hiline
        RTS

dopause:
        JSR movecur
        JSR linerow
        JSR people
        JSR pointer
        JSR newstop
        BNE dp1
        LDA hit
        BEQ dp9
        LDA hiline
        BEQ dp1
        CMP #1
        BEQ dp2
        CMP #2
        BEQ dp3
        CMP #3
        BEQ gocode
        CMP #4
        BNE dp9
        JMP goenter
dp3:    JMP gotitle
dp1:    LDA #SPLAY
        STA state
        JMP panel
dp2:    LDA #SPLAY
        STA state
        JMP givehint
dp9:    RTS

; ---------------------------------------------------------------- codes, the same as in codes.py
gocode: LDX rm                  ; what has to be remembered
        STX sav
        LDY #1
gc1:    CPY #NSAVE
        BCS gc2
        LDX savvar,Y
        LDA vars,X
        STA sav,Y
        INY
        BNE gc1
gc2:    JSR makecode
        LDA #SCODE
        STA state
        JSR wipepanel
        LDA #<codebuf
        STA tptr
        LDA #NCODE
        JSR letters
        LDX #VCODE
        LDY #20
        JSR label
        LDX #VFIRE
        LDY #24
        JMP label

docode: JSR movecur
        JSR people
        JSR pointer
        JSR newstop
        BNE dp1
        LDA hit
        BNE dp1
        RTS

goenter:
        LDA #0
        STA typed
        STA wrong
        LDA #$FF
        STA keyold
        LDA #SENTER
        STA state
        JSR wipepanel
        LDX #VCODE+3
        LDY #24
        JSR label
        LDA #3
        STA paint
        LDX #31
ge1:    TXA                     ; the letters to choose from: two rows of 16
        PHA
        AND #16
        LSR A
        LSR A
        LSR A
        CLC
        ADC #20
        TAX
        JSR setrow
        PLA
        PHA
        AND #15
        ASL A
        ADC #4
        TAY
        PLA
        TAX
        LDA alpha,X
        STA (ptr),Y
        LDA paint
        STA (cptr),Y
        DEX
        BPL ge1
; what was entered until now
entered:
        LDA #<inbuf
        STA tptr
        LDA typed
        JSR letters
        LDX #16
        JSR wipeall
        LDX #VCODE+1
        LDA wrong
        BEQ en2
        INX
en2:    LDY #16
        JMP label
en9:    RTS

doenter:
        JSR movecur
        JSR people
        JSR pointer
        JSR newstop
        BEQ de0
        JMP dp1
de0:    JSR typekey
        BPL enter
        LDA hit
        BEQ en9
        LDA cy
        LSR A
        LSR A
        LSR A
        CMP #24
        BEQ de5
        CMP #20
        BCC en9
        CMP #24
        BCS en9
        SBC #19                 ; C is clear: rows 20 and 21, 22 and 23
        AND #2
        ASL A
        ASL A
        ASL A
        STA tmp
        LDA cx                  ; the letter nearest to the pointer
        SEC
        SBC #14
        BCC en9
        LSR A
        LSR A
        LSR A
        CMP #16
        BCS en9
        ORA tmp
        JMP enter
de5:    LDA cx
        CMP #80
        BCS erase
        JMP dp1                 ; back to the game that was there
erase:  LDX typed
        BEQ en9
        DEC typed
        JMP en1

; A: a number from 0 to 31, or 32 to take one back
enter:  CMP #32
        BEQ erase
        LDX typed
        CPX #NCODE
        BCS en9
        STA inbuf,X
        INC typed
en1:    LDA #0
        STA wrong
        LDA #NCODE
        CMP typed
        BNE en3
        JSR readcode
        BCS goon
        INC wrong
        LDA #5
        JSR sfx
en3:    JMP entered

; the code fits: that game, at the entrance of its room
goon:   JSR forget
        LDY #1
go1:    CPY #NSAVE
        BCS go2
        LDX savvar,Y
        LDA sav,Y
        STA vars,X
        INY
        BNE go1
go2:    LDX sav
        STX rm
        LDA rmcome,X
        STA pcell
        LDA rmface,X
        STA aface
        LDA rmseen,X
        TAX
        LDA #1
        STA vars,X
        STA aon
        JSR loadroom
        JSR begin
        JMP opend

; X: words, Y: row. In the middle of the panel's color
label:  TYA
        PHA
        JSR verbof
        PLA
        TAX
        JSR setrow
        LDA #7
        STA paint
        LDY #2
        JMP puts

; tptr: low byte of a buffer in codebuf's page, A: how many letters are there. The others are shown as dots
letters:
        STA cnt
        LDA #>codebuf
        STA tptr+1
        LDA #0
        STA col
        LDX #17
        STX row
lt1:    LDX row
        JSR setrow
        LDX #5                  ; groups of five
        LDY #2
lt2:    STY tmp3
        LDY col
        CPY #NCODE
        BCS lt9
        LDA #'.'
        CPY cnt
        BCS lt3
        LDA (tptr),Y
        TAY
        LDA alpha,Y
lt3:    LDY tmp3
        STA (ptr),Y
        LDA #1
        STA (cptr),Y
        INC col
        INY
        DEX
        BNE lt2
        INY
        LDX #5
        CPY #38
        BCC lt2
        INC row
        BNE lt1
lt9:    RTS

; what is in sav becomes letters in codebuf
makecode:
        LDA #<CODESEED
        STA crc
        LDA #>CODESEED
        STA crch
        LDX #0
        STX cpos
        STX field
        LDA #5
        STA bitn
mk1:    LDX field
        LDA sav,X
        STA tmp
        LDY savbits,X
        BEQ mk3
mk2:    LSR tmp
        JSR outbit
        DEY
        BNE mk2
mk3:    INC field
        LDA field
        CMP #NSAVE
        BNE mk1
mk4:    LDA bitn                ; the last letter is filled with zeros
        CMP #5
        BEQ mk5
        CLC
        JSR outbit
        JMP mk4
mk5:    LDA crc
        ASL A
        STA sum
        LDA crch
        ROL A
        STA sumh
        LDY #15
mk6:    ASL sum
        ROL sumh
        JSR outbit
        DEY
        BNE mk6
        RTS

; C: the next bit. Keeps Y
outbit: ROL bitv
        ASL crc
        ROL crch
        LDA bitv
        LSR A
        LDA #0
        ROR A
        EOR crch
        PHP
        LDA crch
        AND #$7F
        STA crch
        PLP
        BPL ob1
        EOR #$45
        STA crch
        LDA crc
        EOR #$99
        STA crc
ob1:    DEC bitn
        BNE ob2
        LDX cpos
        LDA bitv
        AND #31
        STA codebuf,X
        INC cpos
        LDA #5
        STA bitn
ob2:    RTS

; inbuf to sav. C set: the code fits. Until then nothing of the game that is played has changed
readcode:
        LDX #0
        STX rdp
        STX rdn
        STX field
rc1:    LDX field
        LDY savbits,X
        BEQ rc4
        LDA #0
        STA tmp
rc2:    DEC rdn
        BPL rc3
        LDX rdp
        INC rdp
        LDA inbuf,X
        ASL A
        ASL A
        ASL A
        STA rdv
        LDA #4
        STA rdn
rc3:    ASL rdv
        ROR tmp
        DEY
        BNE rc2
        LDX field               ; the bits are at the upper end: move them down
        SEC
        LDA #8
        SBC savbits,X
        TAY
        LDA tmp
rc3a:   LSR A
        DEY
        BNE rc3a
        BEQ rc5
rc4:    LDA #0
rc5:    LDX field
        STA sav,X
        LDA savmost,X
        CMP sav,X
        BCC rc9                 ; more than there is
        INC field
        LDA field
        CMP #NSAVE
        BNE rc1
        JSR makecode            ; the same letters have to come out again
        LDX #NCODE
rc6:    LDA inbuf-1,X
        CMP codebuf-1,X
        BNE rc8
        DEX
        BNE rc6
        SEC
        RTS
rc8:    CLC
rc9:    RTS

; a key that is pressed now: A 0 to 32, or N set
typekey:
        LDA joy
        BNE tk9
        LDX #32
tk1:    LDA alrow,X
        STA $DC00
        LDA $DC01
        AND albit,X
        BEQ tk2
        DEX
        BPL tk1
tk2:    LDA #$FF
        STA $DC00
        CPX keyold
        BEQ tk9
        STX keyold
        TXA
        RTS
tk9:    LDA #$FF
        RTS

; ---------------------------------------------------------------- rooms
loadroom:
        LDA #$0B                ; dark while the room is drawn
        STA $D011
        INC drawn
        LDX rm
        LDA rmc1,X
        STA $D022
        LDA rmc2,X
        STA $D023
        LDA rmtillo,X
        STA cond
        LDA rmtilhi,X
        STA cond+1
        LDY #0
        LDA (cond),Y
        STA cnt
        LDA #<backdrop
        STA ptr
        LDA #>backdrop
        STA ptr+1
        LDA #0
        STA row
ld1:    LDY row                 ; X: the tile
        INY
        STY row
        LDA (cond),Y
        TAX
        LDA tllo,X
        STA tptr
        LDA tlhi,X
        STA tptr+1
        LDY #31
ld2:    LDA (tptr),Y
        STA (ptr),Y
        DEY
        BPL ld2
        LDA row                 ; four colors behind the 32 bytes
        SEC
        SBC #1
        ASL A
        ASL A
        TAX
        LDY #32
ld3:    LDA (tptr),Y
        STA loccol,X
        INX
        INY
        CPY #36
        BNE ld3
        LDA ptr
        CLC
        ADC #32
        STA ptr
        BCC ld4
        INC ptr+1
ld4:    DEC cnt
        BNE ld1
        LDX #0
        LDA #$FF
ld5:    STA shown,X
        INX
        BNE ld5
        LDX rm                  ; the floor: two bits for each step
        LDA rmwklo,X
        STA tptr
        LDA rmwkhi,X
        STA tptr+1
        LDX #0
        LDY #0
ld6:    LDA (tptr),Y
        STA tmp
        LDA #4
        STA tmp2
ld7:    LDA #0
        ASL tmp
        ROL A
        ASL tmp
        ROL A
        STA walkmap,X
        INX
        DEC tmp2
        BNE ld7
        INY
        CPY #60
        BNE ld6
        LDX #0
        STX wcnt
        STX search
        LDY pcell
        JSR putat
        LDA herotop
        STA atop
        LDA herobot
        STA abot
        LDA heroc1
        STA acol1
        LDA heroc2
        STA acol2
        LDA #0
        STA dirty
        JSR setactors
        JSR refresh
        JSR wipepanel
        LDX #16
        JSR wipeall
        LDA #$1B
        STA $D011
        RTS

; X: person, Y: step of the floor. Puts them there
putat:  LDA cellx,Y
        ASL A
        ASL A
        ASL A
        CLC
        ADC #4
        STA ax,X
        LDA celly,Y
        ASL A
        ASL A
        ASL A
        CLC
        ADC #40
        STA ay,X
        LDA #0
        STA awalk,X
        LDA walkmap,Y
        LSR A
        STA abeh,X
        RTS

; the others in the room
setactors:
        LDA #0
        STA aon+1
        STA aon+2
        LDX rm
        LDA rmactlo,X
        STA cond
        LDA rmacthi,X
        STA cond+1
        LDX #1
        LDY #0
sa1:    LDA (cond),Y            ; thing, step, face, top, bottom, two colors
        BEQ sa9
        STA athing,X
        STY tmp3
        TAY
        LDA thvar,Y
        TAY
        LDA vars,Y
        STA aon,X
        LDY tmp3
        INY
        LDA (cond),Y
        INY
        STY tmp3
        TAY
        JSR putat
        LDY tmp3
        LDA (cond),Y
        STA aface,X
        INY
        LDA (cond),Y
        STA atop,X
        INY
        LDA (cond),Y
        STA abot,X
        INY
        LDA (cond),Y
        STA acol1,X
        INY
        LDA (cond),Y
        STA acol2,X
        INY
        INX
        BNE sa1
sa9:    RTS

; the blocks of the room: the plain room, on top of it what depends on the state of things, and only what changed is drawn
refresh:
        INC drawn
        LDX rm
        LDA rmmaplo,X
        STA tptr
        LDA rmmaphi,X
        STA tptr+1
        LDY #159
rf1:    LDA (tptr),Y
        STA now,Y
        DEY
        CPY #$FF
        BNE rf1
        LDX rm
        LDA rmovlo,X
        STA cond
        LDA rmovhi,X
        STA cond+1
rf2:    LDY #0                  ; variable, value, how many, and for each: place, tile
        LDA (cond),Y
        CMP #$FF
        BEQ rf6
        TAX
        INY
        LDA vars,X
        CMP (cond),Y
        PHP
        INY
        LDA (cond),Y
        STA cnt
        INY
        PLP
        BNE rf4
        LDA cnt
        PHA
rf3:    LDA (cond),Y
        TAX
        INY
        LDA (cond),Y
        INY
        STA now,X
        DEC cnt
        BNE rf3
        PLA
        STA cnt
rf4:    LDA cnt
        ASL A
        ADC #3
        ADC cond
        STA cond
        BCC rf2
        INC cond+1
        BNE rf2
rf6:    LDX #0
rf7:    LDA now,X
        CMP shown,X
        BEQ rf8
        STA shown,X
        JSR block
rf8:    INX
        CPX #160
        BNE rf7
        RTS

; X: block, A: tile of this room. Draws it, keeps X
block:  STX tmp3
        STA tmp
        LDY #0                  ; row and column
        TXA
        SEC
bl1:    SBC #20
        BCC bl2
        INY
        BNE bl1
bl2:    ADC #20
        ASL A
        STA tmp2
        TYA
        ASL A
        TAX
        JSR setrow
        LDA tmp
        ASL A
        ASL A
        TAX
        CLC
        ADC #FIRSTTILE
        STA tmp
        LDY tmp2
        STA (ptr),Y
        LDA loccol,X
        STA (cptr),Y
        INY
        INC tmp
        LDA tmp
        STA (ptr),Y
        LDA loccol+1,X
        STA (cptr),Y
        TYA
        CLC
        ADC #39
        TAY
        INC tmp
        LDA tmp
        STA (ptr),Y
        LDA loccol+2,X
        STA (cptr),Y
        INY
        INC tmp
        LDA tmp
        STA (ptr),Y
        LDA loccol+3,X
        STA (cptr),Y
        LDX tmp3
        RTS

; ---------------------------------------------------------------- walking
; the floor nearest to the pointer: goal
nearest:
        LDA cx
        LSR A
        LSR A
        LSR A
        STA col
        LDA hrow
        SEC
        SBC #4
        BCS ne1
        LDA #0
ne1:    STA row
        LDA #$FF
        STA best
        LDX #0
ne2:    LDA walkmap,X
        BEQ ne6
        LDA cellx,X
        SEC
        SBC col
        BCS ne3
        EOR #$FF
        ADC #1
ne3:    STA tmp
        LDA celly,X
        SEC
        SBC row
        BCS ne4
        EOR #$FF
        ADC #1
ne4:    CLC
        ADC tmp
        CMP best
        BCS ne6
        STA best
        STX goal
ne6:    INX
        CPX #240
        BNE ne2
        RTS

; to goal: first look for the way, from the goal back to the player
walkto: LDA #MWALK
        STA mode
        LDA goal
        CMP pcell
        BNE wk1
        JMP arrived
wk1:    LDX #0
        LDA #$FF
wk2:    STA dirs,X
        INX
        CPX #240
        BNE wk2
        LDX goal
        LDA #8
        STA dirs,X
        STX queue
        LDA #0
        STA qhead
        STA wcnt
        LDA #1
        STA qtail
        STA search
        RTS

dowalk: LDA after
        CMP #2
        BEQ dk1
        JSR look                ; another click changes the mind, at the end of this step
        LDA hit
        BEQ dk1
        LDA wcnt
        BEQ dk0
        STA paint
        JSR finish
dk0:    LDA #MCMD
        STA mode
        LDA #0
        STA awalk
        STA search
        JSR click
        LDA mode
        CMP #MCMD
        BNE dk9
        JMP telline
dk1:    LDA search
        BEQ dk3
        LDA #14                 ; steps to look at in one picture
        STA cnt
dk2:    JSR spread
        LDX pcell
        LDA dirs,X
        CMP #$FF
        BNE dk2a
        DEC cnt
        BNE dk2
        RTS
dk2a:   LDA #0
        STA search
dk3:    LDA wcnt
        BNE dk5
        LDX pcell
        CPX goal
        BNE dk4
        JMP arrived
dk4:    LDA dirs,X
        STA wdir
        LDA #8
        STA wcnt
dk5:    JSR onestep
        LDA wcnt
        BNE dk9
        JSR incell
dk9:    RTS

; the rest of this step at once
finish: JSR onestep
        LDA wcnt
        BNE finish
incell: LDX wdir
        LDA pcell
        CLC
        ADC delta,X
        STA pcell
        TAX
        LDA walkmap,X
        LSR A
        STA abeh
        RTS

onestep:
        LDX wdir
        LDA ax
        CLC
        ADC stepx,X
        STA ax
        LDA ay
        CLC
        ADC stepy,X
        STA ay
        LDA stepx,X
        BEQ os2
        BMI os1
        LDA #0
        BEQ os3
os1:    LDA #1
        BNE os3
os2:    LDA aface               ; up and down: keep looking to the side
        CMP #2
        BCC os3
        LDA #0
os3:    STA aface
        INC awalk
        LDA awalk
        AND #15
        CMP #1
        BNE os4
        LDA #0
        JSR sfx
os4:    DEC wcnt
        RTS

arrived:
        LDA #0
        STA awalk
        LDA gface
        CMP #3
        BEQ ar1
        STA aface
ar1:    LDA after
        BEQ ar2
        CMP #2
        BEQ ar3
        JMP cmdo
ar2:    LDA #MCMD
        STA mode
        RTS
ar3:    JMP script

; looks at one step of the floor: its free neighbours learn the way to it. Straight ways come before corners
spread: LDX qhead
        CPX qtail
        BNE sp0
        RTS
sp0:    INC qhead
        LDA queue,X
        STA near
        TAX
        LDA #0
        STA okr
        STA okl
        STA okd
        STA oku
        LDA cellx,X
        CMP #19
        BCS sp1
        LDA walkmap+1,X
        STA okr
        BEQ sp1
        LDY #0
        JSR learn
sp1:    LDX near
        LDA cellx,X
        BEQ sp2
        LDA walkmap-1,X
        STA okl
        BEQ sp2
        LDY #1
        JSR learn
sp2:    LDX near
        CPX #220
        BCS sp3
        LDA walkmap+20,X
        STA okd
        BEQ sp3
        LDY #2
        JSR learn
sp3:    LDX near
        CPX #20
        BCC sp4
        LDA walkmap-20,X
        STA oku
        BEQ sp4
        LDY #3
        JSR learn
sp4:    LDA okd
        BEQ sp6
        LDA okr
        BEQ sp5
        LDY #4
        JSR learn
sp5:    LDA okl
        BEQ sp6
        LDY #5
        JSR learn
sp6:    LDA oku
        BEQ sp9
        LDA okr
        BEQ sp7
        LDY #6
        JSR learn
sp7:    LDA okl
        BEQ sp9
        LDY #7
        JSR learn
sp9:    RTS

; Y: direction from near. When that step is free and new, it learns the way back
learn:  LDA near
        CLC
        ADC delta,Y
        TAX
        LDA walkmap,X
        BEQ le9
        LDA dirs,X
        CMP #$FF
        BNE le9
        LDA opposite,Y
        STA dirs,X
        TXA
        LDX qtail
        STA queue,X
        INC qtail
le9:    RTS
; right, left, down, up, and the four corners
delta:  .byte 1,$FF,20,$EC,21,19,$ED,$EB
stepx:  .byte 1,$FF,0,0,1,$FF,1,$FF
stepy:  .byte 0,0,1,$FF,1,1,$FF,$FF
opposite:
        .byte 1,0,3,2,7,6,5,4

; ---------------------------------------------------------------- pictures
pointer:
        LDA cx
        ASL A
        LDY #0
        BCC po1
        INY
po1:    CLC
        ADC #24
        STA shx
        BCC po2
        INY
po2:    TYA
        STA shhi
        LDA cy
        CLC
        ADC #50
        STA shy
        LDA #SPFIRST
        STA shp
        LDA #1
        STA shc
        STA shon
        RTS

; everybody: two sprites each, whoever stands lower in front
people: LDX #0
        STX order
        INX
        STX order+1
        INX
        STX order+2
        LDX #0
        JSR swap
        LDX #1
        JSR swap
        LDX #0
        JSR swap
        LDA #0
        STA abeh+3
        STA tmp3
pe1:    LDX tmp3
        LDY order,X
        TXA
        ASL A
        TAX
        INX                     ; X: the first of two sprites, Y: person
        LDA aon,Y
        STA shon,X
        STA shon+1,X
        BNE pe2
        JMP pe8
pe2:    LDA abeh,Y
        BEQ pe3
        LDA abeh+3
        ORA behind,X
        STA abeh+3
pe3:    LDA ax,Y
        CLC
        ADC #6                  ; (x - 6) * 2 + 24
        ASL A
        STA shx,X
        STA shx+1,X
        LDA #0
        ROL A
        STA shhi,X
        STA shhi+1,X
        LDA ay,Y
        CLC
        ADC #8                  ; 50 - 42
        STA shy,X
        ADC #21
        STA shy+1,X
        LDA acol1,Y
        STA shc,X
        LDA acol2,Y
        STA shc+1,X
        LDA atop,Y
        CLC
        ADC aface,Y
        STA shp,X
        LDA aface,Y
        STX tmp
        TAX
        LDA legs,X
        STA tmp2
        LDA awalk,Y
        BEQ pe5
        LSR A
        LSR A
        AND #3
        TAX
        LDA tmp2
        CLC
        ADC stride,X
        STA tmp2
pe5:    LDX tmp
        LDA abot,Y
        CLC
        ADC tmp2
        STA shp+1,X
pe8:    INC tmp3
        LDA tmp3
        CMP #3
        BEQ pe9
        JMP pe1
pe9:    RTS
swap:   LDY order,X
        LDA ay,Y
        LDY order+1,X
        CMP ay,Y
        BCS pe9
        LDA order,X
        PHA
        TYA
        STA order,X
        PLA
        STA order+1,X
        RTS
legs:   .byte 0,3,6
stride: .byte 1,0,2,0
behind: .byte 0,6,0,$18,0,$60

; include sound

; ---------------------------------------------------------------- GENERATED from the design
