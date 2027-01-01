; ---------------------------------------------------------------- what the boss leaves behind
; Each time it goes to another lane, one of three things happens in the lane it was in, in turn. Never while a hazard or a
; power-up works, so there is always one thing to read at a time.
boss:   LDA isboss
        BEQ btr9
        LDA tricktm
        BEQ btr1
        DEC tricktm
        BNE btr1
        LDA hz                  ; its line goes, unless another one stands there
        ORA boon
        BNE btr1
        LDX #2
        JSR wipeall
btr1:    JMP boss0
btr9:    RTS

; Y: where it goes
leave:  LDX bosslot
        STX ci
        LDA #4
        STA cst,X
        TYA
        TAX
        JSR bossin
        LDA #TRICKSON
        BEQ btr9
        LDA hz
        ORA boon
        BNE btr9
        LDX ci
        LDA cslane,X
        TAY
        LDA trick
        BEQ twice
        CMP #1
        BEQ mixup
; something to catch comes from where it stood
        LDX itemat,Y
        LDY #3
btr2:    LDA ist,X
        BEQ btr3
        INX
        DEY
        BNE btr2
        RTS                     ; no place: the same again next time
btr3:    LDA #2
        STA ist,X
        LDA #0
        STA ixf,X
        LDA #BOSSX-4
        STA ix,X
        BNE told

; one more of those who are here already
twice:  LDX custat,Y
        LDY #3
btr4:    LDA cst,X
        BEQ btr5
        INX
        DEY
        BNE btr4
        RTS
btr5:    LDY #15
btr6:    LDA cst,Y
        CMP #1
        BEQ btr7
        DEY
        BPL btr6
        LDA #0                  ; nobody is here: an ordinary one
        BEQ btr8
btr7:    LDA cty,Y
btr8:    STA cty,X
        TAY
        LDA tyneed,Y
        STA cneed,X
        LDA #1
        STA cst,X
        LDA #0
        STA cxf,X
        LDA #BOSSX
        STA cx,X
        BNE told

; everybody who comes is somebody else now
mixup:  LDX #15
bmx1:    LDA cst,X
        CMP #1
        BNE bmx2
        LDA cty,X
        CMP #LEAVER             ; those with ways of their own keep them
        BCS bmx2
        ADC #1
        AND #3
        STA cty,X
        TAY
        LDA tyneed,Y
        STA cneed,X
bmx2:    DEX
        BPL bmx1

told:   LDX #2
        JSR wipeall
        LDA trick
        CLC
        ADC #TTRICK
        TAX
        JSR print
        LDX trick
        INX
        CPX #3
        BCC bto1
        LDX #0
bto1:    STX trick
        LDA #150
        STA tricktm
        LDA #12
        JMP sfx
