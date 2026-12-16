import sys, json, loop
boss=sys.argv[1]; T=int(sys.argv[2]); n=int(sys.argv[3]); tl=int(sys.argv[4]); hint=sys.argv[5] if len(sys.argv)>5 else ''
H={'L0':[['Wind Release','Chakra Overflow','Chakra Pill II'],['Fire Release','Fire Release: Inferno','Saki'],['Gaze into Yomi','Lightning Release']],
   'R8':[['Phantom Step','Seal of Nullification',"Colored Jewel of the Dragon's Neck"],['Prismatic Infusion','Limit Breaker','Saki'],['Quantum Overdrive','Chakra Overflow','Paper Bombs'],['Lunar Descent','Crimson Surge'],['Clear','Chakra Pill II','Elemental Kunai'],['Enjin','Fire Release: Inferno','Chakra Pill'],['Paper Bombs','Saki',"Dragon King's Impact"],['Bonecrusher Kick','Ink of the Void']]}
S={'R7':[['Chakra Pill','Paper Bombs','Chakra Pill II','Phantom Step'],['Enjin','Prismatic Infusion','Infernal Ascension'],["Dragon King's Impact","Colored Jewel of the Dragon's Neck",'Elemental Kunai'],['Chakra Overflow','Saki','Fire Release: Inferno'],['Limit Breaker','Quantum Overdrive','Chakra Pill II'],['Rending Slash','Lunar Descent'],[]]}
import os
starts=[S[x] for x in os.environ.get('RS_STARTS','').split(',') if x]
guide=float(os.environ.get('RS_GUIDE','0.5'))
fb=('Gaze into Yomi',) if boss=='kings' else ()
r=loop.solve(boss,T,n=n,time_limit=tl,hints=[H[hint]] if hint else [],forbid=fb,starts=starts,guide=guide,log=lambda s: print(s,flush=True))
r['state']={k:v for k,v in r['state'].items() if k!='misses'}
print(json.dumps(r,default=str))
