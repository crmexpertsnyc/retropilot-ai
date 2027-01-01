; The part of the platform engine for levels that scroll. It stands behind the tables at $4000.
; Two pictures, at $0400 and $3400: while one is shown, the other is made one character further, in two steps. Then they are
; exchanged, and in the same moment the colors move, ahead of the beam. The lines with the numbers always come from $0400: an
; interrupt at line 66 changes to the picture that moves. The copying loops come from scroll.py.
; The cells of a level lie column by column, 11 in each, so a pointer to a column and one byte reach 23 columns.

; ---------------------------------------------------------------- the picture
splitoff:
        SEI
        LDA #0
        STA $D01A
        STA split
        RTS

spliton:
        LDA #<beam
        STA $FFFE
        LDA #>beam
        STA $FFFF
        JSR setsplit
        LDA #66
        STA $D012
        LDA #$FF
        STA $D019
        LDA #1
        STA $D01A
        STA split
        CLI
        RTS

beam:   PHA
        LDA sp16
        STA $D016
        LDA sp18
        STA $D018
        LDA spback
        STA $D021
        ASL $D019
        PLA
        RTI

setsplit:
        LDA camf
        AND #3
        ASL A
        EOR #$17                ; 38 characters wide, four colors
        STA sp16
        LDX bufsel
        LDA sp18s,X
        STA sp18
        LDY level
        LDX lvtheme,Y
        LDA thback,X
        STA spback
        RTS
sp18s:  .byte $1E,$DE

; right after the picture: what was prepared is shown now
scrolled:
        LDA split
        BEQ sc9
        LDA #$18
        STA $D016
        LDA #$1E
        STA $D018
        LDA #0                  ; the numbers always stand on black
        STA $D021
        LDA commit
        BEQ sc1
        LDA bufsel
        EOR #1
        STA bufsel
        LDA commit
        CMP #2
        BEQ sc2
        JSR colorsright
        JMP sc3
sc2:    JSR colorsleft
sc3:    LDA #0
        STA commit
        STA prep
        LDA #1
        STA busy
sc1:    JSR setsplit
sc9:    RTS

; ---------------------------------------------------------------- the camera
camera: JSR where
        JSR prepare
        LDA #2                  ; not more than two steps at once
        STA steps
        LDA #0
        STA moved
        LDA cam
        ASL A
        ASL A
        ASL A
        ORA camf
        STA slot                ; where the picture was
cm1:    LDA px
        SEC
        SBC camf
        CMP #85
        BCS cmr
        CMP #72
        BCS cm9
        LDA camf                ; to the left
        AND #3
        BNE cml2
        LDA cam
        ORA camf
        BEQ cm9
        LDA #1
        JSR cross
        BCC cm9
        LDA camf
        BNE cml2
        DEC cam
        LDA mptr
        SEC
        SBC #11
        STA mptr
        BCS cml1
        DEC mptr+1
cml1:   LDA px
        CLC
        ADC #8
        STA px
        LDA #8
        JSR along
        LDA #8
        STA camf
cml2:   DEC camf
        JMP cm8
cmr:    LDA cam                 ; to the right
        CMP camax
        BCS cm9
        LDA camf
        AND #3
        CMP #3
        BNE cmr2
        LDA #0
        JSR cross
        BCC cm9
cmr2:   INC camf
        LDA camf
        CMP #8
        BNE cm8
        LDA #0
        STA camf
        INC cam
        LDA mptr
        CLC
        ADC #11
        STA mptr
        BCC cmr3
        INC mptr+1
cmr3:   LDA px
        SEC
        SBC #8
        STA px
        LDA #248
        JSR along
cm8:    INC moved
        DEC steps
        BEQ cm9
        JMP cm1
cm9:    LDA moved
        BEQ cm10
        JSR setend
        LDA cam                 ; only the sprites move along: to look for all enemies again takes too long
        ASL A
        ASL A
        ASL A
        ORA camf
        EOR #$FF
        SEC
        ADC slot
        STA slot
        LDX #5
