import streamlit as st
import pandas as pd
from datetime import date,datetime,timedelta,time
from modules.smart import *
from modules.resources import search_resources
from modules import accounts
import json
from pathlib import Path
import streamlit.components.v1 as components
import copy
import os
from dotenv import load_dotenv
load_dotenv()
import time as clock
st.set_page_config(page_title='SchedulyAI',page_icon='🌙',layout='wide')
st.markdown("""<style>[data-testid="stMetric"]{background:linear-gradient(135deg,#18243b,#111a2e);border:1px solid #334765;border-radius:20px;padding:20px;} [data-testid="stSidebar"]{border-right:1px solid #a5b4fc44;} .block-container{max-width:1200px;padding-top:2rem;} [data-testid="stSidebar"]{background:#10192b;} h1{color:#a5b4fc;} div.stButton > button{border-radius:12px;} [data-testid="stForm"]{background:#141f33;border-radius:20px;padding:24px;} </style>""",unsafe_allow_html=True)
S=st.session_state
storage=components.declare_component('study_browser_storage',path=str(Path(__file__).parent/'browser_storage'))
result=storage(write=S.get('storage_write'),key='browser_storage',default=None)
if result is None:
    st.info('Loading your browser workspace…'); st.stop()
if result.get('error'):
    st.error('Browser storage unavailable: '+result['error']); st.stop()
if 'users' not in S: S.users=copy.deepcopy(result['users'])
def flush():
    S.storage_write=copy.deepcopy(S.users)

if not S.get('user'):
    st.title('SchedulyAI | Your learning dashboard')
    if S.pop('signup_notice',False): st.success('Account created. Open the Log in tab.')
    st.caption('Plan smarter • Build consistency • Achieve your goals')
    left,right=st.columns([1,1])
    with left:
        st.subheader('Make time for what matters')
        st.write('Adaptive schedules, exam preparation, weekly mock tests and focused learning for students and working professionals.')
    with right:
        login_tab,signup_tab=st.tabs(['Log in','Create account'])
        with login_tab:
            with st.form('login'):
                u=st.text_input('Username'); pw=st.text_input('Password',type='password')
                if st.form_submit_button('Log in',type='primary'):
                    if clock.monotonic()<S.get('retry_after',0): st.error('Please wait before retrying.')
                    elif accounts.login(S.users,u,pw):
                        S.user=u.strip().lower(); st.rerun()
                    else:
                        S.retry_after=clock.monotonic()+3; st.error('Invalid username or password.')
        with signup_tab:
            with st.form('signup'):
                name=st.text_input('Full name'); email=st.text_input('Email'); u=st.text_input('Choose username'); mode=st.radio('I am a',['Student','Professional']); goal=st.text_input('Learning goal'); pw=st.text_input('Create password (minimum 10 characters)',type='password'); confirm=st.text_input('Confirm password',type='password')
                if st.form_submit_button('Create account'):
                    try:
                        if pw!=confirm: raise ValueError('Passwords do not match.')
                        accounts.register(S.users,u,pw,name,email,mode,goal); flush(); S.signup_notice=True; st.rerun(); st.success('Account created. Open the Log in tab.')
                    except ValueError as exc: st.error(str(exc))
    st.stop()
account=S.users[S.user]
if 'events' not in S and account['state']:
    for k,v in copy.deepcopy(account['state']).items(): S[k]=v
    S.pending=None
if 'events' not in S:
    d=(date.today()+timedelta(days=1)).isoformat(); S.events=[event('College / work','class',dict(date=d,start='10:00',end='12:00'))]; S.pending=None; S.logs=[]; S.profile=dict(start='08:00',end='21:00',minutes=180,session=45,preference='Morning',mock_day=6,mock_minutes=60); S.subjects=[dict(subject='Data Structures',deadline=(date.today()+timedelta(days=7)).isoformat(),readiness=2),dict(subject='Generative AI',deadline=(date.today()+timedelta(days=10)).isoformat(),readiness=3)]
def persist():
    state=copy.deepcopy({k:S[k] for k in ('events','profile','subjects','logs')})
    if account['state']!=state:
        account['state']=state; flush(); st.rerun()
if not account['state']:
    S.profile['mode']=account['mode']; persist()
st.sidebar.title('SchedulyAI')
st.sidebar.write(account['name'])
st.sidebar.caption(S.profile.get('mode',account['mode']))
if st.sidebar.button('Log out'):
    persist()
    for k in list(S.keys()):
        if k not in ('users','storage_write','browser_storage'): del S[k]
    st.rerun()
st.title('Your learning dashboard')
st.caption('ADAPTIVE STUDY COPILOT  /  Observe → Prioritise → Plan → Validate → Approve')
page=st.sidebar.radio('Workspace',['Overview','My profile','Preferences','AI Copilot','Agent planner','Calendar','Mock tests & reminders','Focus studio','Resources','Activity log'])
def submit(action,extra=None):
    r=run(S.events,S.profile,S.subjects,action,extra); S.logs.append({'calls':r['budget'].calls,'log':r['budget'].log}); S.pending=None if r['error'] else r
    if r['error']: st.error(r['error'])
