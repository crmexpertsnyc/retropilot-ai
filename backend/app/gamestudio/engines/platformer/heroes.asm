; Choosing who plays, on the title. Only games with more than one hero get this part; it stands behind the tables at $4000.
heropick:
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
        LDX hero
        LDA herocol,X
        STA hcol
        LDA herolo,X
        STA tptr
        LDA herohi,X
        STA tptr+1
        LDX #11                 ; 12 pictures: 6 to the right, 6 to the left
hw1:    LDA herotolo,X
        STA ptr
        LDA herotohi,X
        STA ptr+1
        LDY #63
hw2:    LDA (tptr),Y
        STA (ptr),Y
        DEY
        BPL hw2
        LDA tptr
        CLC
        ADC #64
        STA tptr
        BCC hw3
        INC tptr+1
hw3:    DEX
        BPL hw1
hp9:    RTS
