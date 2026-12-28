; Shared by RetroPilot's C64 engines, MIT license. Texts of the tables txrow, txat, txcol, txlo, txhi.
; X: number of the text
print:  LDA txlo,X
        STA tptr
        LDA txhi,X
        STA tptr+1
        LDA txcol,X
        STA tmp2
        LDA txat,X
        STA tmp3
        LDA txrow,X
        TAX
        JSR setrow
        LDA ptr
        CLC
        ADC tmp3
        STA ptr
        STA cptr
        BCC pr1
        INC ptr+1
        INC cptr+1
pr1:    LDY #0
pr2:    LDA (tptr),Y
        BEQ pr3
        STA (ptr),Y
        LDA tmp2
        STA (cptr),Y
        INY
        BNE pr2
pr3:    RTS

; X: row. Makes columns 4 to 35 empty
wiperow:
        JSR setrow
        LDY #35
        LDA #32
wr1:    STA (ptr),Y
        DEY
        CPY #3
        BNE wr1
        RTS
