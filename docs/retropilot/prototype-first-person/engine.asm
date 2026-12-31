sxl=$02
sxh=$03
syl=$04
syh=$05
dxl=$06
dxh=$07
dyl=$08
dyh=$09
bank=$0A
col=$0B
mx=$0C
my=$0D
fx=$0E
fy=$0F
hdl=$10
hdh=$11
p1l=$12
p1h=$14
p2l=$16
p2h=$18
quad=$1A
tmp=$1B
tmp2=$1C
buf=$1D
cellx=$1E
joy=$1F
wal=$20
nx=$21
nfx=$22
frames=$23
jv=$24
vx=$26
vy=$27
tst=$28
dirn=$29
tele=$0340
FRAMELINE=251
oldc=$C000
 * = $0801
 .byte $0B,$08,10,0,$9E,$32,$30,$36,$31,0,0,0
start: SEI
 LDA #$35
 STA $01
 LDA #0
 STA $D020
 STA $D021
 LDA #9
 STA $D022
 LDA #11
 STA $D023
 LDA #$7F
 STA $DC0D
 LDA $DC0D
 LDX #0
st1: LDA #32
 STA $0400,X
 STA $0500,X
 STA $0600,X
 STA $0700,X
 STA $3400,X
 STA $3500,X
 STA $3600,X
 STA $3700,X
 LDA #0
 STA $C000,X
 STA $D800,X
 STA $D900,X
 STA $DA00,X
 STA $DB00,X
 INX
 BNE st1
 LDX #23
st2: LDA rp,X
 STA tele,X
 DEX
 BPL st2
 LDA #$1E
 STA $D018
 LDA #$18
 STA $D016
 LDA #$1B
 STA $D011
 LDA #>sq1l
 STA p1l+1
 LDA #>sq1h
 STA p1h+1
 LDA #>sq2l
 STA p2l+1
 LDA #>sq2h
 STA p2h+1
 LDA #2
 STA mx
 LDA #4
 STA my
 LDA #128
 STA fx
 STA fy
 LDA #0
 STA hdl
 STA hdh
 STA buf
 LDA #1
 STA buf
main: JSR waitframe
 LDA buf                 ; show what was drawn
 BEQ mn1
 LDA #$1E
 BNE mn2
mn1: LDA #$DE
mn2: STA $D018
 LDA buf
 EOR #1
 STA buf
 JSR move
 JSR render
 INC frames
 JMP main
rp: .byte $52,$50,$47,$53,1,2,0,0,1,1,0,0,0,0,0,0,1,0,0,0,0,0,0,0

waitframe:
wf1: LDA $D012
 CMP #FRAMELINE
 BNE wf1
 RTS

; ---- the player
move: LDA $DC00
 EOR #$FF
 STA joy
 AND #4
 BEQ mv1
 LDA hdl
 SEC
 SBC #8
 STA hdl
 LDA hdh
 SBC #0
 AND #1
 STA hdh
mv1: LDA joy
 AND #8
 BEQ mv2
 LDA hdl
 CLC
 ADC #8
 STA hdl
 LDA hdh
 ADC #0
 AND #1
 STA hdh
mv2: LDA hdh                ; heading in 256 steps
 LSR A
 LDA hdl
 ROR A
 TAX
 LDA joy
 AND #1
 BNE mv4
 LDA joy
 AND #2
 BNE mv3
 RTS
mv3: TXA                    ; back: the other way
 EOR #$80
 TAX
mv4: LDA cosw,X             ; x
 STA vx
 TXA
 SEC
 SBC #64
 TAX
 LDA cosw,X             ; y: the sine
 STA vy
 LDA mx
 STA nx
 LDA fx
 STA nfx
 LDA vx
 JSR addw
 LDA my                 ; may the player go there?
 STA tmp
 LDA tst
 STA tmp2
 JSR free
 BNE mv5
 LDA nx
 STA mx
 LDA nfx
 STA fx
mv5: LDA my
 STA nx
 LDA fy
 STA nfx
 LDA vy
 JSR addw
 LDA tst
 STA tmp
 LDA mx
 STA tmp2
 JSR free
 BNE mv6
 LDA nx
 STA my
 LDA nfx
 STA fy
mv6: RTS
addw: STA dirn
 CMP #$80
 BCS ad1
 CLC
 ADC nfx
 STA nfx
 BCC ad2
 INC nx
ad2: JMP ahead
ad1: CLC
 ADC nfx
 STA nfx
 BCS ad2
 DEC nx
 JMP ahead
; A cell to test: a quarter of a cell further on in the same direction
ahead: LDA nx
 STA tst
 LDA dirn
 BMI ah1
 LDA nfx
 CMP #176
 BCC ah2
 INC tst
