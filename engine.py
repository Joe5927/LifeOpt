import math
from ortools.sat.python import cp_model
SLOT=15
CATEGORIES=['工作','學習','生活','健康','家務','休閒','興趣','交通','睡眠']
DEFAULTS={'早餐':30,'午餐':45,'晚餐':60,'洗澡':30,'刷牙洗臉':15,'洗衣服':30,'運動':60,'整理房間':30}
MODES={'工作':70,'平衡':50,'自由':30}
def solve(tasks,fixed,prefs,days,mode,travel=0):
    H=96*days; m=cp_model.CpModel(); intervals=[]; rows=[]; choices=[]; scores=[]; benefits=[]; work=[]; leisure=[]
    wake=prefs['wake']; sleep=prefs['sleep']; free=prefs['free']; blocked=set()
    for day in range(days):
        for s in range(96):
            awake=(wake<=s<sleep) if wake<sleep else (s>=wake or s<sleep)
            if not awake: blocked.add(day*96+s)
    occupied=set()
    for f in fixed:
        a,b=f['start'],f['end']
        if not 0<=a<b<=H: return {'status':'固定行程超出範圍','rows':[],'missing':[]}
        if occupied.intersection(range(a,b)): return {'status':'固定行程重疊','rows':[],'missing':[]}
        occupied.update(range(a,b)); rows.append(dict(f))
    if occupied & blocked: return {'status':'固定行程與睡眠衝突','rows':[],'missing':[]}
    blocked |= occupied
    # Reserve travel before fixed events with a destination, using per-event estimate.
    for f in fixed:
        d=math.ceil(f.get('travel',travel if f.get('location') else 0)/15)
        if d:
            a,b=f['start']-d,f['start']
            if a<0 or blocked.intersection(range(a,b)): return {'status':'交通時間與既有行程衝突','rows':[],'missing':[]}
            blocked.update(range(a,b)); rows.append({'name':'前往 '+f['name'],'category':'交通','start':a,'end':b})
    usage=[[] for _ in range(H)]
    for i,t in enumerate(tasks):
        duration=math.ceil(t['duration']/15); y=m.NewBoolVar(f'y{i}'); choices.append((t,y,[]))
        if t.get('required'): m.Add(y==1)
        # Splittable tasks use 15-minute pieces; all pieces must be scheduled or none.
        lengths=[1]*duration if t.get('split') else [duration]
        prev=None
        for k,d in enumerate(lengths):
            candidates=[]; starts=[]
            for a in range(max(0,t.get('earliest',0)),min(H,t.get('deadline',H))-d+1):
                if a//96!=(a+d-1)//96 or any(s in blocked for s in range(a,a+d)): continue
                x=m.NewBoolVar(f'x{i}_{k}_{a}'); candidates.append(x); starts.append(a*x)
                choices[-1][2].append((x,a,d))
                for s in range(a,a+d): usage[s].append(x)
                score=0
                for p in prefs.get('periods',[]):
                    if p['category']==t['category']:
                        score+=sum(p['weight'] for s in range(a,a+d) if p['start']<=s%96<p['end'])
                scores.append(score*x)
            m.Add(sum(candidates)==y)
            start=sum(starts)
            if prev is not None: m.Add(start>=prev+1).OnlyEnforceIf(y)
            prev=start
        benefits.append(t['priority']*y)
        if t['category'] in ['工作','學習']: work.append(duration*y)
        if t['category'] in ['休閒','興趣']: leisure.append(duration*y)
    for s in range(H): m.Add(sum(usage[s])<=1)
    for day in range(days):
        slots=range(day*96,(day+1)*96); available=sum(s not in blocked for s in slots)
        m.Add(sum(x for s in slots for x in usage[s])<=available-math.ceil(free/15))
    W=sum(work); R=sum(leisure); ratio=MODES[mode]; B=m.NewIntVar(0,100*H,'deviation'); m.AddAbsEquality(B,100*W-ratio*(W+R))
    # Integer-scaled normalized weighted objective (60/30/10).
    pmax=max(1,H*sum(p['weight'] for p in prefs.get('periods',[]))); cmax=max(1,sum(t['priority'] for t in tasks))
    m.Maximize(round(600000/pmax)*sum(scores)+round(300000/cmax)*sum(benefits)-max(1,round(100000/(100*H)))*B)
    
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 15
    status = solver.Solve(m)

    print("========== LifeOpt 模型診斷 ==========")
    print("排程天數：", days)
    print("排程模式：", mode)
    print("目標比例：", ratio)
    print("起床時間 slot：", wake)
    print("睡眠時間 slot：", sleep)
    print("最低自由時間（分鐘）：", free)
    print("封鎖時間（分鐘）：", len(blocked) * SLOT)
    print("偏好設定：", prefs.get('periods', []))
    print("固定行程數量：", len(fixed))
    print("任務數量：", len(tasks))

    for t in tasks:
        print(
            t['name'],
            "分類：", t['category'],
            "時間：", t['duration'],
            "優先度：", t['priority'],
            "必要：", t.get('required'),
            "分段：", t.get('split'),
            "最早：", t.get('earliest', 0),
            "截止：", t.get('deadline', H)
        )

    print("求解狀態：", solver.StatusName(status))
    print("求解時間：", solver.WallTime())
    print("模型變數數量：", len(m.Proto().variables))

    if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        w_value = solver.Value(W)
        r_value = solver.Value(R)

        print("工作學習分鐘：", w_value * SLOT)
        print("休閒興趣分鐘：", r_value * SLOT)
        print("比例偏差 B：", solver.Value(B))
        print("偏好分數：", solver.Value(sum(scores)))
        print("任務完成分數：", solver.Value(sum(benefits)))
        print("目標函數值：", solver.ObjectiveValue())
        print("目標函數上界：", solver.BestObjectiveBound())

        for t, y, parts in choices:
            print(t['name'], "已安排" if solver.Value(y) else "未安排")

    print("=====================================")

    if status not in (cp_model.OPTIMAL,cp_model.FEASIBLE): return {'status':solver.StatusName(status),'rows':[],'missing':[]}
    missing=[]
    for t,y,parts in choices:
        if not solver.Value(y): missing.append({'name':t['name'],'reason':'沒有足夠可行時段，或在目前目標與其他任務取捨下未入選（未單獨驗證）'}); continue
        for x,a,d in parts:
            if solver.Value(x): rows.append({'name':t['name'],'category':t['category'],'start':a,'end':a+d})
    
    w_value = solver.Value(W)
    r_value = solver.Value(R)

    diagnostics = {
        'mode': mode,
        'target_ratio': ratio,
        'days': days,
        'wake_slot': wake,
        'sleep_slot': sleep,
        'minimum_free_minutes': free,
        'blocked_minutes': len(blocked) * SLOT,
        'available_task_minutes': [
            (sum(
                s not in blocked
                for s in range(day * 96, (day + 1) * 96)
            ) - math.ceil(free / SLOT)) * SLOT
            for day in range(days)
        ],
        'task_count': len(tasks),
        'fixed_count': len(fixed),
        'preference_count': len(prefs.get('periods', [])),
        'work_minutes': w_value * SLOT,
        'leisure_minutes': r_value * SLOT,
        'actual_ratio': round(
            100 * w_value / (w_value + r_value), 2
        ) if w_value + r_value > 0 else None,
        'deviation': solver.Value(B),
        'preference_score': solver.Value(sum(scores)),
        'completion_score': solver.Value(sum(benefits)),
        'objective_value': solver.ObjectiveValue(),
        'objective_bound': solver.BestObjectiveBound(),
        'solve_time': solver.WallTime(),
        'variable_count': len(m.Proto().variables),
        'constraint_count': len(m.Proto().constraints),
        'task_details': [
            {
                **t,
                'selected': bool(solver.Value(y))
            }
            for t, y, parts in choices
        ]
    }

    return {
        'status': solver.StatusName(status),
        'rows': sorted(rows, key=lambda r: r['start']),
        'missing': missing,
        'diagnostics': diagnostics
    }

