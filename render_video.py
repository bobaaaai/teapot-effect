"""Rebuild from the archived study without the simulation library. See video/README.md."""
from pathlib import Path
import math,sys,subprocess,os,csv,json,functools,contextlib,wave
import numpy as np
import skia as sk
from verify import read,check_counts,check_frames,report,D,shape,finalists,selected,pairs
from shapes import boundary
from video.plates import build,work
from statistics import median

FPS=30
W,H=1920,1080
times=[0,6.2,12,18,26.6,31.5,33]
starts=[round(t*FPS) for t in times]
profiles={p['profile']:p for p in read('profiles')}
rows=read('runs')
ref,gen=finalists(rows)
cfg=json.loads((D/'setup.json').read_text())
test=[r for r in rows if r['condition'].startswith('V')]
lookup={(r['profile'],r['condition']):r for r in rows}
gate={r['condition']:r for r in read('gate')}
def fraction(r):
    a=check_counts(r)[40:].sum(axis=0)
    return a[1]/a.sum()
def event(r):return fraction(r)>cfg['threshold']
stats={p:[r for r in test if r['profile']==p] for p in [ref,gen]}
n=len(stats[ref])
ev={p:sum(map(event,rr)) for p,rr in stats.items()}
win,tie,lose=[sum(int(np.sign(d))==v for d,c in pairs(rows)) for v in [1,0,-1]]
slow='S02'
_,clean,versus=selected(rows)
assert clean=='V062' and versus=='V098' and gen=='G46' and ref=='R5'
slowest=min(cfg['speeds_m_s'])
hits=sum(all(event(r) for r in rows if r['profile']==p and r['condition'][0]=='S' and float(r['speed_m_s'])==slowest) for p in profiles)
A='gate_0.5_0.14';B='gate_0.5_0.8'
refs=[k for k in profiles if k.startswith('R')]
candidates=['R1','G14','G11','G30',gen]
class Replay:
    def __init__(self,key):
        self.key=key
        self.row=gate[key] if key in gate else lookup[tuple(key.split('_'))]
        self.pid=self.row['profile']
        check_frames(key,self.row,profiles[self.pid])
        with np.load(D/'replays'/(key+'.npz')) as z:
            self.__dict__.update(dict(z))
        self.f=fraction(self.row)
        self.total=np.r_[[0],self.counts[:,1].cumsum()]
    def frame(self,j):
        return self.particles[self.offsets[j]:self.offsets[j+1],:2]
@functools.cache
def sim(k):return Replay(k)
def rec(pid,c=slow):return sim(pid+'_'+c)
def speed(r):return f'{float(r.speed):.3f}'.rstrip('0')+('0' if float(r.speed)==.8 else '')+' m/s'
def degrees(r):return f'{round(float(r.tilt),2):g}°'
def percent(v):return f'{v*100:.1f}%'

# Layout is in pixels. All numerical labels are computed separately from design constants.
BG=0xff0a1521; CARD=0xff101f30; RULE=0xff31495d; INK=0xfff2f7fc; SUB=0xffa3bbcd
CYAN=0xff50eadf; RED=0xffff7657; WHITE=0xffffffff; SOFT=0xff7f9cb4
GRID=0x203f6077; DARK=0xff081421; frost=0xffd0e0ec
def mix(a,b,u):return a+(b-a)*u
def clamp(t):return max(0,min(1,t))
def ease(t):
    x=clamp(t)
    return x*x*(3-2*x)
def pop(t):return 1-(1-clamp(t))**4
def fade(col,a):return (col&0xffffff)|(round(255*clamp(a))<<24)
def paint(col,sw=0):
    p=sk.Paint(Color=int(col),AntiAlias=True)
    if sw:p.setStyle(sk.Paint.kStroke_Style);p.setStrokeWidth(sw)
    return p
rect=sk.Rect.MakeXYWH
def box(x,y,w,h,col,r=0,sw=0):
    C.drawRoundRect(rect(x,y,w,h),r,r,paint(col,sw))
def line(x,y,u,v,col=RULE,sw=1.5):C.drawLine(x,y,u,v,paint(col,sw))
def dot(x,y,r,col,sw=0):C.drawCircle(x,y,r,paint(col,sw))
def clip(x,y,w,h,r=0):
    C.clipRRect(sk.RRect.MakeRectXY(rect(x,y,w,h),r,r),doAntiAlias=True)
