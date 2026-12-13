import unittest
from collections import Counter
from guide import locate
from solver import parse,plan,key

class GuideTest(unittest.TestCase):
    def test_extend_unordered(self):
        board=[parse('검7 빨7 파7')]
        end=[parse('빨7 파7 검7 주7')]
        steps=plan(board,end)
        self.assertEqual(len(steps),1)
        layout=[(0,t,400+i*90,100,82) for i,t in enumerate(board[0])]
        layout.append((-1,'주7',500,705,82))
        a,b,*_=locate(layout,board,steps.moves[0],1684,945)
        self.assertEqual(a,(541,767))
        self.assertEqual(b,(711,162))
        layout.append((1,'검2',672,100,82))
        self.assertIsNone(locate(layout,board,steps.moves[0],1684,945))

    def test_reuse(self):
        board=[parse('검3 검4 검5 검6')]
        end=[parse('검4 검5 검6'),parse('빨3 파3 검3')]
        steps=plan(board,end)
        self.assertEqual(steps.moves[0][1],board[0])
        self.assertEqual(len(steps),len(steps.moves))
        self.assertEqual(steps[-1][1][1],key(end))

    def test_empty_slot(self):
        move=('검9',(),(),False,3)
        layout=[(-1,'검9',500,705,82)]
        a,b,*_=locate(layout,[],move,1684,945)
        self.assertLess(b[1],620)
        self.assertLess(b[0]+180,1450)
        self.assertIsNone(locate([],[],move,1684,945))

    def test_direct_joker_rebuild(self):
        src=[parse(g) for g in ['주9 J 주11','빨9 빨10 빨11','빨11 빨12 빨13']]
        end=[parse(g) for g in ['빨11 J 주11','빨9 파9 주9','빨10 빨11 빨12 빨13']]
        steps=plan(src,end)
        self.assertEqual(len(steps),4)
        self.assertTrue(all(m[2] for m in steps.moves))
        self.assertEqual([m[0] for m in steps.moves],['빨11','빨10','주9','파9'])
        self.assertEqual(steps[-1][1],(Counter(),key(end)))

    def test_keep_extracted_anchor(self):
        board=[parse('주9 J 주11 주12')]
        steps=plan(board,[parse('주9 J 주11'),parse('파12 검12 주12')])
        self.assertEqual(len(steps),3)
        self.assertEqual(steps.moves[0][-1],3)
        self.assertEqual(steps.moves[1][2],('주12',))

    def test_stuck(self):
        from guide import repair,adjusted
        b=[parse('빨11'),parse('빨1 빨2 빨3 빨4 빨5 J 빨7'),parse('검7 주7 빨7')]
        m=('★',('★',),('빨11',),False,3)
        old=key([b[0],b[1][:-2],b[2],('★',)])
        message,_=repair((),b,(Counter(['빨7']),old),m)
        self.assertIn('조커 오른쪽',message)
        b[1]=b[1][:-1]
        _,move=repair((),b,(Counter(),old),m)
        self.assertEqual(move[1],b[1])
        layout=[(0,'빨11',437,460,78),(1,'★',1388,460,79),(3,'주4',608,460,81)]
        self.assertTrue(adjusted(move,layout,b,1788,1004)[3])


    def test_split_and_attach(self):
        src=[parse('빨1 빨2 빨3 빨4 빨5 빨6 빨7'),parse('주4 파4 빨4 검4')]
        goals=[parse(s) for s in ('빨4 파4 검4','빨4 검4 주4','빨1 빨2 빨3','빨5 빨6 빨7')]
        steps=plan(src,goals)
        self.assertEqual([m[0] for m in steps.moves],['빨4','주4','검4'])
        self.assertEqual(steps.moves[1][2],('빨4',))
        self.assertEqual(steps[-1][1],(Counter(),key(goals)))
