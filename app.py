import math
import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import datetime,timedelta,time
from engine import *
from storage import register,login,load,save
from services import ai_tasks, route_minutes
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

    st.subheader("AI 智慧任務助理")

    st.caption(
        "使用文字或語音描述想完成的事情，"
        "AI 將自動辨識任務、分類、時間及重要程度。"
    )

    # ==========================================
    # 1. Gemini API 設定
    # ==========================================

    with st.expander("Gemini API 設定", expanded=True):

        ai_key = st.text_input(
            "Gemini API Key",
            type="password",
            key="lifeopt_ai_key"
        )

        ai_model = st.text_input(
            "模型名稱",
            value="gemini-3.5-flash-lite",
            key="lifeopt_ai_model"
        )

        st.caption(
            "API Key 僅供本次工作階段使用，"
            "不會儲存至 LifeOpt 資料庫。"
        )

    # ==========================================
    # 2. 目前排程範圍
    # ==========================================

    ai_end_date = startdate + timedelta(
        days=days - 1
    )

    c1, c2 = st.columns(2)

    c1.metric(
        "排程起始日期",
        str(startdate)
    )

    c2.metric(
        "排程結束日期",
        str(ai_end_date)
    )

    # ==========================================
    # 3. 輸入任務描述
    # ==========================================

    input_method = st.radio(
        "輸入方式",
        ["文字輸入", "語音輸入"],
        horizontal=True,
        key="ai_input_method"
    )

    ai_text = ""
    ai_audio = None

    if input_method == "文字輸入":

        ai_text = st.text_area(
            "描述你想完成的任務",
            height=160,
            placeholder=(
                "例如：今天早上9點到12點想花"
                "2小時複習作業研究，"
                "下午想運動1小時，"
                "晚上想看2小時的電影。"
            ),
            key="lifeopt_ai_text"
        )

    else:

        ai_audio = st.audio_input(
            "錄製任務描述",
            key="lifeopt_ai_audio"
        )

        ai_text = st.text_area(
            "補充說明（選填）",
            key="lifeopt_ai_audio_note"
        )

    # ==========================================
    # 4. 呼叫 Gemini API
    # ==========================================

    if st.button(
        "AI 解析任務",
        type="primary",
        key="lifeopt_ai_parse"
    ):

        st.session_state.pop(
            "ai_tasks_draft",
            None
        )

        try:

            with st.spinner(
                "Gemini 正在解析任務..."
            ):

                parsed_tasks = ai_tasks(

                    key=ai_key,

                    model=ai_model,

                    text=ai_text,

                    audio=(
                        ai_audio.getvalue()
                        if ai_audio is not None
                        else None
                    ),

                    categories=d["categories"],

                    start_date=startdate,

                    days=days

                )

            st.session_state.ai_tasks_draft = {
                "tasks": parsed_tasks,
                "start_date": str(startdate),
                "days": days,
                "owner": str(user)
            }

            st.session_state.ai_draft_version = (
                st.session_state.get(
                    "ai_draft_version", 0
                ) + 1
            )

        except Exception as error:

            st.error(str(error))

    # ==========================================
    # 5. 時間轉換輔助函式
    # ==========================================

    def ai_time_label(s):

        s = int(s)

        return (
            f"{s // 4:02d}:"
            f"{s % 4 * 15:02d}"
        )


    def ai_split_slot(s, is_end=False):

        s = int(s)

        if (
            is_end
            and s > 0
            and s % 96 == 0
        ):

            return s // 96 - 1, 96

        return s // 96, s % 96


    # ==========================================
    # 6. AI 解析結果確認
    # ==========================================

    draft = st.session_state.get(
        "ai_tasks_draft"
    )

    if draft is not None:

        if draft.get("owner") != str(user):

            st.session_state.pop(
                "ai_tasks_draft",
                None
            )

            draft = None

        elif (
            draft["start_date"] != str(startdate)
            or draft["days"] != days
        ):

            st.warning(
                "排程日期或範圍已變更，"
                "請重新執行 AI 解析。"
            )

            st.session_state.pop(
                "ai_tasks_draft",
                None
            )

            draft = None

    if draft is not None:

        tasks_draft = draft["tasks"]

        version = st.session_state.get(
            "ai_draft_version", 0
        )

        st.divider()

        st.success(
            f"成功辨識 {len(tasks_draft)} 筆任務"
        )

        st.caption(
            "請確認以下資料。AI 可能會暫估"
            "未明確指定的資訊，你可以自行修改。"
        )

        c1, c2 = st.columns(2)

        c1.metric(
            "辨識任務數",
            len(tasks_draft)
        )

        c2.metric(
            "AI 估計總分鐘",
            sum(
                t["duration"]
                for t in tasks_draft
            )
        )

        # ======================================
        # 7. 可編輯任務表單
        # ======================================

        edited_tasks = []

        with st.form(
            f"ai_confirm_form_{version}"
        ):

            for i, task in enumerate(
                tasks_draft
            ):

                prefix = (
                    f"ai_{version}_{i}"
                )

                with st.container(border=True):

                    st.markdown(
                        f"### 任務 {i + 1}"
                    )

                    selected = st.checkbox(
                        "加入此任務",
                        value=True,
                        key=f"{prefix}_selected"
                    )

                    name = st.text_input(
                        "任務名稱",
                        value=task["name"],
                        key=f"{prefix}_name"
                    )

                    c1, c2 = st.columns(2)

                    category_options = list(
                        d["categories"]
                    )

                    category_index = (
                        category_options.index(
                            task["category"]
                        )
                        if task["category"]
                        in category_options
                        else 0
                    )

                    category = c1.selectbox(
                        "任務類別",
                        category_options,
                        index=category_index,
                        key=f"{prefix}_category"
                    )

                    duration = c2.number_input(
                        "所需分鐘",
                        min_value=1,
                        max_value=10080,
                        value=int(
                            task["duration"]
                        ),
                        step=15,
                        key=f"{prefix}_duration"
                    )

                    priority = st.slider(
                        "優先程度",
                        1, 5,
                        int(task["priority"]),
                        key=f"{prefix}_priority"
                    )

                    c1, c2 = st.columns(2)

                    required = c1.checkbox(
                        "必要任務",
                        value=task["required"],
                        key=f"{prefix}_required"
                    )

                    split = c2.checkbox(
                        "允許分段",
                        value=task["split"],
                        key=f"{prefix}_split"
                    )

                    # 原始時間格轉換
                    # 為日期及當日時間

                    early_day, early_slot = (
                        ai_split_slot(
                            task["earliest"]
                        )
                    )

                    late_day, late_slot = (
                        ai_split_slot(
                            task["deadline"],
                            is_end=True
                        )
                    )

                    st.markdown(
                        "**可安排時間範圍**"
                    )

                    c1, c2 = st.columns(2)

                    start_day = c1.selectbox(

                        "最早開始日期",

                        range(days),

                        index=early_day,

                        format_func=lambda x: str(
                            startdate
                            + timedelta(days=x)
                        ),

                        key=f"{prefix}_start_day"

                    )

                    start_slot = c2.selectbox(

                        "最早開始時間",

                        range(96),

                        index=early_slot,

                        format_func=ai_time_label,

                        key=f"{prefix}_start_slot"

                    )

                    c1, c2 = st.columns(2)

                    end_day = c1.selectbox(

                        "最晚完成日期",

                        range(days),

                        index=late_day,

                        format_func=lambda x: str(
                            startdate
                            + timedelta(days=x)
                        ),

                        key=f"{prefix}_end_day"

                    )

                    end_slot = c2.selectbox(

                        "最晚完成時間",

                        range(1, 97),

                        index=late_slot - 1,

                        format_func=ai_time_label,

                        key=f"{prefix}_end_slot"

                    )

                    earliest = (
                        start_day * 96
                        + start_slot
                    )

                    deadline = (
                        end_day * 96
                        + end_slot
                    )

                    if selected:

                        edited_tasks.append({

                            "name": name.strip(),

                            "duration": int(
                                duration
                            ),

                            "category": category,

                            "priority": int(
                                priority
                            ),

                            "required": required,

                            "split": split,

                            "earliest": earliest,

                            "deadline": deadline

                        })

            # ==================================
            # 8. 確認並新增任務
            # ==================================

            submitted = st.form_submit_button(
                "確認加入所選任務",
                type="primary"
            )

            if submitted:

                errors = []

                if not edited_tasks:

                    errors.append(
                        "請至少選擇一筆任務"
                    )

                for task in edited_tasks:

                    name = task["name"]

                    earliest = task["earliest"]

                    deadline = task["deadline"]

                    duration_slots = (
                        task["duration"] + 14
                    ) // 15

                    if not name:

                        errors.append(
                            "任務名稱不可為空"
                        )

                    elif (
                        task["category"]
                        not in d["categories"]
                    ):

                        errors.append(
                            f"{name}：分類不存在"
                        )

                    elif not (
                        0 <= earliest
                        < deadline
                        <= H
                    ):

                        errors.append(
                            f"{name}："
                            "可安排時間範圍不合法"
                        )

                    elif (
                        duration_slots
                        > deadline - earliest
                    ):

                        errors.append(
                            f"{name}："
                            "所需時間超過可安排範圍"
                        )

                if errors:

                    for error in errors:

                        st.error(error)

                else:

                    d["tasks"].extend(
                        edited_tasks
                    )

                    persist()

                    st.session_state.pop(
                        "ai_tasks_draft",
                        None
                    )

                    st.session_state.ai_success = {
                        "count": len(edited_tasks),
                        "owner": str(user)
                    }

                    st.rerun()

        # ======================================
        # 9. 放棄解析結果
        # ======================================

        if st.button(
            "放棄本次解析結果",
            key="lifeopt_ai_cancel"
        ):

            st.session_state.pop(
                "ai_tasks_draft",
                None
            )

            st.rerun()

    # ==========================================
    # 10. 新增成功訊息
    # ==========================================

    ai_success = st.session_state.pop(
        "ai_success",
        None
    )

    if (
        ai_success is not None
        and ai_success["owner"] == str(user)
    ):

        st.success(
            f"已成功加入 "
            f"{ai_success['count']} 筆彈性任務！"
            "請至「2 行程」查看。"
        )

    # ==========================================
    # 11. 使用說明
    # ==========================================

    with st.expander("AI 助理使用說明"):

        st.markdown("""
**支援的自然語言描述：**

- 花兩個小時複習線性代數。
- 今天下午三點到六點安排一小時運動。
- 明天早上讀書兩小時，晚上看電影。
- 完成作業研究報告，需要三小時，可以分段。
- 星期五前一定要完成專題報告。

**注意事項：**

- AI 解析結果不會直接加入正式任務。
- 使用者可修改任務資訊並選擇要加入的項目。
- 指定日期必須位於目前的排程範圍內。
- 未指定日期及時間時，可能使用整個排程範圍。
- 所有正式任務仍由 CP-SAT 進行最佳化排程。
- AI 不保證每次解析完全正確。
- 文字與錄音會傳送至 Gemini API 進行解析。
        """)