def table(es):
    if es: st.dataframe(pd.DataFrame(es)[['title','type','date','start','end','status']].sort_values(['date','start']),hide_index=True,use_container_width=True)
    else: st.info('No events yet.')
missed=[e for e in S.events if e['type'] in ('study','mock') and e['status']!='completed' and datetime.fromisoformat(e['date']+'T'+e['end'])<datetime.now()]
if page=='My profile':
    st.subheader('My profile'); st.write('Name:',account['name']); st.write('Username:',S.user); st.write('Email:',account['email']); st.write('Learning goal:',account['goal']); st.write('Mode:',S.profile.get('mode',account['mode']))
elif page=='Overview':
    st.subheader('Welcome, '+account['name'])
    a,b,c,d=st.columns(4); a.metric('Study blocks',sum(e['type']=='study' for e in S.events)); b.metric('Mock tests',sum(e['type']=='mock' for e in S.events)); c.metric('Missed',len(missed)); d.metric('Completed',sum(e['status']=='completed' for e in S.events)); st.subheader('Your upcoming schedule'); table(S.events); st.subheader('Agent recommendations'); st.write('Recover missed sessions' if missed else 'No missed sessions detected. Generate your next weekly plan.'); st.write('Calendar clashes:',clashes(S.events))
elif page=='Preferences':
    st.subheader('Personalise your study strategy'); mode=st.radio('Mode',['Student','Professional'],index=int(S.profile.get('mode')=='Professional'),horizontal=True); p=S.profile
    start=st.time_input('Available from',time.fromisoformat(p['start'])); end=st.time_input('Available until',time.fromisoformat(p['end'])); minutes=st.slider('Daily study budget (minutes)',30,480,p['minutes'],15); session=st.selectbox('Session length',[25,30,45,60,90],index=[25,30,45,60,90].index(p['session'])); pref=st.radio('Preferred time',['Morning','Evening'],index=int(p['preference']=='Evening')); md=st.selectbox('Weekly mock day',list(range(7)),index=p['mock_day'],format_func=lambda x:['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday'][x]); mm=st.slider('Mock duration',30,120,p['mock_minutes'],15)
    df=st.data_editor(pd.DataFrame(S.subjects),num_rows='dynamic',hide_index=True,column_config={'readiness':st.column_config.NumberColumn('Preparation (1 low – 5 high)',min_value=1,max_value=5,step=1),'deadline':st.column_config.TextColumn('Deadline YYYY-MM-DD')})
    if st.button('Save preferences'):
        try:
            subjects=df.to_dict('records'); assert subjects and start<end and all(str(x['subject']).strip() and 1<=int(x['readiness'])<=5 and date.fromisoformat(x['deadline'])>=date.today() for x in subjects); S.subjects=subjects; S.profile=dict(start=start.strftime('%H:%M'),end=end.strftime('%H:%M'),minutes=minutes,session=session,preference=pref,mock_day=md,mock_minutes=mm,mode=mode); persist(); st.success('Saved')
        except Exception: st.error('Enter valid unique subjects, future deadlines, preparation scores and time window.')
elif page=='AI Copilot':
    st.subheader('Your AI study companion')
    st.caption('Gemini + LangGraph • tool selection • human approval')
    key=os.getenv('GOOGLE_API_KEY','')
    if not key:
        try: key=st.secrets.get('GOOGLE_API_KEY','')
        except Exception: pass
    model=os.getenv('GEMINI_MODEL','gemini-2.5-flash')
    if not key: st.info('Set GOOGLE_API_KEY in .env or Streamlit secrets. Manual planner remains available.')
    request=st.text_area('What would you like to do?',placeholder='I have an extra class tomorrow from 10 to 11 AM. Rearrange my plan.')
    if st.button('Ask SchedulyAI',type='primary',disabled=not key or not request.strip() or bool(S.pending)):
        try:
            from modules.copilot import chat
            with st.spinner('Agent is reviewing your request…'):
                answer,proposal,budget=chat(request,S.events,S.profile,S.subjects,key,model)
            S.copilot_answer=answer; S.pending=proposal; S.logs.append({'calls':budget.calls,'log':budget.log})
        except Exception as exc: S.copilot_answer='Agent request failed. Check API key, model availability and quota. '+type(exc).__name__
    if S.get('copilot_answer'): st.write(S.copilot_answer)
