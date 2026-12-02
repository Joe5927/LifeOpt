import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import datetime,timedelta,time
from engine import *
from storage import register,login,load,save
from services import ai_task,route_minutes
st.set_page_config(page_title='LifeOpt',layout='wide'); st.title('LifeOpt 智慧生活排程')
if 'user' not in st.session_state:
    email=st.text_input('電子郵件', key='login_email')
    pw=st.text_input('密碼（至少10字元）',type='password',key='login_password')
    a,b=st.columns(2)
    if a.button('登入'):
        try:
            user_id=login(email,pw)
        except Exception:
            st.error('登入失敗：請確認電子郵件已驗證、密碼正確及連線正常。')
        else:
            st.session_state.user=user_id
            st.rerun()
    if b.button('註冊'):
        try:
            register(email,pw)
        except Exception:
            st.error('註冊失敗：請確認電子郵件格式、密碼至少10字元及服務額度。')
        else:
            st.info('若註冊成功，請依電子郵件驗證指示完成驗證，再登入。若已註冊，請直接登入。')
    st.stop()
user=st.session_state.user
if st.sidebar.button('登出'):
    from storage import logout
    try:
        logout()
    except Exception:
        pass
    st.session_state.clear(); st.rerun()
if 'data' not in st.session_state:
    try:
        st.session_state.data=load(user)
    except Exception:
        st.error('無法讀取雲端資料，請重新登入或檢查資料庫設定。')
        st.stop()
d=st.session_state.data
for k,v in {'defaults':DEFAULTS.copy(),'tasks':[],'fixed':[],'periods':[],'categories':CATEGORIES.copy(),'result':None,'wake':32,'sleep':0,'free':60,'mode':'平衡'}.items(): d.setdefault(k,v)
def persist():
    try:
        save(user,d)
    except Exception:
        st.error('雲端資料儲存失敗，請確認網路或重新登入。尚未確認本次變更已儲存。')
        st.stop()
def slot(day,t): return day*96+t.hour*4+t.minute//15
def tm(label,value=time(9),key=None): return st.time_input(label,value,step=900,key=key)
startdate=st.sidebar.date_input('排程起始日期'); days=st.sidebar.radio('範圍',[1,7],format_func=lambda x:'單日' if x==1 else '每週'); H=days*96
names=[str(startdate+timedelta(days=i)) for i in range(days)]
tabs=st.tabs(['1 生活事項','2 行程','3 分類','4 偏好','5 AI 助理','6 交通','7 模式','8 最佳化','9 結果'])
with tabs[0]:
    for n,v in list(d['defaults'].items()): d['defaults'][n]=st.number_input(n,1,1440,int(v),key='default'+n)
    selected=st.multiselect('每天加入的生活事項',list(d['defaults']))
    if st.button('加入所選生活事項'):
        for day in range(days):
            for n in selected:
                t=dict(name=n,duration=d['defaults'][n],category='健康' if n=='運動' else '生活',priority=5,required=True,split=False,earliest=day*96,deadline=(day+1)*96)
                if t not in d['tasks']: d['tasks'].append(t)
        persist(); st.success('已加入')
    if st.button('儲存生活時間'): persist()
    if st.button('恢復預設'): d['defaults']=DEFAULTS.copy(); persist(); st.rerun()