with tabs[5]:

    st.subheader("交通時間管理")

    st.caption(
        "設定前往固定行程所需的交通時間。"
        "可手動輸入，或使用 Google Routes API 估算。"
    )

    # ==========================================
    # 1. 輔助函式
    # ==========================================

    def traffic_time_label(s):

        s = int(s)

        return f"{s // 4:02d}:{s % 4 * 15:02d}"


    def traffic_slots(minutes):

        return (int(minutes) + 14) // 15


    traffic_modes = {

        "開車": "DRIVE",

        "步行": "WALK",

        "自行車": "BICYCLE",

        "大眾運輸": "TRANSIT"

    }

    # ==========================================
    # 2. 交通時間統計
    # ==========================================

    fixed_count = len(d["fixed"])

    travel_count = sum(

        int(f.get("travel", 0)) > 0

        for f in d["fixed"]

    )

    total_travel = sum(

        traffic_slots(f.get("travel", 0)) * 15

        for f in d["fixed"]

    )

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "固定行程數量",
        fixed_count
    )

    c2.metric(
        "已設定交通的行程",
        travel_count
    )

    c3.metric(
        "交通保留時間合計",
        f"{total_travel} 分鐘"
    )

    st.caption(
        "上述統計以已儲存的固定行程設定為單位，"
        "尚未展開每週重複行程。"
    )

    # ==========================================
    # 3. 固定行程交通資料表
    # ==========================================

    st.subheader("目前交通設定")

    if not d["fixed"]:

        st.info(
            "目前沒有固定行程，"
            "請先至「2 行程」新增固定行程。"
        )

    else:

        traffic_rows = []

        for f in d["fixed"]:

            original_minutes = int(
                f.get("travel", 0)
            )

            reserved_minutes = (
                traffic_slots(original_minutes) * 15
            )

            traffic_rows.append({

                "行程名稱": f["name"],

                "日期": f.get("date", ""),

                "開始時間": traffic_time_label(
                    f["start"] % 96
                ),

                "地點": f.get("location", ""),

                "交通分鐘": original_minutes,

                "模型保留分鐘": reserved_minutes,

                "每週重複": (
                    "是"
                    if f.get("repeat", False)
                    else "否"
                )

            })

        st.dataframe(

            pd.DataFrame(traffic_rows),

            hide_index=True,

            width="stretch"

        )

        # ======================================
        # 4. 選擇固定行程
        # ======================================

        st.divider()

        st.subheader("設定行程交通時間")

        traffic_index = st.selectbox(

            "選擇固定行程",

            range(len(d["fixed"])),

            format_func=lambda i: (

                f"{d['fixed'][i]['name']}"

                f"｜{d['fixed'][i].get('date', '')}"

                f"｜{traffic_time_label(d['fixed'][i]['start'] % 96)}"

            ),

            key="traffic_fixed_index"

        )

        selected_fixed = d["fixed"][
            traffic_index
        ]

        current_travel = int(
            selected_fixed.get("travel", 0)
        )

        event_start = (
            selected_fixed["start"] % 96
        )

        event_duration = (

            selected_fixed["end"]

            - selected_fixed["start"]

        )

        event_end = event_start + event_duration

        event_identity = (

            str(user),

            traffic_index,

            selected_fixed["name"],

            selected_fixed.get("date", ""),

            selected_fixed["start"],

            selected_fixed["end"],

            selected_fixed.get("location", "")

        )

        # 切換行程時，重新建立相關輸入欄位

        if (
            st.session_state.get("traffic_event_identity")
            != event_identity
        ):

            st.session_state.traffic_event_identity = (
                event_identity
            )

            st.session_state.pop(
                "traffic_api_result", None
            )

            st.session_state.pop(
                "traffic_manual_minutes", None
            )

            st.session_state.pop(
                "traffic_destination", None
            )

            st.session_state.pop(
                "traffic_source", None
            )

        c1, c2, c3 = st.columns(3)

        c1.metric(

            "行程開始",

            traffic_time_label(event_start)

        )

        c2.metric(

            "行程結束",

            traffic_time_label(event_end)

        )

        c3.metric(

            "目前交通時間",

            f"{current_travel} 分鐘"

        )

        st.write(

            "行程地點：",

            selected_fixed.get("location")
            or "尚未設定"

        )

        # ======================================
        # 5. 選擇交通時間來源
        # ======================================

        traffic_source = st.radio(

            "交通時間設定方式",

            ["手動輸入", "Google Routes API"],

            horizontal=True,

            key="traffic_source"

        )

        proposed_minutes = None

        # ======================================
        # 6. 手動輸入交通時間
        # ======================================

        if traffic_source == "手動輸入":

            proposed_minutes = st.number_input(

                "所需交通時間（分鐘）",

                min_value=0,

                max_value=max(
                    600, current_travel
                ),

                value=current_travel,

                step=1,

                key="traffic_manual_minutes"

            )

            st.caption(
                "設定為 0 分鐘，代表此行程"
                "不需要額外保留交通時間。"
            )

        # ======================================
        # 7. Google Routes API
        # ======================================

        else:

            st.caption(
                "Google Routes API 可能需要啟用"
                "Google Cloud 帳單及相關服務。"
            )

            route_key = st.text_input(

                "Google Routes API Key",

                type="password",

                key="lifeopt_route_key"

            )

            origin = st.text_input(

                "出發地",

                placeholder="例如：台北車站",

                key="traffic_origin"

            )

            destination = st.text_input(

                "目的地",

                value=selected_fixed.get(
                    "location", ""
                ) or "",

                key="traffic_destination"

            )

            traffic_mode_name = st.selectbox(

                "交通方式",

                list(traffic_modes.keys()),

                key="traffic_mode_name"

            )

            traffic_mode = traffic_modes[
                traffic_mode_name
            ]

            route_signature = (

                event_identity,

                origin.strip(),

                destination.strip(),

                traffic_mode

            )

            # ==================================
            # API 估算
            # ==================================

            if st.button(

                "API 估算交通時間",

                type="primary"

            ):

                # 避免失敗時沿用上次結果

                st.session_state.pop(
                    "traffic_api_result", None
                )

                if not route_key.strip():

                    st.error(
                        "請輸入 Routes API Key"
                    )

                elif (
                    not origin.strip()
                    or not destination.strip()
                ):

                    st.error(
                        "請輸入完整的出發地及目的地"
                    )

                else:

                    try:

                        with st.spinner(
                            "正在估算交通時間..."
                        ):

                            estimated_minutes = (
                                route_minutes(

                                    route_key.strip(),

                                    origin.strip(),

                                    destination.strip(),

                                    traffic_mode

                                )
                            )

                        if (
                            type(estimated_minutes) is not int
                            or estimated_minutes < 0
                        ):

                            st.error(
                                "API 回傳的交通時間不合法"
                            )

                        else:

                            st.session_state.traffic_api_result = {

                                "signature": route_signature,

                                "minutes": estimated_minutes

                            }

                    except Exception:

                        st.error(
                            "交通時間估算失敗。"
                            "請確認 API Key、服務權限、"
                            "帳單設定及路線資訊。"
                        )

            # ==================================
            # 驗證估算結果是否仍適用
            # ==================================

            route_result = st.session_state.get(
                "traffic_api_result"
            )

            if route_result is not None:

                if (
                    route_result["signature"]
                    == route_signature
                ):

                    proposed_minutes = (
                        route_result["minutes"]
                    )

                    st.success(
                        f"API 估計交通時間："
                        f"{proposed_minutes} 分鐘"
                    )

                else:

                    st.session_state.pop(
                        "traffic_api_result", None
                    )

                    st.warning(
                        "路線設定已變更，"
                        "請重新執行 API 估算。"
                    )

        # ======================================
        # 8. 模型交通時間轉換
        # ======================================

        if proposed_minutes is not None:

            proposed_minutes = int(
                proposed_minutes
            )

            reserved_slots = traffic_slots(
                proposed_minutes
            )

            reserved_minutes = (
                reserved_slots * 15
            )

            travel_start = (

                event_start

                - reserved_slots

            )

            st.divider()

            st.subheader("交通時間預覽")

            c1, c2, c3 = st.columns(3)

            c1.metric(

                "原本交通時間",

                f"{current_travel} 分鐘"

            )

            c2.metric(

                "新交通時間",

                f"{proposed_minutes} 分鐘",

                delta=(
                    f"{proposed_minutes - current_travel:+d}"
                    " 分鐘"
                ),

                delta_color="off"

            )

            c3.metric(

                "模型實際保留時間",

                f"{reserved_minutes} 分鐘"

            )

            st.caption(
                "CP-SAT 使用 15 分鐘時間格，"
                "交通時間會向上取整。"
            )

            st.latex(

                rf"\left\lceil"
                rf"\frac{{{proposed_minutes}}}{{15}}"
                rf"\right\rceil"
                rf"\times15"
                rf"={reserved_minutes}"

            )

            # ==================================
            # 9. 跨日交通檢查
            # ==================================

            if travel_start < 0:

                st.warning(
                    "交通時間可能需要從前一天開始。"
                    "目前無法保證跨日前的交通"
                    "會完整包含於排程範圍內。"
                    "請確認實際排程結果。"
                )

            # ==================================
            # 10. 交通與固定行程時間軸
            # ==================================

            preview_rows = []

            if reserved_minutes > 0:

                preview_rows.append({

                    "名稱": "前往行程",

                    "開始": travel_start / 4,

                    "長度": reserved_slots / 4,

                    "類型": "交通",

                    "顯示文字": (
                        f"交通 {reserved_minutes} 分鐘"
                    )

                })

            preview_rows.append({

                "名稱": selected_fixed["name"],

                "開始": event_start / 4,

                "長度": event_duration / 4,

                "類型": "固定行程",

                "顯示文字": selected_fixed["name"]

            })

            preview_df = pd.DataFrame(
                preview_rows
            )

            traffic_fig = px.bar(

                preview_df,

                x="長度",

                y=["排程預覽"] * len(preview_df),

                base="開始",

                color="類型",

                text="顯示文字",

                orientation="h",

                color_discrete_map={

                    "交通": "#E69A9A",

                    "固定行程": "#4472C4"

                }

            )

            tick_start = min(

                0,

                math.floor(travel_start / 4)

            )

            tick_end = max(

                24,

                math.ceil(event_end / 4)

            )

            tick_hours = sorted(set(

                list(
                    range(tick_start, tick_end + 1, 2)
                )

                + [tick_end]

            ))

            traffic_fig.update_layout(

                barmode="overlay",

                height=220,

                xaxis=dict(

                    range=[tick_start, tick_end],

                    tickvals=tick_hours,

                    ticktext=[

                        (
                            f"前日 {h % 24:02d}:00"
                            if h < 0
                            else f"{h:02d}:00"
                        )

                        for h in tick_hours

                    ],

                    title="時間"

                ),

                yaxis_title=None,

                legend_title=None,

                margin=dict(
                    t=20,
                    b=20,
                    l=20,
                    r=20
                )

            )

            st.plotly_chart(

                traffic_fig,

                width="stretch"

            )

            if travel_start >= 0:

                st.write(

                    "預計出發時間：",

                    traffic_time_label(
                        travel_start
                    )

                )

            st.write(

                "固定行程開始時間：",

                traffic_time_label(
                    event_start
                )

            )

            # ==================================
            # 11. 儲存交通時間
            # ==================================

            if st.button(

                "儲存交通時間",

                type="primary",

                key="save_traffic_minutes"

            ):

                d["fixed"][traffic_index]["travel"] = (
                    proposed_minutes
                )

                persist()

                st.session_state.traffic_saved = {

                    "owner": str(user),

                    "name": selected_fixed["name"],

                    "minutes": proposed_minutes

                }

                st.rerun()

        # ======================================
        # 12. 儲存成功訊息
        # ======================================

        traffic_saved = st.session_state.pop(
            "traffic_saved", None
        )

        if (
            traffic_saved is not None
            and traffic_saved["owner"] == str(user)
        ):

            st.success(

                f"已成功更新"
                f"「{traffic_saved['name']}」的交通時間："
                f"{traffic_saved['minutes']} 分鐘"

            )

    # ==========================================
    # 13. 使用說明
    # ==========================================

    with st.expander("交通功能使用說明"):

        st.markdown("""
- 交通時間會安排於固定行程開始之前。
- 交通時間屬於模型的時間占用限制。
- 交通分鐘會向上取整至 15 分鐘的倍數。
- 設定為 0 分鐘表示不需要交通時間。
- API 估算結果須確認儲存後才會生效。
- API Key 不會寫入 LifeOpt 資料庫。
- 修改交通設定後，請重新執行最佳化。
- 目前不支援自動 GPS 定位及返程規劃。
        """)

