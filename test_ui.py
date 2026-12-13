import unittest
from unittest.mock import patch
import app
from solver import parse
class ScreenTest(unittest.TestCase):
    def test_tracking(self):
        r=app.tk.Tk()
        r.withdraw()
        try:
            ui=app.Helper(r); ui.live.set(False); ui.arrows.set(False)
            with patch('app.desktop',return_value=(parse('검9 검10 검11 주8'),[])):
                ui.capture()
            self.assertEqual(len(ui.steps),3)
            for i in (1,2,3):
                group=parse('검9 검10 검11')
                with patch('app.desktop',return_value=(group[i:]+('주8',),[group[:i]])):
                    ui.watch()
                self.assertEqual(ui.done,i)
        finally:r.destroy()

    def test_turn_alert(self):
        root=app.tk.Tk()
        root.withdraw()
        try:
            ui=app.Helper(root)
            with patch('app.turn',side_effect=[False,False,True,True,True,True,False,False,True,True]), patch('app.scan',return_value=(parse('검9 검10 검11 주8'),[])), patch('app.winsound.MessageBeep') as beep:
                for _ in range(2):ui.observe(None)
                self.assertFalse(ui.mine)
                beep.assert_not_called()
                for _ in range(4):ui.observe(None)
                self.assertTrue(ui.mine)
                self.assertEqual(len(ui.steps),3)
                beep.assert_called_once()
                ui.sound.set(False)
                for _ in range(4):ui.observe(None)
                beep.assert_called_once()
        finally:root.destroy()
    def test_unknown_location(self):
        root=app.tk.Tk()
        root.withdraw()
        try:
            ui=app.Helper(root)
            ui.load(parse('검1 검2')+('?',),[])
            self.assertIn('손패 3번째',ui.title.cget('text'))
            ui.load(parse('검1'),[('검2','?','검4')])
            self.assertIn('보드 1번 묶음 2번째',ui.title.cget('text'))
        finally:root.destroy()
    def test_next_group(self):
        root=app.tk.Tk()
        root.withdraw()
        try:
            ui=app.Helper(root)
            self.assertFalse(ui.hide_capture.get())
            first=parse('빨1 빨2 빨3')
            second=parse('검7 검8 검9')
            rest=parse('주12')
            def see(hand,board):
                with patch('app.turn',return_value=True),patch('app.scan',return_value=(hand,board)):
                    for _ in range(3):ui.observe(None)
            see(first+second+rest,[])
            original=ui.steps
            see(first[1:]+second+rest,[first[:1]])
            self.assertIs(ui.steps,original)
            see(second+rest,[first])
            self.assertEqual(ui.h,second+rest)
            self.assertEqual(ui.results[0][0],app.Counter(second))
            self.assertIn('6/30',ui.title.cget('text'))
            see(rest,[first,second])
            self.assertIn('턴을 마치세요',ui.next_line.cget('text'))
            see(first+second+rest,[])
            self.assertEqual(ui.h,first+second+rest)
        finally:root.destroy()

    def test_after_registration(self):
        root=app.tk.Tk()
        root.withdraw()
        try:
            ui=app.Helper(root)
            ui.opening.set(False)
            with patch('app.turn',return_value=True):
                for h,b in [('검4 빨3 파3 검3',[parse('검5 검6 검7')]),('빨3 파3 검3',[parse('검4 검5 검6 검7')])]:
                    with patch('app.scan',return_value=(parse(h),b)):
                        for _ in range(3):ui.observe(None)
            self.assertEqual(ui.h,parse('빨3 파3 검3'))
            self.assertEqual(len(ui.steps),1)
            self.assertEqual(ui.steps.moves[0][:4],('검3',(),parse('검4 검5 검6 검7'),True))
            ui.quick.set(False)
            ui.calculate()
            self.assertEqual(len(ui.steps),3)
        finally:root.destroy()
    def test_resize_lists(self):
        root=app.tk.Tk()
        root.attributes('-alpha',0)
        try:
            ui=app.Helper(root)
            def sizes():
                root.update()
                return [(w.winfo_width(),w.winfo_height()) for w in (ui.choices,ui.tasks)]
            root.geometry('480x620')
            small=sizes()
            root.geometry('720x1100')
            large=sizes()
            for (w,h),(x,y) in zip(small,large):
                self.assertGreater(x,w)
                self.assertGreater(y,h+200)
            self.assertFalse(hasattr(ui,'editor'))
            self.assertEqual(sizes(),large)
        finally:root.destroy()


    def test_persistent_step_guide(self):
        root=app.tk.Tk()
        root.withdraw()
        try:
            ui=app.Helper(root)
            self.assertFalse(ui.guiding())
            ui.load(parse('검9 검10 검11 주8'),[])
            rect=(10,10,1700,990,99)
            ui.guide_rect=rect
            ui.mine=ui.pending=True
            with patch.object(ui.guide,'show',return_value=True) as arrow, patch.object(ui.guide,'notice') as notice, patch('app.bounds',return_value=(0,0,1684,945)):
                ui.observed=(parse('검9 검10 검11 주8'),[('?',)])
                ui.draw_move(None,rect,[(-1,'검9',440,705,82)])
                self.assertEqual(arrow.call_args.args[-1],'1/3')
                ui.auto.set(False)
                ui.mark(1)
                ui.refresh_guide()
                self.assertEqual(notice.call_args.args[1],'2/3')
                with patch('app.turn',return_value=True),patch('app.scan',return_value=(ui.h,[])):
                    ui.observe(None)
                    ui.observe(None)
                self.assertEqual(ui.done,1)
                ui.draw_move(None,rect,[])
                self.assertIn('검정 10',notice.call_args.args[2])
                ui.observed=(parse('검10 검11 주8'),[('검9',)])
                ui.draw_move(None,rect,[(0,'검9',500,200,82),(-1,'검10',500,705,82)])
                self.assertEqual(arrow.call_args.args[-1],'2/3')
                ui.mark(0)
                ui.refresh_guide()
                self.assertEqual(notice.call_args.args[1],'1/3')
                ui.mark(3)
                self.assertFalse(ui.guiding())
        finally:root.destroy()

    def test_guide_with_manual_input(self):
        root=app.tk.Tk()
        root.withdraw()
        try:
            ui=app.Helper(root)
            ui.live.set(False)
            ui.auto.set(False)
            ui.load(parse('검9 검10 검11 주8'),[])
            with patch('app.frame',return_value=(None,(0,0,1690,985,99))),patch('app.scan',return_value=(ui.h,[])),patch('app.bounds',return_value=(0,0,1684,945)),patch.object(ui.guide,'show',return_value=False),patch.object(ui.guide,'notice') as notice:
                ui.watch()
                self.assertEqual(notice.call_args.args[1],'1/3')
                ui.image_mode=True
                self.assertFalse(ui.guiding())
        finally:root.destroy()

