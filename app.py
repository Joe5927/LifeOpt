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

        
        # 固定生活活動的顯示順序
        life_order = [
            "早餐",
            "午餐",
            "晚餐",
            "刷牙洗臉",
            "洗澡",
            "運動",
            "洗衣服",
            "整理房間"
        ]

        ordered_life = sorted(
            life.items(),
            key=lambda item: (
                life_order.index(item[0])
                if item[0] in life_order
                else len(life_order)
            )
        )

        for i, (name, config) in enumerate(
            ordered_life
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

    st.subheader("行程與任務管理")

    st.caption(
        "固定行程具有指定的開始及結束時間；"
        "彈性任務則由最佳化模型決定實際安排時間。"
    )

    # ==========================================
    # 1. 輔助函式
    # ==========================================

    def task_time_label(s):
        s = int(s)
        return f"{s // 4:02d}:{s % 4 * 15:02d}"


    def absolute_time_label(s):
        dt = startdate + timedelta(days=int(s) // 96)
        local_slot = int(s) % 96

        return (
            f"{dt} "
            f"{task_time_label(local_slot)}"
        )


    def split_slot(s, is_end=False):
        s = int(s)

        if is_end and s > 0 and s % 96 == 0:
            return s // 96 - 1, 96

        return s // 96, s % 96


    def validate_task_data(
        name, duration, earliest, deadline
    ):

        if not name.strip():
            return "請輸入任務名稱"

        if not 0 <= earliest < deadline <= H:
            return "請確認最早開始與最晚完成時間"

        rounded_duration = (
            (duration + 14) // 15 * 15
        )

        available_minutes = (
            deadline - earliest
        ) * 15

        if rounded_duration > available_minutes:
            return (
                "任務所需時間超過可安排時間範圍"
            )

        return None


    # ==========================================
    # 2. 行程摘要
    # ==========================================

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "固定行程",
        len(d["fixed"])
    )

    c2.metric(
        "彈性任務",
        len(d["tasks"])
    )

    c3.metric(
        "必要彈性任務",
        sum(
            bool(t.get("required", False))
            for t in d["tasks"]
        )
    )

    fixed_tab, task_tab = st.tabs([
        "固定行程",
        "彈性任務"
    ])


    # ==========================================
    # 3. 固定行程管理
    # ==========================================

    with fixed_tab:

        st.subheader("新增固定行程")

        with st.form("new_fixed_form"):

            name = st.text_input(
                "行程名稱"
            )

            c1, c2 = st.columns(2)

            day = c1.selectbox(
                "行程日期",
                range(days),
                format_func=lambda i: names[i]
            )

            category = c2.selectbox(
                "行程類別",
                d["categories"]
            )

            c1, c2 = st.columns(2)

            start_slot = c1.selectbox(
                "開始時間",
                range(96),
                index=36,
                format_func=task_time_label
            )

            end_slot = c2.selectbox(
                "結束時間",
                range(1, 97),
                index=39,
                format_func=task_time_label
            )

            location = st.text_input(
                "目的地（選填）"
            )

            travel = st.number_input(
                "預留交通時間（分鐘）",
                min_value=0,
                max_value=600,
                value=0,
                step=15
            )

            repeat = st.checkbox(
                "每週重複此行程"
            )

            if st.form_submit_button(
                "新增固定行程",
                type="primary"
            ):

                if not name.strip():

                    st.error("請輸入行程名稱")

                elif start_slot >= end_slot:

                    st.error(
                        "結束時間必須晚於開始時間"
                    )

                else:

                    d["fixed"].append({

                        "name": name.strip(),

                        "start": (
                            day * 96 + start_slot
                        ),

                        "end": (
                            day * 96 + end_slot
                        ),

                        "category": category,

                        "location": location,

                        "travel": int(travel),

                        "repeat": repeat,

                        "weekday": (
                            startdate.weekday() + day
                        ) % 7,

                        "date": names[day]

                    })

                    persist()

                    st.rerun()


        # ======================================
        # 4. 固定行程資料表
        # ======================================

        st.divider()
        st.subheader("目前固定行程")

        if d["fixed"]:

            fixed_display = []

            for i, f in enumerate(d["fixed"]):

                local_start = int(f["start"]) % 96

                local_end = (
                    local_start
                    + int(f["end"])
                    - int(f["start"])
                )

                fixed_display.append({

                    "編號": i + 1,

                    "行程名稱": f["name"],

                    "日期": f.get("date", ""),

                    "類別": f["category"],

                    "開始": task_time_label(
                        local_start
                    ),

                    "結束": task_time_label(
                        local_end
                    ),

                    "分鐘": (
                        f["end"] - f["start"]
                    ) * 15,

                    "交通分鐘": f.get(
                        "travel", 0
                    ),

                    "目的地": f.get(
                        "location", ""
                    ),

                    "每週重複": (
                        "是"
                        if f.get("repeat")
                        else "否"
                    )

                })

            st.dataframe(
                pd.DataFrame(fixed_display),
                hide_index=True,
                width="stretch"
            )

            fixed_index = st.selectbox(
                "選擇要管理的固定行程",
                range(len(d["fixed"])),
                format_func=lambda i: (
                    f"{i + 1}. "
                    f"{d['fixed'][i]['name']}"
                ),
                key="manage_fixed_index"
            )

            current = d["fixed"][fixed_index]


            # ==================================
            # 5. 修改固定行程
            # ==================================

            with st.expander("修改固定行程"):

                old_start = (
                    int(current["start"]) % 96
                )

                old_end = (
                    old_start
                    + int(current["end"])
                    - int(current["start"])
                )

                old_end = min(
                    96, max(1, old_end)
                )

                old_date = datetime.fromisoformat(
                    current.get("date") or names[0]
                ).date()

                categories = list(dict.fromkeys(
                    d["categories"]
                    + [current["category"]]
                ))

                with st.form(
                    f"edit_fixed_{fixed_index}"
                ):

                    edit_name = st.text_input(
                        "行程名稱",
                        value=current["name"]
                    )

                    edit_date = st.date_input(
                        "行程日期",
                        value=old_date
                    )

                    edit_category = st.selectbox(
                        "行程類別",
                        categories,
                        index=categories.index(
                            current["category"]
                        )
                    )

                    c1, c2 = st.columns(2)

                    edit_start = c1.selectbox(
                        "開始時間",
                        range(96),
                        index=old_start,
                        format_func=task_time_label
                    )

                    edit_end = c2.selectbox(
                        "結束時間",
                        range(1, 97),
                        index=old_end - 1,
                        format_func=task_time_label
                    )

                    edit_location = st.text_input(
                        "目的地",
                        value=current.get(
                            "location", ""
                        )
                    )

                    edit_travel = st.number_input(
                        "預留交通分鐘",
                        min_value=0,
                        max_value=600,
                        value=int(
                            current.get("travel", 0)
                        )
                    )

                    edit_repeat = st.checkbox(
                        "每週重複",
                        value=bool(
                            current.get("repeat", False)
                        )
                    )

                    if st.form_submit_button(
                        "儲存固定行程修改"
                    ):

                        if not edit_name.strip():

                            st.error("請輸入行程名稱")

                        elif edit_start >= edit_end:

                            st.error("時間範圍不合法")

                        else:

                            relative_day = (
                                edit_date - startdate
                            ).days

                            stored_day = (
                                relative_day
                                if 0 <= relative_day < days
                                else 0
                            )

                            d["fixed"][fixed_index] = dict(
                                current,

                                name=edit_name.strip(),

                                start=(
                                    stored_day * 96
                                    + edit_start
                                ),

                                end=(
                                    stored_day * 96
                                    + edit_end
                                ),

                                category=edit_category,

                                location=edit_location,

                                travel=int(edit_travel),

                                repeat=edit_repeat,

                                weekday=edit_date.weekday(),

                                date=str(edit_date)

                            )

                            persist()

                            st.rerun()


            # ==================================
            # 6. 刪除固定行程
            # ==================================

            if st.button(
                "刪除所選固定行程",
                key="delete_selected_fixed"
            ):

                d["fixed"].pop(fixed_index)

                persist()

                st.rerun()

        else:

            st.info("目前沒有固定行程")


    # ==========================================
    # 7. 彈性任務管理
    # ==========================================

    with task_tab:

        st.subheader("新增彈性任務")

        st.caption(
            "請設定任務所需時間及可安排的日期範圍，"
            "實際開始時間將由最佳化模型決定。"
        )

        with st.form("new_flexible_task"):

            name = st.text_input(
                "任務名稱"
            )

            c1, c2 = st.columns(2)

            duration = c1.number_input(
                "所需分鐘",
                min_value=1,
                max_value=10080,
                value=60,
                step=15
            )

            category = c2.selectbox(
                "任務類別",
                d["categories"]
            )

            priority = st.slider(
                "優先程度",
                1, 5, 3
            )

            c1, c2 = st.columns(2)

            required = c1.checkbox(
                "必要任務"
            )

            split = c2.checkbox(
                "允許分段"
            )

            st.markdown("**最早開始時間**")

            c1, c2 = st.columns(2)

            early_day = c1.selectbox(
                "開始日期",
                range(days),
                format_func=lambda i: names[i]
            )

            early_time = c2.selectbox(
                "最早開始",
                range(96),
                index=0,
                format_func=task_time_label
            )

            st.markdown("**最晚完成時間**")

            c1, c2 = st.columns(2)

            end_day = c1.selectbox(
                "截止日期",
                range(days),
                index=days - 1,
                format_func=lambda i: names[i]
            )

            end_time = c2.selectbox(
                "最晚完成",
                range(1, 97),
                index=95,
                format_func=task_time_label
            )

            if st.form_submit_button(
                "新增彈性任務",
                type="primary"
            ):

                earliest = (
                    early_day * 96 + early_time
                )

                deadline = (
                    end_day * 96 + end_time
                )

                error = validate_task_data(
                    name,
                    int(duration),
                    earliest,
                    deadline
                )

                if error:

                    st.error(error)

                else:

                    d["tasks"].append({

                        "name": name.strip(),

                        "duration": int(duration),

                        "category": category,

                        "priority": int(priority),

                        "required": required,

                        "split": split,

                        "earliest": earliest,

                        "deadline": deadline

                    })

                    persist()

                    st.rerun()


        # ======================================
        # 8. 彈性任務資料表
        # ======================================

        st.divider()
        st.subheader("目前彈性任務")

        if d["tasks"]:

            task_display = []

            for i, t in enumerate(d["tasks"]):

                earliest = int(
                    t.get("earliest", 0)
                )

                deadline = int(
                    t.get("deadline", H)
                )

                task_display.append({

                    "編號": i + 1,

                    "任務名稱": t["name"],

                    "類別": t["category"],

                    "需求分鐘": t["duration"],

                    "優先程度": t["priority"],

                    "必要任務": (
                        "是" if t.get("required")
                        else "否"
                    ),

                    "允許分段": (
                        "是" if t.get("split")
                        else "否"
                    ),

                    "最早開始": absolute_time_label(
                        earliest
                    ),

                    "最晚完成": absolute_time_label(
                        deadline
                    )

                })

            st.dataframe(
                pd.DataFrame(task_display),
                hide_index=True,
                width="stretch"
            )

            task_index = st.selectbox(
                "選擇要管理的彈性任務",
                range(len(d["tasks"])),
                format_func=lambda i: (
                    f"{i + 1}. "
                    f"{d['tasks'][i]['name']}"
                ),
                key="manage_task_index"
            )

            current_task = d["tasks"][task_index]


            # ==================================
            # 9. 修改彈性任務
            # ==================================

            with st.expander("修改彈性任務"):

                old_early = int(
                    current_task.get("earliest", 0)
                )

                old_deadline = int(
                    current_task.get("deadline", H)
                )

                if not (
                    0 <= old_early
                    < old_deadline <= H
                ):

                    st.warning(
                        "此任務的原始時間範圍超出"
                        "目前排程期間，請重新設定。"
                    )

                old_early = max(
                    0, min(H - 1, old_early)
                )

                old_deadline = max(
                    old_early + 1,
                    min(H, old_deadline)
                )

                a_day, a_time = split_slot(
                    old_early
                )

                b_day, b_time = split_slot(
                    old_deadline,
                    is_end=True
                )

                categories = list(dict.fromkeys(
                    d["categories"]
                    + [current_task["category"]]
                ))

                with st.form(
                    f"edit_task_{task_index}_{days}"
                ):

                    edit_name = st.text_input(
                        "任務名稱",
                        value=current_task["name"]
                    )

                    c1, c2 = st.columns(2)

                    edit_duration = c1.number_input(
                        "所需分鐘",
                        min_value=1,
                        max_value=10080,
                        value=int(
                            current_task["duration"]
                        ),
                        step=15
                    )

                    edit_category = c2.selectbox(
                        "任務類別",
                        categories,
                        index=categories.index(
                            current_task["category"]
                        )
                    )

                    edit_priority = st.slider(
                        "優先程度",
                        1, 5,
                        int(current_task["priority"])
                    )

                    c1, c2 = st.columns(2)

                    edit_required = c1.checkbox(
                        "必要任務",
                        value=bool(
                            current_task.get("required")
                        )
                    )

                    edit_split = c2.checkbox(
                        "允許分段",
                        value=bool(
                            current_task.get("split")
                        )
                    )

                    st.markdown("**最早開始時間**")

                    c1, c2 = st.columns(2)

                    edit_early_day = c1.selectbox(
                        "開始日期",
                        range(days),
                        index=a_day,
                        format_func=lambda i: names[i]
                    )

                    edit_early_time = c2.selectbox(
                        "最早開始",
                        range(96),
                        index=a_time,
                        format_func=task_time_label
                    )

                    st.markdown("**最晚完成時間**")

                    c1, c2 = st.columns(2)

                    edit_end_day = c1.selectbox(
                        "截止日期",
                        range(days),
                        index=b_day,
                        format_func=lambda i: names[i]
                    )

                    edit_end_time = c2.selectbox(
                        "最晚完成",
                        range(1, 97),
                        index=b_time - 1,
                        format_func=task_time_label
                    )

                    if st.form_submit_button(
                        "儲存彈性任務修改"
                    ):

                        earliest = (
                            edit_early_day * 96
                            + edit_early_time
                        )

                        deadline = (
                            edit_end_day * 96
                            + edit_end_time
                        )

                        error = validate_task_data(
                            edit_name,
                            int(edit_duration),
                            earliest,
                            deadline
                        )

                        if error:

                            st.error(error)

                        else:

                            d["tasks"][task_index] = dict(
                                current_task,

                                name=edit_name.strip(),

                                duration=int(edit_duration),

                                category=edit_category,

                                priority=int(edit_priority),

                                required=edit_required,

                                split=edit_split,

                                earliest=earliest,

                                deadline=deadline

                            )

                            persist()

                            st.rerun()


            # ==================================
            # 10. 刪除彈性任務
            # ==================================

            if st.button(
                "刪除所選彈性任務",
                key="delete_selected_task"
            ):

                d["tasks"].pop(task_index)

                persist()

                st.rerun()

        else:

            st.info("目前沒有彈性任務")

with tabs[2]:

    st.subheader("任務分類管理")

    st.caption(
        "系統預設分類與最佳化模型相關，"
        "因此僅允許修改或刪除自訂分類。"
    )

    # ==========================================
    # 1. 分類統計
    # ==========================================

    system_categories = list(CATEGORIES)

    custom_categories = [
        cat for cat in d["categories"]
        if cat not in system_categories
    ]

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "全部分類",
        len(d["categories"])
    )

    c2.metric(
        "系統預設",
        len(system_categories)
    )

    c3.metric(
        "自訂分類",
        len(custom_categories)
    )

    # ==========================================
    # 2. 分類使用情況
    # ==========================================

    def category_usage(category):

        return {

            "固定行程": sum(
                f.get("category") == category
                for f in d["fixed"]
            ),

            "彈性任務": sum(
                t.get("category") == category
                for t in d["tasks"]
            ),

            "生活活動": sum(
                config.get("category") == category
                for config in d.get(
                    "life_settings", {}
                ).values()
            ),

            "時間偏好": sum(
                p.get("category") == category
                for p in d["periods"]
            )

        }

    category_rows = []

    for cat in d["categories"]:

        category_rows.append({

            "分類名稱": cat,

            "分類類型": (
                "系統預設"
                if cat in system_categories
                else "自訂分類"
            ),

            **category_usage(cat)

        })

    st.subheader("目前分類")

    st.dataframe(
        pd.DataFrame(category_rows),
        hide_index=True,
        width="stretch"
    )

    # ==========================================
    # 3. 新增自訂分類
    # ==========================================

    st.divider()

    st.subheader("新增自訂分類")

    with st.form("new_category_form"):

        new_category = st.text_input(
            "分類名稱"
        )

        if st.form_submit_button(
            "新增分類",
            type="primary"
        ):

            name = new_category.strip()

            if not name:

                st.error("請輸入分類名稱")

            elif name in d["categories"]:

                st.error("此分類已存在")

            else:

                d["categories"].append(name)

                persist()

                st.rerun()

    # ==========================================
    # 4. 自訂分類管理
    # ==========================================

    st.divider()

    st.subheader("自訂分類管理")

    if custom_categories:

        selected_category = st.selectbox(
            "選擇自訂分類",
            custom_categories
        )

        usage = category_usage(
            selected_category
        )

        total_usage = sum(usage.values())

        st.write(
            f"目前共有 {total_usage} 筆設定"
            "使用此分類。"
        )

        # ======================================
        # 5. 修改分類名稱
        # ======================================

        with st.form(
            "rename_category_form"
        ):

            rename_category = st.text_input(
                "新的分類名稱",
                value=selected_category
            )

            if st.form_submit_button(
                "儲存分類修改"
            ):

                new_name = rename_category.strip()

                if not new_name:

                    st.error("分類名稱不可為空")

                elif new_name == selected_category:

                    st.info("分類名稱沒有變更")

                elif new_name in d["categories"]:

                    st.error("此分類名稱已存在")

                else:

                    # 修改分類清單
                    index = d["categories"].index(
                        selected_category
                    )

                    d["categories"][index] = (
                        new_name
                    )

                    # 同步固定行程、彈性任務及偏好
                    for kind in [
                        "fixed",
                        "tasks",
                        "periods"
                    ]:

                        for item in d[kind]:

                            if (
                                item.get("category")
                                == selected_category
                            ):

                                item["category"] = (
                                    new_name
                                )

                    # 同步生活活動
                    for config in d.get(
                        "life_settings", {}
                    ).values():

                        if (
                            config.get("category")
                            == selected_category
                        ):

                            config["category"] = (
                                new_name
                            )

                    persist()

                    st.rerun()

        # ======================================
        # 6. 刪除自訂分類
        # ======================================

        st.markdown("**刪除分類**")

        if total_usage > 0:

            st.warning(
                "此分類仍被行程、任務、生活活動"
                "或時間偏好使用，請先修改相關設定，"
                "才能刪除此分類。"
            )

        else:

            st.caption(
                "目前沒有任何設定使用此分類，"
                "可以安全刪除。"
            )

        confirm_delete = st.checkbox(
            "確認刪除此自訂分類",
            key="confirm_delete_category"
        )

        if st.button(
            "刪除自訂分類",
            disabled=(
                total_usage > 0
                or not confirm_delete
            )
        ):

            d["categories"].remove(
                selected_category
            )

            persist()

            st.rerun()

    else:

        st.info("目前尚未建立自訂分類")

    # ==========================================
    # 7. 排程模式說明
    # ==========================================

    with st.expander("分類與最佳化模型的關係"):

        st.write(
            "工作及學習：計入工作學習時間 W。"
        )

        st.write(
            "休閒及興趣：計入休閒興趣時間 R。"
        )

        st.write(
            "其他分類：不計入模式比例，"
            "但仍參與排程及時間偏好最佳化。"
        )

        st.latex(r"\frac{W}{W+R}")

        st.caption(
            "自訂分類預設不計入工作學習"
            "或休閒興趣的比例。"
        )

