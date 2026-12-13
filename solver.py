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
    if any(v>2 for v in total.values()): raise ValueError('같은 타일이 3장 이상입니다. 화면을 다시 읽어 주세요.')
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
    # Seed simple plays before searching complex board rearrangements.
    rack=Counter(hand)
    for g,points in options:
        counts=Counter(g)
        if counts<=rack and (not opening or points+credit>=30):
            groups=list(board)+[g]
            results[key(groups)]=(counts,groups,0)
        if not opening and len(g)>=4:
            for j,base in enumerate(board):
                if len(g)!=len(base)+1:continue
                extra=counts-Counter(base)
                if sum(extra.values())==1 and extra<=rack:
                    groups=list(board)
                    groups[j]=g
                    results[key(groups)]=(extra,groups,1)
    # With one rack tile, every tile must be covered. Track legal groups
    # as bits and branch on the tile with the fewest remaining choices.
    def last_tile():
        masks={t:sum(1<<i for i in ids) for t,ids in index.items()}
        doubles=sum(1<<i for i,(g,_) in enumerate(options) if g.count('★')==2)
        dead=set()
        def cover(left,legal,path):
            if monotonic()>end or len(results)>=1500:raise TimeoutError
            if not left:
                groups=[options[i][0] for i in path]
                k=key(groups)
                results[k]=(rack,groups,len(board)-sum((Counter(key(board)) & Counter(k)).values()))
                return True
            state=frozenset(left.items())
            if state in dead:return False
            choices=min((legal & masks.get(t,0) for t in left),key=int.bit_count)
            found=False
            while choices:
                bit=choices & -choices
                choices-=bit
                i=bit.bit_length()-1
                rest=left.copy()
                allowed=legal
                for t in options[i][0]:
                    rest[t]-=1
                    if not rest[t]:
                        del rest[t]
                        allowed &= ~masks[t]
                    elif t=='★':allowed &= ~doubles
                if cover(rest,allowed,path+[i]):found=True
            if not found:dead.add(state)
            return found
        cover(pool,(1<<len(options))-1,[])
    try:
        if len(hand)==1 and not opening:last_tile()
        else:visit(pool,need,[],0,0)
    except TimeoutError: partial=True
    return sorted(results.values(),key=lambda r:(-sum(r[0].values()),r[2])),partial

class Steps(list):
    def __init__(self):
        super().__init__()
        self.moves=[]