with tabs[1]:
    with st.form('fixed'):
        n=st.text_input('固定行程名稱'); day=st.selectbox('日期',range(days),format_func=lambda x:names[x]); a=tm('開始'); b=tm('結束',time(10)); cat=st.selectbox('分類',d['categories']); loc=st.text_input('目的地'); repeat=st.checkbox('每週重複（依星期）'); tr=st.number_input('預留交通分鐘',0,600,0)
        if st.form_submit_button('新增固定行程'):
            if n and a<b and a.minute%15==b.minute%15==0:
                d['fixed'].append(dict(name=n,start=slot(day,a),end=slot(day,b),category=cat,location=loc,travel=tr,repeat=repeat,weekday=(startdate.weekday()+day)%7,date=names[day])); persist()
            else: st.error('請輸入有效名稱與15分鐘對齊的同日時間')
    with st.form('task'):
        n=st.text_input('彈性任務名稱'); dur=st.number_input('分鐘',1,10080,60); cat=st.selectbox('任務分類',d['categories']); pri=st.slider('優先度',1,5,3); req=st.checkbox('必做'); split=st.checkbox('允許分段'); early=st.number_input('最早開始格',0,H-1,0); deadline=st.number_input('截止格（不含）',1,H,H)
        if st.form_submit_button('新增彈性任務'):
            if n and early<deadline: d['tasks'].append(dict(name=n,duration=dur,category=cat,priority=pri,required=req,split=split,earliest=early,deadline=deadline)); persist()
            else: st.error('資料不合法')
    for kind in ['fixed','tasks']:
        st.write(kind)
        edited=st.data_editor(pd.DataFrame(d[kind]),key='edit'+kind,num_rows='fixed') if d[kind] else None
        if edited is not None and st.button('儲存修改 '+kind): d[kind]=edited.to_dict('records'); persist(); st.rerun()
        if d[kind]:
            idx=st.selectbox('選擇刪除',range(len(d[kind])),format_func=lambda i:d[kind][i]['name'],key='del'+kind)
            if st.button('刪除 '+kind): d[kind].pop(idx); persist(); st.rerun()
with tabs[2]:
    st.write(d['categories']); cat=st.text_input('新分類')
    if st.button('新增分類') and cat.strip() and cat not in d['categories']: d['categories'].append(cat); persist(); st.rerun()