with tabs[3]:

    st.subheader("個人生活與時間偏好")

    # ==========================================
    # 1. 輔助函式
    # ==========================================

    def pref_time_label(s):

        s = int(s)

        return f"{s // 4:02d}:{s % 4 * 15:02d}"


    weight_labels = {
        1: "輕微偏好",
        2: "較低偏好",
        3: "普通偏好",
        4: "高度偏好",
        5: "非常希望安排於此時段"
    }

    # ==========================================
    # 2. 基本生活設定
    # ==========================================

    st.subheader("基本生活設定")

    with st.form("basic_life_preferences"):

        c1, c2 = st.columns(2)

        wake = c1.selectbox(

            "起床時間",

            range(96),

            index=int(d["wake"]),

            format_func=pref_time_label

        )

        sleep = c2.selectbox(

            "睡眠時間",

            range(96),

            index=int(d["sleep"]),

            format_func=pref_time_label

        )

        free = st.number_input(

            "每日最低自由時間（分鐘）",

            min_value=0,

            max_value=1440,

            value=int(d["free"]),

            step=15

        )

        if st.form_submit_button(
            "儲存基本生活設定",
            type="primary"
        ):

            awake_minutes = (
                (sleep - wake) % 96
            ) * 15

            rounded_free = (
                (int(free) + 14) // 15 * 15
            )

            if wake == sleep:

                st.error(
                    "起床與睡眠時間不可相同"
                )

            elif rounded_free > awake_minutes:

                st.error(
                    "最低自由時間不可超過清醒時間"
                )

            else:

                d["wake"] = int(wake)

                d["sleep"] = int(sleep)

                d["free"] = int(free)

                persist()

                st.rerun()

    # ==========================================
    # 3. 生活時間分析
    # ==========================================

    awake_minutes = (
        (int(d["sleep"]) - int(d["wake"])) % 96
    ) * 15

    sleep_minutes = 1440 - awake_minutes

    rounded_free = (
        (int(d["free"]) + 14) // 15 * 15
    )

    available_minutes = max(
        0,
        awake_minutes - rounded_free
    )

    c1, c2, c3 = st.columns(3)

    c1.metric(

        "每日清醒時間",

        f"{awake_minutes / 60:.2f} 小時"

    )

    c2.metric(

        "每日睡眠時間",

        f"{sleep_minutes / 60:.2f} 小時"

    )

    c3.metric(

        "每日可安排時間上限",

        f"{available_minutes} 分鐘"

    )

    st.caption(
        "上述可安排時間尚未扣除固定行程、"
        "交通及每日生活活動。"
    )

    # ==========================================
    # 4. 清醒與睡眠時間視覺化
    # ==========================================

    awake_slots = []

    for t in range(96):

        if d["wake"] < d["sleep"]:

            awake = (
                d["wake"] <= t < d["sleep"]
            )

        elif d["wake"] > d["sleep"]:

            awake = (
                t >= d["wake"]
                or t < d["sleep"]
            )

        else:

            awake = False

        awake_slots.append(

            {

                "開始": t / 4,

                "結束": (t + 1) / 4,

                "長度": 0.25,

                "狀態": (
                    "清醒時間"
                    if awake
                    else "睡眠時間"
                )

            }

        )

    awake_df = pd.DataFrame(awake_slots)

    awake_fig = px.bar(

        awake_df,

        x="長度",

        y=["每日生活"] * len(awake_df),

        base="開始",

        color="狀態",

        orientation="h",

        color_discrete_map={

            "清醒時間": "#4472C4",

            "睡眠時間": "#939AA7"

        }

    )

    awake_fig.update_layout(

        height=160,

        barmode="overlay",

        xaxis=dict(

            range=[0, 24],

            tickvals=list(range(0, 25, 4)),

            ticktext=[
                f"{h:02d}:00"
                for h in range(0, 25, 4)
            ],

            title="時間"

        ),

        yaxis_title=None,

        legend_title=None,

        margin=dict(t=10, b=10, l=10, r=10)

    )

    st.plotly_chart(
        awake_fig,
        width="stretch"
    )

    # ==========================================
    # 5. 新增時間偏好
    # ==========================================

    st.divider()

    st.subheader("新增時間偏好")

    st.caption(
        "時間偏好屬於軟性目標，"
        "系統會盡可能滿足，但不保證一定安排。"
    )

    with st.form("new_time_preference"):

        category = st.selectbox(

            "偏好類別",

            d["categories"]

        )

        c1, c2 = st.columns(2)

        early = c1.selectbox(

            "偏好開始時間",

            range(96),

            index=32,

            format_func=pref_time_label

        )

        late = c2.selectbox(

            "偏好結束時間",

            range(1, 97),

            index=47,

            format_func=pref_time_label

        )

        weight = st.slider(

            "偏好權重",

            1, 5, 3

        )

        if st.form_submit_button(
            "新增時間偏好",
            type="primary"
        ):

            new_period = {

                "category": category,

                "start": int(early),

                "end": int(late),

                "weight": int(weight)

            }

            if early >= late:

                st.error(
                    "結束時間必須晚於開始時間"
                )

            elif any(

                p["category"] == category

                and p["start"] < late

                and early < p["end"]

                for p in d["periods"]

            ):

                st.error(
                    "同類別的偏好時段不可重疊"
                )

            else:

                d["periods"].append(
                    new_period
                )

                persist()

                st.rerun()

    # ==========================================
    # 6. 偏好權重說明
    # ==========================================

    with st.expander("偏好權重的意義"):

        st.dataframe(

            pd.DataFrame({

                "權重": list(
                    weight_labels.keys()
                ),

                "意義": list(
                    weight_labels.values()
                )

            }),

            hide_index=True,

            width="stretch"

        )

        st.latex(
            r"P_{\mathrm{raw}}="
            r"\sum_i\sum_t q_{it}x_{it}"
        )

        st.write(
            "例如：120 分鐘的學習任務，"
            "共有 8 個時間格。"
        )

        st.latex(r"8\times5=40")

        st.write(
            "若全部安排在權重 5 的時段，"
            "便可取得 40 分的原始偏好收益。"
        )

    # ==========================================
    # 7. 目前時間偏好資料表
    # ==========================================

    st.divider()

    st.subheader("目前時間偏好")

    if d["periods"]:

        pref_rows = []

        for i, p in enumerate(d["periods"]):

            pref_rows.append({

                "編號": i + 1,

                "類別": p["category"],

                "開始": pref_time_label(
                    p["start"]
                ),

                "結束": pref_time_label(
                    p["end"]
                ),

                "權重": p["weight"],

                "重要程度": weight_labels.get(
                    p["weight"], ""
                )

            })

        st.dataframe(

            pd.DataFrame(pref_rows),

            hide_index=True,

            width="stretch"

        )

        # ======================================
        # 8. 時間偏好視覺化
        # ======================================

        visual_rows = []

        for p in d["periods"]:

            visual_rows.append({

                "類別": p["category"],

                "開始": p["start"] / 4,

                "長度": (
                    p["end"] - p["start"]
                ) / 4,

                "權重": p["weight"],

                "顯示文字": (
                    f"權重 {p['weight']}"
                )

            })

        visual_df = pd.DataFrame(
            visual_rows
        )

        pref_fig = px.bar(

            visual_df,

            x="長度",

            y="類別",

            base="開始",

            color="權重",

            text="顯示文字",

            orientation="h",

            color_continuous_scale="Blues",

            range_color=[1, 5]

        )

        pref_fig.update_layout(

            barmode="overlay",

            xaxis=dict(

                range=[0, 24],

                tickvals=list(
                    range(0, 25, 2)
                ),

                ticktext=[

                    f"{h:02d}:00"

                    for h in range(0, 25, 2)

                ],

                title="時間"

            ),

            yaxis_title="任務類別",

            height=max(

                250,

                len(
                    visual_df["類別"].unique()
                ) * 65 + 120

            )

        )

        st.plotly_chart(

            pref_fig,

            width="stretch"

        )

        # ======================================
        # 9. 修改時間偏好
        # ======================================

        st.subheader("管理時間偏好")

        pref_index = st.selectbox(

            "選擇要管理的偏好",

            range(len(d["periods"])),

            format_func=lambda i: (

                f"{i + 1}. "

                f"{d['periods'][i]['category']} "

                f"{pref_time_label(d['periods'][i]['start'])}"

                "–"

                f"{pref_time_label(d['periods'][i]['end'])}"

            ),

            key="manage_preference_index"

        )

        current_pref = d["periods"][pref_index]

        with st.expander("修改時間偏好"):

            categories = list(dict.fromkeys(

                d["categories"]

                + [current_pref["category"]]

            ))

            with st.form(
                f"edit_preference_{pref_index}"
            ):

                edit_category = st.selectbox(

                    "偏好類別",

                    categories,

                    index=categories.index(
                        current_pref["category"]
                    )

                )

                c1, c2 = st.columns(2)

                edit_start = c1.selectbox(

                    "偏好開始時間",

                    range(96),

                    index=int(
                        current_pref["start"]
                    ),

                    format_func=pref_time_label

                )

                edit_end = c2.selectbox(

                    "偏好結束時間",

                    range(1, 97),

                    index=int(
                        current_pref["end"]
                    ) - 1,

                    format_func=pref_time_label

                )

                edit_weight = st.slider(

                    "偏好權重",

                    1, 5,

                    int(current_pref["weight"])

                )

                if st.form_submit_button(
                    "儲存偏好修改"
                ):

                    if edit_start >= edit_end:

                        st.error(
                            "時間範圍不合法"
                        )

                    elif any(

                        i != pref_index

                        and p["category"]
                        == edit_category

                        and p["start"] < edit_end

                        and edit_start < p["end"]

                        for i, p in enumerate(
                            d["periods"]
                        )

                    ):

                        st.error(
                            "同類別的偏好時段不可重疊"
                        )

                    else:

                        d["periods"][pref_index] = {

                            "category": edit_category,

                            "start": int(edit_start),

                            "end": int(edit_end),

                            "weight": int(edit_weight)

                        }

                        persist()

                        st.rerun()

        # ======================================
        # 10. 刪除時間偏好
        # ======================================

        if st.button("刪除所選時間偏好"):

            d["periods"].pop(pref_index)

            persist()

            st.rerun()

        # ======================================
        # 11. 清除全部偏好
        # ======================================

        confirm_clear = st.checkbox(
            "確認清除全部時間偏好"
        )

        if st.button(

            "清除全部時間偏好",

            disabled=not confirm_clear

        ):

            d["periods"] = []

            persist()

            st.rerun()

    else:

        st.info("目前尚未設定時間偏好")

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