def plan(board,groups):
    src = list(board)
    dst = list(groups)
    for g in board:
        same = next((h for h in dst if sorted(g)==sorted(h)),None)
        if same:
            src.remove(g)
            dst.remove(same)
    direct=direct_plan(board,groups,src,dst)
    if direct:return direct
    # Keep existing contiguous blocks when extending a line.
    live=list(map(tuple,board))
    steps=Steps()
    hand=flat(groups)-flat(board)
    def record(label,tile,source=(),target=(),left=False,space=1):
        steps.moves.append((tile,source,target,left,space))
        origin='손패' if not source else '보드'
        if target:
            label=f'{origin} {tile} → [{" ".join(target)}] 옆에 붙이기'
        elif space>1:
            label=f'{origin} {tile} → 새 줄 시작 · {space}칸 확보'
        else:
            label=f'{origin} {tile} → 임시 분리 · 양옆 한 칸 비우기'
        steps.append((label,(+hand,key(live))))
    bases={}
    # A single extraction can preserve both sides of a long run.
    for g in src.copy():
        for j in range(3,len(g)-3):
            a,b=g[:j],g[j+1:]
            if a in dst and b in dst:
                live.remove(g)
                live.extend([a,b,(g[j],)])
                record(f'보드 {g[0]}~{g[-1]} 가운데 {g[j]} → 빈 곳에 따로 두기',g[j],g)
                src.remove(g)
                src.extend([a,b,(g[j],)])
                break
    for g in sorted(src,key=len,reverse=True):
        if len(g)==1:continue
        for i,h in enumerate(dst):
            if i in bases:continue
            if len(h)==4 and len(set(t[1:] for t in h if t!='★'))==1 and Counter(g)<=Counter(h):
                h=g+tuple((Counter(h)-Counter(g)).elements())
                dst[i]=h
            j=next((j for j in range(len(h)) if h[j:j+len(g)]==g),None)
            if j is not None:
                bases[i]=(g,j)
                src.remove(g)
                break
    # Reuse a split-out tile as the first tile of a new same-number set.
    for singleton in src.copy():
        if len(singleton)!=1:continue
        t=singleton[0]
        for k,group in enumerate(dst):
            if k in bases or t not in group or len({v[1:] for v in group if v!='★'})!=1:continue
            if any(sorted(group) in (sorted(other[1:]),sorted(other[:-1])) for other in src):continue
            idx=next((m for m,v in enumerate(steps.moves) if v[0]==t and v[-1]==1),None)
            if idx is None:continue
            steps.moves[idx]=(t,steps.moves[idx][1],(),False,len(group))
            steps[idx]=(f'보드 {t} → 새 줄 시작 · {len(group)}칸 확보',steps[idx][1])
            dst[k]=singleton+tuple((Counter(group)-Counter(singleton)).elements())
            bases[k]=(singleton,0)
            src.remove(singleton)
            break
    # Keep a destination already present on the board; peel only the extra tile.
    for g in src.copy():
        for i,h in enumerate(dst):
            if i in bases or len(g)!=len(h)+1:continue
            pos=next((k for k in (0,len(g)-1) if sorted(g[:k]+g[k+1:])==sorted(h)),None)
            if pos is None:continue
            keep=g[:pos]+g[pos+1:]
            t=g[pos]
            live.remove(g)
            live.extend([keep,(t,)])
            receiver=next((k for k,(block,j) in bases.items()
                if len(block)==1 and t in dst[k][1:] and len({v[1:] for v in dst[k] if v!='★'})==1),None)
            if receiver is not None:
                block=bases[receiver][0]
                live.remove(block)
                live.remove((t,))
                live.append(block+(t,))
                bases[receiver]=(block+(t,),0)
                dst[receiver]=block+(t,)+tuple((Counter(dst[receiver])-Counter(block+(t,))).elements())
                bases[i]=(keep,0)
                src.remove(g)
                record('',t,g,block,False,len(dst[receiver]))
                break
            # The extracted tile can anchor a set, even if its color was last.
            space=1
            for k,group in enumerate(dst):
                if k==i or k in bases or t not in group:continue
                if len(set(v[1:] for v in group if v!='★'))==1:
                    dst[k]=(t,)+tuple((Counter(group)-Counter((t,))).elements())
                if dst[k][0]==t:
                    space=len(group)
                    break
            label='새 묶음 시작' if space>1 else '빈 곳'
            record(f'보드 {g[0]}~{g[-1]}의 {t} → {label}',t,g,space=space)
            bases[i]=(keep,0)
            src.remove(g)
            src.append((t,))
            break
    # Move an exposed end directly to its destination when that group is ready.
    for g in src.copy():
        if len(g)<2:continue
        src.remove(g)
        while len(g)>1:
            moved=False
            for k in (-1,0):
                t=g[k]
                for i,(block,j) in list(bases.items()):
                    h=dst[i]
                    left=j>0 and h[j-1]==t
                    if not left and h[j+len(block):j+len(block)+1]!=(t,):continue
                    remainder=g[:-1] if k else g[1:]
                    updated=(t,)+block if left else block+(t,)
                    live.remove(g)
                    live.remove(block)
                    live.extend([remainder,updated])
                    bases[i]=(updated,j-int(left))
                    record('',t,g,block,left,len(h))
                    g=remainder
                    moved=True
                    break
                if moved:break
            if not moved:break
        src.append(g)
    spare=flat(src)
    for g in src:
        while len(g)>1:
            live.remove(g)
            live.extend([g[:-1],g[-1:]])
            record(f'보드 {g[0]}~{g[-1]} 끝의 {g[-1]} → 빈 곳에 따로 두기',g[-1],g)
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
            target=block
            if block:live.remove(block)
            block=(t,)+block if pos<j else block+(t,)
            live.append(block)
            record(f'{where} {t} → {i+1}번 묶음  '+' '.join(block),t,(t,) if where=='보드 낱장' else (),target,pos<j,len(g))
    return steps



def group_score(group):
    return max((points for g,points in candidates(Counter(group))
                if len(g)==len(group)),default=0)