def grad(x,y,w,h,c1,c2,r=0,diag=False):
    p=paint(c1)
    p.setShader(sk.GradientShader.MakeLinear([(x,y),(x+w*diag,y+h)],[c1,c2]))
    C.drawRoundRect(rect(x,y,w,h),r,r,p)
@functools.cache
def font(sz,k):
    folder=Path(os.environ.get('VIDEO_FONTS','C:/Windows/Fonts'))
    face=sk.Typeface.MakeFromFile(str(folder/({'b':'segoeuib','s':'seguisb','r':'segoeui','m':'consola','M':'consolab','star':'seguisym'}[k]+'.ttf')))
    if face is None:raise FileNotFoundError(k)
    f=sk.Font(face,sz)
    f.setSubpixel(True);f.setEdging(sk.Font.Edging.kAntiAlias)
    return f
def txt(s,x,y,sz=28,col=INK,k='s',align='l'):
    s=str(s); f=font(sz,k)
    C.drawString(s,x-f.measureText(s)*{'l':0,'r':1,'c':.5}[align],y,f,paint(col))
def mono(s,x,y,sz=24,col=SUB,align='l'):txt(s,x,y,sz,col,'M',align)
def tag(s,x,y,col=SUB,size=20):
    w=font(size,'M').measureText(s)+26
    box(x,y,w,size+16,0xed0b1927,7)
    box(x,y,w,size+16,fade(col,.33),7,1.3)
    mono(s,x+13,y+size+5,size,col)
    return w
def path(pts):
    p=sk.Path()
    p.moveTo(*pts[0])
    for xy in pts[1:]:p.lineTo(*xy)
    return p
def grid(x,y,w,h,gap):
    for i in np.arange(x+gap/2,x+w,gap):line(i,y,i,y+h,GRID,1)
    for i in np.arange(y+gap/2,y+h,gap):line(x,i,x+w,i,GRID,1)
def panel(x,y,w,h,accent=RULE,gr=0):
    grad(x,y,w,h,0xff142739,CARD,18,True)
    if gr:grid(x,y,w,h,gr)
    box(x,y,w,h,accent,18,1.7)
@contextlib.contextmanager
def motion(x,y,t=1,dy=25):
    C.save()
    if t<1:
        C.saveLayerAlpha(None,round(255*t))
        C.translate(x,y+dy*(1-t));C.scale(.972+.028*t,.972+.028*t);C.translate(-x,-y)
    yield
    if t<1:C.restore()
    C.restore()
@functools.cache
def png(name):return sk.Image.open(str(work/(name+'.png')))
sample=sk.SamplingOptions(sk.FilterMode.kLinear)
def img(im,x,y,w,h):C.drawImageRect(im,rect(x,y,w,h),sample)
def mark(x,y):
    # Three nested streamlines.
    for i in range(3):
        q=sk.Path();q.moveTo(x,y+i*10);q.lineTo(x+14,y+i*10)
        q.cubicTo(x+29,y+i*10,x+26,y+16+i*10,x+42,y+16+i*10)
        p=paint(CYAN,4.2);p.setStrokeCap(sk.Paint.kRound_Cap);C.drawPath(q,p)
@functools.cache
def backdrop():
    global C
    store=C
    base=sk.Surface(W,H)
    C=base.getCanvas()
    grad(0,0,W,H,0xff0d1c2a,0xff07111c,0,True)
    C=store
    return base.makeImageSnapshot()
def header(ch,a,hint,caption,progress):
    C.drawImage(backdrop(),0,0)
    mark(61,35)
    txt('The Teapot Effect',123,68,43,WHITE,'b')
    line(519,29,519,82,RULE,2)
    questions=['Why does tea run down the spout?','Which spout dribbles least?','What if we change only the lip?',f'Now try {n} unseen pours.','One last pour.']
    labels=['BASELINE','SIX SPOUTS','REDESIGN','VALIDATION','REPLAY']
    with motion(580,52,1,12):
        txt(questions[ch],549,68,39,frost,'s')
        mono(f'0{ch+1} / '+labels[ch],1860,49,29,CYAN,'r')
        txt('GPT-6.3 Astra',1860,83,24,SUB,'s','r')
    line(60,106,1860,106,RULE)
    box(60,105,1800*progress,2,CYAN)
    box(1622,124,238,47,0xff132737,24)
    box(1622,124,238,47,RULE,24,1.4)
    txt('✻',1642,157,31,CYAN,'star')
    txt('@bobaaa_ai',1683,156,26,INK,'s')
    mono(hint,63,157,26,SUB)
    if caption:txt(caption,960,1023,49,WHITE,'s','c')
