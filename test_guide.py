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

    def test_single_gap_between_groups(self):
        for other,target,source,tile in [
            ('빨4 빨5 빨6','검7 검8 검9','','검6'),
            ('주7 빨7 파7','주10 주11 주12','주7 주8 주9','주9')]:
            board=[parse(other),parse(target)]
            if source:board.append(parse(source))
            layout=[(i,t,x+68*j,y,62) for i,(x,y) in enumerate([(994,163),(1266,163),(452,577)][:len(board)]) for j,t in enumerate(board[i])]
            if not source:layout.append((-1,tile,490,706,82))
            move=(tile,parse(source),board[1],True,4)
            with self.subTest(tile=tile):
                self.assertEqual(locate(layout,board,move,1684,945)[1],(1229,210))
                layout.append((3,'검5',1199,163,61))
                self.assertIsNone(locate(layout,board,move,1684,945))

    def test_new_group_keeps_gap(self):
        board=[parse('검7 검8 검9')]
        layout=[(0,t,700+i*68,163,62) for i,t in enumerate(board[0])]
        layout.append((-1,'빨1',490,706,82))
        _,(x,y),_,pitch=locate(layout,board,('빨1',(),(),False,3),1684,945)
        self.assertTrue(abs(y-210)>pitch*1.35 or x>867+pitch*1.54 or x+2*pitch<731-pitch*1.54)

    def test_local_spacing_and_shifted_gap(self):
        board=[parse('빨1 빨2 빨3 빨4 빨5'),parse('검7 검8 검9')]
        move=('검6',(),board[1],True,4)
        for size in (44,62,82):
            step=round(size*1.1)
            layout=[(0,t,300+j*90,100,82) for j,t in enumerate(board[0])]
            layout.extend((1,t,900+j*step,350,size) for j,t in enumerate(board[1]))
            layout.append((-1,'검6',600,710,82))
            for delta in (-6,0,6):
                side=(2,'빨6',900-2*step+delta,352,size)
                result=locate(layout+[side],board,move,1684,945)
                self.assertIsNotNone(result)
                self.assertAlmostEqual(result[1][0],900+size/2-step+delta/2,delta=1)
                self.assertEqual(result[3],step)
            blocked=(2,'빨6',900-step,350,size)
            self.assertIsNone(locate(layout+[blocked],board,move,1684,945))

    def test_right_side_gap(self):
        group=parse('검7 검8 검9')
        layout=[(0,t,500+i*68,200,62) for i,t in enumerate(group)]
        layout.extend([(1,'파3',770,201,62),(-1,'검10',490,706,82)])
        self.assertEqual(locate(layout,[group],('검10',(),group,False,4),1684,945)[1],(734,247))
