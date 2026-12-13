import cv2 as cv
import numpy as np
from pathlib import Path

def readfile(path):
    return cv.imdecode(np.fromfile(path,np.uint8),1)

def field(img):
    b,g,r=cv.split(img)
    blue=((b>60)&(r<b*.63)&(g<b*.86)).astype('uint8')
    x,y,w,h,_=max(cv.connectedComponentsWithStats(blue)[2][1:],key=lambda s:s[4],default=(0,0,0,0,0))
    if w<350 or not 1.55<w/h<2: raise ValueError('파란 게임 화면 전체가 보이게 해 주세요.')
    return img[y:y+h,x:x+w]

def turn(img):
    a=field(img)
    h,w=a.shape[:2]
    # The draw cross is bright orange when enabled and muted brown when disabled.
    patch=a[int(.716*h):int(.743*h),int(.93*w):int(.94*w)]
    b,g,r=np.median(patch,axis=(0,1))
    if r>200 and r-g>55 and g-b>55:return True
    if 95<r<170 and 10<r-g<45 and 6<g-b<40:return False
    return None

def boxes(img):
    a=field(img)
    h,w=a.shape[:2]
    stats=cv.connectedComponentsWithStats(cv.inRange(a,(244,244,244),(255,255,255)))[2]
    found=[]
    for u,v,d,e,n in map(lambda s:tuple(map(int,s)),stats):
        if not (.013*w<d<.062*w and .035*d<=e<.25*d and .115*w<u<.89*w):continue
        cut=a[v+round(.23*d):v+round(.92*d),u:u+d]
        if not cut.size or np.median(cut)<165:continue
        b1,g1,r1=cv.split(cut)
        mask=((g1<105)|((r1>222)&(b1<125))).astype('uint8')
        if mask.mean()<.045 or cv.boundingRect(mask)[3]<.32*d:continue
        B,G,R=np.median(cut[mask>0],axis=0)
        color='검' if max(B,G,R)<110 else '파' if B>R else '주' if G>75 else '빨'
        found.append((v>.726*h,v,u,d,color,mask))
    return sorted(found,key=lambda z:z[:3])

def norm(mask):
    x,y,w,h=cv.boundingRect(mask)
    return cv.resize(mask[y:y+h,x:x+w].astype('float32'),(28,36),interpolation=cv.INTER_AREA)

def rows(items):
    result=[]
    for item in items:
        rack,y,x,d,*_=item
        if not result or result[-1][0][0]!=rack or abs(result[-1][0][1]-y)>d*.35:result.append([])
        result[-1].append(item)
    return [sorted(row,key=lambda t:t[2]) for row in result]

def scan(img,allow_empty=False):
    refs=np.load(Path(__file__).with_name('digits.npz'))
    hand,board=[],[]
    for row in rows(boxes(img)):
        prev=None
        for rack,y,x,d,c,m in row:
            glyph=norm(m)
            err,num=min((np.mean(abs(refs[k]-glyph)),k) for k in refs.files)
            tile=c+num if err<.19 else '?'
            # A joker's circular outline spans the entire digit crop.
            x0,y0,mw,mh=cv.boundingRect(m)
            if c in ('빨','검') and mw>.65*d and mh>=.94*len(m) and .10<m.mean()<.45:
                band=m[len(m)//3:2*len(m)//3,x0:x0+mw]
                edge=max(2,mw//9)
                if min(band[:,:edge].max(1).mean(),band[:,-edge:].max(1).mean())>.65:
                    tile='★'
            if rack:hand.append(tile)
            else:
                if prev is None or x-prev>1.46*d:board.append([])
                board[-1].append(tile)
            prev=x
    if not hand and not (allow_empty and board):raise ValueError('손패를 찾지 못했습니다. 게임 창을 확인하세요.')
    return tuple(hand),[tuple(g) for g in board]

