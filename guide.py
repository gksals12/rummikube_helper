"""Compute one drag and display it in a click-through Windows overlay."""
import ctypes as ct
import tkinter as tk
from statistics import median
from collections import Counter
from vision import bounds

win=ct.windll.user32

def name(t):
    return '조커' if t=='★' else {'빨':'빨강','주':'주황','파':'파랑','검':'검정'}[t[0]]+' '+t[1:]

def describe(move):
    tile,source,target,left,space=move
    who=('손패 ' if not source else '보드 ')+name(tile)
    if not target:
        if space==1:return f'임시 분리  ·  {who}만 따로 두세요', '다른 패와 붙이지 말고 양옆을 한 칸 이상 비우세요.'
        return f'새 묶음  ·  {who}부터 놓으세요', f'기존 묶음과 한 칸 띄우고 오른쪽 {space-1}칸은 비우세요.'
    anchor=name(target[0 if left else -1])
    side='왼쪽' if left else '오른쪽'
    return f'붙이기  ·  {who} → {anchor} 바로 {side}', '중간을 띄우지 말고 같은 줄에 붙이세요.'

def adjusted(move,layout,board,w,h):
    t,source,target,left,space=move
    if not target:return move
    actual=next((g for g in board if sorted(g)==sorted(target)),target)
    if len({v[1:] for v in (*actual,t) if v!='★'})==1:
        for split in (False,True):
            for side in (left,not left):
                trial=(t,source,actual,side,space)
                if locate(layout,board,trial,w,h,allow_split=split):return trial
    if actual!=target and len({v[1:] for v in (*target,t) if v!='★'})==1:
        return (t,source,actual,left,space)
    return move

def repair(hand,board,expected,move):
    # One unplanned hand tile on the board, or a staged tile touching a group.
    old_hand,old_groups=expected
    extra=old_hand-Counter(hand)
    if sum(extra.values())==1 and not Counter(hand)-old_hand:
        tile=next(iter(extra))
        if Counter(t for g in board for t in g)==Counter(t for g in old_groups for t in g)+extra:
            old=Counter(old_groups)
            for group in board:
                k=tuple(sorted(group))
                if tile in group and not old[k] and group[-1]==tile and len(group)>1:
                    return f'손패로 복귀 · {name(group[-2])} 오른쪽의 {name(tile)}을 빼세요',None
            return f'먼저 손패로  ·  {name(tile)} 한 장을 돌려놓으세요',None
    t,source,target,left,space=move
    if old_hand==Counter(hand) and source==(t,) and target:
        for i,g in enumerate(board):
            if len(g)<2 or t not in (g[0],g[-1]):continue
            rest=g[1:] if g[0]==t else g[:-1]
            fixed=board[:i]+board[i+1:]+[rest,(t,)]
            if tuple(sorted(tuple(sorted(q)) for q in fixed))==old_groups:
                return '',(t,g,target,left,space)
    return '배치가 달라졌어요 · 이동을 잠시 멈추세요',None

def locate(layout,board,move,w,h,allow_split=True):
    tile,source,target,left,space=move
    rows=[[p for p in layout if p[0]==i] for i in range(len(board))]
    def find(g):
        return next((i for i,b in enumerate(board) if b==g),None)
    si=find(source) if source else -1
    if si is None:return
    start=next((p for p in layout if p[:2]==(si,tile)),None)
    if start is None:return
    placed=[p for p in layout if p[0]>=0]
    pitch=median(p[4] for p in placed or layout)*1.10
    def center(p):
        return (round(p[2]+p[4]*.5),round(p[3]+p[4]*.76))
    distances=[b[2]-a[2] for row in rows for a,b in zip(row,row[1:])]
    if distances:pitch=median(distances)
    def free(x,y,ignore=None):
        if not (.155*w<x<.866*w and .065*h<y<.73*h-pitch*.65):return False
        for p in placed:
            if p[0]==ignore:continue
            px,py=center(p)
            # Allow minor detection jitter on both edges of a face.
            span=(pitch+p[4]*1.10)/2
            if abs(py-y)<span*1.32 and abs(px-x)<span*(.86 if ignore is not None else 1.54):
                return False
        return True
    if target:
        ti=find(target)
        if ti is None or not rows[ti]:return
        row=rows[ti]
        anchor=row[0 if left else -1]
        x,y=center(anchor)
        sign=-1 if left else 1
        # Use the target row's measured spacing, independent of rack scaling.
        local=[center(v)[0]-center(u)[0] for u,v in zip(row,row[1:])]
        face=median(p[4] for p in row)*1.10
        if local:pitch=median(local)
        if not .8*face<=pitch<=1.2*face:pitch=face
        # A single irregular gap is best targeted at its actual midpoint.
        offsets=[sign*(center(p)[0]-x) for p in placed if p[0]!=ti
                 and abs(center(p)[1]-y)<pitch*.62 and sign*(center(p)[0]-x)>0]
        gap=min(offsets,default=float('inf'))
        if 1.72*pitch<=gap<=2.24*pitch:
            x+=sign*gap/2
        else:
            x+=sign*pitch
        if not free(x,y,ti):return
        if len({v[1:] for v in (*target,tile) if v!='★'})==1 and len(target)==1:
            # A set can grow on both sides of a lone tile.
            room=0
            for direction in ((sign,-sign) if allow_split else (sign,)):
                for k in range(2 if direction==sign else 1,space):
                    if not free(center(anchor)[0]+direction*pitch*k,y,ti):break
                    room+=1
            if room<space-2:return
    else:
        # Align empty slots to the existing board grid, leaving a gap between groups.
        ax,ay=center(placed[0]) if placed else (w*.5,h*.46)
        options=[]
        for j in range(-10,11):
            y=ay+j*pitch*1.535
            for i in range(-20,21):
                x=ax+i*pitch
                if all(free(x+k*pitch,y) for k in range(space)):
                    options.append((abs(x+(space-1)*pitch/2-w*.5)+abs(y-h*.51),x,y))
        if not options:return
        _,x,y=min(options)
    return center(start),(round(x),round(y)),round(start[4]*1.09),round(pitch)

