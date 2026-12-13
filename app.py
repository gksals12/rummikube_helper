import ctypes as ct
from ctypes import wintypes as wt
import tkinter as tk
from tkinter import ttk, filedialog
from PIL import ImageGrab
import winsound
from pathlib import Path
from math import sqrt
from guide import Guide, adjusted, describe, repair, locate
from vision import bounds
from vision import turn, scan, readfile, cv, np
from solver import parse, solve, plan, key, Counter, flat, group_score

win=ct.windll.user32
win.SetProcessDPIAware()

def frame(with_rect=False):
    rects=[]
    @ct.WINFUNCTYPE(wt.BOOL,wt.HWND,wt.LPARAM)
    def find(hwnd,_):
        s=ct.create_unicode_buffer(512)
        win.GetWindowTextW(hwnd,s,512)
        if s.value.lower().startswith('rummikub') and win.IsWindowVisible(hwnd) and not win.IsIconic(hwnd):
            r=wt.RECT()
            win.GetWindowRect(hwnd,ct.byref(r))
            if r.right-r.left>350:rects.append((r.left,r.top,r.right,r.bottom,hwnd))
        return True
    win.EnumWindows(find,0)
    if not rects: raise ValueError('Rummikub 창을 열고 최소화를 해제하세요.')
    img=ImageGrab.grab(bbox=rects[0][:4],all_screens=True)
    pixels=cv.cvtColor(np.asarray(img),cv.COLOR_RGB2BGR)
    return (pixels,rects[0]) if with_rect else pixels

def desktop(allow_empty=False):
    return scan(frame(),allow_empty)

def join(ts):return ' '.join(ts)
BG='#171426'
PANEL='#231e38'
LINE='#514465'
INK='#f5ecdc'
MUTED='#c9bfd9'
GOLD='#efc584'
PURPLE='#ab9add'
ACTIVE='#463964'
TILE='#fff0ce'
PRESETS={'초급':(True,True,True),'중급':(True,True,False),
         '고수':(True,False,False),'초고수':(False,False,False)}

class RoundedButton(tk.Button):
    """A native focusable button with a rounded face drawn at its actual width."""
    def __init__(self,parent,text,command,width,fill,ink):
        self.fill=fill
        self.ink=ink
        self.hover=False
        self.focused=False
        self.photo=tk.PhotoImage(width=width,height=34,master=parent)
        super().__init__(parent,text=text,command=command,width=width,height=34,
                         image=self.photo,compound='center',font=('Malgun Gothic',10,'bold'),
                         relief='flat',overrelief='flat',bd=0,highlightthickness=0,padx=0,pady=0,
                         bg=parent['bg'],activebackground=parent['bg'],takefocus=True,cursor='hand2')
        self.bind('<Configure>',self.paint)
        for event,field,value in [('<Enter>','hover',True),('<Leave>','hover',False),
                                  ('<FocusIn>','focused',True),('<FocusOut>','focused',False)]:
            self.bind(event,lambda e,k=field,v=value:self.change(k,v))
        self.bind('<Return>',lambda e:self.invoke())
        self.paint()

    def change(self,field,value):
        setattr(self,field,value)
        self.paint()

    def colors(self,fill,ink):
        self.fill,self.ink=fill,ink
        self.paint()

    def paint(self,event=None):
        w=max(self.winfo_width(),int(self['width']))
        h=34
        fill=(TILE if self.ink==BG else '#635185') if self.hover else self.fill
        state=(w,fill,self.ink,self.focused)
        if getattr(self,'_painted',None)==state:return
        self._painted=state
        self.photo.configure(width=w,height=h)
        self.photo.put(self.master['bg'],to=(0,0,w,h))
        for y in range(h):
            offset=max(0,10-min(y+.5,h-y-.5))
            x=round(10-sqrt(100-offset*offset))
            if self.focused:
                self.photo.put(TILE,to=(x,y,w-x,y+1))
                if y<2 or y>=h-2:continue
                x+=2
            self.photo.put(fill,to=(x,y,w-x,y+1))
        self.config(fg=self.ink,activeforeground=self.ink)

