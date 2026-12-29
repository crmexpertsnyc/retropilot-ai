; The boss of a platform game. Only games that have one get this part; it stands behind the tables at $4000.
addboss:
        INC bon
        LDX level
        LDA lvbossx,X
        STA bx
        LDA lvbossy,X
        STA by
        STA byb
        LDA #1
        STA bdir
        LDA #0
        STA bxf
        STA bt
        STA bstun
        RTS

; ---------------------------------------------------------------- the boss
moveboss:
        LDA bon
        BEQ mb9
; if scroll
        LDY lastrm
        JSR roomptr
; endif
        LDA bstun
        BEQ mb1
        DEC bstun
        BNE mb9
        LDA bhp
        BNE mb9
        STA bon                 ; beaten, and the cloud is gone
mb9:    RTS
mb1:    INC bt
        LDA bt
        CMP #BWARN
        BCC bosswalk
        CMP #BLEAP
        BCC mb9
        CMP #BEND
        BCC mb2
        LDA #0
        STA bt
        LDA byb
        STA by
        RTS
mb2:    SBC #BLEAP-1            ; carry is clear
        TAY
        LDA byb
        SEC
        SBC leap,Y
        STA by
        JSR bosswalk            ; twice as fast in the air
bosswalk:
        LDA bdir
        BNE bw1
        LDA bxf
        CLC
        ADC bspeed
        STA bxf
        BCC mb9
        INC bx
        LDA bx
        CLC
        ADC #12
        CMP #160
        BCS bwturn
        BCC bw2
bw1:    LDA bxf
        SEC
        SBC bspeed
        STA bxf
        BCS mb9
        DEC bx
        LDA bx
        SEC
        SBC #13
        BCC bwturn
bw2:    STA probe
        LDY byb                 ; ground in its way, at the feet or at the head?
        DEY
        JSR fcell
        CMP #WALL
        BEQ bwturn
        LDA byb
        SEC
        SBC #17
        TAY
        LDA probe
        JSR fcell
        CMP #WALL
        BEQ bwturn
        LDY byb
        LDA probe
        JSR fcell
        BEQ bwturn
        CMP #THIN+1
        BCC mb9b
        CMP #LADDER
        BEQ mb9b
bwturn: LDA bdir
        EOR #1
        STA bdir
mb9b:   RTS

meetboss:
        LDA bon
        BEQ mb9b
        LDA bstun
        BNE mb9b
; if scroll
        LDA bvis
        BEQ mb9b
; endif
        LDA px
        SEC
        SBC blx
        BCS bm1
        EOR #$FF
        ADC #1
bm1:    CMP #12
        BCS mb9b
        LDA by                  ; how far the feet are above its feet
        SEC
        SBC py
        BCS bm2
        CMP #$F0
        BCC mb9b
        BCS bmhurt
bm2:    CMP #30
        BCS mb9b
        CMP #16
        BCC bmhurt
        LDA ground
        ORA climb
        BNE bmhurt
        LDA vy
        BMI bmhurt
        LDA pdead
        BNE mb9b
        LDA #50                 ; hit from above
        STA bstun
        LDA bspeed
        CLC
        ADC #24
        STA bspeed
        LDA #JUMPHI+1
        STA vy
        LDA #0
        STA vyf
        LDA #1
        STA jumping
        LDA #5                  ; 500 points, and 2000 more for the last hit
        LDY #3
        JSR points
        LDA #3
        JSR sfx
        DEC bhp
        BNE mb9b
        LDA #2
        LDY #2
        JSR points
        INC beaten
        LDA #4
        JSR sfx
        LDA keys
        BNE mb9b
        JMP opendoor
bmhurt: JMP oops

bosspic:
        LDA bon
; if scroll
        AND bvis
; endif
        STA shon+7
        BEQ sb9
        LDX #7
        LDA bvx
; if scroll
        SEC
        SBC #6
        LDY bxf
        JSR sprx
; else
        LDY bxf
        JSR sprx
        LDA shx+7
        SEC
        SBC #12
        STA shx+7
        BCS sb1
        DEC shhi+7
; endif
sb1:    LDA by
        CLC
        ADC #24
        STA shy+7
        LDA #$80
        ORA wide
        STA wide
        LDA rtime
        LSR A
        LSR A
        LSR A
        AND #1
        LDY bdir
        BEQ sb2
        CLC
        ADC #SPLEFT
sb2:    CLC
        ADC #SPBOSS
        LDY bhp
        BNE sb3
        LDA #SPPUFF
sb3:    STA shp+7
        LDY #BOSSCOL
        LDA bstun               ; it blinks when it was hit, and as a warning
        BNE sb4
        LDA bt
        CMP #BWARN
        BCC sb5
        CMP #BLEAP
        BCS sb5
sb4:    LDA rtime
        AND #4
        BEQ sb5
        LDY #7
sb5:    STY shc+7
sb9:    RTS
; if scroll

; where the boss is for the player and in the picture. As "locate" for the others
locboss:
        LDA #0
        STA bvis
        LDA bon
        BEQ lb9
        LDY lastrm
        LDA bx
        JSR local
        BCC lb9
        STA blx
        CLC
        ADC #16
        SEC
        SBC camf
        BCC lb9
        CMP #181
        BCS lb9
        STA bvx
        CMP #6
        BCC lb9
        INC bvis
lb9:    RTS
; endif
