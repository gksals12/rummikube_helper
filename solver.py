from collections import Counter, defaultdict
from itertools import combinations
from time import monotonic

colors = '빨파검주'
def parse(s):
    s = s.upper().translate(str.maketrans('RBKOJ*흑노','빨파검주★★검주'))
    tiles = tuple(s.replace(',', ' ').split())
    for t in tiles:
        if t != '★' and (t[0] not in colors or t[1:] not in map(str,range(1,14))):
            raise ValueError('타일 확인 → '+t)
    return tiles

def patterns():
    for c in colors:
        for a in range(1,12):
            for b in range(a+2,14):
                yield tuple(c+str(i) for i in range(a,b+1))
    for n in range(1,14):
        for k in (3,4):
            for cs in combinations(colors,k):
                yield tuple(c+str(n) for c in cs)

def candidates(pool):
    result = {}
    for p in patterns():
        missing = {t for t in p if not pool[t]}
        if len(missing)>pool['★']: continue
        for k in range(pool['★']-len(missing)+1):
            for extra in combinations([t for t in p if t not in missing],k):
                g = tuple('★' if t in missing or t in extra else t for t in p)
                key = tuple(sorted(g))
                score = sum(int(t[1:]) for t in p)
                if key not in result or score>result[key][1]:
                    result[key] = g,score
    return list(result.values())

def flat(groups):
    return Counter(t for g in groups for t in g)

def key(groups):
    return tuple(sorted(tuple(sorted(g)) for g in groups))

def solve(hand, board, opening=False, seconds=2, credit=0):
    old = flat(board)
    total = old + Counter(hand)
    if any(v>2 for v in total.values()): raise ValueError('같은 타일이 3장 이상입니다. 입력을 확인하세요.')
    for g in board:
        if not any(len(p)==len(g) for p,_ in candidates(Counter(g))):
            raise ValueError('보드 묶음 확인 → '+' '.join(g))
    need = Counter() if opening else old
    pool = need + Counter(hand)
    options = candidates(pool)
    originals = set(key(board))
    options.sort(key=lambda x:(tuple(sorted(x[0])) not in originals,-len(x[0])))
    index = defaultdict(list)
    for i,(g,_) in enumerate(options):
        for t in set(g): index[t].append(i)
    results,seen = {},set()
    end = monotonic()+seconds
    def visit(left,required,ids,points,start):
        if monotonic()>end or len(results)>=1500: raise TimeoutError
        state = (tuple(sorted(ids)),start)
        if state in seen:return
        seen.add(state)
        if required:
            choices = index[min(required,key=lambda t:len(index[t]))]
        else:
            if sum(left.values())<len(hand) and (not opening or points+credit>=30):
                groups = [options[i][0] for i in ids]
                if opening: groups = list(board)+groups
                used = Counter(hand)-left
                changed = len(board)-sum((Counter(key(board)) & Counter(key(groups))).values())
                results[key(groups)] = (used,groups,changed)
            choices = range(start,len(options))
        for i in choices:
            g,score = options[i]
            if all(left[t] for t in g) and (g.count('★')<=left['★']):
                counts = Counter(g)
                visit(left-counts,required-counts,ids+[i],points+score,0 if required else i)
    partial = False
    try:visit(pool,need,[],0,0)
    except TimeoutError: partial=True
    return sorted(results.values(),key=lambda r:(-sum(r[0].values()),r[2])),partial

def plan(board,groups):
    src = list(board)
    dst = list(groups)
    for g in board:
        same = next((h for h in dst if sorted(g)==sorted(h)),None)
        if same:
            src.remove(g)
            dst.remove(same)
    # Keep existing contiguous blocks when extending a line.
    live=list(map(tuple,board))
    steps=[]
    hand=flat(groups)-flat(board)
    def record(label):
        steps.append((label,(+hand,key(live))))
    bases={}
    # A single extraction can preserve both sides of a long run.
    for g in src.copy():
        for j in range(3,len(g)-3):
            a,b=g[:j],g[j+1:]
            if a in dst and b in dst:
                live.remove(g)
                live.extend([a,b,(g[j],)])
                record(f'보드 {g[0]}~{g[-1]} 가운데 {g[j]} → 빈 곳에 따로 두기')
                src.remove(g)
                src.extend([a,b,(g[j],)])
                break
    for g in sorted(src,key=len,reverse=True):
        if len(g)==1:continue
        for i,h in enumerate(dst):
            if i in bases:continue
            j=next((j for j in range(len(h)) if h[j:j+len(g)]==g),None)
            if j is not None:
                bases[i]=(g,j)
                src.remove(g)
                break
    spare=flat(src)
    for g in src:
        while len(g)>1:
            live.remove(g)
            live.extend([g[:-1],g[-1:]])
            record(f'보드 {g[0]}~{g[-1]} 끝의 {g[-1]} → 빈 곳에 따로 두기')
            g=g[:-1]
    for i,g in enumerate(dst):
        block,j=bases.get(i,((),0))
        for pos in [*range(j-1,-1,-1),*range(j+len(block),len(g))]:
            t=g[pos]
            where='손패'
            if spare[t]:
                spare[t]-=1
                live.remove((t,))
                where='보드 낱장'
                if not block:
                    live.append((t,))
                    block=(t,)
                    continue
            else:hand[t]-=1
            if block:live.remove(block)
            block=(t,)+block if pos<j else block+(t,)
            live.append(block)
            record(f'{where} {t} → {i+1}번 묶음  '+' '.join(block))
    return steps



def group_score(group):
    return max((points for g,points in candidates(Counter(group))
                if len(g)==len(group)),default=0)
