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


# ==========================================
# 每日生活活動設定
# ==========================================

LIFE_WINDOWS = {
    "早餐": (6 * 4, 11 * 4),
    "午餐": (11 * 4, 14 * 4),
    "晚餐": (17 * 4, 21 * 4),
    "洗澡": (18 * 4, 96),
    "刷牙洗臉": (6 * 4, 11 * 4),
    "洗衣服": (0, 96),
    "運動": (0, 96),
    "整理房間": (0, 96)
}

LIFE_CATEGORIES = {
    "運動": "健康",
    "洗衣服": "家務",
    "整理房間": "家務"
}


def create_life_settings(defaults):

    settings = {}

    for name, duration in defaults.items():

        early, late = LIFE_WINDOWS.get(
            name, (0, 96)
        )

        settings[name] = {

            "enabled": False,

            "duration": int(duration),

            "category": LIFE_CATEGORIES.get(
                name, "生活"
            ),

            "earliest": early,

            "deadline": late,

            "required": True,

            "split": False

        }

    return settings


def slot_label(s):

    s = int(s)

    return f"{s // 4:02d}:{(s % 4) * 15:02d}"


if "life_settings" not in d:

    d["life_settings"] = create_life_settings(
        d.get("defaults", DEFAULTS)
    )

    persist()



