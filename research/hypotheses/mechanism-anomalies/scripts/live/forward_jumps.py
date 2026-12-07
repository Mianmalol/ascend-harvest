import os
import numpy as np, pandas as pd
np.set_printoptions(linewidth=220, precision=2, suppress=True)
D = {d: pd.read_parquet(f'day_{d}.parquet') for d in range(22, 37)}
main = {'CARROT': 'fwd_CARROT_45', 'POTATO': 'fwd_POTATO_49', 'BROCCOLI': 'fwd_BROCCOLI_53'}
def jumps(d, col, c, thr):
    f=D[d][col].values; s=D[d][c].values; b=f-s
    db=np.diff(b, prepend=b[0])
    idx=np.where(np.abs(db)>thr)[0]
    # merge adjacent
    keep=[]; last=-10
    for i in idx:
        if i-last>3: keep.append(i)
        last=i
    return np.array(keep), db, f, s
for c,col in main.items():
    thr = {'CARROT':6,'POTATO':4,'BROCCOLI':6}[c]
    for name,days in (('fit 22-29',range(22,30)),('chk 30-36',range(30,37))):
        n=0; sizes=[]; paths=[]; pre=[]
        Hs=[1,5,20,50,100,300,1000]
        for d in days:
            idx,db,f,s=jumps(d,col,c,thr)
            for i in idx:
                if i<300 or i+1001>=len(f): continue
                j=db[i]; sg=np.sign(j); sizes.append(abs(j)); n+=1
                paths.append([sg*(f[i+h]-f[i]) for h in Hs]); pre.append([sg*(f[i-1]-f[i-1-h]) for h in (20,100,300)])
        sizes=np.array(sizes); paths=np.array(paths); pre=np.array(pre)
        print(c, name, 'thr', thr, 'jumps/day %.1f'%(n/len(list(days))), 'size mean %.1f median %.1f max %.1f'%(sizes.mean(), np.median(sizes), sizes.max()))
        print('   signed fwd move AFTER the jump tick at', Hs, ':', paths.mean(axis=0), ' se at 300: %.2f'%(paths[:,5].std()/np.sqrt(n)))
        print('   signed fwd move BEFORE (last 20,100,300):', pre.mean(axis=0))
# are CARROT and POTATO jumps simultaneous; and BROCCOLI?
d=25
ic,_,_,_=jumps(d,'fwd_CARROT_45','CARROT',6); ip,_,_,_=jumps(d,'fwd_POTATO_49','POTATO',4); ib,_,_,_=jumps(d,'fwd_BROCCOLI_53','BROCCOLI',6)
print('day 25 jump ticks CARROT', len(ic), 'POTATO', len(ip), 'shared(+-2)', sum(np.min(np.abs(ip-i))<=2 for i in ic), 'BROCCOLI', len(ib), 'shared with CARROT', sum(np.min(np.abs(ic-i))<=2 for i in ib))
# waiting times
w=np.concatenate([np.diff(jumps(d,'fwd_CARROT_45','CARROT',6)[0]) for d in range(22,30)])
print('CARROT waits between jumps: mean %.0f median %.0f sd %.0f (exponential: sd=mean, median=0.69 mean)'%(w.mean(), np.median(w), w.std()))