cm11:   LDA sst,X
        BEQ cm12
        LDA sx,X
        CLC
        ADC slot
        STA sx,X
        CMP #181
        BCC cm12
        LDA #0                  ; out of the picture
        STA sst,X
cm12:   DEX
        BPL cm11
        JMP locboss
cm10:   RTS

; A: how much. Enemies and lifts move along with the player: the next step begins with the question what there is to stand on
along:  STA tmp
; if throws
        CLC                     ; what was thrown stays where it is, too
        ADC thx
        STA thx
; endif
        LDX #NFOE-1
al1:    LDA evis,X
        BEQ al2
        LDA elx,X
        CLC
        ADC tmp
        STA elx,X
al2:    DEX
        BPL al1
        RTS

; A: side. Carry: the picture one character further is ready, and it will be shown
cross:  CMP pdir
        BNE cr1
        LDY prep
        CPY #2
        BNE cr1
        LDY commit
        BNE cr1
        TAY
        INY
        STY commit
        SEC
        RTS
cr1:    CLC
        RTS

; how far the player can go: the end of the level, as seen from here
setend: LDY lastrm
        LDA rm20+1,Y
        SEC
        SBC cam
        CMP #32
        BCS sd1
        ASL A
        ASL A
        ASL A
        SEC
        SBC #2
        STA endx
        RTS
sd1:    LDA #255
        STA endx
        RTS

; the screen the player is in. When there is ground below the feet in a new one, the player will go on from here
where:  LDA px
        LSR A
        LSR A
        LSR A
        CLC
        ADC cam
        STA tmp
        LDX rm
        CMP rm20,X
        BCS wh1
        DEC rm
        JMP wh2
wh1:    CMP rm20+1,X
        BCC wh2
        INC rm
wh2:    LDA rm
        CMP cprm
        BEQ wh9
        LDA safe
        ORA pdead
        ORA ride
        BNE wh9
        LDA ground
        BEQ wh9
        LDA rm
        STA cprm
        LDA tmp
        STA cpc
        LDA px
        AND #7
        STA enx
        LDA py
        STA eny
        LDA face
        STA enface
wh9:    RTS

; the camera and the player to the place cpc, enx
setcam: LDA cprm
        STA rm
        LDY lastrm
        LDA rm20+1,Y
        SEC
        SBC #19
        STA camax
        LDA cpc
        SEC
        SBC #9
        BCS sm1
        LDA #0
sm1:    CMP camax
        BCC sm2
        LDA camax
sm2:    STA cam
        LDA cpc
        SEC
        SBC cam
        ASL A
        ASL A
        ASL A
        ORA enx
        STA px
        LDA #<rooms
        STA mptr
        LDA #>rooms
        STA mptr+1
        LDX cam
        BEQ sm5
sm3:    LDA mptr
        CLC
        ADC #11
        STA mptr
        BCC sm4
        INC mptr+1
sm4:    DEX
        BNE sm3
sm5:    STX camf
        JMP setend

; ---------------------------------------------------------------- drawing
; a part of the next picture
prepare:
        LDA busy                ; the colors have just moved: enough for this time
        BEQ pp1
        DEC busy
        RTS
pp1:    LDA px
        SEC
        SBC camf
        CMP #78
        LDA #0
        BCS pp2
        LDA #1
pp2:    CMP pdir
        BEQ pp3
        STA pdir
        LDA #0
        STA prep
pp3:    LDA prep
        CMP #2
        BCS pp9
        LDA bufsel
        ASL A
        ORA pdir
        ASL A
        ORA prep
        TAX
        LDA partlo,X
        STA tptr
        LDA parthi,X
        STA tptr+1
        JSR pp8
        INC prep
        LDA prep
        CMP #2
        BNE pp9
        LDA pdir                ; and the column that comes in
        BNE pp4
        LDA #40
        JSR column
        LDA #39
        BNE pp5
