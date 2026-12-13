import unittest
from solver import *

class Test(unittest.TestCase):
    def test_opening(self):
        self.assertFalse(solve(parse('검8 검9 검10'),[],True)[0])
        self.assertTrue(solve(parse('검9 검10 검11'),[],True)[0])
        self.assertTrue(solve(parse('검9 검10 J'),[],True)[0])
        self.assertFalse(solve(parse('검12'),[parse('검9 검10 검11')],True)[0])
    def test_split(self):
        board=[parse('빨1 빨2 빨3 빨4 빨5 빨6 빨7')]
        result,limited=solve(parse('파4 검4'),board)
        self.assertFalse(limited)
        self.assertEqual(len(result),1)
        steps=plan(board,result[0][1])
        self.assertEqual(len(steps),3)
        self.assertEqual(steps[-1][1],(Counter(),key(result[0][1])))
    def test_extend(self):
        board=[parse('검9 검10 검11')]
        results,_=solve(parse('검8 검12'),board)
        self.assertEqual(len(results),3)
        self.assertEqual(len(plan(board,results[0][1])),2)
    def test_duplicates(self):
        with self.assertRaises(ValueError):solve(parse('검9 검9 검9'),[])
        self.assertEqual(len(solve(parse('검9 검9 검10 검10 검11 검11'),[])[0]),2)
