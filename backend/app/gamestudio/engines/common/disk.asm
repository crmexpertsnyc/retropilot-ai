; Shared by RetroPilot's C64 engines, MIT license. The high score on the game's own disk. Needs hidef, hsid and the texts TSAVE, TSAVEROW.
; Only a disk that has this game's own file is ever written to. Started without a drive, the score lasts until switched off.
hsload: LDA #0
        STA hsok
        LDA $BA                 ; the drive the game came from
        STA hsdev
        CMP #8
        BCC hl0
        CMP #31
        BCC hl5
hl0:    JMP hl9
hl5:    LDA #HSREND-hsname
        LDX #<hsname
        LDY #>hsname
        JSR hsopen
        BCS hl3
        LDX #2
        JSR $FFC6               ; read from file 2
        BCS hl3
        LDY #0
hl1:    STY hsn
        JSR $FFCF
        LDY hsn
        STA hsbuf,Y
        INY
        STY hsn
        JSR $FFB7               ; not 0 behind the last byte, or if something is wrong
        LDY hsn
        CMP #0
        BNE hl2
        CPY #HSLEN
        BNE hl1
hl2:    CPY #HSLEN
        BNE hl3
        LDX #5                  ; is it a file of this game?
hl4:    LDA hsbuf,X
        CMP hsid,X
        BNE hl3
        LDA hsbuf+6,X
        CMP #10
        BCS hl3
        DEX
        BPL hl4
        JSR hssum
        CMP hsbuf+12
        BNE hl3
        INC hsok
        LDA $E4B9               ; "OR": the free Open ROMs KERNAL. Writing a file stops it for good (seen in VICE)
        CMP #$4F
        BNE hl3
        LDA $E4BA
        CMP #$52
        BNE hl3
        INC hsok
hl3:    JSR hsclose
        JSR hsstat
hl9:    LDX #2                  ; the KERNAL gets its zero page back when it has to save
hl8:    LDA $00,X
        STA kernzp,X
        INX
        BNE hl8
        LDA #<nothing           ; RESTORE does nothing, also while the KERNAL works
        STA $0318
        LDA #>nothing
        STA $0319
        RTS

hssave: LDA hsok
        CMP #1
        BEQ hs0
        RTS
hs0:    LDX #TSAVE
        JSR print
        LDX #5
hs1:    LDA hiscore,X
        STA hsbuf+6,X
        DEX
        BPL hs1
        JSR hssum
        STA hsbuf+12
        LDA #0
        STA $D015               ; sprites would disturb the timing on the cable
        STA $D418
        LDX #2
hs2:    LDA $00,X
        STA gamezp,X
        LDA kernzp,X
        STA $00,X
        INX
        BNE hs2
        LDA #$37
        STA $01
        LDA #15                 ; delete the old file
        LDX hsdev
        TAY
        JSR $FFBA
        LDA #HSDEND-hsdel
        LDX #<hsdel
        LDY #>hsdel
        JSR $FFBD
        JSR $FFC0
        PHP
        LDA #15
        JSR $FFC3
        PLP
        BCS hs5                 ; the drive is gone
        LDA #HSWEND-hswname
        LDX #<hswname
        LDY #>hswname
        JSR hsopen
        BCS hs4
        LDX #2
        JSR $FFC9               ; write to file 2
        BCS hs4
        LDY #0
hs3:    STY hsn
        LDA hsbuf,Y
        JSR $FFD2
        LDY hsn
        INY
        CPY #HSLEN
        BNE hs3
hs4:    JSR hsclose
        JSR hsstat
hs5:    SEI
        LDA #$35
        STA $01
        LDX #2
hs6:    LDA $00,X
        STA kernzp,X
        LDA gamezp,X
        STA $00,X
        INX
        BNE hs6
        LDA #$0F
        STA $D418
        LDX #TSAVEROW
        JMP wiperow

; opens file 2. A, X, Y: length and address of the name
hsopen: PHA
        TXA
        PHA
        TYA
        PHA
        LDA #2
        LDX hsdev
        TAY
        JSR $FFBA
        PLA
        TAY
        PLA
        TAX
        PLA
        JSR $FFBD
        JMP $FFC0

hsclose:
        JSR $FFCC
        LDA #2
        JMP $FFC3

; reads the drive's message, which also stops its light from blinking
hsstat: LDA #15
        LDX hsdev
        TAY
        JSR $FFBA
        LDA #0
        JSR $FFBD
        JSR $FFC0
        BCS hx2
        LDX #15
        JSR $FFC6
        BCS hx2
        LDA #64                 ; never longer than this
        STA hsn
hx1:    JSR $FFCF
        JSR $FFB7
        CMP #0
        BNE hx2
        DEC hsn
        BNE hx1
hx2:    JSR $FFCC
        LDA #15
        JMP $FFC3

hssum:  LDX #11
        LDA #$5A
        CLC
hsum1:  ADC hsbuf,X
        DEX
        BPL hsum1
        RTS

hsdel:  .byte $53,$3A,$48,$49,$53,$43,$4F,$52,$45                    ; "S:HISCORE"
HSDEND:
hsname: .byte $48,$49,$53,$43,$4F,$52,$45,$2C,$53,$2C,$52            ; "HISCORE,S,R"
HSREND:
hswname:
        .byte $48,$49,$53,$43,$4F,$52,$45,$2C,$53,$2C,$57            ; "HISCORE,S,W"
HSWEND:
