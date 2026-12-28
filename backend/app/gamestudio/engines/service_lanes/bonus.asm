
; ---------------------------------------------------------------- bonus rounds
; Between two levels, with nothing to lose: 20 things come. bonus 1: catch them, 2: hit them. 500 points for each.
; This part stands behind the pictures, where there is more room.
gobonus:
        STA bonus
        LDA #SBONUS
        STA state
        LDA #100
        STA timer
        LDA #0
        STA bngot
        STA pdead
        STA throwt
        STA mvcd
        STA lane
        STA isboss
        STA why
        JSR clear
        JSR nohaz
        JSR noboost
        LDA #4
        STA nlanes
        LDA #BNCOUNT
        STA bncnt
        STA left
        LDA #1
        STA bntm
        LDA #HOME
        STA px
        LDA level
        ASL A
        ASL A
        STA levk
        JSR room
        JSR hudtext
        LDX #TBNLEFT
        JSR print
        JSR bnname
        LDX #1
        JMP setsong

; the name of the round and what to do
bnname: LDX level
        LDA lvbname,X
        TAX
        JMP print

dobonus:
        LDA timer
        BEQ bn1
        DEC timer
        JSR moveplayer
        JMP bn8
bn1:    JSR newstop
        BEQ bn2
        LDA #SPAUSE
        STA state
        LDX #TPAUSE
        JMP print
bn2:    JSR moveplayer
        LDA bonus
        CMP #2
        BNE bn3
        JSR throw
bn3:    LDA frame
        AND #3
        BNE bn4
        JSR bntick
bn4:    JSR movethings
        LDA #0                  ; nothing here is a mistake
        STA why
        LDA bncnt
        STA left
        BNE bn8
        LDX #11
bn5:    LDA ist,X
        BNE bn8
        DEX
        BPL bn5
        LDX #15
bn6:    LDA cst,X
        BNE bn8
        DEX
        BPL bn6
        JMP bnover
bn8:    JSR hud
        JMP setsprites

; every fourth picture
bntick: LDX #15                 ; what nobody hits goes away
bk1:    LDA cst,X
        BEQ bk2
        DEC ctm,X
        BNE bk2
        LDA #0
        STA cst,X
bk2:    DEX
        BPL bk1
        LDA bncnt
        BEQ bk9
        DEC bntm
        BNE bk9
        LDA #1                  ; if there is no place now, look again soon
        STA bntm
        JSR random
        AND #3
        TAY
        CPY bnlane              ; not twice in the same lane
        BNE bk3
        INY
        TYA
        AND #3
        TAY
bk3:    LDA bonus
        CMP #2
        BEQ bk5
        LDX itemat,Y
        LDA ist,X
        BEQ bk4
        INX
        LDA ist,X
        BNE bk9
bk4:    LDA #2
        STA ist,X
        LDA #0
        STA ixf,X
        LDA #DOOR
        STA ix,X
        BNE bk6
bk5:    LDX custat,Y
        LDA cst,X
        BNE bk9
        LDA #5
        STA cst,X
        LDA #38                 ; three seconds
        STA ctm,X
        JSR random
        AND #63
        ADC #76
        STA cx,X
bk6:    STY bnlane
        DEC bncnt
        LDA bncnt               ; faster and faster
        LSR A
        ADC #8
        STA bntm
bk9:    RTS

; ii: the package, ci: what it hit
bnhit:  LDX ci
        LDA #0
        STA cst,X
        LDX ii
        STA ist,X
        LDA #13
        BNE bnpts
bncatch:
        LDA #5
bnpts:  JSR sfx
        INC bngot
        LDA #5
        LDY #3
        JMP points

bnover: LDA #SBNOVER
        STA state
        LDA #200
        STA timer
        JSR empty
        LDX #2
        JSR wipeall
        LDA #11
        JSR sfx
        LDX #TBNALL
        LDA bngot
        CMP #BNCOUNT
        BEQ bv1
        LDX #TBNGOT
        JSR print
        LDA bngot
        JSR digits
        LDA num+1
        ORA #48
        STA screen+2*40+20
        LDA num+2
        ORA #48
        STA screen+2*40+21
        RTS
bv1:    JMP print

dobnover:
        JSR hud
        JSR setsprites
        LDA timer
        CMP #160
        BCS bv2
        JSR newfire
        BNE bv3
bv2:    DEC timer
        BNE bv4
bv3:    LDA #0
        STA bonus
        JMP nextlevel
bv4:    RTS