with tabs[0]:

    st.subheader("每日生活活動")

    st.caption(
        "啟用後，系統會在每次最佳化時，"
        "依照排程天數自動生成生活任務。"
    )

    life = d["life_settings"]

    # ======================================
    # 活動設定
    # ======================================

    with st.form("life_settings_form"):

        updated_life = {}

        for i, (name, config) in enumerate(
            life.items()
        ):

            enabled = st.checkbox(

                name,

                value=config["enabled"],

                key=f"life_enabled_{i}_{name}"

            )

            c1, c2 = st.columns(2)

            duration = c1.number_input(

                "所需分鐘",

                min_value=1,

                max_value=1440,

                value=int(config["duration"]),

                step=15,

                key=f"life_duration_{i}_{name}"

            )

            categories = list(dict.fromkeys(
                d["categories"]
                + [config["category"]]
            ))

            category = c2.selectbox(

                "活動類別",

                categories,

                index=categories.index(
                    config["category"]
                ),

                key=f"life_category_{i}_{name}"

            )

            early, late = st.select_slider(

                "可安排時間範圍",

                options=list(range(97)),

                value=(

                    int(config["earliest"]),

                    int(config["deadline"])

                ),

                format_func=slot_label,

                key=f"life_window_{i}_{name}"

            )

            c1, c2 = st.columns(2)

            required = c1.checkbox(

                "必要活動",

                value=config.get(
                    "required", True
                ),

                key=f"life_required_{i}_{name}"

            )

            split = c2.checkbox(

                "允許分段",

                value=config.get(
                    "split", False
                ),

                key=f"life_split_{i}_{name}"

            )

            updated_life[name] = {

                "enabled": enabled,

                "duration": int(duration),

                "category": category,

                "earliest": int(early),

                "deadline": int(late),

                "required": required,

                "split": split

            }

            st.divider()

        if st.form_submit_button(
            "儲存生活活動設定",
            type="primary"
        ):

            errors = []

            for name, config in updated_life.items():

                if not config["enabled"]:
                    continue

                available = (

                    config["deadline"]
                    - config["earliest"]

                ) * 15

                rounded_duration = (
                    (config["duration"] + 14)
                    // 15 * 15
                )

                if rounded_duration > available:

                    errors.append(
                        f"{name}的可安排時間不足"
                    )

            if errors:

                for error in errors:
                    st.error(error)

            else:

                d["life_settings"] = updated_life

                d["defaults"] = {

                    name: config["duration"]

                    for name, config
                    in updated_life.items()

                }

                persist()

                st.success("生活活動設定已儲存")


    # ======================================
    # 新增自訂生活活動
    # ======================================

    st.subheader("新增自訂生活活動")

    with st.form("custom_life_form"):

        custom_name = st.text_input(
            "活動名稱"
        )

        custom_duration = st.number_input(

            "所需分鐘",

            min_value=1,

            max_value=1440,

            value=30,

            step=15

        )

        custom_category = st.selectbox(

            "活動類別",

            d["categories"]

        )

        if st.form_submit_button("新增活動"):

            name = custom_name.strip()

            if not name:

                st.error("請輸入活動名稱")

            elif name in d["life_settings"]:

                st.error("活動名稱已存在")

            else:

                d["life_settings"][name] = {

                    "enabled": True,

                    "duration": int(
                        custom_duration
                    ),

                    "category": custom_category,

                    "earliest": 0,

                    "deadline": 96,

                    "required": True,

                    "split": False

                }

                d["defaults"][name] = int(
                    custom_duration
                )

                persist()

                st.rerun()


    # ======================================
    # 刪除自訂活動
    # ======================================

    custom_names = [

        name

        for name in d["life_settings"]

        if name not in DEFAULTS

    ]

    if custom_names:

        delete_name = st.selectbox(

            "選擇要刪除的自訂活動",

            custom_names

        )

        if st.button("刪除自訂活動"):

            d["life_settings"].pop(
                delete_name
            )

            d["defaults"].pop(
                delete_name, None
            )

            persist()

            st.rerun()


    # ======================================
    # 恢復預設
    # ======================================

    if st.button("恢復生活活動預設值"):

        d["defaults"] = DEFAULTS.copy()

        d["life_settings"] = (
            create_life_settings(DEFAULTS)
        )

        persist()

        # 清除舊的元件狀態
        for key in list(st.session_state):

            if key.startswith("life_"):

                del st.session_state[key]

        st.rerun()


    # ======================================
    # 生活活動摘要
    # ======================================

    active_life = [

        config

        for config
        in d["life_settings"].values()

        if config["enabled"]

    ]

    daily_minutes = sum(

        (config["duration"] + 14)
        // 15 * 15

        for config in active_life

    )

    st.subheader("生活活動摘要")

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "每日活動",
        len(active_life)
    )

    c2.metric(
        "每日需求時間",
        f"{daily_minutes} 分鐘"
    )

    c3.metric(
        "本次生成任務數",
        len(active_life) * days
    )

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

    st.subheader("智慧排程最佳化")

    st.caption(
        "LifeOpt v2.1｜CP-SAT 多目標最佳化模型"
    )

    # ==========================================
    # 1. 計算生活活動與任務數量
    # ==========================================

    active_life = [
        config
        for config in d.get("life_settings", {}).values()
        if config.get("enabled", False)
    ]

    life_count = len(active_life) * days

    task_count = len(d["tasks"])

    total_count = task_count + life_count

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("排程天數", days)

    c2.metric("一般彈性任務", task_count)

    c3.metric("每日生活任務", life_count)

    c4.metric("總任務數量", total_count)

    st.write("目前排程模式：", d["mode"])

    # ==========================================
    # 2. 最佳化模型設定
    # ==========================================

    with st.expander("最佳化模型設定"):

        st.write("模型版本：2.1")

        st.write("時間單位：15 分鐘")

        st.write("最短分段時間：30 分鐘（短任務除外）")

        st.write("每項任務最大分段次數：3 段")

        st.write("目標函數權重")

        st.dataframe(

            pd.DataFrame({

                "目標": [
                    "個人時間偏好",
                    "任務完成收益",
                    "模式比例偏差",
                    "額外分段懲罰"
                ],

                "權重": [
                    "25%",
                    "25%",
                    "45%",
                    "5%"
                ]

            }),

            hide_index=True,

            width="stretch"

        )

    # ==========================================
    # 3. 求解時間設定
    # ==========================================

    max_time = st.select_slider(

        "最長求解時間（秒）",

        options=[5, 10, 15, 30, 60],

        value=15

    )

    st.caption(
        "若時間內未能證明全域最適性，"
        "系統仍可回傳已找到的可行解。"
    )

    # ==========================================
    # 4. 執行最佳化
    # ==========================================

    if st.button(
        "執行最佳化",
        type="primary"
    ):

        try:

            # ==================================
            # 5. 展開固定行程
            # ==================================

            fixed = []

            for f in d["fixed"]:

                for i in range(days):

                    date = (
                        startdate
                        + timedelta(days=i)
                    )

                    matches = (

                        (
                            f.get("repeat")

                            and date.weekday()
                            == f["weekday"]
                        )

                        or

                        (
                            not f.get("repeat")

                            and str(date)
                            == f.get("date")
                        )

                    )

                    if matches:

                        fixed.append(

                            dict(

                                f,

                                start=(
                                    i * 96
                                    + f["start"] % 96
                                ),

                                end=(

                                    i * 96

                                    + f["start"] % 96

                                    + f["end"]

                                    - f["start"]

                                )

                            )

                        )

            # ==================================
            # 6. 複製一般彈性任務
            # ==================================

            tasks = [
                dict(t)
                for t in d["tasks"]
            ]

            # ==================================
            # 7. 自動生成每日生活任務
            # ==================================

            for day in range(days):

                for name, config in d.get(
                    "life_settings", {}
                ).items():

                    if not config.get(
                        "enabled", False
                    ):
                        continue

                    tasks.append({

                        "name": (
                            f"{name}｜第{day + 1}天"
                        ),

                        "duration": int(
                            config["duration"]
                        ),

                        "category": config[
                            "category"
                        ],

                        "priority": 5,

                        "required": config.get(
                            "required", True
                        ),

                        "split": config.get(
                            "split", False
                        ),

                        "earliest": (

                            day * 96

                            + int(config["earliest"])

                        ),

                        "deadline": (

                            day * 96

                            + int(config["deadline"])

                        ),

                        "source": "daily_life"

                    })

            # ==================================
            # 8. 顯示本次求解資訊
            # ==================================

            st.info(

                f"本次最佳化包含 "
                f"{len(tasks)} 項彈性任務"
                f"（含每日生活活動），"
                f"以及 {len(fixed)} 項固定行程。"

            )

            # ==================================
            # 9. 呼叫 v2.1 最佳化引擎
            # ==================================

            with st.spinner(
                "正在求解最佳化模型..."
            ):

                result = solve(

                    tasks=tasks,

                    fixed=fixed,

                    prefs=d,

                    days=days,

                    mode=d["mode"],

                    max_time=max_time

                )

            # ==================================
            # 10. 儲存排程結果
            # ==================================

            result["date"] = str(startdate)

            result["days"] = days

            d["result"] = result

            persist()

            # ==================================
            # 11. 顯示求解狀態
            # ==================================

            status = result["status"]

            if status == "OPTIMAL":

                st.success(
                    "最佳化完成，已證明取得全域最適解。"
                )

            elif status == "FEASIBLE":

                st.info(
                    "已取得可行排程，"
                    "但尚未證明全域最適性。"
                )

            elif status == "INFEASIBLE":

                st.error(
                    "不存在符合所有硬性限制的排程。"
                    "請檢查必要任務、生活活動、"
                    "固定行程及可用時間。"
                )

            elif status == "UNKNOWN":

                st.warning(
                    "求解時間內尚未取得明確結果，"
                    "可以增加求解時間後重新嘗試。"
                )

            else:

                st.error(status)

        except Exception as e:

            st.error(f"最佳化執行失敗：{e}")

