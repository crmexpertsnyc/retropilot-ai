; Shared by RetroPilot's C64 engines, MIT license. Joystick, fire and RUN/STOP. Needs JOYPORT, joy, joyold, runold.
readjoy:
        LDA joy
        STA joyold
        LDA #$FF
        STA $DC00
        LDA JOYPORT
        EOR #$FF
        AND #$1F
        STA joy
        RTS

; fire was let go before and is pressed now: Z clear
newfire:
        LDA joyold
        EOR #$FF
        AND joy
        AND #$10
        RTS

; RUN/STOP was not pressed before and is now: Z clear
newstop:
        LDA #$7F
        STA $DC00
        LDA $DC01
        LDX #$FF
        STX $DC00
        EOR #$FF
        AND #$80
        TAX
        EOR runold
        STX runold
        AND runold
        RTS
