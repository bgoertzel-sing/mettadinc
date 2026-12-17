# WX-RATARITH probe helper (used by probe_ls_import.sh): rename names in live_memory.metta lines 280-342 with an L prefix; writes ./live_memory.metta
import re,sys
L=open(sys.argv[1]).read().split('\n')
names=sys.argv[2].split(',')
for i in range(279,342):
    for n in names:
        L[i]=re.sub(r'(?<=[\s(])'+re.escape(n)+r'(?=[\s)])','L'+n,L[i])
open('live_memory.metta','w').write('\n'.join(L))
