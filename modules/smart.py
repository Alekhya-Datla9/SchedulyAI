from datetime import datetime,date,timedelta
from uuid import uuid4
from copy import deepcopy
from .agent import ToolBudget
from .calendar_tools import event_conflicts,find_free_slots

def now(): return datetime.now()
def event(title,kind,slot,subject=''):
    return dict(id=uuid4().hex,title=title,type=kind,subject=subject,protected=kind not in ('study','mock'),status='planned',**slot)
def score(s,day):
    return (6-int(s['readiness']))*10/(1+max(0,(date.fromisoformat(s['deadline'])-day).days))
def slots(day,minutes,events,p):
    return [s for s in find_free_slots(day.isoformat(),minutes,events,p['start'],p['end']) if datetime.fromisoformat(s['date']+'T'+s['start'])>now()]
def choose(events,p,subjects,days=7,mock=True,revision=False):
    work=deepcopy(events); added=[]; notes=[]; counts={s['subject']:0 for s in subjects}; today=date.today()
    for offset in range(days):
        day=today+timedelta(days=offset); remaining=p['minutes']-sum(duration(e) for e in work if e['date']==day.isoformat() and e['type'] in ('study','mock'))
        if mock and day.weekday()==p['mock_day'] and not any(e['type']=='mock' and date.fromisoformat(e['date']).isocalendar()[:2]==day.isocalendar()[:2] for e in work):
            available=slots(day,p['mock_minutes'],work,p)
            if available and remaining>=p['mock_minutes']:
                e=event('Weekly mock test','mock',available[0]); work.append(e); added.append(e); remaining-=p['mock_minutes']
            else: notes.append(f'{day}: no room for mock test')
        while remaining>=p['session']:
            eligible=[s for s in subjects if day<=date.fromisoformat(s['deadline'])]
            if not eligible: break
            ranked=sorted(eligible,key=lambda s:score(s,day)/(1+counts[s['subject']]),reverse=True)
            available=slots(day,p['session'],work,p)
            if not available: break
            s=ranked[0]; chosen=available[-1] if p['preference']=='Evening' else available[0]
            e=event(('Revision: ' if revision else 'Study: ')+s['subject'],'study',chosen,s['subject']); work.append(e); added.append(e); counts[s['subject']]+=1; remaining-=p['session']
    return added,notes

def duration(e): return int((datetime.fromisoformat(e['date']+'T'+e['end'])-datetime.fromisoformat(e['date']+'T'+e['start'])).total_seconds()/60)
def clashes(events):
    return [(a['title'],b['title']) for i,a in enumerate(events) for b in events[i+1:] if event_conflicts(a,[b])]
def repair(events,p,ids):
    work=deepcopy(events); notes=[]
    for eid in ids:
        e=next(x for x in work if x['id']==eid)
        if e['protected'] or e['status']=='completed': raise ValueError('Cannot move protected or completed event')
        others=[x for x in work if x['id']!=eid]; found=None
        for offset in range(14):
            day=max(date.today(),date.fromisoformat(e['date']))+timedelta(days=offset)
            if sum(duration(x) for x in others if x['date']==day.isoformat() and x['type'] in ('study','mock'))+duration(e)>p['minutes']: continue
            available=slots(day,duration(e),others,p)
            if available: found=available[0]; break
        if not found: raise ValueError('No recovery slot within 14 days; no changes made')
        notes.append(f"Moved {e['title']} from {e['date']} {e['start']} to {found['date']} {found['start']}"); e.update(found,status='planned')
    return work,notes

def run(events,p,subjects,action,extra=None):
    b=ToolBudget(); original=b.call('observe_calendar',deepcopy,events); notes=[]
    try:
        if action in ('plan','revision'):
            ranked=b.call('rank_subjects',sorted,subjects,key=lambda s:score(s,date.today()),reverse=True)
            added,notes=b.call('allocate_sessions',choose,original,p,ranked,7 if action=='plan' else 1,action=='plan',action=='revision'); proposed=original+added
        elif action=='commitment':
            conflicts=b.call('detect_new_event_clashes',event_conflicts,extra,original)
            if any(e['protected'] or e['status']=='completed' for e in conflicts): raise ValueError('Conflicts with a protected or completed event')
            proposed,notes=b.call('reschedule_affected_sessions',repair,original+[extra],p,[e['id'] for e in conflicts])
        elif action=='recover': proposed,notes=b.call('recover_sessions',repair,original,p,extra)
        else: raise ValueError('Unknown action')
        if b.call('validate_calendar',clashes,proposed): raise ValueError('Unresolved calendar clashes')
        return dict(before=original,after=proposed,notes=notes,budget=b,error=None)
    except Exception as exc: return dict(error=str(exc),budget=b)

def approve(proposal,current,accepted):
    b=proposal['budget']
    if not accepted: return current
    if b.call('check_calendar_version',lambda:current!=proposal['before']): raise ValueError('Calendar changed; regenerate proposal')
    if b.call('final_validation',clashes,proposal['after']): raise ValueError('Calendar clashes')
    return b.call('commit_calendar',deepcopy,proposal['after'])