def ms(r,j):return f'{int(r.ms[j])} ms'
def fieldlabel(r,j,x,y,sz=24):
    dot(x+6,y-8,5.6,CYAN)
    mono('2D SIM',x+23,y,sz,INK)
    mono(ms(r,j),x+36+font(sz,'M').measureText('2D SIM'),y,sz,SUB)
@functools.cache
def points(s):
    x,y=boundary(s)
    return np.c_[x,y][::16]
def section(s,ox,oy,z,highlight=0xffadc3d2,ghost=False):
    pts=points(s)
    top=path(pts)
    C.save()
    C.translate(ox,oy);C.scale(z,z)
    if not ghost:
        slab=sk.Path(top);slab.lineTo(-28,15.6);slab.close()
        C.save();C.clipPath(slab,doAntiAlias=True)
        grad(-29,0,38,16,0xff70889e,0xff273f55,0,True)
        for k in range(-48,16):
            line(k*1.1,0,k*1.1-15,15,0x2633455d,1.5/z)
        C.drawPath(top,paint(0x447fa7bf,18/z))
        C.restore()
    C.drawPath(top,paint(highlight,(2 if ghost else 3.2)/z))
    C.restore()
@functools.cache
def sphere():
    u=sk.Surface(64,64); c=u.getCanvas();c.clear(0)
    p=paint(INK);p.setShader(sk.GradientShader.MakeRadial((25,19),41,[0xffd9fbff,0xff61caff,0xff1a95f7,0xff0564ce,0xff7edaff],[0,.21,.56,.82,1]))
    c.drawCircle(32,32,31,p);c.drawCircle(22,18,6,paint(0xbcffffff))
    return u.makeImageSnapshot()
def water(r,j,ox,oy,z,cut=-30,inflate=1):
    a=r.frame(j)
    a=a[a[:,0]>=cut]
    size=float(r.spacing)*z*inflate*1.03
    im=sphere()
    for x,y in a*z+[ox,oy]:img(im,x-size/2,y-size/2,size,size)
def meter(r,x,y,size,final=True):
    col=RED if event(r.row) else CYAN
    txt(percent(r.f) if final else '—',x,y,size,col if final else SUB,'M','r')
def timebar(r,j,x,y,w):
    box(x,y,w,4,0xff2b455b,2)
    box(x,y,max(1,w*j/(len(r.ms)-1)),4,CYAN,2)
def cross(r,j,x,y,w,h,z,ox,oy,measure=True,small=False):
    C.save();clip(x,y,w,h,14)
    origin=x+ox,y+oy
    section(tuple(r.parameters),*origin,z)
    if measure:
        v=origin[1]+cfg['plane_mm']*z
        for a in range(int(x+10),int(x+w-16),17):line(a,v,a+9,v,0x90b9cede,1.6)
        if not small:tag(f"{cfg['plane_mm']} mm",x+22,v-48,INK,21)
    water(r,j,*origin,z)
    C.restore()
def plate(r,j,x,y,w,h,zoom):
    C.save();clip(x,y,w,h,18)
    p=paint(INK);p.setShader(sk.GradientShader.MakeRadial((x+.42*w,y+.5*h),.7*w,[0xff344f65,0xff102131]))
    C.drawRect(rect(x,y,w,h),p)
    wi=max(w,h/.8)*zoom
    xx=x+(w-wi)*.5;yy=y+(h-wi*.8)*.5
    img(png(r.pid),xx,yy,wi,.8*wi)
    z=wi/90
    C.translate(xx+wi*.5+14*z,yy+.4*wi+(9 if r.pid=="R1" else 5)*z*.98456)
    C.scale(1,.98456)
    if r.pid==gen:
        # Front rim of the cup occludes the lower portion of the recorded jet.
        C.clipRect(rect(-18*z,-19*z,44*z,32.91*z))
    C.rotate(float(r.tilt))
    water(r,j,0,0,z,float(points(tuple(r.parameters))[437,0])+(.12 if r.pid=='R1' else -1.3),1.22)
    C.restore()
    box(x,y,w,h,RULE,18,1.5)
    tag('ILLUSTRATION',x+25,y+22,INK,22)
    tag('2D SIM  '+ms(r,j),x+w-257,y+22,CYAN,22)