with tabs[6]:

    st.subheader("排程模式管理")

    st.caption(
        "依據目前的生活需求，"
        "設定工作學習與休閒興趣的目標時間比例。"
    )

    # ==========================================
    # 1. 模式基本設定
    # ==========================================

    mode_descriptions = {
        "工作": "適合考試準備、工作期限及高生產力需求。",
        "平衡": "兼顧工作學習與休閒興趣。",
        "自由": "適合假日、休息及個人興趣發展。"
    }

    mode_icons = {
        "工作": "💼",
        "平衡": "⚖️",
        "自由": "🌿"
    }

    # ==========================================
    # 2. 三種模式介紹
    # ==========================================

    st.subheader("排程模式介紹")

    mode_columns = st.columns(3)

    for col, mode_name in zip(
        mode_columns,
        MODES.keys()
    ):

        with col:

            with st.container(border=True):

                target = MODES[mode_name]

                st.markdown(
                    f"### {mode_icons[mode_name]} "
                    f"{mode_name}模式"
                )

                st.metric(
                    "工作學習比例",
                    f"{target}%"
                )

                st.write(
                    f"休閒興趣比例：{100-target}%"
                )

                st.progress(target / 100)

                st.caption(
                    mode_descriptions[mode_name]
                )

    # ==========================================
    # 3. 選擇及儲存模式
    # ==========================================

    st.divider()

    st.subheader("選擇排程模式")

    st.info(
        f"目前已儲存模式：{d['mode']}模式"
    )

    with st.form("schedule_mode_form"):

        selected_mode = st.radio(

            "選擇適合你的排程模式",

            list(MODES.keys()),

            index=list(MODES.keys()).index(
                d["mode"]
            ),

            format_func=lambda m: (
                f"{mode_icons[m]} {m}模式"
                f"｜{MODES[m]}：{100-MODES[m]}"
            )

        )

        if st.form_submit_button(
            "儲存排程模式",
            type="primary"
        ):

            d["mode"] = selected_mode

            persist()

            st.rerun()

    target_ratio = MODES[d["mode"]]

    # ==========================================
    # 4. 目前目標比例視覺化
    # ==========================================

    st.subheader("目前模式的目標比例")

    target_df = pd.DataFrame({

        "類別": [
            "工作與學習",
            "休閒與興趣"
        ],

        "比例": [
            target_ratio,
            100 - target_ratio
        ]

    })

    target_fig = px.pie(

        target_df,

        names="類別",

        values="比例",

        color="類別",

        hole=0.65,

        color_discrete_map={

            "工作與學習": "#4472C4",

            "休閒與興趣": "#299B80"

        }

    )

    target_fig.update_traces(

        textposition="inside",

        textinfo="percent+label",

        sort=False

    )

    target_fig.update_layout(

        height=300,

        legend_title=None,

        margin=dict(
            t=20,
            b=20,
            l=20,
            r=20
        ),

        annotations=[{

            "text": f"{d['mode']}模式",

            "x": 0.5,

            "y": 0.5,

            "font_size": 20,

            "showarrow": False

        }]

    )

    st.plotly_chart(

        target_fig,

        width="stretch"

    )

    # ==========================================
    # 5. 目前彈性任務需求分析
    # ==========================================

    st.divider()

    st.subheader("目前任務時間需求")

    st.caption(
        "以下統計僅包含正式彈性任務，"
        "並以 15 分鐘時間格向上取整。"
        "這是尚未執行最佳化的需求比例，"
        "並非最終排程結果。"
    )

    work_minutes = 0

    leisure_minutes = 0

    other_minutes = 0

    work_required = 0

    leisure_required = 0

    mode_task_rows = []

    for task in d["tasks"]:

        duration = (

            (int(task["duration"]) + 14)

            // 15 * 15

        )

        category = task["category"]

        required = task.get(
            "required", False
        )

        if category in ["工作", "學習"]:

            work_minutes += duration

            group = "工作與學習"

            if required:

                work_required += duration

        elif category in ["休閒", "興趣"]:

            leisure_minutes += duration

            group = "休閒與興趣"

            if required:

                leisure_required += duration

        else:

            other_minutes += duration

            group = "其他類別"

        mode_task_rows.append({

            "任務名稱": task["name"],

            "任務分類": category,

            "模式歸類": group,

            "原始分鐘": task["duration"],

            "模型分鐘": duration,

            "必要任務": (
                "是" if required else "否"
            )

        })

    c1, c2, c3 = st.columns(3)

    c1.metric(

        "工作學習需求",

        f"{work_minutes} 分鐘"

    )

    c2.metric(

        "休閒興趣需求",

        f"{leisure_minutes} 分鐘"

    )

    c3.metric(

        "其他任務需求",

        f"{other_minutes} 分鐘"

    )

    # ==========================================
    # 6. 需求比例與目標比較
    # ==========================================

    total_mode_minutes = (

        work_minutes + leisure_minutes

    )

    if total_mode_minutes > 0:

        actual_ratio = (

            work_minutes

            / total_mode_minutes

            * 100

        )

        ratio_gap = abs(

            actual_ratio - target_ratio

        )

        compare_df = pd.DataFrame({

            "比例類型": [

                "模式目標",

                "目前任務需求"

            ],

            "工作與學習": [

                target_ratio,

                actual_ratio

            ],

            "休閒與興趣": [

                100 - target_ratio,

                100 - actual_ratio

            ]

        })

        compare_long = compare_df.melt(

            id_vars="比例類型",

            var_name="類別",

            value_name="比例"

        )

        compare_fig = px.bar(

            compare_long,

            x="比例",

            y="比例類型",

            color="類別",

            orientation="h",

            text_auto=".1f",

            color_discrete_map={

                "工作與學習": "#4472C4",

                "休閒與興趣": "#299B80"

            }

        )

        compare_fig.update_layout(

            barmode="stack",

            height=240,

            xaxis=dict(

                range=[0, 100],

                ticksuffix="%",

                title="時間比例"

            ),

            yaxis_title=None,

            legend_title=None,

            margin=dict(
                t=20,
                b=20,
                l=20,
                r=20
            )

        )

        st.plotly_chart(

            compare_fig,

            width="stretch"

        )

        c1, c2, c3 = st.columns(3)

        c1.metric(

            "目標工作學習比例",

            f"{target_ratio}%"

        )

        c2.metric(

            "目前工作學習需求比例",

            f"{actual_ratio:.2f}%"

        )

        c3.metric(

            "需求與目標差距",

            f"{ratio_gap:.2f} 個百分點"

        )

        if work_minutes == 0 or leisure_minutes == 0:

            st.info(
                "目前缺少其中一類模式任務。"
                "CP-SAT v2.1 不會對此情況施加"
                "模式比例偏差懲罰。"
            )

        else:

            st.caption(
                "最佳化模型會綜合任務完成、"
                "個人偏好、模式比例及分段懲罰，"
                "決定最後的任務選擇與時間安排。"
            )

    else:

        st.info(
            "目前沒有工作、學習、休閒"
            "或興趣類別的彈性任務。"
        )

    # ==========================================
    # 7. 必要任務分析
    # ==========================================

    st.subheader("必要任務時間需求")

    c1, c2 = st.columns(2)

    c1.metric(

        "必要工作學習",

        f"{work_required} 分鐘"

    )

    c2.metric(

        "必要休閒興趣",

        f"{leisure_required} 分鐘"

    )

    st.caption(
        "必要任務必須完成。"
        "若所有限制無法同時滿足，模型可能無解；"
        "系統不會為了達成模式比例而捨棄必要任務。"
    )

    # ==========================================
    # 8. 任務分類明細
    # ==========================================

    with st.expander("查看任務需求明細"):

        if mode_task_rows:

            st.dataframe(

                pd.DataFrame(mode_task_rows),

                hide_index=True,

                width="stretch"

            )

        else:

            st.info("目前沒有彈性任務")

    # ==========================================
    # 9. 數學模型說明
    # ==========================================

    st.divider()

    with st.expander("排程模式的數學模型"):

        st.write(
            "令 W 為被安排的工作學習時間，"
            "R 為被安排的休閒興趣時間。"
        )

        st.latex(
            r"W=\sum_{i\in I_W}d_i y_i"
        )

        st.latex(
            r"R=\sum_{i\in I_R}d_i y_i"
        )

        st.write("實際工作學習比例：")

        st.latex(
            r"\frac{W}{W+R}"
        )

        st.write("目前模式的目標比例：")

        st.latex(
            rf"\rho={target_ratio / 100:.2f}"
        )

        st.write("CP-SAT 整數化模式偏差：")

        st.latex(
            r"D=\left|"
            r"\left\lfloor"
            r"\frac{1000W}{W+R}"
            r"\right\rfloor"
            r"-1000\rho"
            r"\right|"
        )

        st.caption(
            "上述偏差公式適用於原始任務同時包含"
            "兩類模式任務，且 W+R>0 的情況。"
        )

        st.markdown("""
**模型特殊情況：**

- 原始任務缺少其中一類時，模式偏差設為 0。
- 原始任務包含兩類，但皆未被選入時，模式偏差設為 1000。
- 固定行程、交通及其他類別不計入 W 或 R。
- 排程模式屬於軟性最佳化目標，而非硬性限制。
- 修改排程模式後，需要重新執行最佳化。
        """)

