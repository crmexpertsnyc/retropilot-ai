; A picture after a level, like a postcard. Only games that have some get this part; it stands behind the tables at $4000. The picture
; is made of characters: its shapes take the place of the tiles at $3800, which wait below the KERNAL meanwhile, where a level waits
; while the player is in a secret room. All of it is packed, see packed() in pack.py.
pgst    = $CD2F         ; a picture is shown

gopage: LDA #1
        STA pgst
        STA drawn
        LDA #250
        STA timer
        JSR clear
        LDA #$38                ; the tiles, out of the way
        LDY #$F4
        JSR pgmove
        LDY level
        LDA pglo,Y
        STA tptr
        LDA pghi,Y
        STA tptr+1
        LDA #$00                ; the shapes, from character 64 on
        LDY #$3A
        JSR unpage
        LDY level
        LDX pgrow,Y
        LDA scrhi,X
        CLC
        ADC #$D4
        TAY
        LDA scrlo,X
        JSR unpage              ; the colors
        LDA #$1E
        STA $D018
        LDY level
        LDX pgrow,Y
        LDY scrhi,X
        LDA scrlo,X
        JSR unpage              ; which character goes where
        LDX level
        LDA lvname,X
        TAX
        JSR printall
        LDX #TFIRE
        JMP printall

dopage: LDA frame               ; about 10 seconds, or until the button
        AND #1
        BNE pg1
        DEC timer
        BEQ pg2
pg1:    JSR newfire
        BNE pg2
        RTS
pg2:    LDA #0
        STA pgst
        LDA #1
        STA drawn
        JSR clear
        LDA #$F4                ; the tiles again
        LDY #$38
        JSR pgmove
        JMP afterpage

; eight pages from A to Y
pgmove: STA tptr+1
        STY ptr+1
        LDY #0
        STY tptr
        STY ptr
        LDX #8
pg3:    LDA (tptr),Y
        STA (ptr),Y
        INY
        BNE pg3
        INC tptr+1
        INC ptr+1
        DEX
        BNE pg3
        RTS

; unpacks what tptr shows to A, Y, up to a 0. 1 to 127: so many bytes follow. From 128 on: so many and 3 as they stood before, and
; then how far before
unpage: STA ptr
        STY ptr+1
pg4:    LDY #0
        LDA (tptr),Y
        INC tptr
        BNE pg5
        INC tptr+1
pg5:    TAX
        BEQ pg9
        BMI pg7
        STX tmp
pg6:    LDA (tptr),Y
        STA (ptr),Y
        INY
        DEX
        BNE pg6
        LDA tmp
        CLC
        ADC tptr
        STA tptr
        BCC pg8
        INC tptr+1
        BCS pg8
pg7:    AND #$7F
        CLC
        ADC #3
        STA tmp
        TAX
        LDA ptr
        SEC
        SBC (tptr),Y
        STA cptr
        LDA ptr+1
        SBC #0
        STA cptr+1
        INC tptr
        BNE pga
        INC tptr+1
pga:    LDA (cptr),Y
        STA (ptr),Y
        INY
        DEX
        BNE pga
pg8:    LDA tmp
        CLC
        ADC ptr
        STA ptr
        BCC pg4
        INC ptr+1
        BCS pg4
pg9:    RTS
