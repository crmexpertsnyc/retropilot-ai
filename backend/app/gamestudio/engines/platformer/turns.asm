; Two players take turns with one joystick: after a lost life and after each level. Only games that want it get this part; it
; stands behind the tables at $4000. What a player has found stays found while the other one plays: the whole level is kept
; below the KERNAL, where nothing else is.
KEPT    = $E000         ; player 1: the figures, and from the next page on the level. Player 2 has the same ten pages later
KEPTGAP = 10
KEPTPG  = 9             ; $C200 to $CAFF: the cells, and the enemies of a level that scrolls
; the figures of a player
turnat: .byte level,lives,score,score+1,score+2,score+3,score+4,score+5,got,beaten,hiflag,resume
        .byte keys,coins,time,ticks,rm,lastrm,enx,eny,enface,late,allgot
        .byte bhp,bon,bx,bxf,by,byb,bdir,bt,bstun,bspeed,bmax,blx,bvx
; if heroes
        .byte hero
; endif
; if secrets
        .byte secf
; endif
; if scroll
        .byte cpc,cprm
; endif
turnend:
NTURN   = turnend-turnat

; Z clear: the other player still has lives
waiting:
        LDA twop
        BEQ twa9
        LDA who
        BNE twa1
        LDA KEPT+KEPTGAP*256+1
        RTS
twa1:   LDA KEPT+1
twa9:   RTS

; ptr: the pages of this player
pages:  LDA #0
        STA ptr
        STA tptr
        LDA #>KEPT
        LDX who
        BEQ tkp1
        CLC
        ADC #KEPTGAP
tkp1:   STA ptr+1
        LDA #>rooms
        STA tptr+1
        RTS

; all of this player goes to the pages
keep:   JSR pages
        LDX #0
tkp2:   LDY turnat,X
        LDA $0000,Y
        PHA
        TXA
        TAY
        PLA
        STA (ptr),Y
        INX
        CPX #NTURN
        BNE tkp2
        LDX #KEPTPG
        LDY #0
tkp3:   INC ptr+1
tkp4:   LDA (tptr),Y
        STA (ptr),Y
        INY
        BNE tkp4
        INC tptr+1
        DEX
        BNE tkp3
        RTS

; and the figures come back
figures:
        JSR pages
        LDX #0
tfi1:   TXA
        TAY
        LDA (ptr),Y
        PHA
        LDY turnat,X
        PLA
        STA $0000,Y
        INX
        CPX #NTURN
        BNE tfi1
        RTS

; the other player
other:  JSR keep
        LDA who
        EOR #1
        STA who
        JSR figures
; if heroes
        JSR heroload
        JMP heroleft
; else
        RTS
; endif

; a new game: both begin alike
deal:   LDA #0
        STA who
        STA resume
        LDA twop
        BEQ tde9
        INC who
        JSR keep
        DEC who
; if heroes
        LDA firsthero
        STA hero
        JSR heroload
        JSR heroleft
; endif
        JSR keep
tde9:   RTS

; a life is lost: this level goes on later as it is now
passon: LDA #1
        STA resume
        JSR other
        JMP goready

; a level is done
nextturn:
        LDA #0
        STA resume
        JSR waiting
        BEQ tnt1
        JSR other
tnt1:   JMP goready

; at the start of a level: fromstart, or as this player left it
goeson: LDA resume
        BNE tgn1
        JMP fromstart
tgn1:   JSR figures
        LDY #0
        STY resume
        LDX #KEPTPG
tgn2:   INC ptr+1
tgn3:   LDA (ptr),Y
        STA (tptr),Y
        INY
        BNE tgn3
        INC tptr+1
        DEX
        BNE tgn2
        LDA late                ; the time was over: from the beginning
        BNE tgn4
        JMP again
tgn4:   JMP fromstart

; the first letters of the screen say whose turn it is
whose:  LDA twop
        BEQ twh9
        LDX #THUDP1
        LDA who
        BEQ twh1
        INX
twh1:   JMP printall
twh9:   RTS

; what stands above a level that begins
ready:  LDX #TREADY
        LDA twop
        BEQ try1
        LDX #TPLAY1
        LDA who
        BEQ try1
        INX
try1:   JMP print

; ---------------------------------------------------------------- the title: up and down choose how many play
choose: LDA picks
        BNE twh9
        LDA joyold
        EOR #$FF
        AND joy
        AND #3
        BEQ twh9
        LDA twop
        EOR #1
        STA twop
        LDA #0
        JSR sfx
howmany:
        LDX #TONE
        LDA twop
        BEQ tho9
        INX
tho9:   JSR print
; if heroes
        LDX #TPICK
        LDA twop
        BEQ thm1
        INX                     ; player 1 chooses, then player 2
        LDA picks
        BEQ thm1
        INX
thm1:   JMP print
; else
        RTS
; endif

; Z clear: fire was pressed, and the game begins
fired:  JSR newfire
        BEQ tfr9
; if heroes
        LDA twop
        BEQ tfr1
        LDA picks
        BNE tfr1
        INC picks               ; now player 2
        LDA hero
        STA firsthero
        LDA #1
        JSR sfx
        JSR howmany
        LDA #0
        RTS
; endif
tfr1:   LDA #1
tfr9:   RTS

; ---------------------------------------------------------------- the page after a game
; fire: the other one goes on, if somebody is left
afterend:
        JSR waiting
        BEQ tae1
        LDA #0
        STA lives
        STA resume
        JSR other
        JMP goready
tae1:   JMP gotitle

; both scores, and what comes now
bothends:
        LDA twop
        BEQ tfr9
        JSR keep
        LDX #TBOTH
        JSR printall
        INX
        JSR printall
        LDX #5
tbe1:   LDA KEPT+2,X
        ORA #48
        STA screen+13,X
        LDA KEPT+KEPTGAP*256+2,X
        ORA #48
        STA screen+32,X
        DEX
        BPL tbe1
        JSR waiting
        BEQ tbe2
        LDX #TNEXT2
        LDA who
        BEQ tbe5
        LDX #TNEXT1
tbe5:   JMP print
tbe2:   LDX #0
tbe3:   LDA KEPT+2,X
        CMP KEPT+KEPTGAP*256+2,X
        BNE tbe4
        INX
        CPX #6
        BNE tbe3
        LDX #TDRAW
        JMP print
tbe4:   LDX #TWON1
        BCS tbe5
        LDX #TWON2
        JMP print