class Helper:
    def __init__(self,root):
        self.root=root
        root.title('한 수 - 루미큐브 도우미')
        root.iconbitmap(default=str(Path(__file__).with_name('hansu.ico')))
        root.configure(bg=BG)
        root.tk.call('tk','scaling',1.4)
        root.geometry(f'500x{min(770,root.winfo_screenheight()-75)}+{max(0,root.winfo_screenwidth()-514)}+20')
        root.attributes('-topmost',True)
        root.option_add('*Font',('Malgun Gothic',10))
        root.columnconfigure(0,weight=1)
        for key,value in dict(opening=True,auto=True,live=True,sound=True,editing=False,
                              hide_capture=False,combos=True,sequence=True,arrows=True,quick=True).items():
            setattr(self,key,tk.BooleanVar(root,value=value))
        self.steps=[]
        self.results=[]
        self.done=0
        self.mine=self.pending=self.last=self.candidate=self.origin=None
        self.guide=Guide(root)
        self.image_mode=False
        self.guide_rect=None
        self.compact_height=None
        self.level_buttons={}
        self.feature_buttons={}
        self.features=(self.combos,self.sequence,self.arrows)
        small=('Malgun Gothic',9)
        bold=('Malgun Gothic',10,'bold')
        style=ttk.Style(root)
        style.theme_use('clam')
        style.configure('Vertical.TScrollbar',background=LINE,troughcolor=BG,
                        arrowcolor=MUTED,bordercolor=BG,lightcolor=LINE,darkcolor=LINE,
                        arrowsize=12)
        style.map('Vertical.TScrollbar',background=[('active',PURPLE)])
        def card(row,plain=False):
            panel=tk.Frame(root,bg=BG if plain else PANEL,highlightbackground=LINE,
                           highlightthickness=0 if plain else 1)
            panel.grid(row=row,column=0,sticky='nsew',padx=14,pady=4)
            return panel
        def line(parent,pad=3):
            f=tk.Frame(parent,bg=parent['bg'])
            f.pack(fill='x',padx=0 if parent['bg']==BG else 11,pady=pad)
            return f
        def label(f,text,fg=INK,font=bold,**kw):
            w=tk.Label(f,text=text,bg=f['bg'],fg=fg,anchor='w',font=font,**kw)
            w.pack(side='left')
            return w
        def button(f,text,cmd,primary=False):
            RoundedButton(f,text,cmd,100 if len(text)>5 else 90,GOLD if primary else ACTIVE,
                          BG if primary else INK).pack(side='right',padx=(6,0))
        self.icons=[]
        for on in (False,True):
            img=tk.PhotoImage(width=16,height=16)
            img.put(GOLD if on else '#877ca1',to=(0,0,16,16))
            img.put(GOLD if on else PANEL,to=(1,1,15,15))
            if on:
                for i in range(10):
                    y=7+i if i<4 else 14-i
                    img.put(BG,to=(i+3,y,i+5,y+2))
            self.icons.append(img)
        def toggle(f,text,var,cmd=None,feature=False):
            w=tk.Checkbutton(f,text='  '+text,variable=var,command=cmd,bg=f['bg'],fg=INK if feature else MUTED,
                             image=self.icons[0],selectimage=self.icons[1],indicatoron=False,compound='left',
                             font=bold if feature else small,selectcolor=f['bg'],activebackground=ACTIVE,
                             activeforeground=TILE,bd=0,highlightthickness=0,relief='flat',offrelief='flat',
                             takefocus=True,cursor='hand2',pady=3,padx=4)
            w.bind('<FocusIn>',lambda e:w.config(fg=GOLD))
            w.bind('<FocusOut>',lambda e:w.config(fg=INK if feature else MUTED))
            w.pack(side='left' if feature else 'right',expand=feature,padx=2)
            return w
        def listing(parent):
            f=line(parent,4)
            f.pack_configure(fill='both',expand=True)
            box=tk.Listbox(f,height=2,width=1,exportselection=False,relief='flat',bd=0,bg=BG,fg=INK,
                           highlightthickness=1,highlightbackground=BG,highlightcolor=GOLD,
                           selectbackground=ACTIVE,selectforeground=TILE,activestyle='none')
            bar=ttk.Scrollbar(f,command=box.yview)
            bar.pack(side='right',fill='y')
            box.configure(yscrollcommand=bar.set)
            box.pack(fill='both',expand=True)
            return box
        header=card(0,True)
        f=line(header,5)
        logo=tk.Canvas(f,width=65,height=36,bg=BG,highlightthickness=0)
        logo.pack(side='left',padx=(0,6))
        for i,n in enumerate((9,10,11)):
            x=1+21*i
            y=1 if i==1 else 5
            logo.create_rectangle(x,y+3,x+18,y+28,fill='#89744f',outline='')
            logo.create_rectangle(x,y,x+18,y+25,fill=GOLD if i==1 else TILE,outline='')
            logo.create_text(x+9,y+13,text=str(n),fill=BG,font=('Consolas',11,'bold'))
        label(f,'한 수',font=('Malgun Gothic',18,'bold'))
        button(f,'화면 읽기',self.capture,True)
        button(f,'이미지 열기',self.file)
        f=line(header,0)
        self.banner=label(f,'게임 연결 대기',GOLD)
        toggle(f,'알림음',self.sound)
        toggle(f,'자동 감지',self.live,self.reset)
        self.status=label(line(header,1),'게임 화면을 준비해 주세요',MUTED,small)
        controls=card(1)
        f=line(controls,6)
        self.level_label=label(f,'연습 난이도',PURPLE)
        for level in PRESETS:
            w=RoundedButton(f,level,lambda name=level:self.preset(name),66,ACTIVE,INK)
            w.pack(side='left',fill='x',expand=True,padx=(5,0))
            self.level_buttons[level]=w
        f=line(controls,1)
        for name,var in zip(('조합','이동 순서','화면 안내'),self.features):
            self.feature_buttons[name]=toggle(f,name,var,self.options,True)
        tk.Frame(controls,bg=LINE,height=1).pack(fill='x',padx=12,pady=4)
        f=line(controls,3)
        toggle(f,'캡처에서 숨김',self.hide_capture,self.visibility)
        toggle(f,'인식값 수정',self.editing,self.expand)
        toggle(f,'첫 등록 30점',self.opening,self.calculate)
        self.editor=card(2)
        def editor(rows):
            widget=tk.Text(line(self.editor,2),width=1,height=rows,wrap='word',relief='flat',padx=6,pady=3,
                           bg=BG,fg=INK,insertbackground=GOLD,selectbackground=ACTIVE,selectforeground=TILE)
            widget.pack(fill='x')
            widget.bind('<KeyRelease>',self.edited)
            return widget
        label(line(self.editor),'내 패  ·  빨 파 검 주  /  조커 J',MUTED,small)
        self.hand=editor(2)
        f=line(self.editor,1)
        label(f,'보드  ·  한 줄에 한 묶음',MUTED,small)
        button(f,'다시 계산',self.calculate)
        self.board=editor(3)
        self.combo_panel=card(3)
        f=line(self.combo_panel,4)
        toggle(f,'짧은 순',self.quick,self.calculate)
        self.title=label(f,'가능한 조합',TILE)
        self.tiles=tk.Text(line(self.combo_panel,2),height=2,width=1,wrap='word',relief='flat',
                           bg=PANEL,fg=PURPLE,font=('Malgun Gothic',11,'bold'),spacing1=2,spacing3=3)
        self.tiles.pack(fill='x')
        for c,col in zip('빨파검주★',['#ab2034','#234baf','#272139','#a84b00','#723f87']):
            self.tiles.tag_configure(c,foreground=col,background=TILE)
        self.choices=listing(self.combo_panel)
        self.choices.bind('<<ListboxSelect>>',self.select)
        self.step_panel=card(4)
        f=line(self.step_panel,4)
        self.count=label(f,'이동 순서',TILE)
        toggle(f,'자동 체크',self.auto)
        self.next_line=label(line(self.step_panel,1),'추천 대기 중',GOLD,wraplength=414,justify='left')
        self.tasks=listing(self.step_panel)
        self.tasks.bind('<ButtonRelease-1>',self.manual)
        self.note=label(line(self.step_panel,3),'단계를 클릭하면 직접 체크하거나 취소할 수 있어요.',MUTED,small)
        self.quiet=card(5,True)
        self.quiet_text=tk.Label(self.quiet,bg=BG,fg=PURPLE,font=bold,justify='center')
        self.quiet_text.pack(expand=True,pady=10)
        self.options()
        root.update_idletasks()
        root.after(250,self.watch)

    def preset(self,name):
        for var,value in zip(self.features,PRESETS[name]):var.set(value)
        self.options()

    def options(self):
        config=tuple(var.get() for var in self.features)
        for name,button in self.level_buttons.items():
            selected=config==PRESETS[name]
            button.colors(GOLD if selected else ACTIVE,BG if selected else INK)
        self.level_label.config(text='연습 난이도' if config in PRESETS.values() else '직접 설정')
        for row,panel,visible in [(3,self.combo_panel,config[0]),(4,self.step_panel,config[1]),
                                  (5,self.quiet,not any(config[:2]))]:
            self.root.rowconfigure(row,weight=int(visible))
            if visible:panel.grid()
            else:panel.grid_remove()
        self.quiet_text.config(text='게임 화면에만 안내를 표시합니다.' if config[2] else '도움 없이 연습 중입니다.')
        self.expand()
        compact=not any(config[:2])
        if self.root.state()=='normal':
            if compact and self.compact_height is None:
                self.compact_height=self.root.winfo_height()
                self.root.geometry(f'{max(455,self.root.winfo_width())}x{550 if self.editing.get() else 330}')
            elif not compact and self.compact_height is not None:
                self.root.geometry(f'{max(455,self.root.winfo_width())}x{self.compact_height}')
                self.compact_height=None
        if self.results:self.render_choices()
        if any(config) and not self.results and self.hand.get('1.0','end').strip():
            self.calculate()
        self.refresh_guide()

    def expand(self):
        if self.editing.get():self.editor.grid()
        else:self.editor.grid_remove()
        height=275+int(self.combos.get())*145+int(self.sequence.get())*145+int(self.editing.get())*210
        self.root.minsize(455,min(height,self.root.winfo_screenheight()-75))

    def visibility(self):
        hwnd=win.GetAncestor(self.root.winfo_id(),2)
        mode=17 if self.hide_capture.get() else 0
        if not win.SetWindowDisplayAffinity(hwnd,mode):
            self.hide_capture.set(not self.hide_capture.get())
            self.note.config(text='Windows에서 캡처 설정을 바꾸지 못했습니다.')
        else:
            self.note.config(text='도우미를 캡처에서 숨깁니다.' if mode else '게임과 도우미 창이 겹치지 않게 놓아 주세요.')

    def edited(self,event):
        self.live.set(False)
        self.reset()
        self.clear()
        self.status.config(text='수정 후 다시 계산을 누르세요.')

    def file(self):
        path=filedialog.askopenfilename(filetypes=[('게임 화면','*.png *.jpg *.jpeg *.bmp')])
        if path:
            self.auto.set(False)
            self.live.set(False)
            self.reset()
            self.capture(path)
    def capture(self,path=None):
        self.image_mode=bool(path)
        self.origin=None
        try:
            h,b=scan(readfile(path)) if path else desktop()
        except Exception as e:
            self.clear()
            self.status.config(text=str(e)[:48])
            return
        self.load(h,b)

    def load(self,h,b):
        self.last=(Counter(h),key(b))
        for w,s in [(self.hand,join(h)),(self.board,'\n'.join(map(join,b)))]:
            w.delete('1.0','end')
            w.insert('1.0',s)
        self.status.config(text=f'내 패 {len(h)}장   •   보드 {len(b)}묶음   │   인식 결과를 확인하세요')
        self.calculate()
    def clear(self):
        self.note.config(text='단계를 클릭하면 직접 체크하거나 취소할 수 있어요.')
        self.steps=[]
        self.results=[]
        self.choices.delete(0,'end')
        self.tiles.config(state='normal')
        self.tiles.delete('1.0','end')
        self.note.config(text='단계 클릭으로 직접 수정할 수 있어요.')
        self.title.config(text='가능한 조합')
        self.mark(0)
    def calculate(self):
        self.clear()
        try:
            for widget,kind in [(self.hand,'손패'),(self.board,'보드')]:
                widget.tag_configure('unknown',background='#ffe095',foreground='#802300')
                widget.tag_remove('unknown','1.0','end')
                pos=widget.search('?', '1.0',stopindex='end')
                if pos:
                    widget.tag_add('unknown',pos,pos+'+1c')
                    widget.see(pos)
                    number=len(widget.get(pos+' linestart',pos).split())+1
                    where='손패' if kind=='손패' else f'보드 {pos.split(".")[0]}번 묶음'
                    raise ValueError(f'{where} {number}번째 패 인식 실패 · ?를 수정하세요')
            self.h=parse(self.hand.get('1.0','end'))
            self.b=[parse(s) for s in self.board.get('1.0','end').splitlines() if s.strip()]
            if not self.h:raise ValueError('손패를 입력하세요.')
            credit=played=0
            if self.origin:
                initial,old=self.origin
                played=sum(initial.values())-len(self.h)
                if self.opening.get() and played>0:
                    added=Counter(key(self.b))-Counter(old)
                    credit=sum(group_score(g) for g in added.elements())
            if not any(var.get() for var in self.features):
                if self.origin is None:self.origin=(Counter(self.h),key(self.b))
                return
            self.results,partial=solve(self.h,self.b,self.opening.get(),seconds=.55 if self.quick.get() else 2,credit=credit)
            self.costs={id(groups):len(plan(self.b,groups)) for _,groups,_ in self.results}
            if self.quick.get():
                self.results.sort(key=lambda r:(self.costs[id(r[1])],-sum(r[0].values()),r[2]))
            if self.origin is None:self.origin=(Counter(self.h),key(self.b))
        except ValueError as e:
            self.editing.set(True)
            self.expand()
            self.title.config(text=str(e)[:44])
            self.status.config(text=str(e)[:44])
            return
        n=len(self.results)
        self.title.config(text=(f'발견한 조합 {n}개  ·  탐색 제한 도달' if partial else f'가능한 조합 {n}개' if n else '낼 수 있는 패가 없어요  ·  한 장 뽑기'))
        self.render_choices()
        if not n:self.next_line.config(text='탐색 시간 초과' if partial else '이번 턴은 한 장 뽑기')
        if played>0:
            summary=f'{played}장 배치 완료'
            if self.opening.get():summary+=f' · 첫 등록 {credit}/30점'
            self.title.config(text=summary+(' · 다음 조합 '+str(n)+'개'+(' 이상' if partial else '') if n else ''))
            if not n and not partial:
                msg='추가로 낼 패가 없어요 · 턴을 마치세요'
                if self.opening.get() and credit<30:
                    msg='30점 미달 · 배치를 다시 조정하세요'
                self.next_line.config(text=msg)
        if n:
            self.choices.selection_set(0)
            self.select()
    def render_choices(self):
        selected=self.choices.curselection()
        self.choices.delete(0,'end')
        for i,(used,groups,changed) in enumerate(self.results):
            cost=f'이동 {self.costs[id(groups)]}회 · ' if self.sequence.get() else ''
            change=f'보드 {changed}묶음 변경' if changed else '새 묶음'
            self.choices.insert('end',f' {i+1}   {cost}{sum(used.values())}장   {change}    '+join(used.elements()))
        if selected:
            self.choices.selection_set(selected[0])
            self.choices.see(selected[0])

    def select(self,event=None):
        if not self.choices.curselection():return
        used,groups,_=self.results[self.choices.curselection()[0]]
        self.rest=Counter(self.h)-used
        self.steps=plan(self.b,groups)
        self.tiles.config(state='normal')
        self.tiles.delete('1.0','end')
        old=Counter(key(self.b))
        for g in groups:
            k=tuple(sorted(g))
            if old[k]:
                old[k]-=1
                continue
            self.tiles.insert('end','  ')
            for t in g:
                self.tiles.insert('end',' '+t+' ',t[0])
                self.tiles.insert('end',' ')
            self.tiles.insert('end','  ')
        self.tiles.config(state='disabled')
        self.mark(0)
        self.refresh_guide()
    def mark(self,n):
        self.next_line.config(fg=GOLD,text=('다음  ·  '+self.steps[n][0] if n<len(self.steps) else '모든 이동 완료' if self.steps else '추천 대기 중'))
        self.done=n
        if n>=len(self.steps):self.guide.hide()
        self.tasks.delete(0,'end')
        for i,(text,_) in enumerate(self.steps):
            self.tasks.insert('end',(' ☑  ' if i<n else ' ☐  ')+text)
            self.tasks.itemconfigure(i,fg=MUTED if i<n else TILE if i==n else INK,bg=ACTIVE if i==n else BG)
        self.count.config(text=f'이동 순서   {n} / {len(self.steps)}')
        if self.steps:
            self.tasks.selection_clear(0,'end')
            self.tasks.see(min(n,len(self.steps)-1))
            if n==len(self.steps):self.note.config(text='배치 완료  ·  게임에서 확인 후 턴을 마치세요.')
            else:self.note.config(text='단계 클릭으로 직접 수정  ·  묶음 사이는 한 칸 띄우세요.')
    def manual(self,event):
        if self.steps and self.tasks.bbox(self.tasks.nearest(event.y)) and event.y<sum(self.tasks.bbox(self.tasks.nearest(event.y))[1::2]):
            i=self.tasks.nearest(event.y)
            self.auto.set(False)
            self.mark(i if i<self.done else i+1)
            self.refresh_guide()
    def reset(self):
        if self.live.get():self.image_mode=False
        self.mine=self.pending=self.last=self.candidate=None
        self.origin=None
        self.banner.config(text='게임 연결 대기' if self.live.get() else '자동 감지 끔',bg=BG,fg=INK)

    def track(self,h,b):
        if not (self.auto.get() and (self.sequence.get() or self.arrows.get())):return
        for i in range(len(self.steps)-1,self.done-1,-1):
            left,expected=self.steps[i][1]
            if key(b)==expected and Counter(h)==self.rest+left:
                self.mark(i+1)
                break

    def observe(self,img,layout=None):
        active=turn(img)
        if active is not None:
            if active!=self.pending:
                self.pending=active
                return
            if active!=self.mine:
                notify=self.mine is False and active
                self.mine=active
                self.last=self.candidate=None
                self.origin=None
                self.clear()
                if not active:
                    self.status.config(text='내 차례가 되면 자동으로 분석합니다.')
                    self.next_line.config(text='상대가 플레이 중입니다')
                else:self.status.config(text="내 패와 보드를 확인하고 있습니다.")
                if notify and self.sound.get():
                    try:winsound.MessageBeep(winsound.MB_ICONASTERISK)
                    except RuntimeError:self.root.bell()
        else:
            self.pending=None
        if self.mine is None:
            self.banner.config(text='턴 확인 중',fg=INK,bg=BG)
            return
        self.banner.config(text='  내 차례입니다  ' if self.mine else '상대 턴 · 대기 중',
                           bg=GOLD if self.mine else BG,fg=BG if self.mine else INK)
        if not self.mine:
            self.status.config(text="내 차례가 되면 자동으로 분석합니다.")
            return
        h,b=scan(img,True,layout)
        self.observed=(h,b)
        state=(Counter(h),key(b))
        if self.last is not None:
            self.status.config(text=f"내 패 {len(h)}장   •   보드 {len(b)}묶음   │   인식 결과를 확인하세요")
        self.track(h,b)
        if state==self.last:
            self.candidate=None
            if self.auto.get() and self.done and self.steps:self.mark(0)
            return
        if self.origin:
            initial,old=self.origin
            # Ignore unstable frames, split runs and tiles in flight.
            if (Counter(h)+flat(b)!=initial+flat(old)
                    or any(len(g)<3 for g in b)
                    or (self.opening.get() and not Counter(old)<=Counter(key(b)))):
                self.candidate=None
                return
        if state!=self.candidate:
            self.candidate=state
            return
        if self.origin and not all(group_score(g) for g in b):return
        if not h:
            if self.origin:
                self.last=state
                self.clear()
                self.next_line.config(text='손패 배치 완료 · 게임에서 확인하세요')
            return
        self.load(h,b)

    def step_label(self):
        return f'{self.done+1}/{len(self.steps)}'

    def guiding(self):
        return self.arrows.get() and not self.image_mode and self.done<len(self.steps)

    def refresh_guide(self):
        if not self.guiding():
            self.guide.hide()
        elif self.guide_rect:
            self.show_instruction(self.guide_rect)

    def show_instruction(self,rect,reason=''):
        title,detail=describe(self.steps.moves[self.done])
        self.next_line.config(text=title,fg=GOLD)
        self.note.config(text=reason or detail)
        self.guide.notice(rect,self.step_label(),title,reason or detail)

    def draw_move(self,img,rect,layout):
        if not self.guiding():
            self.guide.hide()
            return
        if not self.observed:
            self.show_instruction(rect,'위치를 다시 확인 중입니다.')
            return
        h,b=self.observed
        expected=self.last if self.last is not None else (Counter(self.h),key(self.b))
        if self.done:
            left,groups=self.steps[self.done-1][1]
            expected=(self.rest+left,groups)
        move=self.steps.moves[self.done]
        _,_,w,height=bounds(img)
        matches=(Counter(h),key(b))==expected
        if not matches:
            message,fix=repair(h,b,expected,move) if self.auto.get() else ("",None)
            if fix:
                move=fix
            elif message.startswith(('손패','먼저')):
                self.show_instruction(rect,message)
                return
            elif not locate(layout,b,adjusted(move,layout,b,w,height),w,height):
                self.show_instruction(rect,'타일 위치 확인 중 · 위 단계에 맞춰 직접 체크할 수 있어요.')
                return
        move=adjusted(move,layout,b,w,height)
        t,source,target,left,space=move
        if (matches and len(target)==1 and space>=3 and t!=target[0] and
            len({v[1:] for v in (t,*target) if v!='★'})==1 and
            not locate(layout,b,move,w,height)):
            # A lone anchor is boxed in. Start the final row in space for all tiles.
            start=(t,source,(),False,space)
            if locate(layout,b,start,w,height):
                n=self.done
                remaining,after=self.steps[n][1]
                staged=list(after)
                staged.remove(tuple(sorted((t,*target))))
                staged.extend([(t,),target])
                self.steps[n]=(f'새 줄 시작 · {t} 오른쪽 {space-1}칸 확보',(remaining,key(staged)))
                self.steps.moves[n]=start
                self.steps.insert(n+1,(f'보드 {target[0]} → {t} 옆에 붙이기',(remaining,after)))
                self.steps.moves.insert(n+1,(target[0],target,(t,),False,space))
                self.mark(n)
                move=start
        title,detail=describe(move)
        self.next_line.config(text=title,fg=GOLD)
        self.note.config(text=detail)
        if not self.guide.show(img,rect,layout,b,move,self.step_label()):
            self.guide.notice(rect,self.step_label(),title,'정확한 위치 확인 중 · '+detail)

    def watch(self):
        rect=None
        try:
            if self.live.get() or self.guiding():
                img,rect=frame(True)
                self.guide_rect=rect
                layout=[]
                self.observed=None
                if self.live.get():
                    self.observe(img,layout)
                else:
                    self.observed=scan(img,True,layout)
                    self.track(*self.observed)
                self.draw_move(img,rect,layout)
            else:
                self.guide.hide()
                if self.sequence.get() and not self.image_mode and self.auto.get() and self.done<len(self.steps):
                    self.track(*desktop(True))
        except Exception as e:
            if rect and self.guiding() and win.GetForegroundWindow() in (rect[4],win.GetAncestor(self.root.winfo_id(),2)):
                self.show_instruction(rect,'화면을 다시 읽고 있습니다.')
            else:
                self.guide_rect=None
                self.guide.hide()
            self.pending=self.candidate=None
            self.banner.config(text='화면 확인 대기',fg=INK,bg=BG)
            self.status.config(text=str(e)[:46])
        finally:self.root.after(200 if self.guiding() else 500,self.watch)

if __name__=='__main__':
    ct.windll.shell32.SetCurrentProcessExplicitAppUserModelID('GooroomStudio.Hansu')
    root=tk.Tk()
    helper=Helper(root)
    import sys
    if '--self-test' in sys.argv:
        root.withdraw()
        from pathlib import Path
        with np.load(Path(__file__).with_name('digits.npz')) as data:
            assert len(data.files)==13
        helper.load(parse('검9 검10 검11'),[])
        assert len(helper.steps)==3
        root.destroy()
        sys.exit(0)
    root.mainloop()