pp4:    LDA #255
        JSR column
        LDA #0
pp5:    STA tmp
        LDX #22
pp6:    LDA scrlo+2,X
        STA ptr
        LDY bufsel
        LDA scrhi+2,X
        CLC
        ADC backhi,Y
        STA ptr+1
        LDY tmp
        LDA colchr,X
        STA (ptr),Y
        DEX
        BPL pp6
pp9:    RTS
pp8:    JMP (tptr)
backhi: .byte $30,0,$30         ; the hidden picture, and from the second on the shown one

; everything in the picture, and the enemies begin at their places
drawroom:
        LDA #1
        STA drawn
        LDX #0
        STX rtime
        STX bon
        STX bufsel
        STX prep
        STX commit
        STX busy
        STX pdir
        LDA #0
dr1:    STA est,X
        STA evis,X
        INX
        CPX #NFOE
        BNE dr1
; if secrets
        JSR secdoors
; else
        JSR putsigns
; endif
        LDY level
        LDX lvtheme,Y
        LDA thbdlo,X
        STA bdptr
        LDA thbdhi,X
        STA bdptr+1
; if secrets
        LDA insec               ; nothing far behind a secret room
        BEQ dr1b
        LDA #0
        STA bdptr+1
dr1b:
; endif
        JSR setsplit
        LDA #39
        STA colno
dr2:    LDA colno
        JSR column
        LDX #22
dr3:    LDA scrlo+2,X
        STA ptr
        STA cptr
        LDA scrhi+2,X
        STA ptr+1
        CLC
        ADC #$D4
        STA cptr+1
        LDY colno
        LDA colchr,X
        STA (ptr),Y
        LDA colcol,X
        STA (cptr),Y
        DEX
        BPL dr3
        DEC colno
        BPL dr2
        LDA bhp
        BEQ dr4
        JSR addboss
dr4:    LDY #0                  ; enemies: screen by screen, row by row
dr5:    STY slot
        JSR roomptr
        LDA #0
        STA cellno
        STA prow
dr6:    LDA #0
        STA colno
dr7:    LDX colno
        LDA col11,X
        CLC
        ADC prow
        TAY
        LDA (fptr),Y
        CMP #FOES
        BCC dr8
        CMP #16                 ; a sign
        BCS dr8
        STY half
        JSR addfoe
        LDA slot
        STA erm,X
        LDA half
        STA eat,X
dr8:    INC cellno
        INC colno
        LDA colno
        CMP #20
        BNE dr7
        INC prow
        LDA prow
        CMP #11
        BNE dr6
        LDY slot
        CPY lastrm
        INY
        BCC dr5
        JMP locate

; A: a place in the picture, 0 to 40, or 255 for the one before it. Puts the characters of this column into colchr and colcol
column: STA tmp
        LDA camf
        LSR A
        LSR A
        CLC
        ADC tmp
        CLC
        ADC #2
        LSR A                   ; the column of blocks, and 1
        TAX
        LDA #0
        ROL A
        STA half
        LDA mptr
        SEC
        SBC #11
        STA dptr
        LDA mptr+1
        SBC #0
        STA dptr+1
        LDA dptr
        CLC
        ADC col11,X
        STA dptr
        BCC cu1
        INC dptr+1
cu1:    TXA                     ; what is far away in this column
        CLC
        ADC cam
        SEC
        SBC #1
        JSR behind
        LDY #0
cu2:    JSR pick
        LDA dcol
        BMI cusign
        AND half
        CLC
        ADC tile
        STA tmp
        LDA prow
        ASL A
        TAX
        LDA tmp
        STA colchr,X
        LDA dcol
        ASL A
        ADC tmp
        STA colchr+1,X
        LDA what
        STA colcol,X
        STA colcol+1,X
