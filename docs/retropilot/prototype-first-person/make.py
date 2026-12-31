"""The prototype of a first-person view for the C64: tables, map and program. Run it here: PYTHONPATH=../../../backend python make.py"""
import sys
from math import *
MAP="""################
#......#.......#
#......#.......#
#..2...+...33..#
#......#...33..#
#......#.......#
###+####.......#
#......####+####
#......#.......#
#..4...#..2.2..#
#......+.......#
#......#..2.2..#
###.####.......#
#......#########
#.............##
################""".split()
K={'.':0,'#':1,'2':2,'3':3,'4':4,'+':5}
def rows(l,d): 
    d=[int(b)&255 for b in d]
    return f"{l}:\n"+"".join("        .byte "+",".join(f"${b:02X}" for b in d[i:i+16])+"\n" for i in range(0,len(d),16))
COLS=40; HALF=9; F=230.0  # focal length in dots
ang=[atan((c+.5-20)*8/F)*128/pi for c in range(COLS)]   # in 1/256 turns, rounded; the rest goes unseen
A=[round(x*2) for x in ang]                              # 512 steps a turn
N=512
def tab(f): return [f(i*2*pi/N) for i in range(N)]
def delta(v): return 0x1FFF if abs(v)<256/0x1FFF else min(0x1FFF,round(256/abs(v)))
DX=tab(lambda t:delta(cos(t))); DY=tab(lambda t:delta(sin(t)))
sq=[i*i//4 for i in range(512)]
sn=[(i-255)**2//4 for i in range(512)]
L=24
def lg(cells): return max(0,min(255,round(L*log2(max(cells,1/64)*64))))   # 0: 1/64 cell
logA=[lg((i+.5)/16) for i in range(256)]; logB=[lg((i+.5)/128) for i in range(256)]
H0=150.0  # dots of a wall one cell away
hgt=[min(72,round(H0/2/(2**(i/L)/64))) for i in range(256)]
lc=[round(-L*log2(cos(a*2*pi/N))) for a in A]
# chars: 0-63 font space, then banks of 32
def chars():
    c=bytearray(2048)
    # patterns of a wall's inside by bank: rows of 4 dots; 3 wall color, 2 shade
    pats=[[0xFF]*7+[0xAA],[0xFF,0xEE]*3+[0xFF,0xAA],[0xFF,0xBB]*3+[0xEE,0xAA],[0xEE,0xBB]*3+[0xEE,0xAA],[0xBB,0xEE]*4,[0xAA,0xEE]*4]
    for b,p in enumerate(pats):
        o=64+32*b
        def put(n,r): c[(o+n)*8:(o+n)*8+8]=bytes(r)
        put(0,[0]*8); put(1,[0x55]*8); put(2,p)
        for k in range(1,8):
            put(2+k,[0]*(8-k)+p[8-k:])         # upper edge: k lines of wall below the ceiling
            put(9+k,p[:k]+[0x55]*(8-k))        # lower edge
    return c
up=[[ (2 if k<h//8 else (2+h%8 if k==h//8 and h%8 else 0)) for h in range(73)] for k in range(HALF)]  # k rows above the horizon
lo=[[ (2 if k<h//8 else (9+h%8 if k==h//8 and h%8 else 1)) for h in range(73)] for k in range(HALF)]
def dda(xs,ys,n):
    X="INX" if xs>0 else "DEX"
    Y="CLC\n ADC #16" if ys>0 else "SEC\n SBC #16"
    return f"""
dda{n}: LDA sxl
 CMP syl
 LDA sxh
 SBC syh
 BCS ddy{n}
 {X}
 LDA map,X
 BNE hx{n}
 LDA sxl
 CLC
 ADC dxl
 STA sxl
 LDA sxh
 ADC dxh
 STA sxh
 JMP dda{n}
ddy{n}: TXA
 {Y}
 TAX
 LDA map,X
 BNE hy{n}
 LDA syl
 CLC
 ADC dyl
 STA syl
 LDA syh
 ADC dyh
 STA syh
 JMP dda{n}
hx{n}: JMP hitx
hy{n}: JMP hity
"""
def draw(n,base):
    s=f"draw{n}:\n"
    for k in range(HALF):
        s+=f" LDA up{k},Y\n ORA bank\n STA ${base+40*(1+HALF-1-k):04X},X\n LDA lo{k},Y\n ORA bank\n STA ${base+40*(1+HALF+k):04X},X\n"
    return s+" RTS\n"
def mul(d,f): # side = frac*delta/256 -> sl,sh
    return ""
src=open('engine.asm').read()
parts={'DDA':"".join(dda(x,y,n) for n,(x,y) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1)))),
 'DRAW':draw(0,0x0400)+draw(1,0x3400)}
for k,v in parts.items(): src=src.replace(f"; <{k}>",v)
t=" * = $4000\n"+rows("map",[K[c] for r in MAP for c in r])
t+=rows("sq1l",[x&255 for x in sq])+rows("sq1h",[x>>8 for x in sq])+rows("sq2l",[x&255 for x in sn])+rows("sq2h",[x>>8 for x in sn])
for n,T in (("dx",DX),("dy",DY)):
    t+=rows(n+"tl",[x&255 for x in T])+rows(n+"th",[x>>8 for x in T])
t+=rows("logA",logA)+rows("logB",logB)+rows("hgt",hgt)
w=[round(20*cos(i*2*pi/256)) for i in range(256)]
t+=rows("cosw",w)
for k in range(HALF): t+=rows(f"up{k}",up[k])+rows(f"lo{k}",lo[k])
t+=rows("angl",[a&255 for a in A])+rows("angh",[(a>>8)&1 for a in A])+rows("lc",lc)
t+=rows("wcol",[0,8+3,8+2,8+5,8+4,8+7])
t+=" * = $3800\n"+rows("chars",chars())
i=src.index("; <TABLES>"); 
# order: code, $3800 chars, $4000 tables
tt=t.split(" * = $3800\n"); src=src.replace("; <TABLES>"," * = $3800\n"+tt[1]+tt[0])
open('/tmp/first-person.asm','w').write(src)
from app.library import asm6502
g=asm6502.assemble(src,65536)
if g["problems"]:
    ls=src.splitlines()
    for p in g["problems"][:8]: print(p['row'],p['message'],ls[p['row']-1])
if g["prg"] is None: sys.exit(1)
sym=g.get("symbols") or g.get("labels") or {}
open('first-person.prg','wb').write(g["prg"]); print(len(g["prg"]),"code end",hex(sym.get("codeend",0)))