class Guide:
    def __init__(self,root):
        self.root=root
        self.top=tk.Toplevel(root)
        self.top.withdraw()
        self.top.overrideredirect(True)
        self.top.attributes('-topmost',True,'-transparentcolor','#010203')
        self.canvas=tk.Canvas(self.top,bg='#010203',highlightthickness=0)
        self.canvas.pack(fill='both',expand=True)
        self.last=None

    def hide(self):
        if self.last is not None:
            self.top.withdraw()
            self.last=None

    def banner(self,w,step,title,detail):
        c=self.canvas
        width=min(w-12,540)
        x=w//2
        c.create_rectangle(x-width//2,3,x+width//2,55,fill='#0a2439',outline='#56e8bf',width=2)
        c.create_text(x,18,text=f'{step}   {title}',fill='#fff3bf',font=('Malgun Gothic',11,'bold'))
        c.create_text(x,41,text=detail,fill='#c4ffee',font=('Malgun Gothic',9))

    def notice(self,rect,step,title,detail):
        x,y,right,bottom=rect[:4]
        w=right-x
        state=(x,y,w,60,step,title,detail)
        if self.last==state:return True
        self.canvas.delete('all')
        self.banner(w,step,title,detail)
        return self.present(x,y+36,w,60,state)

    def show(self,img,rect,layout,board,move,step=''):

        x,y,w,h=bounds(img)
        result=locate(layout,board,move,w,h)
        if not result:return False
        a,b,d,e=result
        x,y=x+rect[0],y+rect[1]
        state=(x,y,w,h,result,move,step)
        if self.last==state:return True
        c=self.canvas
        c.delete('all')
        tile,source,target,left,space=move
        action=('왼쪽에 붙이기' if left else '오른쪽에 붙이기') if target else ('새 줄 시작' if space>1 else '따로 놓기')
        if not target and space>1:
            for j in range(1,space):
                xx=b[0]+e*j
                c.create_rectangle(xx-e*.45,b[1]-e*.65,xx+e*.45,b[1]+e*.65,outline='#90e8de',width=2,dash=(5,6))
        for color,width in [('#082039',7),('#53ffbd',3)]:
            dx,dy=b[0]-a[0],b[1]-a[1]
            scale=min(.42,.45*min(d,e)/max(1,(dx*dx+dy*dy)**.5))
            c.create_line(a[0]+dx*scale,a[1]+dy*scale,*b,fill=color,width=width,arrow='last',arrowshape=(16,18,8))
        for (cx,cy),size,color,label in [(a,d,'#ffdb38','① '+name(tile)+' 집기'),(b,e,'#53ffbd','② '+action)]:
            box=(cx-size*.47,cy-size*.67,cx+size*.47,cy+size*.67)
            for stroke,width in [('#082039',8),(color,4)]:
                c.create_rectangle(*box,outline=stroke,width=width)
            ly=max(15,cy-size*.67)
            c.create_rectangle(cx-60,ly-13,cx+60,ly+13,fill=color,outline='#082039')
            c.create_text(cx,ly,text=label,fill='#082039',font=('Malgun Gothic',10,'bold'))
        self.banner(w,step,*describe(move))
        return self.present(x,y,w,h,state)

    def present(self,x,y,w,h,state):
        self.top.geometry(f'{w}x{h}+{max(x,0)}+{max(y,0)}')
        self.top.update_idletasks()
        hwnd=win.GetAncestor(self.top.winfo_id(),2)
        # Layered, transparent to mouse input, no focus and no taskbar button.
        flags=0x80000|0x20|0x08000000|0x80
        win.SetWindowLongW(hwnd,-20,win.GetWindowLongW(hwnd,-20)|flags)
        if win.GetWindowLongW(hwnd,-20)&flags!=flags:
            self.top.withdraw()
            self.last=None
            return False
        self.top.deiconify()
        win.SetWindowPos(hwnd,-1,x,y,w,h,0x10)
        if not win.SetWindowDisplayAffinity(hwnd,17) and h>60:
            self.top.withdraw()
            self.last=None
            return False
        self.last=state
        return True
