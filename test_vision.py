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
