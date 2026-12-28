; Shared by RetroPilot's C64 engines, MIT license. Two voices of music, one of effects. Needs the tables so..., sf... and fpal..., fnts...
; X: song
setsong:
        LDA #MUSICON
        BEQ silence
        STX song
        LDA #0
        STA mstep
        LDA #1
        STA mtick
        LDA songlen,X
        STA mlen
        LDA so1lo,X
        STA m1ptr
        LDA so1hi,X
        STA m1ptr+1
        LDA so2lo,X
        STA m2ptr
        LDA so2hi,X
        STA m2ptr+1
        LDA #LEADAD
        STA $D405
        LDA #LEADSR
        STA $D406
        LDA #BASSAD
        STA $D40C
        LDA #BASSSR
        STA $D40D
        LDA #4
        STA $D40A
        RTS
silence:
        LDA #0
        STA mlen
        STA $D404
        STA $D40B
        RTS

music:  LDA mlen
        BEQ mu9
        LDA pw                  ; the width of the lead's wave wanders
        CLC
        ADC #24
        STA pw
        STA $D402
        BCC mu0
        INC cyc
mu0:    LDA cyc
        AND #3
        CLC
        ADC #6
        STA $D403
        DEC mtick
        BNE mu9
        LDX song
        LDA songtempo,X
        STA mtick
        LDY mstep
        LDA (m1ptr),Y
        BEQ mu1
        TAX
        JSR freq
        STA $D401
        LDA tmp
        STA $D400
        LDA #$40
        STA $D404
        LDA #$41
        STA $D404
        BNE mu2
mu1:    LDA #$40
        STA $D404
mu2:    LDA (m2ptr),Y
        BEQ mu3
        TAX
        JSR freq
        STA $D408
        LDA tmp
        STA $D407
        LDA #$20
        STA $D40B
        LDA #$21
        STA $D40B
mu3:    LDA sfxt                ; a light tick on the off beat when nothing else uses the voice
        BNE mu4
        TYA
        AND #3
        CMP #2
        BNE mu4
        LDA #0
        JSR sfx
mu4:    INC mstep
        LDA mstep
        CMP mlen
        BNE mu9
        LDA #0
        STA mstep
mu9:    RTS

; X: note. A: high byte, tmp: low byte, for this television standard. Keeps Y
freq:   LDA pal
        BEQ fr1
        LDA fpallo,X
        STA tmp
        LDA fpalhi,X
        RTS
fr1:    LDA fntslo,X
        STA tmp
        LDA fntshi,X
        RTS

; A: effect. A higher number may cut off a lower one. Keeps X and Y
sfx:    STA tmp2
        LDA #SOUNDON
        BEQ sf9
        LDA sfxt
        BEQ sf1
        LDA tmp2
        CMP sfxid
        BCC sf9
sf1:    STX sfxsave
        LDX tmp2
        STX sfxid
        LDA sflen,X
        STA sfxt
        LDA sfstart,X
        STA sfxf
        STA $D40F
        LDA sfad,X
        STA $D413
        LDA sfsr,X
        STA $D414
        LDA #0
        STA $D40E
        LDA #8
        STA $D411
        LDA sfwave,X
        STA $D412
        ORA #1
        STA $D412
        LDX sfxsave
sf9:    RTS
sfxsave:
        .byte 0

sfxrun: LDA sfxt
        BEQ sr9
        LDX sfxid
        DEC sfxt
        BNE sr1
        LDA sfwave,X
        STA $D412
        RTS
sr1:    LDA sfxf
        CLC
        ADC sfstep,X
        STA sfxf
        STA $D40F
sr9:    RTS
