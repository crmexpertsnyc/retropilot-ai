; A question after a level, about what it taught. Only games that want it get this part; it stands behind the tables at $4000.
; Up and down choose, fire answers. The right answer at the first try gives 1,000 points. A wrong one can be tried again, and who
; does not answer goes on after a while: nobody is held up.
qst     = $CD24         ; 0 the result of the level, 1 a question, 2 answered
qat     = $CD25         ; the answer that is chosen
qtry    = $CD26         ; wrong answers so far

goquiz: LDA #1
        STA qst
        LDA #0
        STA qat
        STA qtry
        LDA #250
        STA timer
        JSR clear
        LDX #TQUIZ
        JSR printall
        LDX #TQHELP
        JSR printall
        LDX level
        LDA qzat,X
        TAX
qz1:    LDY level
        TXA
        CMP qzend,Y
        BEQ qarrow
        JSR printall
        INX
        BNE qz1

; the arrow in front of the chosen answer; the others are empty there
qarrow: LDX #0
qz2:    LDA #32
        CPX qat
        BNE qz3
        LDA #62
qz3:    LDY qzrow,X
        STA screen+QZTOP,Y
        LDA #1
        STA $D800+QZTOP,Y
        INX
        CPX #3
        BNE qz2
        RTS
qzrow:  .byte 0,80,160

doquiz: LDA qst
        CMP #2
        BNE qz8
        DEC timer
        BNE qz9
qzon:   JMP onward
qz8:    LDA frame               ; about 20 seconds
        AND #3
        BNE qz4
        DEC timer
        BEQ qzon
qz4:    LDA joyold
        EOR #$FF
        AND joy
        AND #1
        BEQ qz5
        LDX qat
        BEQ qz9
        DEC qat
        JMP qz6
qz5:    LDA joyold
        EOR #$FF
        AND joy
        AND #2
        BEQ qz7
        LDY level
        LDX qat
        INX
        TXA
        CMP qzmany,Y
        BEQ qz9
        INC qat
qz6:    LDA #1
        JSR sfx
        JMP qarrow
qz9:    RTS
qz7:    JSR newfire
        BEQ qz9
        LDX level
        LDA qat
        CMP qzright,X
        BEQ qzgood
        INC qtry
        LDA #QZBAD
        JSR sfx
        LDX #TWRONG
        JMP print
qzgood: LDA #2
        STA qst
        LDA #90
        STA timer
        LDX #QZSAYS
        JSR wiperow
        LDX #TRIGHT
        LDA qtry
        BNE qza
        LDA #1
        LDY #2
        JSR points
        LDX #TBEST
qza:    JSR print
        LDA #QZOK
        JMP sfx