with tabs[8]:

    r = d.get("result")

    if r:

        status = r["status"]

        diag = r.get("diagnostics", {})

        st.subheader("智慧排程結果")

        st.caption(
            f"最佳化引擎版本："
            f"{diag.get('version', '1.0')}"
        )

        st.write("起始日期：", r.get("date"))

        if status == "OPTIMAL":

            st.success("已取得全域最適解")

        elif status == "FEASIBLE":

            st.info("已取得可行解，尚未證明最適性")

        else:

            st.error(status)

        df = pd.DataFrame(r["rows"])

        # ======================================
        # 1. 排程摘要
        # ======================================

        if diag:

            details = diag.get("task_details", [])

            selected_count = sum(
                bool(t.get("selected"))
                for t in details
            )

            total_count = len(details)

            c1, c2, c3, c4 = st.columns(4)

            c1.metric(
                "完成任務",
                f"{selected_count}/{total_count}"
            )

            completion_rate = (
                100 * selected_count / total_count
                if total_count else 0
            )

            c2.metric(
                "任務完成率",
                f"{completion_rate:.1f}%"
            )

            c3.metric(
                "額外分段",
                diag.get("fragmentation_score", "—")
            )

            c4.metric(
                "求解時間",
                f"{diag['solve_time']:.2f} 秒"
            )

        # ======================================
        # 2. 甘特圖及排程資料
        # ======================================

        if not df.empty:

            base = datetime.fromisoformat(
                r["date"]
            )

            df["開始"] = df.start.map(

                lambda s: base
                + timedelta(minutes=int(s) * 15)

            )

            df["結束"] = df.end.map(

                lambda s: base
                + timedelta(minutes=int(s) * 15)

            )

            df["分鐘"] = (
                df.end - df.start
            ) * 15

            st.subheader("排程甘特圖")

            fig = px.timeline(

                df,

                x_start="開始",

                x_end="結束",

                y="name",

                color="category"

            )

            fig.update_yaxes(
                autorange="reversed"
            )

            fig.update_layout(

                xaxis_title="時間",

                yaxis_title="任務",

                legend_title="任務類別"

            )

            st.plotly_chart(
                fig,
                width="stretch"
            )

            # ==================================
            # 3. 排程表格
            # ==================================

            st.subheader("詳細排程")

            schedule_df = df[[
                "name",
                "category",
                "開始",
                "結束",
                "分鐘"
            ]].copy()

            schedule_df = schedule_df.rename(

                columns={

                    "name": "任務名稱",

                    "category": "任務類別"

                }

            )

            st.dataframe(

                schedule_df,

                hide_index=True,

                width="stretch"

            )

            st.download_button(

                "匯出 CSV",

                schedule_df.to_csv(
                    index=False
                ).encode("utf-8-sig"),

                "schedule.csv"

            )

            # ==================================
            # 4. 時間分配圓餅圖
            # ==================================

            st.subheader("已安排時間的類別分布")

            category_df = df.groupby(

                "category",

                as_index=False

            )["分鐘"].sum()

            pie = px.pie(

                category_df,

                names="category",

                values="分鐘",

                hole=0.4

            )

            st.plotly_chart(
                pie,
                width="stretch"
            )

        # ======================================
        # 5. 未安排任務
        # ======================================

        st.subheader("未安排任務")

        if r.get("missing"):

            st.dataframe(

                pd.DataFrame(r["missing"]),

                hide_index=True

            )

        elif status in ["OPTIMAL", "FEASIBLE"]:

            st.success("所有任務皆已安排")

        else:

            st.info("目前沒有可用的求解結果。")

        # ======================================
        # 6. 排程模式分析
        # ======================================

        if diag:

            st.divider()

            st.subheader("排程模式分析")

            actual = diag.get("actual_ratio")

            c1, c2, c3 = st.columns(3)

            c1.metric(
                "排程模式",
                diag["mode"]
            )

            c2.metric(

                "目標工作學習比例",

                f"{diag['target_ratio']}%"

            )

            c3.metric(

                "實際工作學習比例",

                f"{actual:.2f}%"
                if actual is not None
                else "無"

            )

            if actual is not None:

                st.progress(

                    min(1.0, max(0.0, actual / 100)),

                    text=f"工作學習比例：{actual:.2f}%"

                )

            c1, c2, c3 = st.columns(3)

            c1.metric(

                "工作學習時間",

                f"{diag['work_minutes']} 分鐘"

            )

            c2.metric(

                "休閒興趣時間",

                f"{diag['leisure_minutes']} 分鐘"

            )

            ratio_error = diag.get(

                "ratio_error_percentage_points",

                abs(actual - diag["target_ratio"])
                if actual is not None
                else None

            )

            c3.metric(

                "比例誤差",

                f"{ratio_error:.2f} pp"
                if ratio_error is not None
                else "無"

            )

            st.caption(
                "模式比例僅計算工作、學習、"
                "休閒及興趣類別的彈性任務。"
            )

            # ==================================
            # 7. 任務分段分析
            # ==================================

            st.subheader("任務分段分析")

            c1, c2 = st.columns(2)

            c1.metric(

                "總分段次數",

                diag.get("total_segments", "—")

            )

            c2.metric(

                "額外分段次數",

                diag.get("fragmentation_score", "—")

            )

            task_details = pd.DataFrame(
                diag.get("task_details", [])
            )

            columns = [

                "name",

                "duration",

                "selected",

                "segments",

                "segment_minutes"

            ]

            if not task_details.empty:

                available_columns = [

                    c for c in columns

                    if c in task_details.columns

                ]

                st.dataframe(

                    task_details[
                        available_columns
                    ].rename(columns={

                        "name": "任務名稱",

                        "duration": "需求分鐘",

                        "selected": "是否安排",

                        "segments": "分段數量",

                        "segment_minutes": "各段分鐘"

                    }),

                    hide_index=True

                )

            # ==================================
            # 8. 數學模型診斷
            # ==================================

            with st.expander("CP-SAT 數學模型診斷"):

                st.write(

                    "模型版本：",

                    diag.get("version", "1.0")

                )

                c1, c2, c3 = st.columns(3)

                c1.metric(

                    "決策變數",

                    diag["variable_count"]

                )

                c2.metric(

                    "限制式數量",

                    diag["constraint_count"]

                )

                c3.metric(

                    "查表組合數",

                    diag.get("ratio_table_size", "—")

                )

                c1, c2, c3 = st.columns(3)

                obj = diag["objective_value"]

                bound = diag["objective_bound"]

                gap = (

                    100 * max(0, bound - obj)

                    / max(1, abs(obj))

                )

                c1.metric(

                    "目標函數值",

                    f"{obj:,.2f}"

                )

                c2.metric(

                    "目標函數上界",

                    f"{bound:,.2f}"

                )

                c3.metric(

                    "最適差距",

                    f"{gap:.2f}%"

                )

                st.write("目標函數原始分數")

                st.dataframe(pd.DataFrame({

                    "項目": [

                        "個人偏好 P",

                        "任務完成 C",

                        "模式偏差 D",

                        "額外分段 S"

                    ],

                    "原始分數": [

                        diag.get("preference_score"),

                        diag.get("completion_score"),

                        diag.get("deviation"),

                        diag.get("fragmentation_score")

                    ]

                }), hide_index=True)

                st.write(

                    "每日可用任務時間（分鐘）：",

                    diag.get("available_task_minutes")

                )

                st.write(

                    "最低自由時間（分鐘）：",

                    diag.get("minimum_free_minutes")

                )

                st.write(

                    "目標函數權重：",

                    diag.get("weights", {})

                )

            with st.expander("完整模型診斷 JSON"):

                st.json(diag)

        else:

            st.info(
                "目前沒有模型診斷資訊，"
                "請重新執行最佳化。"
            )

    else:

        st.info("請先執行最佳化。")