with tabs[7]:

    import json
    import hashlib

    st.subheader("智慧排程最佳化")

    st.caption(
        "LifeOpt v2.1｜CP-SAT 多目標最佳化模型"
    )

    # ==========================================
    # 1. 輔助函式
    # ==========================================

    def opt_slots(minutes):

        return (int(minutes) + 14) // 15


    def opt_time_label(s):

        s = int(s)

        day = s // 96

        local_slot = s % 96

        date = startdate + timedelta(days=day)

        return (
            f"{date} "
            f"{local_slot // 4:02d}:"
            f"{local_slot % 4 * 15:02d}"
        )


    # ==========================================
    # 2. 展開固定行程
    # ==========================================

    fixed = []

    for f in d["fixed"]:

        for i in range(days):

            date = startdate + timedelta(
                days=i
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

    # ==========================================
    # 3. 複製正式彈性任務
    # ==========================================

    tasks = [
        dict(t)
        for t in d["tasks"]
    ]

    ordinary_count = len(tasks)

    # ==========================================
    # 4. 自動生成每日生活任務
    # ==========================================

    life_count = 0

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

                "category": config["category"],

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

            life_count += 1

    # ==========================================
    # 5. 排程資料摘要
    # ==========================================

    st.subheader("本次排程摘要")

    st.write(
        f"排程期間：{startdate} ～ "
        f"{startdate + timedelta(days=days - 1)}"
    )

    st.write(
        f"目前排程模式：{d['mode']}模式"
        f"（{MODES[d['mode']]}："
        f"{100 - MODES[d['mode']]}）"
    )

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "排程天數",
        days
    )

    c2.metric(
        "一般彈性任務",
        ordinary_count
    )

    c3.metric(
        "每日生活任務",
        life_count
    )

    c4.metric(
        "固定行程",
        len(fixed)
    )

    required_count = sum(
        t.get("required", False)
        for t in tasks
    )

    optional_count = (
        len(tasks) - required_count
    )

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "總彈性任務數",
        len(tasks)
    )

    c2.metric(
        "必要任務",
        required_count
    )

    c3.metric(
        "非必要任務",
        optional_count
    )

    # ==========================================
    # 6. 建立清醒與睡眠時間格
    # ==========================================

    horizon = days * 96

    wake_slot = int(d["wake"])

    sleep_slot = int(d["sleep"])

    free_slots = opt_slots(
        d["free"]
    )

    awake_set = set()

    for t in range(horizon):

        local_slot = t % 96

        if wake_slot < sleep_slot:

            awake = (
                wake_slot
                <= local_slot
                < sleep_slot
            )

        elif wake_slot > sleep_slot:

            awake = (
                local_slot >= wake_slot
                or local_slot < sleep_slot
            )

        else:

            awake = False

        if awake:

            awake_set.add(t)

    # ==========================================
    # 7. 固定行程及交通占用時間
    # ==========================================

    fixed_set = set()

    travel_set = set()

    occupied_by = {}

    warning_messages = []

    conflict_messages = []

    for f in fixed:

        start = int(f["start"])

        end = int(f["end"])

        travel_length = opt_slots(
            f.get("travel", 0)
        )

        travel_start = (
            start - travel_length
        )

        if not (
            0 <= start < end <= horizon
        ):

            warning_messages.append(
                f"「{f['name']}」"
                "的固定行程時間超出排程範圍。"
            )

        if travel_start < 0:

            warning_messages.append(
                f"「{f['name']}」"
                "的交通時間超出排程起點。"
            )

        event_slots = set(

            range(
                max(0, start),
                min(horizon, end)
            )

        )

        transport_slots = set(

            range(
                max(0, travel_start),
                min(horizon, start)
            )

        )

        fixed_set.update(
            event_slots
        )

        travel_set.update(
            transport_slots
        )

        blocks = [

            (
                f["name"],
                event_slots
            ),

            (
                f"前往 {f['name']}",
                transport_slots
            )

        ]

        for label, block in blocks:

            # 檢查是否占用睡眠時段

            if block - awake_set:

                warning_messages.append(

                    f"「{label}」"
                    "包含睡眠時段，"
                    "請確認生活設定。"

                )

            # 檢查固定行程及交通重疊

            for t in sorted(block):

                if t in occupied_by:

                    conflict_messages.append(

                        f"{opt_time_label(t)}："

                        f"「{occupied_by[t]}」"

                        f"與「{label}」重疊"

                    )

                else:

                    occupied_by[t] = label

    blocked_set = (
        fixed_set | travel_set
    )

    # ==========================================
    # 8. 每日可用任務時間
    # ==========================================

    capacity_rows = []

    total_available = 0

    for day in range(days):

        day_slots = set(

            range(
                day * 96,
                (day + 1) * 96
            )

        )

        daily_awake = (

            awake_set & day_slots

        )

        daily_fixed = (

            fixed_set & daily_awake

        )

        # 使用集合差集避免重複扣除

        daily_travel = (

            (travel_set - fixed_set)

            & daily_awake

        )

        daily_blocked = (

            blocked_set & daily_awake

        )

        remaining_slots = (

            len(daily_awake)

            - len(daily_blocked)

        )

        available_slots = max(

            0,

            remaining_slots - free_slots

        )

        effective_free = min(

            remaining_slots,

            free_slots

        )

        if remaining_slots < free_slots:

            warning_messages.append(

                f"第 {day + 1} 天的剩餘清醒時間"

                "不足以滿足最低自由時間。"

            )

        total_available += (

            available_slots * 15

        )

        capacity_rows.append({

            "日期": str(

                startdate
                + timedelta(days=day)

            ),

            "清醒時間": (
                len(daily_awake) * 15
            ),

            "睡眠時間": (
                96 - len(daily_awake)
            ) * 15,

            "固定行程": (
                len(daily_fixed) * 15
            ),

            "交通時間": (
                len(daily_travel) * 15
            ),

            "最低自由時間": (
                free_slots * 15
            ),

            "自由時間預留": (
                effective_free * 15
            ),

            "可用任務時間": (
                available_slots * 15
            )

        })

    # ==========================================
    # 9. 任務需求分析
    # ==========================================

    required_minutes = sum(

        opt_slots(t["duration"]) * 15

        for t in tasks

        if t.get("required", False)

    )

    optional_minutes = sum(

        opt_slots(t["duration"]) * 15

        for t in tasks

        if not t.get("required", False)

    )

    total_demand = (

        required_minutes
        + optional_minutes

    )

    # ==========================================
    # 10. 時間容量統計
    # ==========================================

    st.divider()

    st.subheader("排程時間容量分析")

    capacity_df = pd.DataFrame(
        capacity_rows
    )

    st.dataframe(

        capacity_df.drop(
            columns=["自由時間預留"]
        ),

        hide_index=True,

        width="stretch"

    )

    st.caption(
        "所有時間均以分鐘為單位。"
        "固定行程及交通只扣除清醒時段內的占用，"
        "重疊區間不會重複扣除。"
    )

    c1, c2, c3 = st.columns(3)

    c1.metric(

        "清醒時間合計",

        f"{len(awake_set) * 15} 分鐘"

    )

    c2.metric(

        "固定及交通占用",

        f"{len(blocked_set & awake_set) * 15} 分鐘"

    )

    c3.metric(

        "可用任務時間",

        f"{total_available} 分鐘"

    )

    # ==========================================
    # 11. 每日時間分配視覺化
    # ==========================================

    capacity_visual = capacity_df.melt(

        id_vars="日期",

        value_vars=[

            "睡眠時間",

            "固定行程",

            "交通時間",

            "自由時間預留",

            "可用任務時間"

        ],

        var_name="時間類型",

        value_name="分鐘"

    )

    capacity_fig = px.bar(

        capacity_visual,

        x="分鐘",

        y="日期",

        color="時間類型",

        orientation="h",

        color_discrete_map={

            "睡眠時間": "#939AA7",

            "固定行程": "#8064A2",

            "交通時間": "#E69A9A",

            "自由時間預留": "#299B80",

            "可用任務時間": "#4472C4"

        }

    )

    capacity_fig.update_layout(

        barmode="stack",

        height=max(
            230,
            days * 55 + 120
        ),

        xaxis=dict(

            range=[0, 1440],

            tickvals=list(
                range(0, 1441, 240)
            ),

            ticktext=[

                f"{h} 小時"

                for h in range(0, 25, 4)

            ],

            title="每日時間總量"

        ),

        yaxis_title=None,

        legend_title=None,

        margin=dict(
            t=20,
            b=20,
            l=20,
            r=20
        )

    )

    st.plotly_chart(

        capacity_fig,

        width="stretch"

    )

    st.caption(
        "此圖表示每日時間總量分配，"
        "並非實際行程的時間先後順序。"
    )

    # ==========================================
    # 12. 任務需求與容量比較
    # ==========================================

    st.subheader("任務需求與容量比較")

    c1, c2, c3 = st.columns(3)

    c1.metric(

        "必要任務需求",

        f"{required_minutes} 分鐘"

    )

    c2.metric(

        "非必要任務需求",

        f"{optional_minutes} 分鐘"

    )

    c3.metric(

        "全部任務需求",

        f"{total_demand} 分鐘"

    )

    demand_df = pd.DataFrame({

        "項目": [

            "可用任務時間",

            "全部任務需求",

            "全部任務需求"

        ],

        "類型": [

            "可用容量",

            "必要任務",

            "非必要任務"

        ],

        "分鐘": [

            total_available,

            required_minutes,

            optional_minutes

        ]

    })

    demand_fig = px.bar(

        demand_df,

        x="分鐘",

        y="項目",

        color="類型",

        orientation="h",

        text="分鐘",

        color_discrete_map={

            "可用容量": "#4472C4",

            "必要任務": "#299B80",

            "非必要任務": "#D1A15C"

        }

    )

    demand_fig.update_layout(

        barmode="stack",

        height=230,

        xaxis_title="分鐘",

        yaxis_title=None,

        legend_title=None,

        margin=dict(
            t=20,
            b=20,
            l=20,
            r=20
        )

    )

    st.plotly_chart(

        demand_fig,

        width="stretch"

    )

    # ==========================================
    # 13. 容量不足提醒
    # ==========================================

    if required_minutes > total_available:

        st.error(

            "必要任務需求超出可用時間 "

            f"{required_minutes - total_available} "

            "分鐘。依目前容量估算，"

            "無法安排所有必要任務。"

        )

    elif total_demand > total_available:

        st.warning(

            "全部任務需求超出可用時間 "

            f"{total_demand - total_available} "

            "分鐘，部分非必要任務可能無法安排。"

        )

    else:

        st.success(

            "總時間容量足夠，"

            "剩餘容量為 "

            f"{total_available - total_demand} "

            "分鐘。"

        )

    st.caption(
        "總時間容量足夠不代表一定存在可行解，"
        "仍需考慮個別時間範圍、分段限制"
        "及固定行程衝突。"
    )

    # ==========================================
    # 14. 個別任務時間範圍檢查
    # ==========================================

    free_task_slots = (

        awake_set - blocked_set

    )

    for t in tasks:

        earliest = int(
            t.get("earliest", 0)
        )

        deadline = int(
            t.get("deadline", horizon)
        )

        duration_slots = opt_slots(
            t["duration"]
        )

        if not (

            0 <= earliest
            < deadline
            <= horizon

        ):

            warning_messages.append(

                f"「{t['name']}」"

                "的時間範圍不合法，"

                "請至行程設定確認。"

            )

            continue

        window_slots = set(

            range(
                earliest,
                deadline
            )

        )

        possible_slots = (

            window_slots
            & free_task_slots

        )

        if len(possible_slots) < duration_slots:

            warning_messages.append(

                f"「{t['name']}」"

                "的指定時段內，"

                "可用時間不足。"

            )

        # 不可分段任務需要連續時間格

        elif not t.get("split", False):

            longest_run = 0

            current_run = 0

            for s in range(
                earliest,
                deadline
            ):

                if s in possible_slots:

                    current_run += 1

                    longest_run = max(

                        longest_run,

                        current_run

                    )

                else:

                    current_run = 0

            if longest_run < duration_slots:

                warning_messages.append(

                    f"「{t['name']}」"

                    "沒有足夠的連續時間"

                    "完成不可分段任務。"

                )

    # ==========================================
    # 15. 求解前檢查
    # ==========================================

    st.divider()

    st.subheader("求解前檢查")

    warning_messages = list(

        dict.fromkeys(
            warning_messages
        )

    )

    if conflict_messages:

        st.warning(

            "偵測到固定行程或交通時段重疊，"

            "請檢查相關設定。"

        )

        with st.expander(
            "查看重疊時間明細"
        ):

            for message in conflict_messages:

                st.write(message)

    if warning_messages:

        st.warning(

            f"發現 {len(warning_messages)} 項"

            "可能影響排程的設定。"

        )

        with st.expander(
            "查看求解前提醒",
            expanded=True
        ):

            for message in warning_messages:

                st.write(f"- {message}")

    if (

        not warning_messages

        and not conflict_messages

        and required_minutes <= total_available

    ):

        st.success(

            "目前未發現明顯的時間範圍"

            "或必要任務容量問題。"

        )

    st.caption(

        "上述為初步檢查，"

        "不會直接阻止求解；"

        "最終可行性仍由 CP-SAT 判定。"

    )

    # ==========================================
    # 16. 建立本次排程資料指紋
    # ==========================================

    signature_data = {

        "model_version": "2.1",

        "start_date": str(startdate),

        "days": days,

        "tasks": tasks,

        "fixed": fixed,

        "wake": d["wake"],

        "sleep": d["sleep"],

        "free": d["free"],

        "mode": d["mode"],

        "periods": d["periods"]

    }

    signature_text = json.dumps(

        signature_data,

        ensure_ascii=False,

        sort_keys=True,

        default=str

    )

    current_signature = hashlib.sha256(

        signature_text.encode("utf-8")

    ).hexdigest()

    # ==========================================
    # 17. 檢查舊排程是否仍然適用
    # ==========================================

    previous_result = d.get("result")

    if previous_result is not None:

        old_signature = previous_result.get(
            "input_signature"
        )

        if old_signature != current_signature:

            st.warning(

                "目前設定與上一次求解時不同，"

                "或舊結果尚未包含版本資訊。"

                "建議重新執行最佳化。"

            )

        elif previous_result.get("status") in (

            "OPTIMAL",

            "FEASIBLE"

        ):

            st.info(

                "目前已有符合本次輸入設定的"

                "排程結果，可至「9 結果」查看。"

            )

    # ==========================================
    # 18. 最佳化模型設定
    # ==========================================

    st.divider()

    st.subheader("最佳化求解設定")

    with st.expander(
        "最佳化模型設定"
    ):

        st.write("模型版本：2.1")

        st.write("時間單位：15 分鐘")

        st.write(
            "最短分段時間：30 分鐘（短任務除外）"
        )

        st.write(
            "每項任務最多分為 3 段"
        )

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

    max_time = st.select_slider(

        "最長求解時間（秒）",

        options=[5, 10, 15, 30, 60],

        value=15,

        key="optimization_max_time"

    )

    st.caption(

        "若時間內未能證明全域最適性，"

        "系統仍可回傳已找到的可行解。"

    )

    # ==========================================
    # 19. 執行最佳化
    # ==========================================

    if st.button(

        "執行智慧排程最佳化",

        type="primary",

        key="run_optimization_v21"

    ):

        try:

            st.info(

                f"本次求解包含 {len(tasks)} "

                "項彈性任務（含每日生活活動），"

                f"以及 {len(fixed)} 項固定行程。"

            )

            # 呼叫原本的 CP-SAT v2.1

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
            # 20. 儲存結果及輸入資訊
            # ==================================

            result["date"] = str(
                startdate
            )

            result["days"] = days

            result["input_signature"] = (
                current_signature
            )

            result["max_time"] = max_time

            result["generated_at"] = (

                datetime.now().isoformat()

            )

            d["result"] = result

            persist()

            # ==================================
            # 21. 顯示求解狀態
            # ==================================

            status = result["status"]

            if status == "OPTIMAL":

                st.success(

                    "最佳化完成，"

                    "已找到並證明全域最適解。"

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

            elif status == "MODEL_INVALID":

                st.error(

                    "數學模型設定不合法，"

                    "請檢查模型參數。"

                )

            else:

                st.error(

                    f"求解狀態：{status}"

                )

            # ==================================
            # 22. 顯示求解摘要
            # ==================================

            if status in (

                "OPTIMAL",

                "FEASIBLE"

            ):

                diagnostics = result.get(
                    "diagnostics", {}
                ) or {}

                c1, c2, c3 = st.columns(3)

                c1.metric(

                    "求解狀態",

                    status

                )

                solve_time = diagnostics.get(
                    "solve_time"
                )

                c2.metric(

                    "求解時間",

                    (
                        f"{solve_time:.2f} 秒"

                        if solve_time is not None

                        else "—"
                    )

                )

                gap = diagnostics.get(
                    "relative_gap"
                )

                c3.metric(

                    "最適性證明",

                    (
                        "已證明"

                        if status == "OPTIMAL"

                        else "尚未證明"
                    )

                )

                st.success(

                    "排程結果已儲存，"

                    "請切換至「9 結果」"

                    "查看完整排程。"

                )

        except Exception as e:

            st.error(

                f"最佳化執行失敗：{e}"

            )

    # ==========================================
    # 23. 求解狀態說明
    # ==========================================

    with st.expander(
        "CP-SAT 求解狀態說明"
    ):

        st.dataframe(

            pd.DataFrame({

                "求解狀態": [

                    "OPTIMAL",

                    "FEASIBLE",

                    "INFEASIBLE",

                    "UNKNOWN",

                    "MODEL_INVALID"

                ],

                "意義": [

                    "已找到並證明全域最適解",

                    "已找到可行解，但尚未證明最適性",

                    "已證明不存在可行解",

                    "尚未確定是否存在可行解",

                    "數學模型設定不合法"

                ]

            }),

            hide_index=True,

            width="stretch"

        )

with tabs[8]:

    st.subheader("智慧排程結果")

    r = d.get("result")

    # ==========================================
    # 1. 輔助函式及分類配色
    # ==========================================

    result_colors = {
        "工作": "#D1A15C",
        "學習": "#4472C4",
        "生活": "#68B5D2",
        "健康": "#55A868",
        "家務": "#A68B70",
        "休閒": "#8064A2",
        "興趣": "#299B80",
        "交通": "#E69A9A",
        "睡眠": "#939AA7"
    }

    def result_time_label(slot):

        slot = int(slot)

        return (
            f"{slot // 4:02d}:"
            f"{slot % 4 * 15:02d}"
        )


    def result_number(value, decimals=0):

        if value is None:
            return "—"

        return f"{value:,.{decimals}f}"


    # ==========================================
    # 2. 檢查是否存在求解結果
    # ==========================================

    if not r:

        st.info(
            "目前尚未產生排程，"
            "請先至「8 最佳化」執行求解。"
        )

    else:

        status = r.get("status", "UNKNOWN")

        diag = r.get("diagnostics", {}) or {}

        result_days = int(r.get("days", 1))

        result_date = r.get("date")

        st.caption(
            f"LifeOpt｜CP-SAT "
            f"v{diag.get('version', '2.1')}"
        )

        st.write(
            f"排程起始日期：{result_date}"
        )

        if r.get("generated_at"):

            st.caption(
                f"結果產生時間："
                f"{r['generated_at']}"
            )

        # ======================================
        # 3. 排程結果有效性
        # ======================================

        old_signature = r.get(
            "input_signature"
        )

        if old_signature != current_signature:

            st.warning(
                "目前設定與此排程結果的輸入不同，"
                "或此結果尚未包含資料指紋。"
                "以下顯示的是上一次求解結果，"
                "建議重新執行最佳化。"
            )

        else:

            st.caption(
                "此求解結果與目前排程設定一致。"
            )

        # ======================================
        # 4. 求解狀態
        # ======================================

        if status == "OPTIMAL":

            st.success(
                "已找到並證明全域最適解。"
            )

        elif status == "FEASIBLE":

            st.info(
                "已取得可行排程，"
                "但尚未證明全域最適性。"
            )

        elif status == "INFEASIBLE":

            st.error(
                "不存在符合所有硬性限制的排程。"
                "請檢查必要任務、固定行程、"
                "生活設定及時間容量。"
            )

        elif status == "UNKNOWN":

            st.warning(
                "求解器尚未取得明確結果。"
                "可增加求解時間後重新嘗試。"
            )

        elif status == "MODEL_INVALID":

            st.error(
                "數學模型設定不合法。"
            )

        else:

            st.error(
                f"求解狀態：{status}"
            )

        # 只有可行結果才顯示排程內容

        if status in ["OPTIMAL", "FEASIBLE"]:

            # ==================================
            # 5. 排程摘要
            # ==================================

            details = diag.get(
                "task_details", []
            ) or []

            selected_count = sum(

                bool(t.get("selected"))

                for t in details

            )

            total_count = len(details)

            required_count = sum(

                bool(t.get("required"))

                for t in details

            )

            selected_required = sum(

                bool(t.get("required"))

                and bool(t.get("selected"))

                for t in details

            )

            completion_rate = (

                selected_count / total_count * 100

                if total_count > 0
                else None

            )

            required_rate = (

                selected_required
                / required_count * 100

                if required_count > 0
                else None

            )

            st.subheader("排程成果摘要")

            c1, c2, c3 = st.columns(3)

            c1.metric(

                "完成任務",

                (
                    f"{selected_count}/{total_count}"
                    if diag else "—"
                )

            )

            c2.metric(

                "任務完成率",

                (
                    f"{completion_rate:.1f}%"
                    if completion_rate is not None
                    else "—"
                )

            )

            c3.metric(

                "必要任務完成率",

                (
                    f"{required_rate:.1f}%"
                    if required_rate is not None
                    else "—"
                )

            )

            c1, c2, c3 = st.columns(3)

            c1.metric(

                "排程天數",

                result_days

            )

            c2.metric(

                "額外分段",

                diag.get(
                    "fragmentation_score", "—"
                )

            )

            solve_time = diag.get(
                "solve_time"
            )

            c3.metric(

                "求解時間",

                (
                    f"{solve_time:.2f} 秒"
                    if solve_time is not None
                    else "—"
                )

            )

            st.caption(
                "任務完成率以彈性任務與每日生活活動"
                "為計算範圍，不包含固定行程及交通。"
            )

            # ==================================
            # 6. 建立完整排程資料
            # ==================================

            base = datetime.fromisoformat(
                result_date
            )

            result_horizon = result_days * 96

            df = pd.DataFrame(

                r.get("rows", []),

                columns=[
                    "name",
                    "category",
                    "start",
                    "end"
                ]

            )

            if not df.empty:

                df["start"] = df["start"].astype(int)

                df["end"] = df["end"].astype(int)

                df = df.sort_values(

                    ["start", "end"]

                ).reset_index(drop=True)

                df["開始"] = df["start"].map(

                    lambda s: base
                    + timedelta(minutes=s * 15)

                )

                df["結束"] = df["end"].map(

                    lambda s: base
                    + timedelta(minutes=s * 15)

                )

                df["分鐘"] = (

                    df["end"] - df["start"]

                ) * 15

            # 自訂分類配色

            custom_palette = (
                px.colors.qualitative.Plotly
            )

            if not df.empty:

                custom_categories = [

                    cat
                    for cat in df["category"].unique()

                    if cat not in result_colors

                ]

                for i, cat in enumerate(
                    custom_categories
                ):

                    result_colors[cat] = (

                        custom_palette[
                            i % len(custom_palette)
                        ]

                    )

            # ==================================
            # 7. 日期篩選
            # ==================================

            st.divider()

            st.subheader("排程日期篩選")

            result_dates = [

                str(
                    base.date()
                    + timedelta(days=i)
                )

                for i in range(result_days)

            ]

            if result_days > 1:

                date_filter = st.selectbox(

                    "選擇查看範圍",

                    ["完整排程"] + result_dates,

                    key="result_date_filter"

                )

            else:

                date_filter = result_dates[0]

            if date_filter == "完整排程":

                filter_start = 0

                filter_end = result_horizon

            else:

                day_index = result_dates.index(
                    date_filter
                )

                filter_start = day_index * 96

                filter_end = (
                    day_index + 1
                ) * 96

            if not df.empty:

                filtered_df = df[

                    (df["start"] < filter_end)

                    &

                    (df["end"] > filter_start)

                ].copy()

            else:

                filtered_df = df.copy()

            # ==================================
            # 8. 建立每日時間區段
            # 跨午夜的行程依日期切開
            # ==================================

            daily_rows = []

            for row in df.to_dict("records"):

                s = max(
                    0, int(row["start"])
                )

                e = min(
                    result_horizon,
                    int(row["end"])
                )

                if s >= e:
                    continue

                while s < e:

                    day = s // 96

                    day_end = min(

                        e,

                        (day + 1) * 96

                    )

                    local_start = s - day * 96

                    local_end = day_end - day * 96

                    daily_rows.append({

                        "任務名稱": row["name"],

                        "任務類別": row["category"],

                        "日期": result_dates[day],

                        "開始": local_start / 4,

                        "長度": (
                            local_end - local_start
                        ) / 4,

                        "開始時間": result_time_label(
                            local_start
                        ),

                        "結束時間": result_time_label(
                            local_end
                        ),

                        "分鐘": (
                            local_end - local_start
                        ) * 15

                    })

                    s = day_end

            daily_columns = [

                "任務名稱",

                "任務類別",

                "日期",

                "開始",

                "長度",

                "開始時間",

                "結束時間",

                "分鐘"

            ]

            daily_df = pd.DataFrame(

                daily_rows,

                columns=daily_columns

            )

            if date_filter == "完整排程":

                view_df = daily_df.copy()

            else:

                view_df = daily_df[

                    daily_df["日期"] == date_filter

                ].copy()

            # ==================================
            # 9. 排程甘特圖
            # ==================================

            st.subheader("排程甘特圖")

            if not view_df.empty:

                if date_filter == "完整排程":

                    # 每一天一列

                    gantt_fig = px.bar(

                        view_df,

                        x="長度",

                        y="日期",

                        base="開始",

                        color="任務類別",

                        orientation="h",

                        hover_name="任務名稱",

                        hover_data={

                            "開始時間": True,

                            "結束時間": True,

                            "分鐘": True,

                            "開始": False,

                            "長度": False

                        },

                        color_discrete_map=(
                            result_colors
                        )

                    )

                    gantt_fig.update_yaxes(

                        categoryorder="array",

                        categoryarray=result_dates,

                        autorange="reversed"

                    )

                    chart_height = max(

                        300,

                        result_days * 65 + 120

                    )

                else:

                    # 指定日期：
                    # 每個任務區段一列

                    chart_df = view_df.sort_values(

                        "開始"

                    ).copy()

                    chart_df["顯示名稱"] = [

                        f"{i + 1}. {name}"

                        for i, name in enumerate(
                            chart_df["任務名稱"]
                        )

                    ]

                    gantt_fig = px.bar(

                        chart_df,

                        x="長度",

                        y="顯示名稱",

                        base="開始",

                        color="任務類別",

                        orientation="h",

                        hover_data={

                            "開始時間": True,

                            "結束時間": True,

                            "分鐘": True,

                            "開始": False,

                            "長度": False

                        },

                        color_discrete_map=(
                            result_colors
                        )

                    )

                    gantt_fig.update_yaxes(

                        categoryorder="array",

                        categoryarray=list(
                            chart_df["顯示名稱"]
                        ),

                        autorange="reversed"

                    )

                    chart_height = max(

                        300,

                        len(chart_df) * 35 + 120

                    )

                gantt_fig.update_layout(

                    barmode="overlay",

                    height=chart_height,

                    xaxis=dict(

                        range=[0, 24],

                        tickvals=list(
                            range(0, 25, 2)
                        ),

                        ticktext=[

                            f"{h:02d}:00"

                            for h in range(
                                0, 25, 2
                            )

                        ],

                        title="時間"

                    ),

                    yaxis_title=None,

                    legend_title="任務類別",

                    margin=dict(
                        t=20,
                        b=20,
                        l=20,
                        r=20
                    )

                )

                st.plotly_chart(

                    gantt_fig,

                    width="stretch"

                )

                st.caption(
                    "將滑鼠移至色塊，"
                    "可查看任務名稱與詳細時間。"
                )

            else:

                st.info(
                    "此日期範圍內沒有排程事項。"
                )

            # ==================================
            # 10. 詳細排程
            # ==================================

            st.subheader("詳細排程")

            schedule_columns = [

                "日期",

                "任務名稱",

                "任務類別",

                "開始時間",

                "結束時間",

                "分鐘"

            ]

            schedule_df = view_df.sort_values(

                ["日期", "開始"]

            )[schedule_columns].copy()

            st.dataframe(

                schedule_df,

                hide_index=True,

                width="stretch"

            )

            st.caption(
                "跨午夜的行程會依日期分列，"
                "此表格的分列不代表模型額外分段。"
            )

            # ==================================
            # 11. CSV 排程匯出
            # ==================================

            c1, c2 = st.columns(2)

            full_export = daily_df.sort_values(

                ["日期", "開始"]

            )[schedule_columns]

            c1.download_button(

                "下載完整排程 CSV",

                data=full_export.to_csv(

                    index=False

                ).encode("utf-8-sig"),

                file_name=(
                    f"LifeOpt_{result_date}_full.csv"
                ),

                mime="text/csv",

                key="download_full_schedule"

            )

            c2.download_button(

                "下載目前篩選結果 CSV",

                data=schedule_df.to_csv(

                    index=False

                ).encode("utf-8-sig"),

                file_name=(
                    f"LifeOpt_{date_filter}.csv"
                ),

                mime="text/csv",

                key="download_filtered_schedule"

            )

            # ==================================
            # 12. 已安排時間類別分布
            # ==================================

            st.divider()

            st.subheader("已安排時間的類別分布")

            if not view_df.empty:

                category_df = view_df.groupby(

                    "任務類別",

                    as_index=False

                )["分鐘"].sum()

                category_fig = px.pie(

                    category_df,

                    names="任務類別",

                    values="分鐘",

                    color="任務類別",

                    color_discrete_map=(
                        result_colors
                    ),

                    hole=0.45

                )

                category_fig.update_traces(

                    textinfo="percent+label"

                )

                category_fig.update_layout(

                    height=350,

                    legend_title=None

                )

                st.plotly_chart(

                    category_fig,

                    width="stretch"

                )

                st.dataframe(

                    category_df.sort_values(

                        "分鐘",

                        ascending=False

                    ),

                    hide_index=True,

                    width="stretch"

                )

            else:

                st.info("目前沒有可統計的任務")

            # ==================================
            # 13. 每日睡眠及自由時間分析
            # 使用求解當時的設定
            # ==================================

            if (

                diag.get("wake_slot") is not None

                and

                diag.get("sleep_slot") is not None

            ):

                result_wake = int(
                    diag["wake_slot"]
                )

                result_sleep = int(
                    diag["sleep_slot"]
                )

                result_free = int(

                    diag.get(
                        "minimum_free_minutes", 0
                    )

                )

                # 建立所有已占用時間格

                occupied_slots = set()

                for row in df.to_dict("records"):

                    occupied_slots.update(

                        range(

                            max(0, row["start"]),

                            min(
                                result_horizon,
                                row["end"]
                            )

                        )

                    )

                daily_summary = []

                for day in range(result_days):

                    day_slots = set(

                        range(

                            day * 96,

                            (day + 1) * 96

                        )

                    )

                    awake_slots = set()

                    for s in day_slots:

                        local = s % 96

                        if result_wake < result_sleep:

                            awake = (

                                result_wake

                                <= local

                                < result_sleep

                            )

                        elif result_wake > result_sleep:

                            awake = (

                                local >= result_wake

                                or

                                local < result_sleep

                            )

                        else:

                            awake = False

                        if awake:

                            awake_slots.add(s)

                    sleep_slots = (

                        day_slots - awake_slots

                    )

                    occupied_awake = (

                        awake_slots & occupied_slots

                    )

                    occupied_sleep = (

                        sleep_slots & occupied_slots

                    )

                    remaining_free = (

                        len(
                            awake_slots
                            - occupied_slots
                        ) * 15

                    )

                    daily_summary.append({

                        "日期": result_dates[day],

                        "清醒時間": (

                            len(awake_slots) * 15

                        ),

                        "未被占用的睡眠時間": (

                            len(
                                sleep_slots
                                - occupied_slots
                            ) * 15

                        ),

                        "清醒時段已安排": (

                            len(occupied_awake) * 15

                        ),

                        "睡眠時段已占用": (

                            len(occupied_sleep) * 15

                        ),

                        "剩餘自由時間": (

                            remaining_free

                        ),

                        "最低自由時間": result_free,

                        "是否滿足自由時間": (

                            "是"

                            if remaining_free >= result_free

                            else "否"

                        )

                    })

                summary_df = pd.DataFrame(
                    daily_summary
                )

                if date_filter != "完整排程":

                    summary_df = summary_df[

                        summary_df["日期"]

                        == date_filter

                    ].copy()

                st.subheader("每日時間使用分析")

                c1, c2, c3 = st.columns(3)

                c1.metric(

                    "清醒時段已安排",

                    f"{summary_df['清醒時段已安排'].sum()} 分鐘"

                )

                c2.metric(

                    "剩餘自由時間",

                    f"{summary_df['剩餘自由時間'].sum()} 分鐘"

                )

                c3.metric(

                    "最低自由時間合計",

                    f"{summary_df['最低自由時間'].sum()} 分鐘"

                )

                summary_visual = summary_df.melt(

                    id_vars="日期",

                    value_vars=[

                        "未被占用的睡眠時間",

                        "睡眠時段已占用",

                        "清醒時段已安排",

                        "剩餘自由時間"

                    ],

                    var_name="時間類型",

                    value_name="分鐘"

                )

                summary_fig = px.bar(

                    summary_visual,

                    x="分鐘",

                    y="日期",

                    color="時間類型",

                    orientation="h",

                    color_discrete_map={

                        "未被占用的睡眠時間": "#939AA7",

                        "睡眠時段已占用": "#D65353",

                        "清醒時段已安排": "#4472C4",

                        "剩餘自由時間": "#299B80"

                    }

                )

                summary_fig.update_layout(

                    barmode="stack",

                    height=max(

                        230,

                        len(summary_df) * 55 + 120

                    ),

                    xaxis=dict(

                        range=[0, 1440],

                        title="每日時間（分鐘）"

                    ),

                    yaxis_title=None,

                    legend_title=None

                )

                summary_fig.update_yaxes(

                    autorange="reversed"

                )

                st.plotly_chart(

                    summary_fig,

                    width="stretch"

                )

                st.dataframe(

                    summary_df,

                    hide_index=True,

                    width="stretch"

                )

                if any(

                    summary_df["睡眠時段已占用"] > 0

                ):

                    st.warning(
                        "部分排程事項占用原先設定的睡眠時段，"
                        "請檢查固定行程與交通設定。"
                    )

                if all(

                    summary_df["是否滿足自由時間"]

                    == "是"

                ):

                    st.success(
                        "目前顯示的每一天均滿足最低自由時間。"
                    )

                else:

                    st.warning(
                        "部分日期未滿足最低自由時間，"
                        "請檢查排程設定。"
                    )

                st.caption(
                    "自由時間由清醒時段扣除已占用時間計算，"
                    "不保證為連續時間。"
                )

            # ==================================
            # 14. 未安排任務
            # ==================================

            st.divider()

            st.subheader("未安排任務")

            st.caption(
                "以下統計為完整排程期間，"
                "不受上方日期篩選影響。"
            )

            missing_details = [

                t for t in details

                if not t.get("selected", False)

            ]

            if missing_details:

                missing_rows = []

                for t in missing_details:

                    missing_rows.append({

                        "任務名稱": t.get(
                            "name", ""
                        ),

                        "需求分鐘": t.get(
                            "duration", 0
                        ),

                        "優先程度": t.get(
                            "priority", "—"
                        ),

                        "必要任務": (

                            "是"

                            if t.get(
                                "required", False
                            )

                            else "否"

                        )

                    })

                st.warning(

                    f"本次有 {len(missing_rows)} "

                    "項任務未安排。"

                )

                st.dataframe(

                    pd.DataFrame(missing_rows),

                    hide_index=True,

                    width="stretch"

                )

                st.caption(
                    "非必要任務可能因時間容量、"
                    "個人偏好或模式比例等因素未被選入。"
                    "此處不推定每筆任務未安排的確切原因。"
                )

            elif r.get("missing"):

                missing = r["missing"]

                if isinstance(missing[0], dict):

                    st.dataframe(

                        pd.DataFrame(missing),

                        hide_index=True,

                        width="stretch"

                    )

                else:

                    st.dataframe(

                        pd.DataFrame({

                            "未安排任務": missing

                        }),

                        hide_index=True,

                        width="stretch"

                    )

            elif details or "missing" in r:

                st.success(
                    "所有彈性任務皆已安排。"
                )

            else:

                st.info(
                    "此結果沒有完整的未安排任務資訊。"
                )

            # ==================================
            # 15. 排程模式分析
            # ==================================

            if diag:

                st.divider()

                st.subheader("排程模式分析")

                st.caption(
                    "以下為完整排程期間的模型結果，"
                    "不受日期篩選影響。"
                )

                actual = diag.get(
                    "actual_ratio"
                )

                target = diag.get(
                    "target_ratio"
                )

                c1, c2, c3 = st.columns(3)

                c1.metric(

                    "排程模式",

                    diag.get("mode", "—")

                )

                c2.metric(

                    "目標工作學習比例",

                    (
                        f"{target}%"
                        if target is not None
                        else "—"
                    )

                )

                c3.metric(

                    "實際工作學習比例",

                    (
                        f"{actual:.2f}%"
                        if actual is not None
                        else "無"
                    )

                )

                if (

                    actual is not None

                    and

                    target is not None

                ):

                    mode_df = pd.DataFrame({

                        "比例類型": [

                            "模式目標",

                            "實際排程"

                        ],

                        "工作與學習": [

                            target,

                            actual

                        ],

                        "休閒與興趣": [

                            100 - target,

                            100 - actual

                        ]

                    })

                    mode_long = mode_df.melt(

                        id_vars="比例類型",

                        var_name="類別",

                        value_name="比例"

                    )

                    mode_fig = px.bar(

                        mode_long,

                        x="比例",

                        y="比例類型",

                        color="類別",

                        orientation="h",

                        text_auto=".1f",

                        color_discrete_map={

                            "工作與學習": "#4472C4",

                            "休閒與興趣": "#299B80"

                        }

                    )

                    mode_fig.update_layout(

                        barmode="stack",

                        height=240,

                        xaxis=dict(

                            range=[0, 100],

                            ticksuffix="%",

                            title="時間比例"

                        ),

                        yaxis_title=None,

                        legend_title=None

                    )

                    st.plotly_chart(

                        mode_fig,

                        width="stretch"

                    )

                ratio_error = diag.get(

                    "ratio_error_percentage_points"

                )

                if (

                    ratio_error is None

                    and actual is not None

                    and target is not None

                ):

                    ratio_error = abs(

                        actual - target

                    )

                c1, c2, c3 = st.columns(3)

                c1.metric(

                    "工作學習時間",

                    f"{diag.get('work_minutes', '—')} 分鐘"

                )

                c2.metric(

                    "休閒興趣時間",

                    f"{diag.get('leisure_minutes', '—')} 分鐘"

                )

                c3.metric(

                    "比例誤差",

                    (

                        f"{ratio_error:.2f} pp"

                        if ratio_error is not None

                        else "無"

                    )

                )

                st.caption(
                    "模式比例只計算被安排的工作、學習、"
                    "休閒與興趣類別的彈性任務，"
                    "不包含固定行程及交通。"
                )

                # ==============================
                # 16. 任務分段分析
                # ==============================

                st.subheader("任務分段分析")

                c1, c2 = st.columns(2)

                c1.metric(

                    "總分段次數",

                    diag.get(
                        "total_segments", "—"
                    )

                )

                c2.metric(

                    "額外分段次數",

                    diag.get(
                        "fragmentation_score", "—"
                    )

                )

                st.caption(
                    "額外分段次數為已安排任務的分段數"
                    "超過每項一段的部分。"
                )

                with st.expander(
                    "查看各任務分段明細"
                ):

                    segment_rows = []

                    for t in details:

                        minutes = t.get(
                            "segment_minutes", []
                        ) or []

                        segment_rows.append({

                            "任務名稱": t.get(
                                "name", ""
                            ),

                            "需求分鐘": t.get(
                                "duration", 0
                            ),

                            "必要任務": (

                                "是"

                                if t.get(
                                    "required", False
                                )

                                else "否"

                            ),

                            "是否安排": (

                                "是"

                                if t.get(
                                    "selected", False
                                )

                                else "否"

                            ),

                            "分段數量": t.get(
                                "segments", 0
                            ),

                            "各段分鐘": "、".join(

                                str(m)

                                for m in minutes

                            ) or "—"

                        })

                    if segment_rows:

                        st.dataframe(

                            pd.DataFrame(
                                segment_rows
                            ),

                            hide_index=True,

                            width="stretch"

                        )

                    else:

                        st.info(
                            "沒有任務分段明細"
                        )

                # ==============================
                # 17. CP-SAT 數學模型診斷
                # ==============================

                st.divider()

                with st.expander(
                    "CP-SAT 數學模型診斷"
                ):

                    st.write(

                        "模型版本：",

                        diag.get("version", "2.1")

                    )

                    st.write(
                        "求解狀態：", status
                    )

                    c1, c2, c3 = st.columns(3)

                    c1.metric(

                        "決策變數",

                        diag.get(
                            "variable_count", "—"
                        )

                    )

                    c2.metric(

                        "限制式數量",

                        diag.get(
                            "constraint_count", "—"
                        )

                    )

                    c3.metric(

                        "查表組合數",

                        diag.get(
                            "ratio_table_size", "—"
                        )

                    )

                    obj = diag.get(
                        "objective_value"
                    )

                    bound = diag.get(
                        "objective_bound"
                    )

                    if (

                        obj is not None

                        and bound is not None

                    ):

                        gap = (

                            100

                            * max(0, bound - obj)

                            / max(1, abs(obj))

                        )

                    else:

                        gap = None

                    c1, c2, c3 = st.columns(3)

                    c1.metric(

                        "目標函數值",

                        result_number(obj, 2)

                    )

                    c2.metric(

                        "目標函數上界",

                        result_number(bound, 2)

                    )

                    c3.metric(

                        "最適差距",

                        (

                            f"{gap:.2f}%"

                            if gap is not None

                            else "—"

                        )

                    )

                    if status == "OPTIMAL":

                        st.success(
                            "求解器已證明全域最適性。"
                        )

                    elif status == "FEASIBLE":

                        st.info(
                            "目前僅能確認此排程為可行解。"
                        )

                    st.markdown(
                        "**目標函數原始分數**"
                    )

                    st.dataframe(

                        pd.DataFrame({

                            "項目": [

                                "個人偏好 P",

                                "任務完成 C",

                                "模式偏差 D",

                                "額外分段 S"

                            ],

                            "原始分數": [

                                diag.get(
                                    "preference_score"
                                ),

                                diag.get(
                                    "completion_score"
                                ),

                                diag.get(
                                    "deviation"
                                ),

                                diag.get(
                                    "fragmentation_score"
                                )

                            ]

                        }),

                        hide_index=True,

                        width="stretch"

                    )

                    st.caption(
                        "以上為原始分數，"
                        "不能直接視為正規化後的目標函數值。"
                    )

                    st.markdown(
                        "**模型時間與輸入設定**"
                    )

                    model_info = {

                        "排程天數": result_days,

                        "時間格分鐘": 15,

                        "起床時間": (

                            result_time_label(
                                diag["wake_slot"]
                            )

                            if diag.get(
                                "wake_slot"
                            ) is not None

                            else "—"

                        ),

                        "睡眠時間": (

                            result_time_label(
                                diag["sleep_slot"]
                            )

                            if diag.get(
                                "sleep_slot"
                            ) is not None

                            else "—"

                        ),

                        "最低自由時間": diag.get(
                            "minimum_free_minutes"
                        ),

                        "可用任務時間": diag.get(
                            "available_task_minutes"
                        ),

                        "固定行程數量": diag.get(
                            "fixed_count"
                        ),

                        "時間偏好數量": diag.get(
                            "preference_count"
                        ),

                        "求解時間上限": r.get(
                            "max_time"
                        )

                    }

                    st.dataframe(

                        pd.DataFrame({

                            "設定項目": list(
                                model_info.keys()
                            ),

                            "設定值": [

                                str(value)

                                if value is not None

                                else "—"

                                for value in
                                model_info.values()

                            ]

                        }),

                        hide_index=True,

                        width="stretch"

                    )

                    st.markdown(
                        "**目標函數權重**"
                    )

                    objective_labels = {

                        "preference": "個人時間偏好",

                        "completion": "任務完成收益",

                        "mode": "模式比例偏差",

                        "fragmentation": "額外分段懲罰"

                    }

                    weights = diag.get(
                        "weights", {}
                    ) or {}

                    if weights:

                        weight_rows = [

                            {

                                "目標": objective_labels.get(

                                    key, key

                                ),

                                "權重": f"{value}%"

                            }

                            for key, value in
                            weights.items()

                        ]

                        st.dataframe(

                            pd.DataFrame(
                                weight_rows
                            ),

                            hide_index=True,

                            width="stretch"

                        )

                # ==============================
                # 18. 完整模型診斷資料
                # ==============================

                with st.expander(
                    "完整模型診斷 JSON"
                ):

                    st.json(diag)

            else:

                st.info(
                    "目前沒有完整的模型診斷資訊，"
                    "建議重新執行最佳化。"
                )

        else:

            # 無可行解時不顯示甘特圖及完成率

            st.info(
                "目前沒有可供顯示的可行排程。"
                "請回到「8 最佳化」檢查設定後重新求解。"
            )

            if diag:

                with st.expander(
                    "查看求解診斷資訊"
                ):

                    st.json(diag)

    else:

        st.info("請先執行最佳化。")

