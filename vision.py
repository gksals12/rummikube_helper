import cv2 as cv
import numpy as np
from pathlib import Path

def readfile(path):
    return cv.imdecode(np.fromfile(path,np.uint8),1)

def bounds(img):
    b,g,r=cv.split(img)
    blue=((b>60)&(r<b*.63)&(g<b*.86)).astype('uint8')
    x,y,w,h,_=max(cv.connectedComponentsWithStats(blue)[2][1:],key=lambda s:s[4],default=(0,0,0,0,0))
    if w<350 or not 1.55<w/h<2: raise ValueError('파란 게임 화면 전체가 보이게 해 주세요.')
    return tuple(map(int,(x,y,w,h)))

def field(img):
    x,y,w,h=bounds(img)
    return img[y:y+h,x:x+w]

def turn(img):
    a=field(img)
    h,w=a.shape[:2]
    # The draw cross is bright orange when enabled and muted brown when disabled.
    patch=a[int(.716*h):int(.743*h),int(.93*w):int(.94*w)]
    b,g,r=np.median(patch,axis=(0,1))
    if r>200 and r-g>55 and g-b>55:return True
    if 95<r<170 and 10<r-g<45 and 6<g-b<40:return False
    # After a placement the draw control becomes a green confirmation mark.
    check=a[int(.83*h):int(.92*h),int(.905*w):int(.965*w)]
    b,g,r=cv.split(check)
    if np.mean((g>190)&(r<135)&(b>90))>.025:return True
    return None

def boxes(img):
    a=field(img)
    h,w=a.shape[:2]
    white=cv.inRange(a,(242,242,242),(255,255,255))
    white=cv.morphologyEx(white,cv.MORPH_OPEN,np.ones((1,max(5,w//220)),np.uint8))
    stats=cv.connectedComponentsWithStats(white)[2]
    found=[]
    for u,v,d,e,n in map(lambda s:tuple(map(int,s)),stats):
        if not (.013*w<d<.062*w and .022*d<=e<.25*d and .115*w<u<.89*w):continue
        cut=a[v+round(.23*d):v+round(.92*d),u:u+d]
        if not cut.size or np.median(cut)<165:continue
        b1,g1,r1=cv.split(cut)
        mask=((g1<105)|((r1>222)&(b1<125))).astype('uint8')
        # Narrow vertical seams must not expand the digit bounding box.
        edge=max(1,round(d*.045))
        mask[:,:edge]=0
        mask[:,-edge:]=0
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

def digit(mask,refs):
    glyph=norm(mask)
    scores=sorted((float(np.mean(abs(ref-glyph))),k) for k,ref in refs.items())
    err,num=scores[0]
    if num in ('6','8','9') and scores[1][0]-err<.045:
        # For small glyphs the loop count and height distinguish 6, 8 and 9.
        x,y,w,h=cv.boundingRect(mask)
        contours,tree=cv.findContours(mask,cv.RETR_CCOMP,cv.CHAIN_APPROX_SIMPLE)
        loops=[cv.boundingRect(c) for c,node in zip(contours,tree[0])
               if node[3]>=0 and cv.contourArea(c)>.025*w*h] if tree is not None else []
        if len(loops)==2:preferred='8'
        elif len(loops)==1:
            _,top,_,height=loops[0]
            preferred='6' if top+height/2>y+h/2 else '9'
        else:return err,num
        for delta,n in scores:
            if n==preferred and delta<=err+.045:return delta,n
    return err,num

def scan(img,allow_empty=False,layout=None):
    with np.load(Path(__file__).with_name('digits.npz')) as data:
        refs=dict(data)
    hand,board=[],[]
    for row in rows(boxes(img)):
        prev=None
        for rack,y,x,d,c,m in row:
            err,num=digit(m,refs)
            tile=c+num if err<.19 else '?'
            # A joker's circular outline spans the entire digit crop.
            x0,y0,mw,mh=cv.boundingRect(m)
            if c in ('빨','검') and mw>.65*d and mh>=.82*len(m) and .78<mw/mh<1.35 and .10<m.mean()<.45:
                band=m[y0+mh//3:y0+2*mh//3,x0:x0+mw]
                edge=max(2,mw//9)
                if min(band[:,:edge].max(1).mean(),band[:,-edge:].max(1).mean())>.65:
                    tile='★'
            if rack:hand.append(tile)
            else:
                if prev is None or x-prev>1.46*d:board.append([])
                board[-1].append(tile)
            if layout is not None:
                layout.append((-1 if rack else len(board)-1,tile,x,y,d))
            prev=x
    if not hand and not (allow_empty and board):raise ValueError('손패를 찾지 못했습니다. 게임 창을 확인하세요.')
    return tuple(hand),[tuple(g) for g in board]

