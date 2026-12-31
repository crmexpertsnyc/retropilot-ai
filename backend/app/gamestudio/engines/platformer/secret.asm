; Secret rooms: a small hidden door, and behind it one screen with coins and something to learn. Only games that scroll and have such
; a door get this part; it stands behind the tables at $4000. Pulling down at the door goes in, and at the door inside back again.
; Meanwhile the level waits below the KERNAL, behind what the two players keep, and the time stands still. Each one opens once.
insec   = $9D           ; the player is in a secret room
secf    = $9E           ; those of this level that were found, one bit each
seccpc  = $CD27         ; where the player goes on afterwards
seccprm = $CD28
secenx  = $CD29
seceny  = $CD2A
secface = $CD2B
seccoin = $CD2C
secbhp  = $CD2D
secno   = $CD2E         ; which one: level times 2, and 0 or 1
SECKEPT = $F400
SECPG   = 7             ; eight screens

; Carry: went in or out
dosecret:
        LDA joyold
        EOR #$FF
        AND joy
        AND #2
        BEQ se9
        LDA climb
        ORA ride
        ORA pdead
        BNE se9
        LDA ground
        BEQ se9
        LDA py
        SEC
        SBC #8
        TAY
        LDA px
        JSR cell
        CMP #SECRET
        BCC se9
        CMP #SECRET+2
        BCS se9
        LDX insec
        BNE secback
        SBC #SECRET-1           ; carry is clear
        TAX
        LDA #0                  ; it is gone when the player comes back
        STA (mptr),Y
        LDA secbit,X
        ORA secf
        STA secf
        STX secno
        LDA level
        ASL A
        ORA secno
        STA secno
        LDA px
        LSR A
        LSR A
        LSR A
        CLC
        ADC cam
        STA seccpc
        LDA px
        AND #7
        STA secenx
        LDA rm
        STA seccprm
        LDA py
        STA seceny
        LDA face
        STA secface
        LDA coins
        STA seccoin
        LDA bhp
        STA secbhp
        LDA #>rooms
        LDY #>SECKEPT
        JSR secmove
        JMP secin
se9:    CLC
        RTS

; back into the level
secback:
        LDA #>SECKEPT
        LDY #>rooms
        JSR secmove
        LDX level
        LDY lvrooms,X
        DEY
        STY lastrm
        LDA seccpc
        STA cpc
        LDA seccprm
        STA cprm
        LDA secenx
        STA enx
        LDA seceny
        STA eny
        LDA secface
        STA enface
        LDA seccoin
        STA coins
        LDA secbhp
        STA bhp
        LDA #0
        STA insec
        JSR again
        JSR levelname
        LDA #0
        JSR sfx
        SEC
        RTS

secin:  LDY secno
        LDA seclo,Y
        STA tptr
        LDA sechi,Y
        STA tptr+1
        LDA #<rooms
        STA ptr
        STA tmp3
        STA lastrm
        STA bhp
        STA cprm
        STA enface
        LDA #>rooms
        STA ptr+1
        JSR un1
        LDA #1
        STA insec
        LDA #SECCOL
        STA cpc
        LDA #4
        STA enx
        LDA #144
        STA eny
        JSR again
        LDA #0                  ; the picture stands still: the card is only written into this one
        STA camax
        LDA #1                  ; 1000 points
        LDY #2
        JSR points
        LDX #1
        JSR wipeall
        LDX #TSECRET
        JSR print
        LDY secno
        LDX secat,Y
se1:    TXA
        LDY secno
        CMP secend,Y
        BEQ se2
        JSR printall
        INX
        BNE se1
se2:    LDA #4
        JSR sfx
        SEC
        RTS

; the pages from A to Y
secmove:
        STA tptr+1
        STY ptr+1
        LDY #0
        STY tptr
        STY ptr
        LDX #SECPG
se3:    LDA (tptr),Y
        STA (ptr),Y
        INY
        BNE se3
        INC tptr+1
        INC ptr+1
        DEX
        BNE se3
        RTS

; the doors go into the cells as the signs do, with numbers of their own
secdoors:
        LDA insec
        BEQ se4
        LDA #SECRET
        STA rooms+SECDOOR
        RTS
se4:    JSR putsigns
        LDX #1
se5:    LDA secf
        AND secbit,X
        BNE se6
        STX tmp
        LDA level
        ASL A
        ORA tmp
        TAY
        LDA secahi,Y
        BEQ se6
        STA ptr+1
        LDA secalo,Y
        STA ptr
        LDY #0
        TXA
        CLC
        ADC #SECRET
        STA (ptr),Y
se6:    DEX
        BPL se5
        RTS
secbit: .byte 1,2