def clock(t,duration,start=0):return round(start+(80-start)*clamp(t/duration))
def baseline(t):
    r=sim(A);j=clock(t,5.93)
    plate(r,j,60,190,847,750,1+.043*ease(t/6.2))
    x=928;y=190;w=932;h=750
    panel(x,y,w,h,gr=46)
    cross(r,j,x,y,w,h,33,432,307)
    fieldlabel(r,j,x+30,y+54,26)
    txt('Classic teapot',x+30,y+111,41,INK,'b')
    mono('LIVE DRIBBLE',x+w-30,y+49,24,SUB,'r')
    assert not r.counts[:j,0].sum()
    meter(r,x+w-26,y+115,63,r.total[j]>0)
    # Live first-passage count, distinct from the final run fraction.
    if r.total[j]:
        mono(f'{int(r.total[j])} attached',x+w-30,y+162,27,RED,'r')
    with motion(1650,771,pop((t-1.42)/.51)):
        q=sim(B)
        X=1436;Y=597
        panel(X,Y,399,317,0xff55748c,30)
        cross(q,j,X,Y,399,317,11,121,161,False)
        fieldlabel(q,j,X+17,Y+35,20)
        mono('FAST',X+376,Y+35,21,CYAN,'r')
        mono(speed(q),X+17,Y+78,23,INK)
        meter(q,X+378,Y+79,34,j>=40)
    timebar(r,j,x+24,y+h-12,w-48)
