import unittest
from unittest.mock import patch
import numpy as np
import cv2 as cv
from vision import scan,boxes

class VisionTest(unittest.TestCase):
    def test_joker(self):
        face=np.zeros((56,82),np.uint8)
        cv.circle(face,(36,28),29,1,3)
        with patch('vision.boxes',return_value=[(True,821,487,82,'빨',face)]):
            self.assertEqual(scan(None), (('★',),[]))

    def test_border(self):
        a=np.full((945,1684,3),(130,60,20),np.uint8)
        a[714:739,680:705]=210
        a[714:717,680:705]=255
        a[734:737,695:705]=(20,120,255)
        self.assertEqual(boxes(a),[])

    def test_board_joker_clipped_at_top(self):
        face=np.zeros((62,89),np.uint8)
        cv.circle(face,(47,25),31,1,3)
        with patch('vision.boxes',return_value=[(False,248,1298,89,'빨',face)]):
            self.assertEqual(scan(None,True), ((),[('★',)]))
        cv.rectangle(face,(15,6),(80,53),0,-1)
        with patch('vision.boxes',return_value=[(False,248,1298,89,'빨',face)]):
            self.assertNotEqual(scan(None,True)[1],[('★',)])


    def test_tile_seam(self):
        a=np.full((1004,1788,3),(130,60,20),np.uint8)
        a[284:380,1202:1267]=210
        a[284:289,1202:1267]=255
        a[303:332,1222:1244]=0
        a[300:360,1266]=0
        mask=boxes(a)[0][-1]
        self.assertEqual(cv.boundingRect(mask)[2],22)

    def test_small_six(self):
        from vision import digit,norm
        m=np.zeros((45,65),np.uint8)
        cv.ellipse(m,(25,18),(10,15),0,0,360,1,-1)
        cv.circle(m,(25,24),4,0,-1)
        glyph=norm(m)
        self.assertEqual(digit(m,{'8':glyph,'6':glyph+.01})[1],'6')