cu2a:   LDY prow
        INY
        CPY #11
        BNE cu2
        LDY #10                 ; the last line goes on with the ground above it
        LDA (dptr),Y
        CMP #WALL
        BNE cu3
        LDA thtile
        CLC
        ADC #4
        ADC half
        STA colchr+22
        LDY thcol
        LDA thcols+1,Y
        STA colcol+22
        RTS
cu3:    LDA #32
        STA colchr+22
        RTS

; a part of a sign: four letters
cusign: LDA prow
        ASL A
        TAX
        LDY tile
        LDA what
        STA colcol,X
        STA colcol+1,X
        LDA half
        BNE cus1
        LDA sg0,Y
        STA colchr,X
        LDA sg2,Y
        STA colchr+1,X
        JMP cu2a
cus1:   LDA sg1,Y
        STA colchr,X
        LDA sg3,Y
        STA colchr+1,X
        JMP cu2a

; A: a column of the level. Finds what is far away there: the same again after 32 columns
behind: AND #31
        TAY
        LDA bdlo,Y
        CLC
        ADC bdptr
        STA bptr
        LDA bdhi,Y
        ADC bdptr+1
        STA bptr+1
        RTS

; the signs of the level go into its cells, as numbers from 16 on
putsigns:
        LDX level
        LDA lvsglo,X
        STA tptr
        LDA lvsghi,X
        STA tptr+1
        LDX #0
ps21:   LDY #2
        LDA (tptr),Y
        BEQ ps29
        STA tmp
        LDY #0
        LDA (tptr),Y
        STA ptr
        INY
        LDA (tptr),Y
        STA ptr+1
        LDA tmp
        STA (ptr,X)
        LDA tptr
        CLC
        ADC #3
        STA tptr
        BCC ps21
        INC tptr+1
        BNE ps21
ps29:   RTS

; dptr: a column, Y: row. Gives the picture of the cell: tile, dcol, what (its color)
pick:   STY prow
        LDA (dptr),Y
        BEQ pk4
        CMP #WALL
        BNE pk1
        DEY                     ; ground: is there ground above it?
        BMI pk0
        LDA (dptr),Y
        CMP #WALL
        BEQ pk0
        LDX #0
        BEQ pktheme
pk0:    LDX #1
        BNE pktheme
pk1:    CMP #THIN
        BNE pk2
        LDX #2
pktheme:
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
        STA tile
        LDA #1
        STA dcol
        RTS
pk2:    CMP #16
        BCS pksign
        CMP #LADDER
        BNE pk2a
        LDA #11
        BNE pk3
pk2a:   BCS pk4                 ; an enemy: nothing here
        CMP #DOOR
        BNE pk3
        LDA keys
        ORA bhp
        BNE pk2b
        LDA #9                  ; the open door
        BNE pk3
pk2b:   LDA #DOOR
pk3:    TAX
        LDA tilecol,X
        STA what
        LDA tileat,X
        STA tile
        LDA #1
        STA dcol
        RTS
pk4:    INY                     ; nothing: perhaps the upper part of a door, or something far away
        CPY #11
        BCS pk5
        LDA (dptr),Y
        CMP #DOOR
        BNE pk5
        LDA #10
        BNE pk3
pk5:    LDA bdptr+1
        BEQ pk6
        LDY prow                ; a skyline
        LDA (bptr),Y
        BEQ pk7
        TAX
        LDA bdtile,X
        STA tile
        LDA bdcol,X
        STA what
        LDA #1
        STA dcol
        RTS
pksign: SBC #16
        TAX
        STA tile
        LDA sgcol,X
        STA what
        LDA #$80
        STA dcol
        RTS
pk6:    LDA dptr
        CLC
        ADC prow
        ADC level
        TAY
        LDX #3
        LDA fartab,Y
        BEQ pk7
        JMP pktheme
pk7:    LDA #32
        STA tile
        LDA #0
        STA dcol
        RTS

; Y: a cell, counted from the column cam. Draws it, and the next picture has to be made again
drawcell:
        STY cellno
        LDX #0
        STX prep
        TYA
