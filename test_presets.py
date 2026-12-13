import unittest
import tkinter as tk
from itertools import product
from PIL import Image
from pathlib import Path
from app import Helper, parse

class PracticeTests(unittest.TestCase):
    def test_levels_and_independent_controls(self):
        root=tk.Tk()
        root.withdraw()
        self.addCleanup(root.destroy)
        ui=Helper(root)
        for event in root.tk.call('after','info'):root.after_cancel(event)
        for name,expected in zip(('초급','중급','고수','초고수'),('111','110','100','000')):
            ui.level_buttons[name].invoke()
            self.assertEqual(''.join(str(int(v.get())) for v in ui.features),expected)
        ui.load(parse('검9 검10 검11 주8'),[])
        self.assertFalse(ui.results)
        for state in product((False,True),repeat=3):
            for name,var,wanted in zip(('조합','이동 순서','화면 안내'),ui.features,state):
                if var.get()!=wanted:ui.feature_buttons[name].invoke()
            self.assertEqual((bool(ui.combo_panel.winfo_manager()),bool(ui.step_panel.winfo_manager()),ui.guiding()),state)
            if state[0] and not state[1]:self.assertNotIn('이동',ui.choices.get(0))

    def test_windows_icon(self):
        with Image.open(Path(__file__).with_name('hansu.ico')) as icon:
            self.assertEqual(icon.ico.sizes(),{(n,n) for n in (16,20,24,32,40,48,64,96,128,256)})
