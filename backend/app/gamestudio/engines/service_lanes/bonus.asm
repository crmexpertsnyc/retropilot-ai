
; ---------------------------------------------------------------- bonus rounds
; Between two levels, with nothing to lose. bonus 1: catch 20 things, 2: hit 20 targets, 3: ten times hit the one of four who is
; not like the others, 4: watch the counters light up and do the same, 2 to 6 in a row. 500 points for each, 1000 in round 3.
bseq    = ctm           ; round 4 needs no people, so their clocks are free: the order,
bphase  = ctm+6         ; 0 a rest, 1 it is shown, 2 it is done by the player
bidx    = ctm+7
blen    = ctm+8
btime   = ctm+9
blit    = ctm+10        ; how long the light still shines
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
        STA blit                ; not 0: put out by itself
        LDA #0
        STA bphase
        LDA #2
        STA blen
        LDX bonus
        LDA bntotal-1,X
        STA bncnt
        STA left
        LDA #1
        STA bntm
        STA btime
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
        CMP #1
        BEQ bn3
        CMP #4
        BEQ bn7
        JSR throw
bn3:    LDA frame
        AND #3
        BNE bn4
        JSR bntick
        JMP bn4
bn7:    JSR bnorder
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
        LDA bonus
        CMP #3
        BNE bk7
        JMP bnfour
bk7:    JSR random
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
bnhit:  LDA bonus
        CMP #3
        BNE bnh1
        JMP bnodd
bnh1:
        LDX ci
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
        LDY bonus
        LDA bngot
        CMP bntotal-1,Y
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
        LDA bonus
        CMP #3
        BNE bv5
        LDA #49                 ; of 10
        STA screen+2*40+26
bv5:    RTS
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

bntotal: .byte BNCOUNT,BNCOUNT,10,BNCOUNT

; four people, three of a kind. The next four come when nobody is there any more
bnfour: LDX #15
bf1:    LDA cst,X
        BNE bf9
        DEX
        BPL bf1
        JSR random
        EOR frame
        AND #3
        STA bnlane              ; where the other one stands
        JSR random
        AND #3
        STA tmp                 ; what the three are
        JSR random
        AND #1
        CLC
        ADC #1
        ADC tmp
        AND #3
        STA kind                ; and the other one
        DEC bncnt
        LDY #3
bf2:    LDX custat,Y
        LDA tmp
        CPY bnlane
        BNE bf3
        LDA kind
bf3:    STA cty,X
        LDA #1
        STA cst,X
        LDA #110
        STA cx,X
        LDA bncnt               ; less time every turn
        ASL A
        ADC #34
        STA ctm,X
        DEY
        BPL bf2
        LDA #6
        STA bntm
bf9:    RTS

; somebody was hit: right or not, the turn is over
bnodd:  LDX ci
        LDA cslane,X
        STA tmp
        JSR empty
        LDA #8
        STA bntm
        LDA tmp
        CMP bnlane
        BEQ bq0
        LDA #2
        JMP sfx
bq0:    INC bngot
        LDA #13
        JSR sfx
        LDA #1
        LDY #2
        JMP points

; ---------------------------------------------------------------- the order of the lights, once in every picture
bnorder:
        LDA throwt
        BEQ bq1
        DEC throwt
bq1:    LDA blit
        BEQ bq2
        DEC blit
        BNE bq2
        JSR bodark
bq2:    LDA bncnt
        BEQ bq9
        LDX bphase
        BEQ borest
        DEX
        BNE bq4
        JMP boshow
bq4:
        JSR newfire
        BEQ bq5
        LDA #8
        STA throwt
        LDX bidx
        LDA bseq,X
        CMP lane
        BNE bowrong
        JSR bolight
        INC bngot
        DEC bncnt
        LDA #5
        JSR sfx
        LDA #5
        LDY #3
        JSR points
        INC bidx
        LDA bidx
        CMP blen
        BEQ bonx
        LDA #250
        STA btime
bq9:    RTS
bq5:    DEC btime
        BNE bq9
bowrong:
        LDA #2
        JSR sfx
        LDA bncnt               ; the rest of this order is lost
        SEC
        SBC blen
        CLC
        ADC bidx
        STA bncnt
bonx:   INC blen
        LDA #0
        STA bphase
        LDA #50
        STA btime
        RTS
borest: DEC btime
        BNE bq9
        LDX blen
bq6:    JSR random
        JSR random
        AND #3
        CMP bseq,X              ; never the same counter twice in a row
        BNE bq7
        CLC
        ADC #1
        AND #3
bq7:    DEX
        STA bseq,X
        BNE bq6
        STX bidx
        LDA #1
        STA bphase
        LDA #40
        STA btime
        LDY #TBNWATCH
        BNE bosay
boshow: DEC btime
        BNE bq9
        LDX bidx
        CPX blen
        BEQ bq8
        LDA bseq,X
        JSR bolight
        INC bidx
        LDA #11
        JSR sfx
        LDA #34
        STA btime
        RTS
bq8:    LDA #0
        STA bidx
        LDA #2
        STA bphase
        LDA #250
        STA btime
        LDY #TBNTURN
bosay:  TYA
        PHA
        LDX #2
        JSR wipeall
        PLA
        TAX
        JMP print

; A: the lane whose light shines for a moment
bolight:
        PHA
        JSR bodark
        PLA
        TAY
        LDX custat,Y
        LDA #5
        STA cst,X
        LDA #100
        STA cx,X
        LDA #22
        STA blit
        RTS
bodark: LDA #0
        LDX #15
bd1:    STA cst,X
        DEX
        BPL bd1
        RTS
