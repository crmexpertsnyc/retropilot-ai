; Something to throw: the joystick pulled down, away from ladders. Only games that want it get this part; it stands behind the
; tables at $4000. One at a time, straight ahead. It ends at ground, at the side of the picture and when it hits.
noshot: LDA #0
        STA tht
        JMP drawroom

shots:  LDA tht
        BNE th1
        LDA joyold
        EOR #$FF
        AND joy
        AND #2
        BEQ thmeet
        LDA climb
        BNE thmeet
        LDA py
        SEC
        SBC #9
        BCC thmeet
        STA thy
        LDA px
        STA thx
        LDA face
        STA thd
        LDA #THREACH
        STA tht
        LDA rm
        STA thrm
        LDA #7
        JSR sfx
thmeet: JMP meet
thend:  LDA #0
        STA tht
        BEQ thmeet

th1:    DEC tht
        BEQ thend
        LDA thd
        BNE th2
        LDA thx
        CLC
        ADC #3
        CMP #160
        BCS thend
        BCC th3
th2:    LDA thx
        SEC
        SBC #3
        BCC thend
th3:    STA thx
        LDY thy
        JSR cell
        CMP #WALL
        BEQ thend
        LDX #NFOE-1
th4:    LDA est,X
        CMP #1
        BNE th6
        LDA ek,X
        CMP #LIFTS
        BCS th6
; if scroll
        LDA evis,X
        BEQ th6
; endif
        LDA elx,X
        JSR thnear
        CMP #7
        BCS th6
        LDA ey,X                ; from its feet up to its head
        SEC
        SBC thy
        CMP #19
        BCS th6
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
        LDA #1                  ; 100 points: half of what a jump gives
        LDY #3
        JSR points
        LDA #3
        JSR sfx
        JMP thend
th6:    DEX
        BPL th4

        LDA bon                 ; the boss
        BEQ th9
        LDA bhp
        BEQ th9
; if scroll
        LDA bvis
        BEQ th9
; endif
        LDA blx
        JSR thnear
        CMP #13
        BCS th9
        LDA by
        SEC
        SBC thy
        CMP #32
        BCS th9
        LDA bstun               ; it was hit a moment ago
        BNE th8
        LDA #50
        STA bstun
        LDA bspeed
        CLC
        ADC #24
        STA bspeed
        LDA #5
        LDY #3
        JSR points
        LDA #3
        JSR sfx
        DEC bhp
        BNE th8
        LDA #2
        LDY #2
        JSR points
        INC beaten
        LDA #4
        JSR sfx
        LDA keys
        BNE th8
        JSR opendoor
th8:    JMP thend
th9:    JMP meet

; if scroll
; the picture went on by a character: what was thrown stays where it is
thwest: LDA thx
        CLC
        ADC #8
        STA thx
        RTS
theast:   LDA thx
        SEC
        SBC #8
        STA thx
        RTS

; endif
; A: x. Gives how far from it the thrown thing is
thnear: SEC
        SBC thx
        BCS tn1
        EOR #$FF
        ADC #1
tn1:    RTS

; it takes a sprite nobody needs now. When there is none, it and the boss (or the last enemy) are shown in turn
shotpic:
        LDA #0                  ; a game without a boss never clears this
        STA shon+7
        JSR bosspic
        LDA tht
        BEQ tp9
; if rooms
        LDA rm                  ; the player went to another screen
        CMP thrm
        BEQ tp0
        LDA #0
        STA tht
        RTS
tp0:
; endif
        LDX #7
tp1:    LDA shon,X
        BEQ tp2
        DEX
        BNE tp1
        LDX #7
        LDA rtime
        LSR A
        BCS tp9
tp2:    LDA bits,X
        EOR #$FF
        AND wide
        STA wide
        LDA thx
; if scroll
        CLC
        ADC #16
        SEC
        SBC camf
; endif
        LDY #0
        JSR sprx
        LDA thy
        CLC
        ADC #56
        STA shy,X
        LDA #THRCOL
        STA shc,X
        LDA rtime               ; it turns
        LSR A
        LSR A
        AND #1
        CLC
        ADC #SPTHROW
        STA shp,X
        LDA #1
        STA shon,X
tp9:    RTS