ah2: RTS
ah1: LDA nfx
 CMP #80
 BCS ah2
 DEC tst
 RTS
free: LDA tmp
 ASL A
 ASL A
 ASL A
 ASL A
 ORA tmp2
 TAX
 LDA map,X
 RTS

; ---- the picture
render: LDX #39
rn1: STX col
 LDA hdl
 CLC
 ADC angl,X
 TAY
 LDA hdh
 ADC angh,X
 AND #1
 BEQ rnlo
 LDA dxtl+256,Y
 STA dxl
 LDA dxth+256,Y
 STA dxh
 LDA dytl+256,Y
 STA dyl
 LDA dyth+256,Y
 STA dyh
 CPY #128                ; $100-$17F: x-, y-; $180-$1FF: x+, y-
 LDA #2
 ADC #0
 BNE rnq
rnlo: LDA dxtl,Y
 STA dxl
 LDA dxth,Y
 STA dxh
 LDA dytl,Y
 STA dyl
 LDA dyth,Y
 STA dyh
 CPY #128
 LDA #0
 ADC #0
rnq: STA quad
 TAX
 LDA fx                  ; to the next line of the grid
 EOR xinv,X
 STA p1l
 STA p1h
 EOR #$FF
 STA p2l
 STA p2h
 LDY dxl
 LDA (p1l),Y
 SEC
 SBC (p2l),Y
 LDA (p1h),Y
 SBC (p2h),Y
 STA tmp
 LDY dxh
 LDA (p1l),Y
 SEC
 SBC (p2l),Y
 STA sxl
 LDA (p1h),Y
 SBC (p2h),Y
 STA sxh
 LDA sxl
 CLC
 ADC tmp
 STA sxl
 BCC rn2
 INC sxh
rn2: LDA fy
 EOR yinv,X
 STA p1l
 STA p1h
 EOR #$FF
 STA p2l
 STA p2h
 LDY dyl
 LDA (p1l),Y
 SEC
 SBC (p2l),Y
 LDA (p1h),Y
 SBC (p2h),Y
 STA tmp
 LDY dyh
 LDA (p1l),Y
 SEC
 SBC (p2l),Y
 STA syl
 LDA (p1h),Y
 SBC (p2h),Y
 STA syh
 LDA syl
 CLC
 ADC tmp
 STA syl
 BCC rn3
 INC syh
rn3: LDA jlo,X
 STA jv
 LDA jhi,X
 STA jv+1
 LDA my
 ASL A
 ASL A
 ASL A
 ASL A
 ORA mx
 TAX
 JMP (jv)
xinv: .byte 255,0,0,255
yinv: .byte 255,255,0,0
jlo: .byte <dda0,<dda1,<dda2,<dda3
jhi: .byte >dda0,>dda1,>dda2,>dda3
; <DDA>
hitx: STA wal
 LDA #64
 STA bank
 LDA sxl
 LDY sxh
 JMP high
hity: STA wal
 LDA #96
 STA bank
 LDA syl
 LDY syh
; A, Y: how far, along the ray
high: CPY #2
 BCS hg1
 STA tmp
 TYA
 LSR A
 LDA tmp
 ROR A
 TAY
 LDA logB,Y
 JMP hg2
hg1: STA tmp
 TYA
 ASL A
 ASL A
 ASL A
 ASL A
 STA tmp2
 LDA tmp
 LSR A
 LSR A
 LSR A
 LSR A
 ORA tmp2
 CPY #16
 BCC hg3
 LDA #255
hg3: TAY
 LDA logA,Y
hg2: LDX col
 SEC
 SBC lc,X
 BCS hg4
 LDA #0
hg4: TAY
 LDA hgt,Y
 TAY
 CPY #14                 ; far away: darker
 BCS hg5
 LDA bank
 ADC #32
 STA bank
hg5: LDA wal
 CMP oldc,X
 BEQ hg6
 STA oldc,X
 STY tmp
 TAY
 LDA wcol,Y
 STA $D828,X
 STA $D850,X
 STA $D878,X
 STA $D8A0,X
 STA $D8C8,X
 STA $D8F0,X
 STA $D918,X
 STA $D940,X
 STA $D968,X
 STA $D990,X
 STA $D9B8,X
 STA $D9E0,X
 STA $DA08,X
 STA $DA30,X
 STA $DA58,X
 STA $DA80,X
 STA $DAA8,X
 STA $DAD0,X
 LDY tmp
hg6: LDA buf
 BNE hg7
 JSR draw0
 JMP hg8
hg7: JSR draw1
hg8: LDX col
 DEX
 BMI rn9
 JMP rn1
rn9: RTS
; <DRAW>
codeend:
; <TABLES>
