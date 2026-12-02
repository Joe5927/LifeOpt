
import math
from ortools.sat.python import cp_model

SLOT = 15

CATEGORIES = [
    "工作",
    "學習",
    "生活",
    "健康",
    "家務",
    "休閒",
    "興趣",
    "交通",
    "睡眠"
]

DEFAULTS = {
    "早餐": 30,
    "午餐": 45,
    "晚餐": 60,
    "洗澡": 30,
    "刷牙洗臉": 15,
    "洗衣服": 30,
    "運動": 60,
    "整理房間": 30
}

MODES = {
    "工作": 70,
    "平衡": 50,
    "自由": 30
}

WEIGHTS = {
    "preference": 25,
    "completion": 25,
    "mode": 45,
    "fragmentation": 5
}

def solve(
    tasks,
    fixed,
    prefs,
    days=1,
    mode="平衡",
    travel=0,
    weights=None,
    max_time=30
):

    if weights is None:
        weights = WEIGHTS.copy()

    H = 96 * days

    m = cp_model.CpModel()

    rows = []
    blocked = set()
    occupied = set()

    wake = prefs["wake"]
    sleep = prefs["sleep"]
    free = prefs["free"]

    # ==========================================
    # 1. 睡眠時間限制
    # ==========================================

    for day in range(days):
        for s in range(96):

            if wake < sleep:
                awake = wake <= s < sleep
            else:
                awake = s >= wake or s < sleep

            if not awake:
                blocked.add(day * 96 + s)

    # ==========================================
    # 2. 固定行程限制
    # ==========================================

    for f in fixed:

        a, b = f["start"], f["end"]

        if not 0 <= a < b <= H:
            return {
                "status": "固定行程超出範圍",
                "rows": [],
                "missing": []
            }

        slots = set(range(a, b))

        if occupied & slots:
            return {
                "status": "固定行程重疊",
                "rows": [],
                "missing": []
            }

        occupied.update(slots)
        rows.append(dict(f))

    if occupied & blocked:
        return {
            "status": "固定行程與睡眠衝突",
            "rows": [],
            "missing": []
        }

    blocked.update(occupied)

    # ==========================================
    # 3. 交通時間限制
    # ==========================================

    for f in fixed:

        minutes = f.get(
            "travel",
            travel if f.get("location") else 0
        )

        duration = math.ceil(minutes / SLOT)

        if duration > 0:

            a = f["start"] - duration
            b = f["start"]

            slots = set(range(a, b))

            if a < 0 or blocked & slots:
                return {
                    "status": "交通時間衝突",
                    "rows": [],
                    "missing": []
                }

            blocked.update(slots)

            rows.append({
                "name": "前往 " + f["name"],
                "category": "交通",
                "start": a,
                "end": b
            })

    # ==========================================
    # 4. 建立決策變數
    # ==========================================

    x = {}
    y = {}
    z = {}

    durations = {}
    max_segments = {}

    usage = [[] for _ in range(H)]

    preference_terms = []
    completion_terms = []
    fragmentation_terms = []

    preference_upper = [0] * H

    work_terms = []
    leisure_terms = []

    for i, task in enumerate(tasks):

        duration = math.ceil(
            task["duration"] / SLOT
        )

        if duration <= 0:
            raise ValueError("任務時間必須大於零")

        durations[i] = duration

        y[i] = m.NewBoolVar(f"y_{i}")

        if task.get("required", False):
            m.Add(y[i] == 1)

        # 分段規則

        if task.get("split", False):

            L = min(2, duration)

            K = min(
                3,
                duration // L
            )

        else:

            L = duration
            K = 1

        max_segments[i] = K

        earliest = max(
            0, task.get("earliest", 0)
        )

        deadline = min(
            H, task.get("deadline", H)
        )

        # ======================================
        # 5. 時間占用變數
        # ======================================

        for t in range(H):

            allowed = (
                earliest <= t < deadline
                and t not in blocked
            )

            if allowed:

                x[i, t] = m.NewBoolVar(
                    f"x_{i}_{t}"
                )

                usage[t].append(x[i, t])

            else:

                # 不可用時間直接使用常數0
                x[i, t] = 0

        # 任務完整性

        m.Add(
            sum(
                x[i, t]
                for t in range(H)
            )
            == duration * y[i]
        )

        # ======================================
        # 6. 任務開始變數及分段限制
        # ======================================

        for t in range(H):

            current = x[i, t]

            if isinstance(current, int):
                z[i, t] = 0
                continue

            z[i, t] = m.NewBoolVar(
                f"z_{i}_{t}"
            )

            # 每日第一個區塊視為新的一段

            previous = (
                0 if t % 96 == 0
                else x[i, t - 1]
            )

            m.Add(
                z[i, t] >= current - previous
            )

            m.Add(
                z[i, t] <= current
            )

            m.Add(
                z[i, t] <= 1 - previous
            )

            # 最短分段時間
            # 同時禁止跨午夜延續同一段

            day_end = (t // 96 + 1) * 96

            if t + L > min(H, day_end):

                m.Add(z[i, t] == 0)

            else:

                m.Add(
                    sum(
                        x[i, k]
                        for k in range(t, t + L)
                    )
                    >= L * z[i, t]
                )

        segment_count = sum(
            z[i, t]
            for t in range(H)
        )

        # 最大分段次數

        m.Add(
            segment_count <= K * y[i]
        )

        # 只懲罰額外分段

        fragmentation_terms.append(
            segment_count - y[i]
        )

        # ======================================
        # 7. 個人偏好分數
        # ======================================

        for t in range(H):

            if isinstance(x[i, t], int):
                continue

            score = 0

            for p in prefs.get("periods", []):

                if p["category"] != task["category"]:
                    continue

                local_t = t % 96

                if p["start"] <= local_t < p["end"]:
                    score += p["weight"]

            preference_upper[t] = max(
                preference_upper[t],
                score
            )

            if score > 0:

                preference_terms.append(
                    score * x[i, t]
                )

        # ======================================
        # 8. 任務完成收益及類別時間
        # ======================================

        completion_terms.append(
            task["priority"] * y[i]
        )

        if task["category"] in ["工作", "學習"]:

            work_terms.append(
                duration * y[i]
            )

        elif task["category"] in ["休閒", "興趣"]:

            leisure_terms.append(
                duration * y[i]
            )

    # ==========================================
    # 9. 時間不重疊
    # ==========================================

    for t in range(H):

        m.Add(
            sum(usage[t]) <= 1
        )

    # ==========================================
    # 10. 每日最低自由時間
    # ==========================================

    available_minutes = []

    for day in range(days):

        slots = range(
            day * 96,
            (day + 1) * 96
        )

        available = sum(
            t not in blocked
            for t in slots
        )

        capacity = (
            available
            - math.ceil(free / SLOT)
        )

        available_minutes.append(
            capacity * SLOT
        )

        m.Add(
            sum(
                v
                for t in slots
                for v in usage[t]
            )
            <= capacity
        )

    # ==========================================
    # 11. 模式比例偏差（v2.1 查表法）
    # ==========================================

    W = m.NewIntVar(0, H, "work_slots")
    R = m.NewIntVar(0, H, "leisure_slots")

    m.Add(W == sum(work_terms))
    m.Add(R == sum(leisure_terms))

    ratio = MODES[mode]

    deviation = m.NewIntVar(
        0, 1000, "mode_deviation"
    )

    work_tasks = [
        t for t in tasks
        if t["category"] in ["工作", "學習"]
    ]

    leisure_tasks = [
        t for t in tasks
        if t["category"] in ["休閒", "興趣"]
    ]

    # 計算所有可能的任務時間總和
    # Subset Sum

    def possible_sums(group, capacity):

        sums = {0}

        for task in group:

            duration = math.ceil(
                task["duration"] / SLOT
            )

            if task.get("required", False):

                sums = {
                    s + duration
                    for s in sums
                    if s + duration <= capacity
                }

            else:

                sums = sums | {
                    s + duration
                    for s in sums
                    if s + duration <= capacity
                }

        return sorted(sums)

    # 總可用時間上限

    capacity = sum(
        available_minutes
    ) // SLOT

    table = []

    if work_tasks and leisure_tasks:

        possible_W = possible_sums(
            work_tasks, capacity
        )

        possible_R = possible_sums(
            leisure_tasks, capacity
        )

        # 建立合法的 (W, R, D) 組合

        for w in possible_W:

            for r in possible_R:

                if w + r > capacity:
                    continue

                if w + r == 0:

                    d = 1000

                else:

                    actual = (1000 * w) // (w + r)

                    d = abs(
                        actual - ratio * 10
                    )

                table.append((w, r, d))

        if table:

            m.AddAllowedAssignments(
                [W, R, deviation],
                table
            )

        else:

            # 不存在任何合法組合
            m.AddBoolOr([])

    else:

        m.Add(deviation == 0)

    table_size = len(table)

    # ==========================================
    # 12. 目標函數正規化
    # ==========================================

    P = sum(preference_terms)
    C = sum(completion_terms)
    S = sum(fragmentation_terms)

    pmax = max(
        1, sum(preference_upper)
    )

    cmax = max(
        1,
        sum(t["priority"] for t in tasks)
    )

    smax = max(
        1,
        sum(K - 1 for K in max_segments.values())
    )

    SCALE = 1000000

    wp = round(
        SCALE * weights["preference"]
        / 100 / pmax
    )

    wc = round(
        SCALE * weights["completion"]
        / 100 / cmax
    )

    wd = round(
        SCALE * weights["mode"]
        / 100 / 1000
    )

    ws = round(
        SCALE * weights["fragmentation"]
        / 100 / smax
    )

    m.Maximize(
        wp * P
        + wc * C
        - wd * deviation
        - ws * S
    )

    # ==========================================
    # 13. 求解器設定
    # ==========================================

    solver = cp_model.CpSolver()

    solver.parameters.max_time_in_seconds = max_time

    solver.parameters.num_search_workers = 4

    solver.parameters.random_seed = 42

    status = solver.Solve(m)

    if status not in (
        cp_model.OPTIMAL,
        cp_model.FEASIBLE
    ):

        return {
            "status": solver.StatusName(status),
            "rows": [],
            "missing": []
        }

    # ==========================================
    # 14. 合併連續時間區塊
    # ==========================================

    missing = []
    task_details = []

    total_segments = 0

    for i, task in enumerate(tasks):

        selected = bool(
            solver.Value(y[i])
        )

        task_rows = []

        if not selected:

            missing.append({
                "name": task["name"],
                "reason": "未入選或沒有足夠可行時間"
            })

        else:

            slots = [
                t for t in range(H)
                if solver.Value(x[i, t])
            ]

            if slots:

                start = slots[0]
                previous = slots[0]

                for t in slots[1:]:

                    # 合併同一天的連續區塊

                    if (
                        t != previous + 1
                        or t % 96 == 0
                    ):

                        task_rows.append({
                            "name": task["name"],
                            "category": task["category"],
                            "start": start,
                            "end": previous + 1
                        })

                        start = t

                    previous = t

                task_rows.append({
                    "name": task["name"],
                    "category": task["category"],
                    "start": start,
                    "end": previous + 1
                })

            rows.extend(task_rows)

        segment_count = len(task_rows)

        total_segments += segment_count

        task_details.append({
            **task,
            "selected": selected,
            "segments": segment_count,
            "segment_minutes": [
                (r["end"] - r["start"]) * SLOT
                for r in task_rows
            ]
        })

    # ==========================================
    # 15. 模型診斷資訊
    # ==========================================

    w = solver.Value(W)
    r = solver.Value(R)

    obj = solver.ObjectiveValue()
    bound = solver.BestObjectiveBound()

    diagnostics = {

        "version": "2.1",

        "ratio_table_size": table_size,

        "mode": mode,
        "target_ratio": ratio,
        "days": days,

        "wake_slot": wake,
        "sleep_slot": sleep,

        "minimum_free_minutes": free,
        "blocked_minutes": len(blocked) * SLOT,
        "available_task_minutes": available_minutes,

        "task_count": len(tasks),
        "fixed_count": len(fixed),
        "preference_count": len(
            prefs.get("periods", [])
        ),

        "work_minutes": w * SLOT,
        "leisure_minutes": r * SLOT,

        "actual_ratio": round(
            100 * w / (w + r), 2
        ) if w + r > 0 else None,

        "deviation": solver.Value(deviation),

        "ratio_error_percentage_points": round(
            abs(100 * w / (w + r) - ratio), 2
        ) if w + r > 0 else None,

        "preference_score": solver.Value(P),
        "completion_score": solver.Value(C),

        "fragmentation_score": solver.Value(S),
        "total_segments": total_segments,

        "objective_value": obj,
        "objective_bound": bound,

        "relative_gap": round(
            100 * max(0, bound - obj)
            / max(1, abs(obj)),
            4
        ),

        "solve_time": solver.WallTime(),

        "variable_count": len(
            m.Proto().variables
        ),

        "constraint_count": len(
            m.Proto().constraints
        ),

        "weights": weights,

        "task_details": task_details
    }

    return {
        "status": solver.StatusName(status),
        "rows": sorted(
            rows,
            key=lambda r: r["start"]
        ),
        "missing": missing,
        "diagnostics": diagnostics
    }

