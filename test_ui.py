import unittest
from unittest.mock import patch
import app
from solver import parse
class ScreenTest(unittest.TestCase):
    def test_tracking(self):
        r=app.tk.Tk()
        r.withdraw()
        try:
            ui=app.Helper(r); ui.live.set(False)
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
            for editing in (True,False):
                ui.editing.set(editing)
                ui.expand()
                sizes()
                self.assertEqual(root.winfo_height(),1100)
            self.assertEqual(sizes(),large)
        finally:root.destroy()