class DetachedTileTests(unittest.TestCase):
    def test_expose_and_recover(self):
        from solver import plan, Counter, key
        from types import SimpleNamespace
        board=list(map(parse,['검11 검12 검13','주9 주10 J 주12 주13','빨11 파11 주11','파12 빨12 주12']))
        goals=list(map(parse,['검13 주13 빨13','주9 주10 J 주12','빨11 파11 주11 검11','파12 빨12 주12 검12']))
        steps=plan(board,goals)
        self.assertFalse(any(m[0]=='주13' and m[2]==board[0] for m in steps.moves))
        h=parse('빨13')
        b=[board[0],board[1][:-1],('주13',),*board[2:]]
        on=SimpleNamespace(get=lambda:True)
        ui=SimpleNamespace(auto=on,sequence=on,steps=steps,done=0,goals=goals,h=h,b=board,rest=Counter())
        ui.mark=lambda i:setattr(ui,'done',i)
        app.Helper.track(ui,h,b[:-1])
        self.assertEqual(ui.done,0)
        app.Helper.track(ui,h,b)
        self.assertEqual(ui.done,1)
        self.assertEqual(ui.steps[0][1],(Counter(h),key(b)))
        self.assertEqual(ui.steps[-1][1],(Counter(),key(goals)))

    def test_space_on_both_sides(self):
        from guide import locate
        b=list(map(parse,['검11 검12 검13','주13','주7 검7 빨7','파13 빨13 주13 검13']))
        layout=[(i,t,[655,981,1143,1143][i]+81*j,304 if i<3 else 552,74)
                for i,g in enumerate(b) for j,t in enumerate(g)]
        move=('검13',b[3],b[1],False,3)
        self.assertEqual(locate(layout,b,move,1684,940)[1][0],1099)


class DrawAdviceTest(unittest.TestCase):
    def test_draw_and_errors(self):
        root=app.tk.Tk()
        root.withdraw()
        self.addCleanup(root.destroy)
        ui=app.Helper(root)
        ui.load(('?',),[])
        self.assertIn('인식 실패',ui.title['text'])
        self.assertFalse(hasattr(ui,'editor'))
        ui.load(('주3',),[])
        self.assertIn('한 장 뽑기',ui.title['text'])
        with patch('app.solve',return_value=([],True)):
            ui.calculate()
            self.assertIn('한 장 뽑기',ui.next_line['text'])
            self.assertIn('찾은 조합',ui.title['text'])
            ui.origin=(app.Counter(parse('검1 검2 검3 주3')),())
            ui.load(('주3',),[parse('검1 검2 검3')])
            self.assertIn('30점 미달',ui.next_line['text'])
            ui.opening.set(False)
            ui.calculate()
            self.assertIn('턴을 마치세요',ui.next_line['text'])
