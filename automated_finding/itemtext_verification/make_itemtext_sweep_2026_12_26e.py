# Builds the seven item text tables of the 2026-12-26e batch from the cached source files (run the data scripts first; run from automated_finding/).
import pandas as pd,csv,pyreadstat,sys,re
C="table section_id item instrument language instructions section_prompt item_text correct_response option_text resp instructions_translated section_prompt_translated item_text_translated option_text_translated".split()
R='runs/raw_cache/'
def out(t,inst,lang,stems,opts,prompt=None,ins=None,secs=None):
    d=pd.read_csv(f'irw_output/{t}.csv',low_memory=False); assert set(d.item)==set(stems),(set(d.item)^set(stems)); rows=[]
    for k,(i,s) in enumerate(stems.items()):
        o=opts(i) if callable(opts) else opts
        for r,x in o.items(): rows.append({'table':t,'section_id':f'{t}_{secs(i) if secs else 1}','item':i,'instrument':inst,'language':lang,'instructions':ins,'section_prompt':prompt(i) if callable(prompt) else prompt,'item_text':s,'option_text':x,'resp':r})
    pd.DataFrame(rows,columns=C).to_csv(f'itemtext_output/{t}__items.csv',index=False,quoting=csv.QUOTE_NONNUMERIC,na_rep='NA'); print(t,len(stems),len(rows))
def lab(p): 
    _,m=pyreadstat.read_sav(p,metadataonly=True); return m.column_names_to_labels,m.variable_value_labels
L,V=lab(R+'bourbonnais_2026_cybervictim/03_Cybervic1_Wide_Final.sav')
out('bourbonnais_2026_acme','Affective and Cognitive Measure of Empathy (ACME)','English',{f'ACME_{i}':L[f'ACME_{i}'].replace('ACME: ','').strip() for i in range(1,37)},{int(k):v.rstrip('12345') for k,v in V['ACME_1'].items()})
L,V=lab(R+'stavropoulos_2020_gaming/IGRG3.sav')
out('stavropoulos_2020_dass21','Depression Anxiety Stress Scales, 21-item form (DASS-21)','English',{f'DASS_Q{i}':re.sub(r'\s+',' ',L[f'DASS_Q{i}'].replace('\xa0',' ')).strip() for i in range(1,22)},{int(k):v for k,v in V['DASS_Q1'].items()})
d=pd.read_excel(R+'marino_2026_ai_teaching/Respuestas_al_cuestionario.xlsx',nrows=1)
st={'P'+m[1]:re.sub(r'\s+',' ',m[2]).strip() for c in d.columns if (m:=re.match(r'(\d+)\. (Mi docente.*)',str(c)))}
out('marino_2026_ai_teaching',"Perception of teachers' pedagogical use of artificial intelligence, study questionnaire",'Spanish',st,{1:'Totalmente en desacuerdo',2:'En desacuerdo',3:'Ni de acuerdo ni en desacuerdo',4:'De acuerdo',5:'Totalmente de acuerdo'})
d=pd.read_excel(R+'wojnarowska_2026_consumption/Survey_Generation_Z.xlsx'); col=[str(c) for c in d.columns]
def pick(start):
    r=[]
    for c in col:
        if c.startswith(start): m=re.match(r'(.*?):\s*\[?([^\[]*)\]$',c); r.append((m[1].rstrip('?:')+('?' if '?' in m[1] or 'How' in m[1] else ''),m[2].strip()))
    return r
A=pick('How often do you consume each'); B=pick('When you personally go grocery'); D=pick('How much do you agree with the following'); E=pick('How much do you agree with these')
print(A[0],B[1],D[0],E[0]); raw={x for c in col if c.startswith('How much do you agree') for x in d[c].dropna().str.strip().unique()}; f={x for c in col if c.startswith('How often do you consume each') for x in d[c].dropna().str.strip().unique()}; print(raw,f)
F={int(k):next(x for x in f if x.lower()==v) for k,v in enumerate(['never','rarely','sometimes','often','always'],1)}
mid=[x for x in raw if x.lower() not in('strongly disagree','disagree','agree','strongly agree')][0]
G={1:'Strongly disagree',2:'Disagree',3:mid,4:'Agree',5:'Strongly agree'}
I='Food consumption and purchasing survey of Generation Z, study questionnaire'
out('wojnarowska_2026_food_eaten',I,'English',{f'eat{i}':a[1] for i,a in enumerate(A,1)},F,A[0][0])
out('wojnarowska_2026_food_bought',I,'English',{f'buy{i}':a[1] for i,a in enumerate(B,1)},F,B[0][0])
out('wojnarowska_2026_food_attitudes',I,'English',{**{f'driver{i}':a[1] for i,a in enumerate(D,1)},**{f'sustain{i}':a[1] for i,a in enumerate(E,1)}},G,lambda i:(D if i[0]=='d' else E)[0][0],secs=lambda i:1 if i[0]=='d' else 2)
T="""T1.1 Engage with students in a motivating and supportive way
T1.3 Create a safe, motivating and inclusive learning climate
T1.5 Clearly communicate goals, the subject matter and how to proceed to students
T1.7 Support students in reflection and development of learning strategies
T1.9 Support and mentor students in their personal and academic development
T2.2 Define learning goals for a course
T2.4 Compose teaching and learning materials for a course
T2.6 Align the design of a course with other courses in a program
T3.2 Give feedback on student performance
T3.4 Develop full exams for a course (e.g. entire test or assignment)
T4.1 Engage with all relevant stakeholders in a course (e.g. students, teachers, community partners, program director, etc.)
T4.3 Carry out evaluations and quality assurance for a course
T4.5 Support my colleagues in their teaching-related development
T4.7 Realise innovation of education within a course
T5.2 Apply knowledge, theories and models about teaching and learning to my own teaching practice
T5.4 Engage in educational research to contribute to the knowledge base about teaching and learning
T1.2 Steer student behavior during class
T1.4 Ensure that my classes proceed in a well-organized, smooth manner
T1.6 Stimulate active learning during class
T1.8 Adapt to different student levels and needs during teaching
T2.1 Use evaluations and other information for designing a course
T2.3 Design learning activities for a course
T2.5 Align learning goals, learning activities and assessment for a course
T3.1 Accurately assess student performance
T3.3 Develop parts of exams (e.g. an exam question)
T3.5 Be responsible for how students will be assessed in a course
T4.2 Coordinate and organize a course
T4.4 Participate in and contribute to education-related committees and fora
T4.6 Contribute to policy and culture related to education
T5.1 Gain and maintain an understanding of educational theories and models
T5.3 Engage in practice-based research to improve my own or colleagues' teaching practices
T5.5 Share and disseminate my ideas and knowledge about teaching and learning"""
st=dict(sorted((x.split(' ',1)[0]+'_SE',x.split(' ',1)[1]) for x in T.split('\n')))
out('vandijk_2022_teacher_efficacy','University teachers\' self-efficacy in teacher tasks (van Dijk et al. 2022)','English',st,{1:'Not confident',2:'Slightly confident',3:'Somewhat confident',4:'Quite confident',5:'Completely confident'},'Right now in your present situation, how confident are you in your capabilities to carry out the following tasks?','This question concerns your level of confidence in your capabilities to carry out a variety of teacher tasks. In these tasks, the word "class" is used for any single teaching session, for example a lecture, work group or practical.')