def direct_plan(board,goals,src,dst):
    """Reserve existing runs, moving exposed tiles directly onto a final group."""
    if len(src)<2 or len(dst)<2:return
    stable=list(board)
    for g in src:stable.remove(g)
    lines=list(src)
    wanted=list(dst)
    sets=[len({v[1:] for v in g if v!='★'})==1 for g in dst]
    matches=[]
    for i,g in enumerate(src):
        for k,h in enumerate(dst):
            if not set(g).intersection(h):continue
            if sets[k] and Counter(g)<=Counter(h):
                matches.append((-len(g),i,k,0,0))
                continue
            best=0
            for start,t in enumerate(g):
                if t not in h:continue
                for pos in [n for n,v in enumerate(h) if v==t]:
                    length=1
                    while start+length<len(g) and pos+length<len(h) and g[start+length]==h[pos+length]:
                        length+=1
                    if length>best:
                        best=length
                        matches.append((-length,i,k,start,pos))
    reserved={}
    owner={}
    for neg,i,k,start,pos in sorted(matches,key=lambda m:(m[0],m[1],len(dst[m[2]]),m[2:])):
        if i in reserved or k in owner:continue
        reserved[i]=[start,start-neg]
        owner[k]=i

    for k in range(len(dst)):
        if k not in owner:
            owner[k]=len(lines)
            reserved[len(lines)]=[0,0]
            lines.append(())
    rack=flat(goals)-flat(board)
    steps=Steps()
    while True:
        options=[]
        blocked=[]
        for k,h in enumerate(wanted):
            i=owner[k]
            lo,hi=reserved[i]
            keep=lines[i][lo:hi]
            if len(keep)==len(h):continue
            # Expose a single anchor before using it to start another group.
            if len(keep)==1 and len(lines[i])>1:
                if (lo==0 or hi==len(lines[i])) and (sets[k] or h[:1]==keep):
                    blocked.append((k,i,lo,keep))
                continue
            if not keep:
                choices=[(t,False) for t in (h if sets[k] else h[:1])]
            elif sets[k]:
                choices=[(t,left) for t in (Counter(h)-Counter(keep)) for left in (False,True)]
            else:
                pos=next((j for j in range(len(h)) if h[j:j+len(keep)]==keep),None)
                if pos is None:return
                choices=[]
                if pos:choices.append((h[pos-1],True))
                if pos+len(keep)<len(h):choices.append((h[pos+len(keep)],False))
            for t,left in choices:
                if (lo if left else hi!=len(lines[i])):continue
                for j,g in enumerate(lines):
                    if j==i or not g:continue
                    a,b=reserved.get(j,(len(g),0))
                    if a and g[0]==t:options.append((not keep,0,len(lines[i])-len(keep),k,i,j,0,t,left))
                    elif b<len(g) and g[-1]==t:options.append((not keep,0,len(lines[i])-len(keep),k,i,j,-1,t,left))
                if rack[t]:options.append((not keep,1,len(lines[i])-len(keep),k,i,-1,0,t,left))
        if not options and blocked:
            # Break a cycle by starting a final row with an exposed anchor.
            k,i,lo,keep=min(blocked)
            source=lines[i]
            lines[i]=source[:lo]+source[lo+1:]
            del reserved[i]
            owner[k]=len(lines)
            reserved[len(lines)]=[0,1]
            lines.append(keep)
            t=keep[0]
            size=len(dst[k])
            steps.moves.append((t,source,(),False,size))
            steps.append((f'보드 {t} → 새 줄 시작 · {size}칸 확보',(+rack,key(stable+[g for g in lines if g]))))
            continue
        if not options:break
        _,is_hand,_,k,i,j,end,t,left=min(options)
        source=() if is_hand else lines[j]
        if is_hand:rack[t]-=1
        else:
            lines[j]=source[1:] if end==0 else source[:-1]
            if end==0 and j in reserved:reserved[j]=[v-1 for v in reserved[j]]
        target=lines[i]
        lines[i]=(t,)+target if left else target+(t,)
        reserved[i][1]+=1
        action=f'[{" ".join(target)}] 옆에 붙이기' if target else f'새 줄 시작 · {len(dst[k])}칸 확보'
        label=('손패 ' if is_hand else '보드 ')+t+' → '+action
        steps.moves.append((t,source,target,left,len(dst[k])))
        steps.append((label,(+rack,key(stable+[g for g in lines if g]))))
    if steps and steps[-1][1]==(Counter(),key(goals)):return steps