with tabs[3]:
    d['wake']=slot(0,tm('起床',time(d['wake']//4,d['wake']%4*15))); d['sleep']=slot(0,tm('睡覺',time(d['sleep']//4,d['sleep']%4*15))); d['free']=st.number_input('每天最低自由分鐘',0,1440,int(d['free']))
    cat=st.selectbox('偏好分類',d['categories']); a=tm('偏好開始',time(17)); b=tm('偏好結束',time(19)); weight=st.slider('重要程度',1,5,3)
    if st.button('新增偏好') and a<b: d['periods'].append(dict(category=cat,start=slot(0,a),end=slot(0,b),weight=weight)); persist()
    st.write(d['periods'])
    if st.button('清除偏好'): d['periods']=[]; persist(); st.rerun()
    if st.button('儲存偏好'): persist()

with tabs[4]:
    import json

    key = st.text_input(
        'Gemini API key',
        type='password'
    )

    model = st.text_input(
        '模型名稱',
        'gemini-3.5-flash-lite'
    )

    text = st.text_area('描述任務')
    audio = st.audio_input('錄音')

    if st.button('AI 解析'):
        try:
            result = ai_task(
                key,
                model,
                text,
                audio.getvalue() if audio else None
            )

            # 統一轉換為 Dictionary
            if isinstance(result, list):
                if len(result) == 1:
                    result = result[0]
                else:
                    raise ValueError('目前僅支援單一任務')

            if not isinstance(result, dict):
                raise ValueError('AI 回傳格式錯誤')

            st.session_state.draft = result

            st.session_state.ai_task_json = json.dumps(
                result,
                ensure_ascii=False,
                indent=4
            )

        except Exception as e:
            st.error(str(e))

    if 'draft' in st.session_state:

        raw = st.text_area(
            '確認或修改 JSON',
            key='ai_task_json',
            height=220
        )

        if st.button('確認加入任務'):
            try:
                t = json.loads(raw)

                # 相容包含單一任務的 List 格式
                if isinstance(t, list):
                    if len(t) == 1:
                        t = t[0]
                    else:
                        raise ValueError('目前僅支援單一任務')

                if not isinstance(t, dict):
                    raise ValueError('任務必須為 JSON 物件')

                # 驗證任務資料
                if not isinstance(t.get('name'), str) or not t['name'].strip():
                    raise ValueError('任務名稱不合法')

                if type(t.get('duration')) is not int or not 0 < t['duration'] <= 10080:
                    raise ValueError('任務時間不合法')

                if t.get('category') not in d['categories']:
                    raise ValueError('任務分類不合法')

                if type(t.get('priority')) is not int or not 1 <= t['priority'] <= 5:
                    raise ValueError('重要程度必須介於1至5')

                if type(t.get('required')) is not bool:
                    raise ValueError('required 格式不合法')

                if type(t.get('split')) is not bool:
                    raise ValueError('split 格式不合法')

                # 加入排程限制
                t.update(
                    earliest=0,
                    deadline=H
                )

                # 加入任務並儲存
                d['tasks'].append(t)

                try:
                    persist()
                except Exception:
                    d['tasks'].pop()
                    raise

                del st.session_state.draft

                st.rerun()

            except Exception as e:
                st.error(f'加入任務失敗：{e}')

with tabs[5]:
    st.caption('請手動輸入起點；定位需額外瀏覽器元件，目前未整合。')
    origin=st.text_input('起點'); dest=st.text_input('目的地'); mode=st.selectbox('交通方式',['DRIVE','WALK','BICYCLE','TRANSIT']); key=st.text_input('Routes API key',type='password'); minutes=st.number_input('手動交通分鐘',0,600,30)
    if st.button('API 估算'):
        try: st.session_state.route=route_minutes(key,origin,dest,mode)
        except Exception as e: st.error(str(e))
    if 'route' in st.session_state: st.write('API 估計分鐘：',st.session_state.route)
    if d['fixed']:
        idx=st.selectbox('套用至固定行程',range(len(d['fixed'])),format_func=lambda i:d['fixed'][i]['name']); use=st.checkbox('使用 API 估計值')
        if st.button('儲存交通時間'): d['fixed'][idx]['travel']=st.session_state.get('route',minutes) if use else minutes; persist()
with tabs[6]:
    d['mode']=st.radio('模式',list(MODES),index=list(MODES).index(d['mode'])); st.write('工作學習目標比例',MODES[d['mode']],'%')
    if st.button('儲存模式'): persist(); st.success('已儲存模式')
with tabs[7]:
    st.caption('可指定重排日期範圍；範圍外舊結果保留。彈性任務時間格相對於目前起始日期。')
    lo,hi=st.slider('重排日期（第幾天）',1,days,(1,days)) if days>1 else (1,1)
    if st.button('執行最佳化',type='primary'):
        try:
            fixed=[]
            for f in d['fixed']:
                for i in range(days):
                    date=startdate+timedelta(days=i)
                    if (f.get('repeat') and date.weekday()==f['weekday']) or (not f.get('repeat') and str(date)==f.get('date')):
                        fixed.append(dict(f,start=i*96+f['start']%96,end=i*96+f['start']%96+f['end']-f['start']))
            tasks=[dict(t,earliest=max(t.get('earliest',0),(lo-1)*96),deadline=min(t.get('deadline',H),hi*96)) for t in d['tasks']]
            # Partial replanning freezes outside time, and preserves old rows only for display.
            # Use a sliced horizon instead of blocking entire days (which would violate free-time constraint).
            offset=(lo-1)*96; limit=hi*96
            localfixed=[dict(f,start=f['start']-offset,end=f['end']-offset) for f in fixed if offset<=f['start']<limit]
            localtasks=[dict(t,earliest=max(0,t['earliest']-offset),deadline=t['deadline']-offset) for t in tasks if t['deadline']>t['earliest']]
            result=solve(localtasks,localfixed,d,hi-lo+1,d['mode']); result['rows']=[dict(r,start=r['start']+offset,end=r['end']+offset) for r in result['rows']]
            result['missing'] += [{'name':t['name'],'reason':'不在重排範圍'} for t in tasks if t['deadline']<=t['earliest']]
            result['date']=str(startdate); result['days']=days
            d['result']=result; persist(); st.write(result['status'])
        except Exception as e: st.error(str(e))

with tabs[8]:
    r = d['result']

    if r:
        st.write('求解狀態：', r['status'])
        st.write('起始日期：', r.get('date'))

        df = pd.DataFrame(r['rows'])

        # ==========================================
        # 原有排程結果
        # ==========================================
        if not df.empty:
            base = datetime.fromisoformat(r['date'])

            df['開始'] = df.start.map(
                lambda s: base + timedelta(minutes=int(s)*15)
            )

            df['結束'] = df.end.map(
                lambda s: base + timedelta(minutes=int(s)*15)
            )

            df['分鐘'] = (df.end - df.start)*15

            st.plotly_chart(
                px.timeline(
                    df,
                    x_start='開始',
                    x_end='結束',
                    y='name',
                    color='category'
                ),
                width='stretch'
            )

            st.dataframe(
                df[['name', 'category', '開始', '結束', '分鐘']]
            )

            st.plotly_chart(
                px.pie(
                    df.groupby('category', as_index=False)['分鐘'].sum(),
                    names='category',
                    values='分鐘'
                )
            )

            st.download_button(
                '匯出 CSV',
                df.to_csv(index=False).encode('utf-8-sig'),
                'schedule.csv'
            )

        st.subheader('未安排任務')
        st.dataframe(pd.DataFrame(r['missing']))

        # ==========================================
        # 新增：數學模型診斷
        # ==========================================
        st.divider()
        st.subheader('CP-SAT 數學模型診斷')

        diag = r.get('diagnostics')

        if diag:

            # 求解器基本資訊
            c1, c2, c3 = st.columns(3)

            c1.metric(
                '求解狀態',
                r['status']
            )

            c2.metric(
                '求解時間',
                f"{diag['solve_time']:.3f} 秒"
            )

            c3.metric(
                '決策變數數量',
                diag['variable_count']
            )

            c4, c5, c6 = st.columns(3)

            c4.metric(
                '目標函數值',
                f"{diag['objective_value']:.2f}"
            )

            c5.metric(
                '目標函數上界',
                f"{diag['objective_bound']:.2f}"
            )

            c6.metric(
                '限制式數量',
                diag['constraint_count']
            )

            # 最適差距
            obj = diag['objective_value']
            bound = diag['objective_bound']

            gap = max(0, bound - obj)
            relative_gap = (
                100 * gap / max(1, abs(obj))
            )

            st.metric(
                '相對最適差距',
                f'{relative_gap:.2f}%'
            )

            # ======================================
            # 排程模式分析
            # ======================================
            st.subheader('排程模式分析')

            c1, c2, c3 = st.columns(3)

            c1.metric(
                '目前模式',
                diag['mode']
            )

            c2.metric(
                '目標工作學習比例',
                f"{diag['target_ratio']}%"
            )

            actual = diag.get('actual_ratio')

            c3.metric(
                '實際工作學習比例',
                f"{actual:.2f}%" if actual is not None else '無'
            )

            c4, c5, c6 = st.columns(3)

            c4.metric(
                '工作學習時間',
                f"{diag['work_minutes']} 分鐘"
            )

            c5.metric(
                '休閒興趣時間',
                f"{diag['leisure_minutes']} 分鐘"
            )

            c6.metric(
                '比例偏差 B',
                diag['deviation']
            )

            # ======================================
            # 目標函數分析
            # ======================================
            st.subheader('目標函數分析')

            c1, c2 = st.columns(2)

            c1.metric(
                '個人偏好原始分數',
                diag['preference_score']
            )

            c2.metric(
                '任務完成原始分數',
                diag['completion_score']
            )

            # ======================================
            # 排程限制與任務分析
            # ======================================
            with st.expander('排程限制與任務詳細資訊'):

                st.write(
                    '排程天數：',
                    diag['days']
                )

                st.write(
                    '起床時間 slot：',
                    diag['wake_slot']
                )

                st.write(
                    '睡眠時間 slot：',
                    diag['sleep_slot']
                )

                st.write(
                    '最低自由時間（分鐘）：',
                    diag['minimum_free_minutes']
                )

                st.write(
                    '封鎖時間（分鐘）：',
                    diag['blocked_minutes']
                )

                st.write(
                    '每日可用任務時間（分鐘）：',
                    diag['available_task_minutes']
                )

                st.write(
                    '固定行程數量：',
                    diag['fixed_count']
                )

                st.write(
                    '偏好設定數量：',
                    diag['preference_count']
                )

                st.dataframe(
                    pd.DataFrame(diag['task_details'])
                )

            with st.expander('完整模型診斷 JSON'):
                st.json(diag)

        else:
            st.info(
                '目前尚無模型診斷資訊，請重新執行最佳化。'
            )

    else:
        st.info('請先執行最佳化。')
