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


class LastTileTest(unittest.TestCase):
    def test_dense_board(self):
        b=[parse(row) for row in (
            '검3 파3 주3|빨1 검1 파1 주1|빨4 주4 검4|검2 검3 검4 검5|주7 주8 주9 주10|빨6 빨7 J|파2 파3 파4|'
            '주12 빨12 검12|검11 검12 검13|주7 검7 빨7|주5 검5 파5|빨9 빨10 빨11 빨12|검8 검9 검10 검11|'
            '파8 파9 파10 파11|검2 파2 주2|빨2 빨3 빨4|검8 파8 주8|파13 검13 주13|파13 빨13 주13|'
            '주6 빨6 파6|검1 빨1 파1|주9 빨9 파9|주10 주11 주12').split('|')]
        r,partial=solve(('주3',),b,seconds=2)
        self.assertFalse(partial)
        self.assertEqual(len(r),6)
        for used,groups,_ in r:
            self.assertEqual(used,Counter(['주3']))
            self.assertEqual(flat(groups),flat(b)+used)
            self.assertTrue(all(group_score(g) for g in groups))

    def test_impossible(self):
        self.assertEqual(solve(('주3',),[parse('파1 파2 파3')]),([],False))