elif page=='Agent planner':
    st.subheader('Autonomous planning agent'); st.dataframe(pd.DataFrame([dict(subject=x['subject'],priority=round(score(x,date.today()),2)) for x in sorted(S.subjects,key=lambda x:score(x,date.today()),reverse=True)]),hide_index=True)
    if st.button('Generate 7-day adaptive plan',type='primary'): submit('plan')
    if st.button('Last-minute revision today'): submit('revision')
    if st.button('Recover all missed sessions',disabled=not missed): submit('recover',[e['id'] for e in missed])
elif page=='Calendar':
    table(S.events); st.subheader('Add a new commitment — agent resolves clashes'); title=st.text_input('Event title'); kind=st.selectbox('Type',['class','exam','work','personal']); day=st.date_input('Date'); start=st.time_input('Start',time(10)); end=st.time_input('End',time(11));
    if st.button('Analyse and propose change'):
        if title.strip() and start<end: submit('commitment',event(title,kind,dict(date=day.isoformat(),start=start.strftime('%H:%M'),end=end.strftime('%H:%M'))))
        else: st.error('Enter a title and valid times')
    choices={e['id']:e for e in S.events if e['type'] in ('study','mock') and e['status']!='completed'}
    if choices:
        eid=st.selectbox('Session to mark completed',list(choices),format_func=lambda x:choices[x]['title']+' '+choices[x]['date']+' '+choices[x]['start']);
        if st.button('Confirm completion'): choices[eid]['status']='completed'; persist(); st.rerun()
elif page=='Mock tests & reminders':
    st.subheader('Weekly mock tests'); tests=[e for e in S.events if e['type']=='mock']; table(tests); lead=st.slider('Reminder lead time (minutes)',15,1440,60,15)
    for e in tests:
        delta=(datetime.fromisoformat(e['date']+'T'+e['start'])-datetime.now()).total_seconds()/60
        if e['status']!='completed' and 0<=delta<=lead: st.warning(f"Mock test starts in {int(delta)} minutes")
    st.caption('Reminders are in-app when this page is open or refreshed. Export calendar for external reminders.')
    lines=['BEGIN:VCALENDAR','VERSION:2.0','PRODID:-//StudySync//EN']
    for e in tests:
        stamp=lambda t:e['date'].replace('-','')+'T'+t.replace(':','')+'00'
        lines+=['BEGIN:VEVENT','UID:'+e['id']+'@studysync','DTSTAMP:'+datetime.utcnow().strftime('%Y%m%dT%H%M%SZ'),'DTSTART:'+stamp(e['start']),'DTEND:'+stamp(e['end']),'SUMMARY:Weekly mock test','BEGIN:VALARM',f'TRIGGER:-PT{lead}M','ACTION:DISPLAY','DESCRIPTION:Mock test reminder','END:VALARM','END:VEVENT']
    st.download_button('Export mock tests (.ics)','\r\n'.join(lines+['END:VCALENDAR','']),file_name='mock-tests.ics',mime='text/calendar')
elif page=='Focus studio':
    focus=st.number_input('Focus minutes',5,120,25); rest=st.number_input('Break minutes',1,30,5)
    if st.button('Start focus'): S.timer=(datetime.now()+timedelta(minutes=focus),'Focus')
    if st.button('Start break'): S.timer=(datetime.now()+timedelta(minutes=rest),'Break')
    if st.button('Stop'): S.pop('timer',None)
    @st.fragment(run_every=1)
    def timer():
        if 'timer' in S:
            end,phase=S.timer; left=max(0,int((end-datetime.now()).total_seconds())); st.metric(phase,f'{left//60:02}:{left%60:02}');
            if left==0: st.success('Session finished!')
    timer()
elif page=='Resources':
    st.subheader('Free learning library')
    subject=st.selectbox('Choose a learning area',['All','Data Structures','Python','Web Development','AI & Machine Learning','Mathematics','SQL','Professional Skills'])
    for r in search_resources(subject):
        with st.container(border=True):
            st.write(r['title']); st.caption(r['description']); st.link_button('Open free resource',r['url'])
elif page=='Activity log':
    for i,b in enumerate(S.logs):
        with st.expander(f"Run {i+1} • {b['calls']}/10 tools",expanded=True): st.dataframe(pd.DataFrame(b['log']),hide_index=True)
if S.pending:
    st.divider(); st.subheader('Human approval required'); r=S.pending; old={e['id']:e for e in r['before']}; changed=[e for e in r['after'] if old.get(e['id'])!=e]; table(changed); st.write('\n'.join(r['notes'])); st.caption(f"Tools used: {r['budget'].calls}/10. Nothing is changed until approval.")
    a,b=st.columns(2)
    if a.button('Approve changes',type='primary'):
        try: S.events=approve(r,S.events,True); S.logs.append({'calls':r['budget'].calls,'log':copy.deepcopy(r['budget'].log)}); S.pending=None; persist(); st.rerun()
        except Exception as exc: S.pending=None; st.error(str(exc))
    if b.button('Reject proposal'): S.pending=None; st.rerun()

persist()
