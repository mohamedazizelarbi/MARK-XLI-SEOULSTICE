from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import simpleSplit
from pathlib import Path
from sys import argv

# Run from the project root with ReportLab installed. Optional first argument is the font directory.
fonts=Path(argv[1]) if len(argv)>1 else Path('C:/Windows/Fonts')

for key,font in [('body','georgia'),('sans','calibri'),('bold','calibrib')]:
    fm.registerFont(TTFont(key,str(fonts/(font+'.ttf'))))
c=Canvas('output/pdf/Seoulstice.pdf',pagesize=(595,842),invariant=1)
pages=Path('output/pdf/Seoulstice.md').read_text(encoding='utf8').split('\n---\n')
c.setTitle(pages[0].splitlines()[0][2:])
c.setAuthor('Mohamed Aziz El Arbi')
ink='#152F40'
teal='#006D65'
grey='#476174'
gold='#A04B20'
def txt(x,y,s,font='sans',size=10,color=ink,right=False):
    c.setFillColor(HexColor(color))
    c.setFont(font,size)
    (c.drawRightString if right else c.drawString)(x,y,s)
def rect(x,y,w,h,col):
    c.setFillColor(HexColor(col))
    c.rect(x,y,w,h,stroke=0,fill=1)
def draw_table(y,table,pg):
    n=len(table[0])
    widths=[max(fm.stringWidth(row[j],'bold',10) for row in table)+8 for j in range(n)]
    extra=(491-sum(widths))/n
    assert extra>=0
    widths=[w+extra for w in widths]
    for i,row in enumerate(table):
        x=52
        for j,v in enumerate(row):
            w=widths[j]
            bg=ink if i==0 else '#EDF4F4' if i%2 else '#F8FAFB'
            colour='#FFFFFF' if i==0 else ink
            if pg==3 and j:
                if not i and j>=7:bg=teal
                if i:
                    bg,colour=('#D8EFEA',teal) if v.startswith('+') else ('#F9E9DE',gold)
            rect(x,y-6,w,19,bg)
            if pg==3 and j==7:rect(x,y-6,1,19,teal)
            txt(x+w-5 if j else x+5,y,v,'bold' if not i or not j else 'sans',10,colour,j>0)
            x+=w
        y-=19
    return y-11


for pg,content in enumerate(pages,1):
    txt(52,799,'SEOULSTICE     /     SOLAR FORECASTING','bold',10,teal)
    txt(543,799,'WORKING PAPER     •     24 DEC 2026','bold',9,grey,True)
    rect(52,787,491,1,teal)
    rect(52,47,491,.6,grey)
    txt(52,30,'Mohamed Aziz El Arbi     /     ESEN                                  Tunisia and South Korea     /     2023–2024 evaluation','sans',9,grey)
    txt(543,30,f'{pg}   /   {len(pages)}','bold',10,teal,True)
    y=757
    for p in content.strip().split('\n\n'):
        p=p.strip()
        if not p:continue
        if p.startswith('|'):
            y=draw_table(y,[[v.strip() for v in row.strip('|').split('|')] for row in p.splitlines() if not row.replace(' ','').startswith('|---')],pg)
            continue
        f,size,h,color,pad,after='body',11.1,16.2,ink,0,10
        if pg in (1,2,3):size,h,after=11.2,16.5,11
        if pg in (4,6,7):size,h,after=10.6,15,9
        if pg==5:size,h,after=10.3,14,7
        if p.startswith('# '):
            f,size,h,p,after='body',25 if pg==1 else 23,29,p[2:],6
        elif p.startswith('## '):
            f,size,h,color,p,after='bold',15,20,teal,p[3:],2
            y-=3
        elif p.startswith('> '):
            f,size,h,color,p,pad='bold',11,14,teal,p[2:],11
            y-=4
        elif p.startswith('Mohamed'):f,size,h,color,after='bold',12,17,grey,16
        elif p.startswith(('Table','Figure')):f,size,h,color='sans',10,12,grey
        elif p.startswith('['):f,size,h,color,after='sans',9.8,11.5,grey,5
        lines=simpleSplit(p,f,size,491-pad)
        assert all(fm.stringWidth(line,f,size)<=491-pad+1 for line in lines),p
        if pad:rect(52,y-len(lines)*h+8,2,len(lines)*h,teal)
        if 'https://' in p:
            url='https://'+p.split('https://')[1]
            c.linkURL(url,(52,y-len(lines)*h+6,543,y+9),relative=0)
        for ln in lines:
            txt(52+pad,y,ln,f,size,color);y-=h
        y-=after
    print(pg,round(y,2))
    assert y>53, 'Page overflow'
    c.showPage()
c.save()
