# речь задаёт время: T ролика -> t старой раскадровки (story.js). Пишет plan.js
import wave,json
d=[(lambda w:w.getnframes()/w.getframerate())(wave.open(f'vw/{i:02d}.wav')) for i in range(26)]
S=[0]*26; K=[(0,0)]; T=.9
for i in range(5): S[i]=T; T+=d[i]+(.55 if i<4 else .1)
K+=[(S[2]-.6,5.55),(T,5.8)]
# строка: t начала, t конца; свободный ход не быстрее 1.12
R=[(5,18.2,23.4),(6,23.6,28.3),(7,28.8,33.2),(8,33.4,39.3),(9,40,49.4),(10,50.3,58.3),(11,59.2,66.8),(12,68.6,80.4),(13,85.6,94),(14,97.3,106),(15,106.3,111.9),(16,112.5,118.4),(17,118.9,125.2),(18,126.5,138),(19,140.6,149.4),(20,151,164.5),(21,165.8,174.4)]
t=5.8
for i,a,b in R:
    T+=(a-t)/1.12; S[i]=T; K.append((T,a)); T+=max(d[i]+.35,(b-a)/1.12); K.append((T,b)); t=b
S[22]=T+(181.2-t)/1.12; K.append((S[22],181.2)); T=S[22]+d[22]+.5
for i in (23,24,25): S[i]=T; T+=d[i]+.5
END=round(T+2.6,1); K.append((END,191))
open('plan.js','w').write('export const PLAN='+json.dumps(dict(END=END,S=[round(x,3) for x in S],D=[round(x,3) for x in d],K=[[round(a,3),b] for a,b in K],CUE=dict(a1=1.3,a2=5.9,a3=8.6,n1=3.2,n2=7.1,n3=10.9,f=[1.5,4.6,6.6,8.8,11.2],p=[.2,4.1,6.9,9.6]))))
print(END,[(round(a,1),b) for a,b in K]); print([round(x,1) for x in S])
