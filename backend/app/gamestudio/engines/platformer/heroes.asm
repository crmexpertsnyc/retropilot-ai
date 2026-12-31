; Choosing who plays, on the title. Only games with more than one hero get this part; it stands behind the tables at $4000.
heropick:
        JSR heroleft
        LDA hcol
        STA shc
        LDA joyold
        EOR #$FF
        AND joy
        AND #$0C
        BNE hp0
        RTS
hp0:    LDX hero
        AND #8
        BEQ hp1
        INX
        CPX #NHEROES
        BCC hp2
        LDX #0
        BEQ hp2
hp1:    DEX
        BPL hp2
        LDX #NHEROES-1
hp2:    STX hero
        LDA #1
        JSR sfx

; the name, the color and the pictures of the hero
heroshow:
        LDX #THERO-1
        LDA txrow+1,X
        TAX
        JSR wiperow
        LDA hero
        CLC
        ADC #THERO
        TAX
        JSR print
heroload:
        LDX hero
        LDA herocol,X
        STA hcol
        LDA #1
        STA herowait            ; those to the left come with the next picture: both at once take too long
        LDX #5                  ; 6 pictures to the right
hw1:    JSR heroat
        LDA herotolo,X
        STA ptr
        LDA herotohi,X
        STA ptr+1
        LDY #62
hw2:    LDA (tptr),Y
        STA (ptr),Y
        DEY
        BPL hw2
        DEX
        BPL hw1
        RTS

; X: picture. Where it comes from
heroat: LDY hero
        LDA herolo,Y
        CLC
        ADC herosteplo,X
        STA tptr
        LDA herohi,Y
        ADC herostephi,X
        STA tptr+1
hp9:    RTS

; the same 6 pictures, looking to the left: each line is turned around
heroleft:
        LDA herowait
        BEQ hp9
        LDA #0
        STA herowait
        LDX #5
ho1:    JSR heroat
        LDA herotolo+6,X
        STA ptr
        LDA herotohi+6,X
        STA ptr+1
        STX tmp
        LDY #0
ho2:    LDA (tptr),Y
        PHA
        INY
        LDA (tptr),Y
        PHA
        INY
        LDA (tptr),Y
        DEY
        DEY
        TAX
        LDA heroturn,X
        STA (ptr),Y
        INY
        PLA
        TAX
        LDA heroturn,X
        STA (ptr),Y
        INY
        PLA
        TAX
        LDA heroturn,X
        STA (ptr),Y
        INY
        CPY #63
        BNE ho2
        LDX tmp
        DEX
        BPL ho1
        RTS