def six(t):
    j=clock(t-.38,5.15)
    for i,pid in enumerate(refs):
        x=60+(i%3)*607; y=190+(i//3)*384
        r=rec(pid)
        w,h=586,366
        with motion(x+w/2,y+h/2,pop((t-i*.068)/.45)):
            panel(x,y,w,h,gr=39)
            cross(r,j,x,y,w,h,13.6,244,179,True,True)
            txt(profiles[pid]['name'],x+21,y+46,32,INK,'b')
            fieldlabel(r,j,x+22,y+82,21)
            meter(r,x+w-17,y+57,44,j>=23)
            mono('DRIBBLE',x+w-22,y+84,19,SUB,'r')
            img(png('icon'+str(i+1)),x+388,y+129,171,145)
            tag('ILLUSTRATION',x+392,y+276,INK,18)
            timebar(r,j,x+17,y+h-12,w-34)
def common(r,j,x,y,title,kicker,accent=False,loop=False):
    w=888;h=750
    panel(x,y,w,h,CYAN if accent else RULE,48)
    if r.key.endswith(slow):z=31;ox=439
    else:z=28;ox=316
    cross(r,j,x,y,w,h,z,ox,317)
    mono(kicker,x+29,y+50,24,CYAN if accent else SUB)
    txt(title,x+28,y+110,45,WHITE,'b')
    fieldlabel(r,j,x+31,y+157)
    mono('RUN DRIBBLE',x+w-28,y+49,24,SUB,'r')
    meter(r,x+w-25,y+116,64,True)
    if not loop:timebar(r,j,x+25,y+h-13,w-50)
def redesign(t):
    x=60;y=190;w=888;h=750
    panel(x,y,w,h,gr=38)
    tick=clamp((t-.05)/4.5)*(len(candidates)-1)
    i=min(3,int(tick))
    b=ease((tick-i-.5)*2)
    cur=candidates[i+(b>=.5)]
    s1=shape(profiles[candidates[i]]);s2=shape(profiles[candidates[i+1]])
    morph=tuple(mix(u,v,b) for u,v in zip(s1,s2))
    u,v=x+501,y+336
    C.save();clip(x,y,w,h,18)
    section(morph,u,v,38,CYAN)
    if tick>.7:section(shape(profiles['R1']),u,v,38,0xff91a6b7,True)
    C.restore()
    mono('LIP GEOMETRY',x+30,y+52,24,SUB)
    txt(profiles[cur]['name'],x+30,y+119,55,CYAN,'b')
    mono('EDGE RADIUS',x+w-32,y+52,24,SUB,'r')
    rr=shape(profiles[cur])[0]
    txt(f'{rr:g} mm',x+w-30,y+119,54,WHITE,'M','r')
    pos=u+morph[2]*38
    hei=v+morph[0]*(1-math.cos(math.radians(morph[1])))*38
    dot(pos,hei,7,CYAN);dot(pos,hei,15,fade(CYAN,.62),2)
    line(pos,hei-15,pos,y+237,CYAN,1.8)
    line(u,y+214,u,y+270,SUB,1.6)
    line(u,y+237,pos,y+237,CYAN,2)
    line(pos,y+225,pos,y+249,CYAN,2)
    box(x+26,y+554,w-52,166,0xf00d1d2b,12)
    mono('OVERHANG',x+53,y+598,24,SUB)
    txt(f'{shape(profiles[cur])[2]:g} mm',x+51,y+671,52,INK,'M')
    for a,k in enumerate(candidates):
        X=x+426+a*90
        mono(k,X,y+609,24,CYAN if k==cur else SUB,'c')
        line(X-34,y+649,X+34,y+649,CYAN if k==cur else RULE,6)
    with motion(1400,540,pop(t/.5)):
        common(rec(gen),clock(t,5.8),972,190,gen,'BEST IN SCREENING',True)
@functools.cache
def loop_start():
    # Compare both visible point sets in physical coordinates. No interpolation
    # or ping-pong playback. Thirty consecutive source frames, three holds each.
    from scipy.spatial import cKDTree
    def loss(i):
        d=0
        for pid in (ref,gen):
            r=rec(pid)
            x,y=[r.frame(j) for j in (i,i+29)]
            x=x[x[:,0]>=-439/31]
            y=y[y[:,0]>=-439/31]
            for a,b in [(x,y),(y,x)]:d+=float(np.mean(cKDTree(a).query(b)[0]**2))
        return d
    return min(range(40,52),key=loss)
def comparison(t,loop=False):
    j=loop_start()+round(t*FPS)//3 if loop else clock(t-.12,3.27)
    for i,p in enumerate([ref,gen]):
        r=rec(p,slow if loop else versus)
        with motion(500+i*912,535,1 if loop else pop((t-.11*i)/.43)):
            common(r,j,60+i*912,190,profiles[p]['name'],
                   ('TOP REFERENCE   /   '+ref if not i else 'BEST IN SCREENING'),bool(i),loop)
def scatter(t):
    for i,p in enumerate([ref,gen]):
        x=60+912*i;y=190
        with motion(x+444,y+324,pop((t-.105*i)/.43)):
            panel(x,y,888,623,CYAN if i else RULE)
            txt(profiles[p]['name'],x+28,y+68,42,INK,'b')
            mono('TOP REFERENCE' if not i else 'BEST IN SCREENING',x+30,y+113,24,CYAN if i else SUB)
            txt(str(ev[p]),x+681,y+89,82,RED,'M','r')
            txt('/ '+str(n),x+698,y+88,45,INK,'M')
            mono('DRIBBLE EVENTS',x+846,y+126,22,SUB,'r')
            l=x+111; top=y+183; h=322;w=705
            ux=cfg['speeds_m_s']; ty=cfg['tilt_deg']
            def xy(a,b):
                return l+w*(a-ux[0])/(ux[-1]-ux[0]),top+h*(1-(b-ty[0])/(ty[-1]-ty[0]))
            for k in ty:
                _,Y=xy(ux[0],k)
                line(l,Y,l+w,Y,RULE,1.5)
                mono(f'{k}°',l-23,Y+8,26,frost,'r')
            for k in ux:
                X,_=xy(k,ty[0]);line(X,top,X,top+h,RULE,1.5)
                mono(f'{k:.2f}',X,top+h+40,26,frost,'c')
            mono('TILT',l-25,top-29,20,SUB,'r')
            mono('INFLOW SPEED  /  m/s',l+w/2,y+595,25,SUB,'c')
            for r in stats[p]:
                a=float(r['speed_m_s']); b=float(r['tilt_deg'])
                X,Y=xy(a,b)
                q=pop((t-.31-(a-ux[0])*1.5)/.29)
                if q>0:
                    dot(X,Y,9*q,DARK);dot(X,Y,7.15*q,RED if event(r) else CYAN)
    with motion(960,866,pop((t-.63)/.4)):
        panel(60,835,1800,105)
        dot(98,886,10,RED);txt(f'Over {cfg["threshold"]*100:g}%',120,897,30)
        dot(299,886,10,CYAN);txt(f'{cfg["threshold"]*100:g}% or less',322,897,30)
        line(520,857,520,918,RULE,2)
        txt(gen+' vs '+ref,563,898,32,INK,'b')
        for k,(v,word,col) in enumerate([(win,'wins',CYAN),(tie,'ties',INK),(lose,'losses',RED)]):
            X=834+k*263
            mono(v,X,903,49,col)
            txt(word,X+79,898,31,frost)
def last(t):
    r=rec(gen,clean);j=clock(t,4.7)
    plate(r,j,60,190,950,750,1+.075*ease(t/5))
    with motion(1440,565,pop((t-.09)/.4)):
        panel(1030,190,830,750,CYAN,43)
        cross(r,j,1030,190,830,750,26.8,235,338)
        mono('FASTER POUR',1060,242,24,CYAN)
        txt(gen,1058,308,55,WHITE,'b')
        fieldlabel(r,j,1060,358)
        mono('RUN DRIBBLE',1830,242,24,SUB,'r')
        meter(r,1834,310,68,True)
        timebar(r,j,1055,926,778)
def finalcard():
    panel(60,190,1800,750,gr=60)
    mono('SLOWEST POUR    /    '+speed(sim(A)),960,335,33,SUB,'c')
    txt(f'{hits} / {len(profiles)}',960,582,216,RED,'M','c')
    txt('spouts dribbled at every tilt.',960,706,73,INK,'b','c')
    txt('2D simulation · fixed contact angle · no physical tests',960,870,32,SUB,'s','c')
def frame(f,loop=False):
    global C
    surf=sk.Surface(W,H)
    C=surf.getCanvas()
    if loop:
        header(2,1,'SLOW POUR    /    '+speed(sim(A))+'    /    '+degrees(sim(A)),
            'Both lips dribble at the slowest speed.',1)
        comparison(f/FPS,True)
    else:
        chap=max(i for i,s in enumerate(starts[:-1]) if f>=s)
        t=(f-starts[chap])/FPS
        left=(starts[chap+1]-f)/FPS
        r=sim(A) if chap<3 else rec(gen,versus if chap==3 else clean)
        hint=speed(r)+'    /    '+degrees(r)
        hints=['SLOW POUR    /    '+hint,'REFERENCE LIPS    /    '+hint,
            'SAME SLOW POUR    /    '+hint,
            ('LARGEST GAP FAVORING '+gen+'    /    '+hint if t<3.6 else 'PAIRED RESULTS    /    '+str(n)+' NEW CONDITIONS    /    BOTH MEDIANS  '+percent(median(map(fraction,stats[gen])))),
            'FASTER POUR    /    '+hint,'STUDY RESULT']
        caps=['Pour slowly and the water follows the spout.',
            'Same pour. Same water. Six different spouts.',
            'The lip extends farther. Water still clings.',
            'Same 120 pours. Different lips.',
            'Both lips poured cleanly at this speed.','']
        header(min(4,chap),1 if chap in [0,5] else pop(t/.32),hints[chap],caps[chap],f/(starts[-1]-1))
        with motion(960,580,1 if chap==5 else ease(left/.22),-20):
            if chap==0:baseline(t)
            if chap==1:six(t)
            if chap==2:redesign(t)
            if chap==3:
                if t<3.6:
                    with motion(960,565,ease((3.6-t)/.22),-30):comparison(t)
                else:scatter(t-3.6)
            if chap==4:last(t)
            if chap==5:finalcard()
    return surf.makeImageSnapshot()
def stills(fs):
    for f in fs:frame(f).save(str(work/f'f{f}.png'),sk.kPNG)


def audio():
    sr=48000
    dur=times[-1]
    track=np.zeros((sr*dur,2),np.float64)
    rng=np.random.default_rng(128)
    def note(at,key,length,level,kind=0,pan=0):
        off=round(sr*at);buf=track[off:off+round(sr*length)]
        t=np.arange(len(buf))/sr
        f=440*2**((key-69)/12)
        a=2*math.pi*f*t
        if kind==0: # felt mallet
            s=np.sin(a+.39*np.exp(-4*t)*np.sin(2*a))+.15*np.sin(a*2.002)+.085*np.sin(3.012*a)
            s*=np.exp(-2.2*t)*(1-np.exp(-150*t))
        elif kind==1:
            s=np.sin(a)+.5*np.sin(a*1.003)+.21*np.sin(a*2.003)
            s*=np.minimum(1,t/.85)*np.exp(-t*.38)
        elif kind==2:
            s=(np.sin(a*1.02)+.52*np.sin(1.48*a)+.08*rng.normal(size=len(t)))*np.exp(-t*48)*(1-np.exp(-t*1800))
        else:
            s=np.sin(a+12*(1-np.exp(-t*26)))*np.exp(-t*6.6)*(1-np.exp(-160*t))
        s*=level*np.minimum(1,(length-t)/min(.46,length/3))
        buf+=s[:,None]*np.sqrt([1-pan,1+pan])
    chords=[[38,50,57,61,64,69],[33,49,56,59,64,68],[35,47,54,57,62,66],
            [30,45,52,57,61,66],[31,47,54,57,62,69],[33,45,52,59,61,64],
            [38,50,57,61,64,69],[31,47,54,57,62,69],[35,47,54,57,62,66],
            [33,45,52,59,61,64],[38,50,57,61,64,69]]
    for i,c in enumerate(chords):
        for k,m in enumerate(c[:5]):
            note(i*3+.053*k,m,5,.075 if not k else .025,1,(-1)**k*.32)
        for k,v in enumerate([[4,3,2,5],[2,5,4,3],[3,4,5,2]][i%3]):
            at=i*3+[.05,.8,1.18,2.27][k]
            if at<31:note(at,c[v]+(12 if k==1 else 0),2.6,.083 if k==0 else .049,0,(-1)**k*.27)
    for t in (times[1],times[2],times[3],21.6,times[4],times[5]):
        note(t+.028,37,.9,.131,3)
    for t in (.86,1.63,6.27,6.43,6.61,12.95,14.07,15.2,16.3,18.16,21.85,22.64,26.67,31.54):
        note(t,83,.19,.076,2,.19);note(t+.034,90,.105,.04,2,-.18)
    note(times[5],81,1.5,.085)
    for delay,gain in ((.17,.094),(.31,.08),(.44,.07),(.61,.049)):
        m=round(sr*delay);track[m:]+=track[:-m,::-1]*gain
    t=np.arange(len(track))/sr
    track*=np.clip(np.minimum(t/.75,(dur-t)/1.5),0,1)[:,None]
    track*=.69/np.max(np.abs(track))
    with wave.open(str(work/'score.wav'),'w') as f:
        f.setparams((2,2,sr,0,'NONE','NONE'))
        f.writeframes((track*32767).astype('<i2').tobytes())

def _worker(mem):
    global shared
    from multiprocessing.shared_memory import SharedMemory
    shared=SharedMemory(name=mem)
def _picture(args):
    i,slot=args
    start=slot*W*H*4
    shared.buf[start:start+W*H*4]=frame(i).tobytes()
    return slot
def write_main(pipe):
    from multiprocessing import get_context
    from multiprocessing.shared_memory import SharedMemory
    workers=max(1,int(os.environ.get("RENDER_WORKERS",5)))
    if workers==1:
        for i in range(starts[-1]):
            pipe.write(frame(i).tobytes())
        return
    slots=workers*3
    stride=W*H*4
    mem=SharedMemory(create=True,size=slots*stride)
    try:
        with get_context("spawn").Pool(workers,_worker,(mem.name,)) as pool:
            jobs=[pool.apply_async(_picture,((i,i),)) for i in range(slots)]
            for i in range(starts[-1]):
                slot=jobs[i%slots].get()
                pipe.write(mem.buf[slot*stride:(slot+1)*stride])
                if i+slots<starts[-1]:
                    jobs[slot]=pool.apply_async(_picture,((i+slots,slot),))
                if i%90==0:print("main",i,flush=True)
    finally:
        mem.close()
        mem.unlink()
def encode(loop):
    name='loop.mp4' if loop else 'teapot-effect.mp4'
    cmd=['ffmpeg','-hide_banner','-v','error','-y','-f','rawvideo','-pix_fmt','bgra','-s','1920x1080','-r',str(FPS),'-i','pipe:0']
    if not loop:cmd+=['-i',str(work/'score.wav'),'-c:a','aac','-b:a','192k']
    cmd+=['-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
          '-c:v','libx264','-preset','fast','-crf','16','-profile:v','high','-colorspace','bt709',
          '-color_trc','bt709','-color_primaries','bt709','-movflags','+faststart',str(work/name)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as pipe:
        if not loop:write_main(pipe.stdin)
        for i in range(3*FPS if loop else 0):
            if not loop or i%3==0:im=frame(i,loop)
            pipe.stdin.write(im.tobytes())
            if i%90==0:print(name,i,flush=True)
        pipe.stdin.close()
        if pipe.wait():raise RuntimeError(name)
    (work/name).replace(name)
def number_sheet():
    out=['# Числа в ролике','',
         'Запустить `python verify.py`, затем `python render_video.py numbers`. Код монтажа использует verify.read, check_counts, check_frames, finalists, selected и pairs. Кадры и счётчики проверяются до экспорта. Доля считается из окна исследования и округляется до одной десятой процента только при выводе. Прочерк означает отсутствие показания.','',
         '## Прогоны и условия','',
         'Каждая строка указывает имя NPZ в data/replays. Время берётся из ms, координаты — из particles через offsets. Параметры кадра speed и tilt проверены по speed_m_s и tilt_deg. Точность отображения скорости до трёх десятичных знаков, угла до двух. Доля получена из attached_bins и free_bins в data/gate.csv для gate и data/runs.csv для прочих строк.','',
         '| Файл | Скорость | Наклон | Доля |','|---|---:|---:|---:|']
    for r in [sim(A),sim(B)]+[rec(k) for k in refs+[gen]]+[rec(k,c) for c in (versus,clean) for k in (ref,gen)]:
        out.append(f'| {r.key}.npz | {speed(r)} | {degrees(r)} | {percent(r.f)} |')
    out+=['','## Часы и живой счётчик','',
        'Все возможные метки времени перечислены ниже. В главе BASELINE красный счётчик показывает накопленное количество частиц у стенки от начала прогона. Это сумма counts[:j,1] из медленного gate. Доля LIVE DRIBBLE равна этой сумме, делённой на сумму выходов обоих видов за те же интервалы. Все зарегистрированные выходы в этом прогоне пристенные. До первого выхода показан прочерк. Остальные проценты описывают итог прогона.','',
        '| ms | Частицы | LIVE DRIBBLE |','|---:|---:|---:|']
    r=sim(A)
    for j,time in enumerate(r.ms):
        tot=r.counts[:j].sum()
        out.append(f'| {time} | {r.total[j]} | '+(percent(r.total[j]/tot) if tot else '—')+' |')
    i=loop_start()
    out+=['',f'В loop.mp4 оба поля S02 показаны с {int(r.ms[i])} до {int(r.ms[i+29])} мс включительно. Начало найдено по минимуму двустороннего среднего квадрата расстояний до ближайших видимых частиц на концах фрагмента. Каждый сохранённый кадр повторён трижды. На стыке часы возвращаются к началу.']
    out+=['','## Геометрия','',
        'data/profiles.csv, ключ profile, имена из name. Модель меняет контур без воды. Подпись переключается между исходными проектами, промежуточный контур не получает новых чисел.','',
        '| ID | radius_mm | projection_mm |','|---|---:|---:|']
    for k in candidates:
        s=shape(profiles[k])
        out.append(f'| {k} | {s[0]:g} | {s[2]:g} |')
    out+=['','## Графики и заключение','',
        f"- Сечение {cfg['plane_mm']} мм, граница события строго выше {100*cfg['threshold']:g}% из data/setup.json. Оси подписаны значениями speeds_m_s {cfg['speeds_m_s']} и tilt_deg {cfg['tilt_deg']}. Точки — все строки V из data/runs.csv, без смещения. Цвет по event.",
        f'- Для иллюстрации взят {versus} по максимуму разницы в пользу {gen}. Финальный повтор — {clean}, нижняя медиана разницы. Это более быстрая подача. Оба условия выбраны функцией selected.',
        f'- {n} новых пар. '+', '.join(f'{k} — число событий {ev[k]}, медиана {percent(median(map(fraction,stats[k])))}' for k in [ref,gen])+'.',
        f'- По pairs со стороны {gen} меньше в {win}, равенство в {tie}, больше в {lose}.',
        f'- Заголовок из claims.md. При минимальной скорости {slowest} м/с у {hits} из {len(profiles)} профилей событие на каждом наклоне. Фильтр S, минимум speed_m_s, группировка по profile.',
        '- Номера глав 01–05, обозначение 2D SIM, текст GPT-6.3 Astra и подпись аккаунта заданы в сценарии и не являются измерениями. SIX SPOUTS соответствует шести эталонам в profiles.csv.']
    Path('video_numbers.md').write_text('\n'.join(out)+'\n',encoding='utf8')
def main():
    mode=sys.argv[1] if len(sys.argv)>1 else 'all'
    with (work/'verification.txt').open('w',encoding='utf8') as f,contextlib.redirect_stdout(f):report()
    number_sheet()
    if mode=='numbers':return
    names=['R1',gen]+[f'icon{i+1}' for i in range(len(refs))]
    if mode=='rebuild' or any(not (work/(k+'.png')).exists() for k in names):build(names)
    if mode=='stills':stills([40,90,116,302,510,612,724,880,976]);return
    if mode!='loop':
        audio()
        encode(False)
        subprocess.run(['ffmpeg','-loglevel','error','-y','-ss','4.7','-i','teapot-effect.mp4','-frames:v','1','-q:v','1','preview.jpg'],check=True)
    encode(True)
if __name__=='__main__':main()


