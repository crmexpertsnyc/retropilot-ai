; Shared by RetroPilot's C64 engines, MIT license. Where a row of the screen begins. Needs scrlo, scrhi, ptr, cptr.
; X: row. Sets ptr and cptr
setrow: LDA scrlo,X
        STA ptr
        STA cptr
        LDA scrhi,X
        STA ptr+1
        CLC
        ADC #$D4
        STA cptr+1
        RTS
