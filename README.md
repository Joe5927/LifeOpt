# LifeOpt｜智慧生活排程最佳化系統

**Intelligent Life Scheduling and Optimization System**

![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?logo=streamlit&logoColor=white)
![OR-Tools](https://img.shields.io/badge/OR--Tools-CP--SAT-4285F4)
![Supabase](https://img.shields.io/badge/Supabase-3ECF8E?logo=supabase&logoColor=white)
![Gemini](https://img.shields.io/badge/AI-Google%20Gemini-8E75B2)
![Version](https://img.shields.io/badge/Optimization%20Engine-v2.1-blue)
![Project](https://img.shields.io/badge/Project-Operations%20Research-orange)

> Combining Operations Research, Artificial Intelligence, and Mathematical Optimization to build a personalized life scheduling system.

LifeOpt 是一套結合作業研究（Operations Research）、數學最佳化（Mathematical Optimization）及生成式人工智慧（Generative AI）的智慧生活排程系統。

透過 Google Gemini 理解使用者的自然語言需求，並利用 Google OR-Tools CP-SAT Solver 建立多目標最佳化模型，在考量時間限制、任務優先程度、個人偏好、交通時間及生活平衡的情況下，自動產生個人化的每日或每週排程。

本專案以作業研究課程專題為出發點，探索數學最佳化方法與人工智慧在日常生活中的實際應用。

## 線上使用 Live Demo

- [LifeOpt 智慧生活排程系統](https://lifeopt-tta2jjqgdybgpitswcfalr.streamlit.app/)
- [GitHub Repository](https://github.com/Joe5927/LifeOpt)

## 目錄 Table of Contents

- [專案背景](#1-專案背景-project-background)
- [核心功能](#2-核心功能-features)
- [系統架構](#3-系統架構-system-architecture)
- [技術堆疊](#4-技術堆疊-tech-stack)
- [數學最佳化模型](#5-數學最佳化模型-mathematical-optimization-model)
- [演算法版本演進](#6-演算法版本演進-algorithm-evolution)
- [AI 助理](#7-ai-助理-ai-assistant)
- [資料庫與使用者管理](#8-資料庫與使用者管理)
- [專案目錄](#9-專案目錄-project-structure)
- [安裝與部署](#10-安裝與部署-installation)
- [使用方式](#11-使用方式-usage)
- [實驗與測試](#12-實驗與測試-experiments-and-testing)
- [研究限制](#13-研究限制-limitations)
- [未來發展](#14-未來發展-future-work)
- [參考資源](#15-參考資源-references)

---

## 1. 專案背景 Project Background

在日常生活中，人們經常需要同時處理工作、學習、休閒、家庭活動及其他生活事項。然而，每個人的可用時間有限，且不同任務具有不同的重要程度、時間限制與執行需求。

傳統行事曆及待辦事項管理工具主要提供事件紀錄與提醒功能，通常仍需要使用者自行決定任務的執行順序及時間分配。

LifeOpt 希望透過數學最佳化模型解決以下問題：

- 如何在有限的時間內安排更多重要任務？
- 如何確保所有必要任務皆能完成？
- 如何避免行程發生時間衝突？
- 如何根據個人偏好選擇適合的任務執行時段？
- 如何平衡工作、學習與休閒活動？
- 如何降低任務過度分段所造成的時間碎片化？
- 如何透過自然語言降低使用者建立排程的操作成本？

LifeOpt 將日常生活排程視為一個具有多重限制與多重目標的組合最佳化問題（Combinatorial Optimization Problem），並透過 CP-SAT Solver 尋找符合使用者需求的排程。

---

## 2. 核心功能 Features

LifeOpt 提供九個主要功能模組。

| 模組 | 功能說明 |
|---|---|
| 01 生活事項 | 管理每日重複的生活活動 |
| 02 行程 | 管理固定行程與彈性任務 |
| 03 分類 | 管理系統分類及自訂任務分類 |
| 04 偏好 | 設定作息、自由時間與個人時間偏好 |
| 05 AI 助理 | 透過文字或語音建立結構化任務 |
| 06 交通 | 設定交通時間及路線估算 |
| 07 模式 | 選擇工作、平衡或自由排程模式 |
| 08 最佳化 | 建立並求解 CP-SAT 數學模型 |
| 09 結果 | 視覺化排程結果及模型診斷 |

### 2.1 每日生活事項 Daily Activities

支援管理每日重複執行的生活活動，例如：

- 早餐、午餐及晚餐
- 刷牙洗臉
- 洗澡
- 運動
- 洗衣服
- 整理房間
- 自訂生活事項

使用者可以設定每項生活活動的持續時間、任務類別、可執行時段、必要性及是否允許分段。

在每週排程中，系統會自動為各日期生成對應的生活任務，不需要使用者重複輸入。

### 2.2 行程管理 Schedule Management

系統將行程分為兩種類型：

**固定行程 Fixed Events**

具有指定開始與結束時間的行程，例如上課、會議及預約活動。

支援：

- 指定日期及時間
- 任務分類
- 行程地點
- 交通時間
- 每週重複行程
- 行程新增、編輯及刪除

**彈性任務 Flexible Tasks**

由最佳化模型決定執行時間的任務，例如複習課業、閱讀、運動及工作事項。

支援設定：

- 任務名稱
- 任務類別
- 任務持續時間
- 優先程度（1–5）
- 是否為必要任務
- 是否允許分段
- 最早開始時間（Earliest Start Time）
- 最晚完成時間（Deadline）

### 2.3 任務分類 Categories

系統預設提供九種任務分類：

| 分類 | Category |
|---|---|
| 工作 | Work |
| 學習 | Study |
| 生活 | Daily Life |
| 健康 | Health |
| 家務 | Housework |
| 休閒 | Leisure |
| 興趣 | Interest |
| 交通 | Transportation |
| 睡眠 | Sleep |

使用者亦可新增、重新命名及刪除自訂分類。

系統會檢查分類的使用情況，避免刪除仍被其他任務或偏好設定使用的分類。

### 2.4 個人偏好 Personal Preferences

使用者可以設定：

- 每日固定起床時間
- 每日固定睡眠時間
- 每日最低自由時間
- 不同任務類別的偏好時段
- 時間偏好權重（1–5）

例如，使用者可以設定上午適合學習、下午適合工作、晚上適合休閒活動。

最佳化模型會將時間偏好納入目標函數，在滿足硬性限制的前提下，盡可能提高排程與個人偏好的符合程度。

### 2.5 AI 智慧助理 AI Assistant

整合 Google Gemini API，支援：

- 自然語言文字輸入
- 自然語言語音輸入
- 單筆任務辨識
- 多筆任務辨識
- 日期與時間解析
- 任務持續時間辨識
- 任務分類及優先程度辨識
- 任務草稿編輯
- 選擇性確認新增

AI 生成的任務不會直接寫入正式行程，而是先交由使用者確認及修改。

### 2.6 交通時間 Transportation

固定行程可設定前往目的地所需的交通時間。

系統支援：

- 手動設定交通分鐘數
- Google Routes API 路線時間估算介面
- 交通時間自動轉換為模型時間格
- 固定行程前的交通時間預留
- 行程與交通時間重疊提醒

手動交通時間功能已完成驗證，Google Routes API 的實際服務呼叫仍待驗證。

### 2.7 排程模式 Scheduling Modes

LifeOpt 提供三種生活排程模式。

| 模式 | 工作與學習 | 休閒與興趣 |
|---|---:|---:|
| 工作模式 Work Mode | 70% | 30% |
| 平衡模式 Balanced Mode | 50% | 50% |
| 自由模式 Free Mode | 30% | 70% |

模式比例是最佳化目標，而非強制限制。

因此，若必要任務或時間限制使目標比例無法達成，系統仍會優先滿足所有硬性限制，再尋找模式偏差較小且整體目標函數表現較佳的排程。

### 2.8 智慧排程最佳化 Optimization

使用 Google OR-Tools CP-SAT Solver 建立多目標最佳化模型。

主要功能包括：

- 單日及每週排程
- 15 分鐘離散時間格
- 必要任務限制
- 固定行程與交通時間限制
- 睡眠時間限制
- 最低自由時間限制
- 任務時間範圍限制
- 任務分段限制
- 個人偏好最佳化
- 排程模式最佳化
- 求解前容量分析
- 固定行程衝突偵測
- 自訂求解時間上限
- 排程資料變更提醒

### 2.9 排程結果 Visualization

系統提供完整的排程結果與數學模型分析：

- 任務完成率
- 必要任務完成率
- 每日及每週甘特圖（Gantt Chart）
- 指定日期篩選
- 詳細排程表格
- 任務類別時間分布
- 每日自由時間分析
- 未安排任務清單
- 模式目標與實際比例比較
- 任務分段分析
- CP-SAT Solver 診斷資訊
- CSV 排程匯出
- 排程結果持久化儲存

---

## 3. 系統架構 System Architecture

LifeOpt 採用模組化設計，將使用者介面、AI 任務解析、數學最佳化及資料庫管理分離。

```mermaid
flowchart TD
    A[User 使用者] --> B[Streamlit Web Application]

    B --> C[Manual Task Input]
    B --> D[AI Text / Voice Input]
    B --> E[Preference and Mode Settings]

    D --> F[Google Gemini API]
    F --> G[Structured JSON Tasks]
    G --> H[Data Validation and User Confirmation]

    C --> I[Scheduling Input Data]
    H --> I
    E --> I

    B --> J[Transportation Module]
    J --> I

    I --> K[Pre-solve Validation]
    K --> L[OR-Tools CP-SAT Solver]

    L --> M[Multi-objective Optimization]
    M --> N[Optimized Schedule]

    N --> O[Plotly Visualization]
    N --> P[CSV Export]

    B <--> Q[Supabase Database]
    N --> Q
```

### 系統設計理念

LifeOpt 的核心設計是將生成式 AI 與數學最佳化分工。

| 系統元件 | 負責事項 |
|---|---|
| Gemini | 理解自然語言及擷取任務資訊 |
| Python | 資料驗證及時間格式轉換 |
| CP-SAT | 建立限制式與最佳化求解 |
| Streamlit | 使用者介面與操作流程 |
| Plotly | 排程視覺化與分析 |
| Supabase | 使用者驗證與資料儲存 |

生成式 AI 不直接決定最終排程，而是負責將非結構化的人類語言轉換為數學模型可以使用的結構化資料。

最終排程由 CP-SAT Solver 負責求解，以確保回傳的可行排程滿足模型所定義的硬性限制。

---

## 4. 技術堆疊 Tech Stack

| 技術 | 用途 |
|---|---|
| Python | 核心程式語言 |
| Streamlit | Web Application |
| Google OR-Tools | 數學最佳化工具 |
| CP-SAT Solver | 組合最佳化與限制式求解 |
| Google Gemini API | 自然語言與語音理解 |
| Google Routes API | 交通時間估算介面 |
| Supabase | 雲端資料庫及身分驗證 |
| PostgreSQL | 底層關聯式資料庫 |
| Pandas | 資料整理及分析 |
| Plotly | 互動式資料視覺化 |
| Requests | 外部 API 通訊 |
| Google Colab | 數學模型開發與實驗 |
| GitHub | 版本控制 |
| Streamlit Community Cloud | 網頁應用程式部署 |

---

## 5. 數學最佳化模型 Mathematical Optimization Model

LifeOpt v2.1 將生活排程建構為一個離散時間、多目標的限制式最佳化問題。

模型以 Constraint Programming 與 Boolean Decision Variables 為基礎，透過 CP-SAT Solver 求解。

以下為核心數學模型的概念化表示；實際程式另包含整數化、正規化及比例查表等實作細節。

### 5.1 時間離散化 Time Discretization

LifeOpt 將每一天劃分為 96 個時間格，每個時間格為 15 分鐘。

$$
\Delta t=15\text{ minutes}
$$

$$
T=\frac{24\times60}{15}=96
$$

若排程期間為 $D$ 天，則總時間格數為：

$$
H=96D
$$

| 排程範圍 | 時間格數 |
|---|---:|
| 單日排程 | 96 |
| 每週排程 | 672 |

任務所需的時間格數採無條件進位：

$$
d_i=\left\lceil\frac{m_i}{15}\right\rceil
$$

其中 $m_i$ 為任務所需的原始分鐘數。

例如，38 分鐘的交通時間在模型中會轉換為 3 個時間格，也就是 45 分鐘。

此設計可避免因時間離散化而低估任務的執行需求。

### 5.2 集合與參數 Sets and Parameters

| 符號 | 定義 |
|---|---|
| $I$ | 所有彈性任務的集合 |
| $I_{\mathrm{req}}$ | 必要任務集合 |
| $I_{\mathrm{work}}$ | 工作與學習類別的彈性任務集合 |
| $I_{\mathrm{leisure}}$ | 休閒與興趣類別的彈性任務集合 |
| $\mathcal T$ | 所有時間格的集合 |
| $d_i$ | 任務 $i$ 所需的時間格數 |
| $p_i$ | 任務 $i$ 的優先程度 |
| $a_i$ | 任務 $i$ 的最早開始時間格 |
| $b_i$ | 任務 $i$ 的最晚完成時間邊界 |
| $w_{it}$ | 任務 $i$ 在時間格 $t$ 的偏好分數 |
| $A_j$ | 第 $j$ 天的清醒時間格集合 |
| $B$ | 固定行程、交通及不可用時間格集合 |
| $F$ | 每日最低自由時間格數 |
| $K_i$ | 任務 $i$ 允許的最大分段數 |
| $L_i$ | 任務 $i$ 的最短分段長度 |
| $r$ | 排程模式的目標工作學習比例 |

### 5.3 決策變數 Decision Variables

模型主要使用三類二元決策變數。

**任務時間占用變數**

$$
x_{it}\in\{0,1\}
$$

其中：

- $x_{it}=1$：任務 $i$ 在時間格 $t$ 執行。
- $x_{it}=0$：任務 $i$ 未在該時間格執行。

**任務選擇變數**

$$
y_i\in\{0,1\}
$$

其中：

- $y_i=1$：任務 $i$ 被安排。
- $y_i=0$：任務 $i$ 未被安排。

**任務分段起始變數**

$$
z_{it}\in\{0,1\}
$$

其中：

- $z_{it}=1$：任務 $i$ 的一個執行區段於時間格 $t$ 開始。
- $z_{it}=0$：該時間格不是區段起點。

引入分段起始變數，使模型能直接限制任務分段數量，而不只是決定每個時間格是否被占用。

### 5.4 硬性限制 Hard Constraints

硬性限制為所有可行排程必須滿足的條件。

#### Constraint 1：任務完整執行限制

$$
\sum_{t\in\mathcal T}x_{it}=d_i y_i,
\qquad \forall i\in I
$$

若任務被安排，必須完整安排所需時間；若未被選擇，則不能占用任何時間格。

模型不允許只完成一部分任務，卻將其視為已完成。

#### Constraint 2：必要任務限制

$$
y_i=1,
\qquad \forall i\in I_{\mathrm{req}}
$$

所有必要任務都必須被安排。

若無法同時滿足必要任務與其他硬性限制，求解器將回傳無解狀態，而不是直接捨棄必要任務。

#### Constraint 3：時間互斥限制

$$
\sum_{i\in I}x_{it}\leq1,
\qquad \forall t\in\mathcal T
$$

任一時間格最多只能安排一項彈性任務，避免任務相互重疊。

#### Constraint 4：不可用時間限制

$$
x_{it}=0,
\qquad \forall i\in I,\ t\in B
$$

彈性任務不能安排在固定行程、交通或睡眠等不可用時段。

#### Constraint 5：任務時間範圍限制

$$
x_{it}=0,
\qquad t\notin[a_i,b_i)
$$

每項任務只能安排於指定的最早開始時間與最晚完成時間之間。

#### Constraint 6：每日最低自由時間限制

令：

$$
A_j'=A_j\setminus B
$$

代表第 $j$ 天扣除固定占用後的可用清醒時間格。

則：

$$
\sum_{i\in I}\sum_{t\in A_j'}x_{it}
\leq |A_j'|-F
$$

此限制確保模型不會將所有清醒時間完全填滿，必須保留使用者所要求的最低自由時間。

自由時間以每日剩餘時間總量計算，不要求為單一連續區段。

#### Constraint 7：任務分段起始限制

在非日期邊界的時間格中，分段起始變數滿足：

$$
z_{it}\geq x_{it}-x_{i,t-1}
$$

$$
z_{it}\leq x_{it}
$$

$$
z_{it}\leq1-x_{i,t-1}
$$

當任務由未執行狀態轉換為執行狀態時，模型會辨識出一個新的執行區段。

在每日起始時間格，模型重新計算區段起點，以避免區段跨越日期邊界。

#### Constraint 8：任務分段數量限制

$$
k_i=\sum_{t\in\mathcal T}z_{it}
$$

$$
k_i\leq K_i y_i
$$

其中 $k_i$ 代表任務 $i$ 的實際分段數量。

| 任務類型 | 分段規則 |
|---|---|
| 不可分段任務 | 必須以單一連續區段完成 |
| 可分段任務 | 最多允許三個執行區段 |
| 最短分段時間 | 一般為 30 分鐘，短任務除外 |

#### Constraint 9：最短分段長度限制

若任務於時間格 $t$ 開始一個區段，則該區段必須至少持續 $L_i$ 個時間格。

對於合法的區段起始位置：

$$
\sum_{\tau=t}^{t+L_i-1}x_{i\tau}
\geq L_i z_{it}
$$

無法容納最短分段長度的起始位置不得啟動新區段。

此限制可避免模型將長任務切割成大量零碎的 15 分鐘區段。

### 5.5 多目標最佳化 Multi-objective Optimization

LifeOpt 同時考量四個最佳化目標。

#### Objective 1：最大化個人時間偏好

$$
P=\sum_{i\in I}\sum_{t\in\mathcal T}
w_{it}x_{it}
$$

模型盡可能將任務安排於使用者偏好的時段。

#### Objective 2：最大化任務完成收益

$$
C=\sum_{i\in I}p_i y_i
$$

模型根據任務優先程度計算完成收益，在時間有限的情況下，盡可能提高被安排任務的總價值。

#### Objective 3：最小化排程模式比例偏差

定義工作與學習的總時間格數：

$$
W=\sum_{i\in I_{\mathrm{work}}}d_i y_i
$$

定義休閒與興趣的總時間格數：

$$
R=\sum_{i\in I_{\mathrm{leisure}}}d_i y_i
$$

當 $W+R>0$ 時，實際工作學習比例為：

$$
q=\frac{W}{W+R}
$$

令 $r\in\{0.7,0.5,0.3\}$ 為模式目標比例，則比例偏差概念上表示為：

$$
D_{\mathrm{ratio}}=|q-r|
$$

由於 CP-SAT 採用整數運算，實際模型將比例轉換至 0–1000 的整數尺度：

$$
D_{\mathrm{int}}
=
\left|
\left\lfloor\frac{1000W}{W+R}\right\rfloor
-1000r
\right|
$$

v2.1 使用 Allowed Assignments Table 表示工作時間、休閒時間與整數化比例偏差之間的關係。

當原始任務缺少其中一種類別群組時，模型不強制追求模式比例；若兩類任務皆存在但皆未選入，模型另設偏差懲罰，以處理比例分母為零的情況。

#### Objective 4：最小化額外分段

$$
S=\sum_{i\in I}(k_i-y_i)
$$

每個已安排任務至少需要一個執行區段，因此額外分段數量為實際分段數扣除被安排任務數量。

透過降低 $S$，模型可減少不必要的時間碎片化。

### 5.6 綜合目標函數 Combined Objective Function

由於四項目標具有不同的數值尺度，LifeOpt 先進行正規化，再透過加權方式建立綜合目標函數。

$$
\boxed{
\max Z=
0.25\widehat P
+0.25\widehat C
-0.45\widehat D
-0.05\widehat S
}
$$

其中 $\widehat P$、$\widehat C$、$\widehat D$ 及 $\widehat S$ 分別代表各項目標的正規化分數。

| 最佳化目標 | 方向 | 權重 |
|---|---|---:|
| 個人時間偏好 | Maximize | 25% |
| 任務完成收益 | Maximize | 25% |
| 模式比例偏差 | Minimize | 45% |
| 額外分段懲罰 | Minimize | 5% |

實際程式透過整數縮放及係數取整，使目標函數符合 CP-SAT 的整數運算要求。

以上權重為本專案採用的模型設計參數，並非透過大規模使用者研究得到的普遍最適權重。

### 5.7 求解狀態 Solver Status

| 狀態 | 說明 |
|---|---|
| OPTIMAL | 已找到並證明全域最適解 |
| FEASIBLE | 已找到可行解，但尚未證明全域最適性 |
| INFEASIBLE | 已證明不存在可行解 |
| UNKNOWN | 尚未取得明確的求解結論 |
| MODEL_INVALID | 數學模型設定不合法 |

### 5.8 最適差距 Optimality Gap

令 $Z^*$ 為目前已取得的目標函數值，$UB$ 為求解器提供的目標函數上界。

系統以以下方式呈現相對最適差距：

$$
\mathrm{Gap}
=
\frac{\max(0,UB-Z^*)}
{\max(1,|Z^*|)}
\times100\%
$$

當求解器證明取得全域最適解時，目標函數值與上界相等，最適差距為 0%。

### 5.9 求解前容量分析 Pre-solve Analysis

令第 $j$ 天的清醒時間為 $A_j^{\mathrm{min}}$ 分鐘，固定及交通占用時間為 $B_j^{\mathrm{min}}$ 分鐘，最低自由時間為 $F^{\mathrm{min}}$ 分鐘。

則可供彈性任務使用的時間容量為：

$$
T_j=
\max\left(
0,
A_j^{\mathrm{min}}-B_j^{\mathrm{min}}-F^{\mathrm{min}}
\right)
$$

整個排程期間的可用任務時間為：

$$
T_{\mathrm{available}}=\sum_{j=1}^{D}T_j
$$

若必要任務的需求已超過可用時間，系統會在求解前提出警告。

但總時間容量足夠並不代表一定存在可行解，仍須考量任務時間範圍、連續性、分段及其他限制。

因此，求解前檢查僅作為初步診斷，最終可行性仍由 CP-SAT Solver 判定。

---

## 6. 演算法版本演進 Algorithm Evolution

LifeOpt 的最佳化引擎經過多次模型改良。

### Version 1.0

初始版本透過 CP-SAT 建立基本排程模型。

主要功能：

- 基礎固定行程與彈性任務排程
- 任務時間限制
- 優先程度最佳化
- 個人偏好最佳化
- 基礎模式比例控制

主要問題：

- 可分段任務容易產生過多零碎區段。
- 缺乏足夠明確的最短分段限制。
- 任務完成收益與模式比例之間的平衡仍有改善空間。

### Version 2.0

重新設計任務時間占用及分段模型。

主要改良：

- 引入時間占用變數。
- 引入任務選擇變數。
- 引入任務分段起始變數。
- 加入最短分段時間限制。
- 加入最大分段數量限制。
- 建立四目標加權最佳化模型。
- 加入各項目標的正規化。
- 改善工作、學習與休閒活動的比例控制。

### Version 2.1 — Current Version

進一步改善模式比例的求解方式。

v2.0 透過整數除法建立工作與休閒比例關係，可能增加求解器的運算負擔。

v2.1 改為使用 Allowed Assignments Table：

```python
model.AddAllowedAssignments(
    [work_time, leisure_time, deviation],
    ratio_table
)
```

模型預先建立可能的工作與休閒時間組合，以及對應的比例偏差。

透過查表式限制（Table Constraint），在維持相同整數化比例關係的情況下，降低測試案例的求解成本。

| 版本 | 核心特色 |
|---|---|
| v1.0 | 基礎生活排程 |
| v2.0 | 分段限制與多目標最佳化 |
| v2.1 | 查表式比例限制與求解效率改善 |

目前 LifeOpt 使用 v2.1 作為正式展示版本的最佳化引擎。

---

## 7. AI 助理 AI Assistant

### 7.1 自然語言任務解析

使用者不需要逐一手動輸入任務欄位，可以直接使用自然語言描述需求。

例如：

> 今天下午兩點到六點之間，我要安排九十分鐘複習線性代數，這是學習類別的必要任務，優先程度為四，不可以分段。

Gemini API 將文字或語音轉換為結構化的任務資料。

經過 Python 驗證及時間格轉換後，可得到類似以下的內部任務格式：

```json
{
  "name": "複習線性代數",
  "duration": 90,
  "category": "學習",
  "priority": 4,
  "required": true,
  "split": false,
  "earliest": 56,
  "deadline": 72
}
```

其中：

- `earliest = 56` 代表排程首日 14:00。
- `deadline = 72` 代表排程首日 18:00。
- `duration = 90` 代表任務需要 90 分鐘。

### 7.2 AI 處理流程

```mermaid
flowchart TD
    A[Text or Voice Input] --> B[Gemini API]
    B --> C[Structured JSON Response]
    C --> D[Python Data Validation]
    D --> E[Date and Time Conversion]
    E --> F[Editable Task Drafts]
    F --> G{User Confirmation}
    G -->|Confirm| H[Save Selected Tasks]
    G -->|Modify| F
    G -->|Cancel| I[Discard Drafts]
    H --> J[CP-SAT Optimization]
    J --> K[Optimized Schedule]
```

### 7.3 Human-in-the-loop

LifeOpt 採用 Human-in-the-loop（人類參與決策）的 AI 設計。

AI 負責理解及整理任務，但使用者仍可：

- 修改任務名稱
- 調整任務時間
- 修改優先程度
- 修改任務分類
- 調整必要性
- 決定是否允許分段
- 選擇需要新增的任務
- 取消 AI 生成的草稿

避免 AI 在未經確認的情況下直接修改正式排程資料。

### 7.4 語音輸入 Voice Input

透過 Streamlit 錄音功能取得語音資料，再傳送至支援音訊輸入的 Gemini 模型進行理解。

語音功能已完成以下測試：

- 麥克風錄音
- Gemini 語音資料傳輸
- 單筆語音任務辨識
- 多筆語音任務辨識
- 任務草稿編輯及確認
- 資料庫儲存與 CP-SAT 整合

---

## 8. 資料庫與使用者管理

LifeOpt 使用 Supabase 作為雲端資料管理服務。

### 8.1 使用者驗證 Authentication

系統支援：

- Email 帳號註冊
- Email 帳號登入
- 使用者登出
- 個人資料載入
- 個人排程資料持久化

### 8.2 資料庫結構 Database Schema

主要資料表：

```text
public.lifeopt_data
├── user_id       UUID
├── data          JSONB
├── created_at    TIMESTAMPTZ
└── updated_at    TIMESTAMPTZ
```

其中 `user_id` 對應 Supabase Auth 的使用者帳號，`data` 欄位儲存個人化設定及排程資料。

主要儲存內容包括：

- 每日生活事項
- 固定行程
- 彈性任務
- 自訂分類
- 個人時間偏好
- 起床及睡眠設定
- 最低自由時間
- 排程模式
- 最佳化結果
- 模型診斷資訊

### 8.3 Row Level Security

系統使用 PostgreSQL Row Level Security（RLS）限制資料存取權限。

基本存取原則為：

```sql
auth.uid() = user_id
```

使用者僅能存取及修改屬於自己的排程資料。

專案已進行不同帳號之間的基本資料隔離與重新登入測試，但尚未進行正式的資安滲透測試。

### 8.4 排程資料指紋

為避免使用者將舊排程誤認為最新結果，LifeOpt 使用 SHA-256 建立排程輸入資料指紋。

```python
signature = hashlib.sha256(
    serialized_input.encode("utf-8")
).hexdigest()
```

當任務、個人偏好、排程日期或其他模型輸入發生變更時，系統會比較目前資料指紋與上一次求解時的資料指紋。

若兩者不同，系統會提醒使用者重新執行最佳化。

資料指紋用於辨識輸入是否變更，不代表加密使用者資料。

### 8.5 API Key 管理

- Supabase 連線資訊透過 Streamlit Secrets 管理。
- Gemini API Key 由使用者於介面中輸入。
- Google Routes API Key 由使用者自行提供。
- Gemini API Key 不應寫入正式排程資料。
- 不應將真實 API Key 或資料庫管理金鑰提交至 GitHub。

---

## 9. 專案目錄 Project Structure

```text
LifeOpt/
│
├── app.py
├── engine.py
├── services.py
├── storage.py
├── requirements.txt
└── README.md
```

### 檔案說明

| 檔案 | 功能 |
|---|---|
| `app.py` | Streamlit 使用者介面、九大功能模組及排程視覺化 |
| `engine.py` | CP-SAT 數學最佳化模型、限制式及目標函數 |
| `services.py` | Gemini API、自然語言及語音解析、交通 API |
| `storage.py` | Supabase 帳號驗證、資料載入及資料儲存 |
| `requirements.txt` | Python 專案相依套件 |
| `README.md` | 專案說明、數學模型及使用文件 |

---

## 10. 安裝與部署 Installation

### 10.1 Clone Repository

```bash
git clone https://github.com/Joe5927/LifeOpt.git
cd LifeOpt
```

### 10.2 建立 Python 虛擬環境

```bash
python -m venv .venv
```

Windows：

```bash
.venv\Scripts\activate
```

macOS / Linux：

```bash
source .venv/bin/activate
```

### 10.3 安裝相依套件

```bash
pip install -r requirements.txt
```

### 10.4 設定 Supabase

至 [Supabase](https://supabase.com/) 建立專案，並啟用 Email Authentication。

接著在 SQL Editor 建立 LifeOpt 所需的資料表。

以下為新資料庫的參考初始化設定：

```sql
create table if not exists public.lifeopt_data (
    user_id uuid primary key
        references auth.users(id)
        on delete cascade,
    data jsonb not null default '{}'::jsonb,
    created_at timestamptz default now(),
    updated_at timestamptz default now()
);

alter table public.lifeopt_data
enable row level security;

revoke all on public.lifeopt_data from anon;

grant select, insert, update, delete
on public.lifeopt_data
to authenticated;

create policy "Users can read own data"
on public.lifeopt_data
for select
to authenticated
using (auth.uid() = user_id);

create policy "Users can insert own data"
on public.lifeopt_data
for insert
to authenticated
with check (auth.uid() = user_id);

create policy "Users can update own data"
on public.lifeopt_data
for update
to authenticated
using (auth.uid() = user_id)
with check (auth.uid() = user_id);

create policy "Users can delete own data"
on public.lifeopt_data
for delete
to authenticated
using (auth.uid() = user_id);
```

若資料庫已經建立相同用途的 RLS Policies，不需要重複執行政策建立指令。

### 10.5 設定 Streamlit Secrets

於專案根目錄建立：

```text
.streamlit/secrets.toml
```

設定以下內容：

```toml
SUPABASE_URL = "YOUR_SUPABASE_PROJECT_URL"
SUPABASE_KEY = "YOUR_SUPABASE_PUBLISHABLE_KEY"
```

請使用 Supabase 提供的公開用戶端金鑰，不要在前端應用中使用具有管理權限的 Service Role Key。

建議於 `.gitignore` 中加入：

```gitignore
.streamlit/secrets.toml
.env
.venv/
__pycache__/
*.pyc
```

### 10.6 設定 Gemini API

1. 前往 [Google AI Studio](https://aistudio.google.com/)，取得 Gemini API Key。
2. 啟動 LifeOpt。
3. 進入「5 AI 助理」。
4. 輸入 API Key。
5. 選擇帳號可使用且支援所需輸入格式的 Gemini 模型。

Gemini API 的模型可用性、使用限制及費用依 Google 官方服務規則而定。

### 10.7 啟動應用程式

```bash
streamlit run app.py
```

開啟瀏覽器並進入：

```text
http://localhost:8501
```

### 10.8 Streamlit Community Cloud 部署

本專案可透過 Streamlit Community Cloud 部署。

基本部署流程：

1. 將程式碼推送至 GitHub。
2. 登入 Streamlit Community Cloud。
3. 選擇 LifeOpt Repository。
4. 將 Main File Path 設定為 `app.py`。
5. 在 Secrets 中設定 Supabase 連線資訊。
6. 執行部署。

---

## 11. 使用方式 Usage

### Step 1：註冊及登入

建立個人帳號，系統將載入對應的個人設定及排程資料。

### Step 2：設定排程範圍

選擇排程起始日期及排程範圍：

- 單日排程
- 每週排程

### Step 3：設定每日生活事項

選擇每日需要安排的生活活動，設定持續時間及執行時間範圍。

### Step 4：建立固定行程及彈性任務

手動新增固定行程及彈性任務，或透過 AI 助理使用文字與語音建立任務。

### Step 5：設定個人偏好

設定起床時間、睡眠時間、最低自由時間及各類別的偏好時段。

### Step 6：設定交通時間

若固定行程需要移動，設定前往目的地所需的交通時間。

### Step 7：選擇排程模式

根據目前生活需求選擇：

- 工作模式
- 平衡模式
- 自由模式

### Step 8：執行最佳化

檢查時間容量分析及求解前提醒，設定求解時間上限，再執行 CP-SAT 最佳化。

### Step 9：查看排程結果

透過甘特圖、詳細排程、自由時間分析及模型診斷資訊查看求解成果。

亦可將完整排程或指定日期的排程匯出為 CSV。

---

## 12. 實驗與測試 Experiments and Testing

本專案透過 Google Colab 進行數學模型開發與實驗，並在 Streamlit 網頁中進行功能整合驗證。

### 12.1 演算法效能比較

在包含六項 180 分鐘非必要任務的代表性測試案例中，針對工作、平衡及自由三種模式比較 v2.0 與 v2.1 的求解表現。

| 演算法版本 | 三種模式總求解時間 |
|---|---:|
| CP-SAT v2.0 | 41.532 秒 |
| CP-SAT v2.1 | 4.426 秒 |

求解時間改善幅度：

$$
\frac{41.532-4.426}{41.532}
\times100\%
\approx89.34\%
$$

在此測試中，v2.1 相較 v2.0 的總求解時間降低約 **89.34%**，並成功取得相同測試目標下的最適解。

此結果來自特定實驗環境與測試案例的單次比較，不代表所有排程問題皆具有相同的效能改善幅度。

### 12.2 排程模式測試

| 排程模式 | 目標工作學習比例 | 實際比例 | 求解狀態 |
|---|---:|---:|---|
| 工作模式 | 70% | 60% | OPTIMAL |
| 平衡模式 | 50% | 50% | OPTIMAL |
| 自由模式 | 30% | 40% | OPTIMAL |

測試結果顯示，不同模式會影響最終選擇的任務組合。

由於任務具有固定持續時間及不可任意拆分的選擇限制，最佳化結果不一定能精確達到指定比例。

### 12.3 數學模型功能測試

| 測試類型 | 通過數量 |
|---|---:|
| 任務分段限制 | 6/6 |
| 任務選擇限制 | 6/6 |
| 個人偏好最佳化 | 6/6 |
| 固定行程、交通與自由時間 | 8/8 |
| 多日及每週排程 | 8/8 |
| **合計** | **34/34** |

上述測試用於驗證 v2.1 核心數學模型的限制式及功能邏輯。

### 12.4 壓力測試 Stress Testing

模型另進行八組較大規模的排程壓力測試。

| 測試項目 | 結果 |
|---|---|
| 取得可行排程 | 8/8 |
| 符合硬性限制 | 8/8 |
| 必要任務完整安排 | 8/8 |
| 在時間限制內證明全域最適 | 1/8 |

其餘測試案例在設定的求解時間限制內取得可行解，但尚未證明全域最適性。

結果顯示，隨著任務數量增加，組合最佳化問題的求解難度也會提高。

LifeOpt 目前以個人每日及每週生活排程為主要應用範圍，不以大規模工業排程為開發目標。

### 12.5 Web Application 功能驗證

| 功能 | 驗證狀態 |
|---|---|
| 使用者註冊及登入 | Passed |
| 帳號資料隔離 | Passed |
| 個人資料持久化 | Passed |
| 每日生活事項管理 | Passed |
| 固定及彈性任務管理 | Passed |
| 自訂分類管理 | Passed |
| 個人偏好設定 | Passed |
| AI 文字任務解析 | Passed |
| AI 語音任務解析 | Passed |
| AI 草稿確認及編輯 | Passed |
| 手動交通時間設定 | Passed |
| 排程模式管理 | Passed |
| 單日最佳化 | Passed |
| 每週最佳化 | Passed |
| 求解前衝突偵測 | Passed |
| 甘特圖及日期篩選 | Passed |
| CSV 排程匯出 | Passed |
| 模式比例及分段分析 | Passed |
| CP-SAT 模型診斷 | Passed |
| 排程資料變更提醒 | Passed |
| 新版結果頁無解及重新登入最終驗收 | Passed |

### 12.6 AI 語音功能整合測試

| 測試項目 | 結果 |
|---|---|
| 麥克風權限及錄音 | Passed |
| Gemini 語音傳輸及解析 | Passed |
| 單筆任務參數辨識 | Passed |
| 多筆任務辨識 | Passed |
| 草稿編輯及確認新增 | Passed |
| 資料儲存及最佳化整合 | Passed |
| **合計** | **6/6** |

功能驗證包含人工操作及程式化模型測試，並非全部由自動化測試框架執行。

---

## 13. 研究限制 Limitations

雖然 LifeOpt 已具備完整的核心生活排程流程，目前仍存在以下限制。

### 13.1 時間離散化

模型以 15 分鐘為最小時間單位，因此無法精確表示任意分鐘數的執行時間。

不符合時間格長度的任務會採無條件進位，可能造成少量時間保留差異。

### 13.2 求解複雜度

隨著任務數量、排程天數及可分段任務增加，決策變數與限制式規模也會增加。

在較大規模的問題中，求解器可能無法於指定時間內證明全域最適性。

### 13.3 模式比例限制

工作與休閒比例屬於軟性最佳化目標，並非強制限制。

因此，即使模型已取得全域最適解，也不代表實際模式比例一定等於目標比例。

### 13.4 目標函數權重

目前四項最佳化目標的權重由專案開發過程中的模型設計與測試決定，尚未透過大規模使用者研究或個人化學習方法調整。

### 13.5 AI 辨識限制

生成式 AI 可能因語意模糊、語音品質、日期描述或模型服務變動而產生錯誤。

因此，本專案保留資料驗證及使用者確認機制，但尚未進行大規模 AI 辨識準確率研究。

### 13.6 交通功能限制

目前交通模型主要考量固定行程前的交通時間，尚未完整支援：

- 多地點最佳路線規劃
- 即時交通變化下的動態重新排程
- 完整的返程交通模型
- GPS 即時位置追蹤

Google Routes API 的實際服務整合仍待驗證。

### 13.7 專案規模

LifeOpt 為學術性與教育性專題原型（Academic Prototype），目前並非商業級排程服務。

系統尚未進行大規模多人負載測試、正式資安稽核或長期使用者研究。

---

## 14. 未來發展 Future Work

未來可進一步研究以下方向：

- [ ] 動態重新排程（Dynamic Rescheduling）
- [ ] 局部排程修正（Local Rescheduling）
- [ ] 使用者自訂目標函數權重
- [ ] 個人化偏好學習
- [ ] 機器學習任務優先程度預測
- [ ] 任務持續時間預測
- [ ] 自然語言固定行程辨識
- [ ] Google Calendar 整合
- [ ] ICS 行事曆格式匯出
- [ ] 即時交通資訊整合
- [ ] 多地點交通路線最佳化
- [ ] 多使用者協同排程
- [ ] 行動裝置介面最佳化
- [ ] 更大規模的最佳化效能研究

未來的研究重點可由單純的靜態排程，延伸至具有即時資訊、個人行為學習及動態決策能力的智慧排程系統。

---

## 15. 參考資源 References

### Operations Research and Mathematical Optimization

- Hillier, F. S., & Lieberman, G. J. *Introduction to Operations Research*. McGraw-Hill.
- [Google OR-Tools](https://developers.google.com/optimization)
- [Google OR-Tools CP-SAT Solver](https://developers.google.com/optimization/cp/cp_solver)
- [Google OR-Tools Scheduling](https://developers.google.com/optimization/scheduling)

### Artificial Intelligence

- [Google Gemini API Documentation](https://ai.google.dev/gemini-api/docs)
- [Google AI Studio](https://aistudio.google.com/)

### Web Application and Database

- [Python Documentation](https://docs.python.org/3/)
- [Streamlit Documentation](https://docs.streamlit.io/)
- [Supabase Documentation](https://supabase.com/docs)
- [Supabase Row Level Security](https://supabase.com/docs/guides/database/postgres/row-level-security)
- [PostgreSQL Documentation](https://www.postgresql.org/docs/)

### Data Visualization and Transportation

- [Pandas Documentation](https://pandas.pydata.org/docs/)
- [Plotly Python Documentation](https://plotly.com/python/)
- [Google Routes API Documentation](https://developers.google.com/maps/documentation/routes)

---

## Author

**GitHub:** [Joe5927](https://github.com/Joe5927)

**Academic Field:** Applied Mathematics

**Project Type:** Operations Research Course Project

**Research Interests:**

- Operations Research
- Mathematical Optimization
- Constraint Programming
- Artificial Intelligence
- Intelligent Scheduling Systems
- Software Engineering

---

## Project Statement

LifeOpt demonstrates how mathematical optimization and artificial intelligence can complement each other in solving everyday scheduling problems.

Rather than relying solely on generative AI to produce schedules, LifeOpt integrates natural language understanding with a constraint-based optimization engine, enabling the system to generate schedules that satisfy mathematical constraints while considering individual preferences and multiple optimization objectives.

LifeOpt 不只是行事曆或待辦事項管理工具，而是一個以數學最佳化為核心、人工智慧為輔助的智慧決策支援系統。

---

## License

本專案目前以學術研究與教育用途為主。正式授權條款應以 Repository 中實際提供的 LICENSE 檔案為準。

---

**LifeOpt — Optimize Your Time, Balance Your Life.**

*以數學最佳化有限時間，讓生活擁有更多可能。*