dc1:    CMP #11
        BCC dc2
        SBC #11
        INX
        BNE dc1
dc2:    TAY
        TXA
        ASL A
        STA colno
        LDA col11,X
        CLC
        ADC mptr
        STA dptr
        LDA mptr+1
        ADC #0
        STA dptr+1
        STY prow
        LDA colno
        LSR A
        CLC
        ADC cam
        JSR behind
        LDY prow
        JSR pick
        LDA camf
        LSR A
        LSR A
        STA half
        LDA colno
        SEC
        SBC half
        STA colno
        LDA prow
        ASL A
        TAX
        INX
        INX
        JSR dcpair
        LDA tile
        CLC
        ADC dcol
        STA tile
        INX
dcpair: LDY bufsel              ; two characters side by side in the row X
        LDA scrhi,X
        CLC
        ADC backhi+1,Y
        STA ptr+1
        LDA scrlo,X
        STA ptr
        STA cptr
        LDA scrhi,X
        CLC
        ADC #$D4
        STA cptr+1
        LDY colno
        JSR dcone
        LDA tile
        CLC
        ADC dcol
        STA tile
        INY
dcone:  CPY #40
        BCS dc9
        LDA tile
        STA (ptr),Y
        LDA what
        STA (cptr),Y
dc9:    RTS

; ---------------------------------------------------------------- enemies
; X: an enemy. fptr: its screen
foeroom:
        LDY erm,X
roomptr:
        LDA rmlo,Y
        STA fptr
        LDA rmhi,Y
        STA fptr+1
        RTS

; as "cell", in the screen fptr
fcell:  LSR A
        LSR A
        LSR A
        STA tmp
        TYA
        LSR A
        LSR A
        LSR A
        LSR A
        CMP #11
        BCS fc1
        LDY tmp
        ADC col11,Y
        TAY
        LDA (fptr),Y
        RTS
fc1:    LDY #255
        LDA #0
        RTS

; A: x in the screen Y. Gives x as the player has it; carry: it is near the picture. Left of it: 240 to 255
local:  STA tmp
        LSR A
        LSR A
        LSR A
        CLC
        ADC rm20,Y
        SEC
        SBC cam
        CMP #22
        BCC lc1
        CMP #$FE
        BCC lc9
lc1:    ASL A
        ASL A
        ASL A
        STA tmp2
        LDA tmp
        AND #7
        ORA tmp2
        SEC
lc9:    RTS

; where the enemies are for the player, and up to six of them for the sprites
locate: LDX #5
        LDA #0
la21:   STA sst,X
        DEX
        BPL la21
        STA slot
        LDX #NFOE-1
la22:   LDA est,X
        BEQ la28
        LDA #0
        STA evis,X
        LDA erm,X               ; two screens away it can't be seen: the player is in the middle of the picture
        TAY
        SBC rm                  ; one more or less, whatever the carry is, leaves the screens beside
        CLC
        ADC #2
        CMP #4
        BCS la28
        LDA ex,X
        JSR local
        BCC la28
        STA elx,X
        INC evis,X
        CLC
        ADC #16
        SEC
        SBC camf
        BCC la28
        CMP #181
        BCS la28
        LDY slot
        CPY #6
        BCS la28
        STA sx,Y
        LDA est,X
        STA sst,Y
        LDA ek,X
        STA sk,Y
        LDA exf,X
        STA sxf,Y
        LDA ey,X
        STA sy,Y
        LDA edir,X
        STA sdir,Y
        INC slot
la28:   DEX
        BPL la22
        JMP locboss

; A, Y: x in the picture and 16, and its fraction. X: sprite. At the left of the picture x goes on with the end of the line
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
        SEC
        SBC #13
        STA shx,X
        BCS sx1
        DEC shhi,X
        BPL sx1
        LDY pal                 ; PAL has 504 places in a line
        BEQ sx1
        SBC #7
        STA shx,X
sx1:    RTS
