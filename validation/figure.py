# SPDX-License-Identifier: AGPL-3.0-only
"""Draw the two-site comparison directly from the aggregate table."""
import csv
from pathlib import Path

from study.illustrate import text, svg, rect, INK, TEAL, COPPER
from .sample import CONTROLS, BANDS

HERE = Path(__file__).parent


def figure():
    with (HERE/'rates.csv').open() as f:
        cells = {(r['source'], r['tc'], r['band']):r for r in csv.DictReader(f)}
    art = rect(0,0,1040,626,'#f0f5f2',20)
    art += text(32,43,'OPEN CHESS DETECTIVE     /     EXTERNAL VALIDATION',15,TEAL,weight=700)
    art += text(1004,43,'JUNE 2026     •     SCORE V2',15,INK,'end',700)
    art += text(30,94,'How often did a game reach review?',40,serif=True)
    art += text(32,127,'Each cell shows scores of 0–4 divided by all scored players in that group.',20)
    for j, (key,title) in enumerate([('lichess','Lichess'),('chesscom','Chess.com')]):
        left = 32+j*502
        overall = cells[key,'all','all']
        art += rect(left,154,474,84,'#133847',12)
        art += text(left+18,190,title,29,'#ffffff',serif=True)
        art += text(left+18,217,'Median score '+f"{float(overall['median']):g}",17,'#c1dad8')
        art += text(left+454,190,f"{100*float(overall['rate']):.2f}%",29,'#86e1c1','end',700)
        art += text(left+454,217,overall['low']+' of '+overall['scored'],17,'#ffffff','end')
        for n, tc in enumerate(CONTROLS):
            base, inc = tc.split('+')
            y = 285+n*52
            art += text(left+6,y+30,f'{int(base)//60}+{inc}',20,INK,weight=700)
            for i, band in enumerate(BANDS):
                x = left+75+134*i
                if not n:
                    art += text(x+63,268,band.replace('-','–'),16,INK,'middle',700)
                r = cells.get((key,tc,band))
                hot = r and float(r['rate'])>=.01
                art += rect(x,y,127,45,'#f8ddc7' if hot else '#d9ebe4',7)
                label = r['low']+' / '+r['scored'] if r else '—'
                art += text(x+63,y+30,label,20,COPPER if hot else TEAL,'middle',700)
    art += rect(32,562,14,14,'#edb080',3)
    art += text(57,575,'At least 1% observed. In a group of 80, just one low score is 1.25%.',18,INK,weight=600)
    art += text(32,604,'Ratings are local to each site. Public records do not establish whether a player used assistance.',17,INK)
    return svg(1040,626,art,'Public-game review rates by clock and rating. Orange marks observed rates of 1% or higher.')


if __name__ == '__main__':
    (HERE/'review-rates.svg').write_text(figure())
