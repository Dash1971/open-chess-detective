# SPDX-License-Identifier: AGPL-3.0-only
"""Render the repo figures and self-contained, printable study from local results."""
import csv
from html import escape
import json
from pathlib import Path
import sys

import chess
import chess.svg
import chess.pgn

HERE = Path(__file__).parent
SCORE = HERE.parent/'score'
INK = '#193c4e'
TEAL = '#097467'
COPPER = '#a74b23'
MINT = '#78dfbe'
PALE = '#c5dcd9'


def text(x, y, value, size=18, fill=INK, anchor='start', weight=400, serif=False):
    face = 'Georgia,serif' if serif else 'Arial,Helvetica,sans-serif'
    return (f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" '
            f'font-weight="{weight}" font-family="{face}">{escape(str(value))}</text>')


def rect(x,y,w,h,color,r=0):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{color}"/>'


def svg(w,h,content,caption):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
            f'viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img">'
            f'<title>{escape(caption)}</title>{content}</svg>')


def cover(game):
    a,b = game['white'], game['black']
    m = min(a['moves'],key=lambda r:r['score'])
    assert m['ply']==81 and m['san']=='d5' and m['hit']
    diagram = chess.svg.board(chess.Board(m['fen']), coordinates=False, size=310,
        arrows=[chess.pgn.Arrow(chess.D4,chess.D5,color='#b4511b')],
        colors={'square dark':'#80a495','square light':'#ecf0e5'},
        fill={chess.D4:'#f5cb8a',chess.D5:'#f5cb8a'})
    s = rect(0,0,960,484,'#133847',20)
    s += text(36,42,'OPEN CHESS DETECTIVE     /     GAME REVIEW  01',15,MINT,weight=700)
    s += text(922,42,'5 + 0     •     LICHESS',15,PALE,'end',700)
    s += '<g transform="translate(36 70)">'+str(diagram)+'</g>'
    s += text(390,105,'A quiet pawn push.',44,'#ffffff',serif=True)
    s += text(390,141,'41. d5 was Stockfish’s first choice. Maia gave it just 0.4%.',20,PALE)
    for x,side,v in [(390,'WHITE',a),(665,'BLACK',b)]:
        s += text(x,195,side,15,PALE,weight=700)
        s += text(x,253,v['score'],56,'#ffffff',serif=True)+text(x+72,251,'/ 100',20,PALE)
        s += rect(x,270,226,7,'#42616c',3)+rect(x,270,2.26*v['score'],7,MINT,3)
    s += text(390,327,'White’s clock',17,PALE,weight=700)
    s += text(390,357,'3.36 s played',20,'#ffffff')
    s += text(919,357,'1.11–9.55 s expected',18,PALE,'end')
    s += rect(390,373,530,7,'#42616c',3)+rect(439,373,373,7,MINT,3)+rect(536,367,5,19,'#ffc181',2)
    s += text(36,425,'WHITE  /  40 DECISIONS',14,PALE,weight=700)
    s += text(36,452,'Taller bars mean more unusual strength.',15,PALE)
    for j,row in enumerate(a['moves']):
        h=5+(100-row['score'])*.50
        s+=rect(390+j*13.3,454-h,9,h,'#ffbd78' if row==m else '#6cc9b0',2)
    return svg(960,484,s,'White scored 59 and Black 99. The selected pawn move was unusual, while its timing was ordinary.')


def chart():
    rows = list(csv.DictReader((SCORE/'checks.csv').open()))
    names=['Engine-like moves','Hard finds','Unusually slow','Snap decisions','Time variance','Perfect scrambles']
    s=rect(0,0,920,440,'#f0f5f2',18)
    s+=text(30,43,'How common was each finding?',31,serif=True)
    s+=text(30,75,'Share of all performances in each group with at least one finding',18,'#476371')
    s+=text(740,111,'Unassisted',16,TEAL,'end',700)+text(886,111,'Assisted',16,COPPER,'end',700)
    for i,name in enumerate(names):
        y=143+i*51
        s+=text(30,y+6,name,19,weight=600)
        for j,(col,x) in enumerate(((TEAL,740),(COPPER,886))):
            row=rows[2*i+j]
            rate=int(row['flagged'])/int(row['sides'])*100
            s+=rect(246,y-10+j*12,350,8,'#dce6e1',3)
            s+=rect(246,y-10+j*12,rate*3.5,8,col,3)
            s+=text(x,y+6,f'{rate:.1f}%',20,col,'end',700)
    return svg(920,440,s,'Incidence of the six checks in 603 unassisted and 407 assisted performances.')


def main():
    sample=json.loads(Path(sys.argv[1]).read_text())
    hero, plot = cover(sample), chart()
    (HERE/'example.svg').write_text(hero)
    (HERE/'checks.svg').write_text(plot)
    html=(HERE/'template.html').read_text()
    pages=(HERE/'pages.html').read_text().replace('@@CHECKS@@',plot)
    pieces={c:chess.svg.PIECES[c] for c in 'KQRBNPkqrbnp'}
    html=html.replace('@@PAGES@@',pages).replace('@@SCRIPT@@',(HERE/'viewer.js').read_text())
    html=html.replace('@@GAME@@',json.dumps(sample,separators=(',',':'))).replace('@@PIECES@@',json.dumps(pieces))
    (HERE/'review.html').write_text(html)


if __name__ == '__main__':
    main()
