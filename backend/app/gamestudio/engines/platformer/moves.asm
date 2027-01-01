; What only this hero can do: down and the button together, every 15 seconds. Only games that scroll and have heroes with such a move
; get this part; it stands behind the tables at $4000. 1: enemies at half speed. 2: shows where something is still to be found, and the
; hidden doors. 3: helpers bring what lies around. Each for five seconds.
mvt     = $CD30         ; how long it still lasts, in steps
mvc     = $CD31         ; how long until the next one, in 4 steps
mvd     = $CD32         ; the hidden doors are turned around now
mvx     = $CD33         ; how far the search has come
mvy     = $CD34
mvsay   = $CD35         ; what stands beside the name of the level
doorch  = $3800+DOORAT*8

domove:
; if secrets
        LDA insec
        BEQ mvdm0
        RTS
mvdm0:
; endif
        JSR mvkind
        BNE mvdma
        RTS
mvdma:
        LDA rtime
        AND #3
        BNE mvdm1
        LDA mvc
        BEQ mvdm1
        DEC mvc
mvdm1:    LDA mvt
        BNE mvdm4
        LDX #32
        LDA mvc
        BNE mvdm3
        LDX #42                 ; a star: it can be used
        LDA joy
        AND #$12
        CMP #$12
        BNE mvdm3
        LDA joyold
        AND #$10
        BNE mvdm3
        LDA joyold              ; so this is neither a jump nor a throw
        ORA #$12
        STA joyold
        LDA #250
        STA mvt
        LDA #188
        STA mvc
        LDA #0
        STA mvx
        STA mvy
        LDX #42
        STX mvsay
        LDA #4
        JSR sfx
        JMP mvdm4
mvdm3:    TXA
        LDX #7
        JMP mvshow

mvdm4:    DEC mvt
        BEQ moveoff
        JSR mvkind
        CMP #2
        BEQ search
        BCC mvdm5
        JSR helpers
mvdm5:    LDA rtime               ; the star blinks as long as it lasts
        AND #8
        BEQ mvdm6
        LDA #42
        BNE mvdm7
mvdm6:    LDA #32
mvdm7:    LDX #1
mvshow: STA screen+42
        STX $D800+42
        RTS

; the end of it, also when a level begins
moveoff:
        LDA mvd
        BEQ mvdm8
        JSR doorturn
mvdm8:    LDA #0
        STA mvt
mvdm9:    RTS
moveready:
        JSR moveoff
        STA mvc
        RTS

mvkind:
; if heroes
        LDX hero
; else
        LDX #0
; endif
        LDA heromove,X
        RTS

; Carry: enemies stand still in this step
halted: LDA mvt
        BEQ mvha1
        JSR mvkind
        CMP #1
        BNE mvha1
        LDA rtime
        LSR A
        RTS
mvha1:    CLC
        RTS

; the hidden doors blink
doorturn:
        LDX #31
mvdt1:    LDA doorch,X
        EOR #$FF
        STA doorch,X
        DEX
        BPL mvdt1
        LDA mvd
        EOR #1
        STA mvd
        RTS

; one column to the right and one to the left in each step, until there is something
search: LDA rtime
        AND #7
        BNE mvsc1
        JSR doorturn
mvsc1:    LDA px
        LSR A
        LSR A
        LSR A
        CLC
        ADC cam
        STA tmp3                ; the column of the player
        CLC
        ADC mvx
        BCS mvsc2
        LDY lastrm
        CMP mvcols,Y
        BCS mvsc2
        JSR incol
        LDA #62
        BCS mvsc4
mvsc2:    LDA tmp3
        SEC
        SBC mvx
        BCC mvsc3
        JSR incol
        LDA #60
        BCS mvsc4
mvsc3:    INC mvx
        LDA mvx
        CMP #160
        BCC mvsc6
        LDA #32                 ; everything was found
        BNE mvsc5
mvsc4:    LDX mvx
        CPX #2
        BCS mvsc5
        LDA #42                 ; here, above or below
mvsc5:    STA mvsay
        LDA #0
        STA mvx
mvsc6:    LDA mvsay
        LDX #7
        JMP mvshow

; A: column of the level. Carry: something to find is in it
incol:  LDY #0
        STY ptr+1
        STA ptr
        STA tmp
        ASL A                   ; times 11: 8 and 2 and 1
        ROL ptr+1
        STA tmp2
        LDA ptr+1
        STA what
        LDA tmp2
        ASL A
        ROL ptr+1
        ASL A
        ROL ptr+1
        CLC
        ADC tmp2
        STA ptr
        LDA ptr+1
        ADC what
        STA ptr+1
        LDA ptr
        CLC
        ADC tmp
        STA ptr
        LDA ptr+1
        ADC #>rooms
        STA ptr+1
        LDY #10
mvic1:    LDA (ptr),Y
        JSR worth
        BCS mvic2
        DEY
        BPL mvic1
        CLC
mvic2:    RTS

; A: what stands in a cell. Carry: a coin, a key, a heart or a hidden door
worth:  CMP #COIN
        BEQ mvwo1
        CMP #KEYC
        BEQ mvwo1
        CMP #HEART
        BEQ mvwo1
; if secrets
        CMP #SECRET
        BCC mvwo2
        CMP #SECRET+2
        BCC mvwo1
; endif
        CLC
mvwo2:    RTS
mvwo1:    SEC
        RTS

; three cells in each step, of the 13 columns around the player. Not more than one thing at once
helpers:
        LDA #3
        STA tmp3
mvhe1:    INC mvy
        LDA mvy
        CMP #11
        BCC mvhe2
        LDA #0
        STA mvy
        INC mvx
        LDA mvx
        CMP #13
        BCC mvhe2
        LDA #0
        STA mvx
mvhe2:    LDA px
        LSR A
        LSR A
        LSR A
        CLC
        ADC mvx
        SEC
        SBC #6
        BCC mvhe3
        CMP #20
        BCS mvhe3
        TAX
        LDA col11,X
        CLC
        ADC mvy
        TAY
        LDA (mptr),Y
        CMP #COIN
        BEQ mvhe4
        CMP #KEYC
        BEQ mvhe4
        CMP #HEART
        BEQ mvhe4
mvhe3:    DEC tmp3
        BNE mvhe1
        RTS
mvhe4:    LDX #0                  ; as if the player stood there
        JMP to9
