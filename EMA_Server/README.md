# EMA Server

心理健康 EMA 监测项目后端服务，基于 **微信小程序**、**VUE 3**、**Python 3.10+**、**FastAPI**、**SQLAlchemy**、**MySQL**。

为微信小程序提供数据持久化、用户身份绑定、风险与反馈接口，并预留 Web 管理端与多模态分析扩展能力。

---

## 目录结构

```
EMA_Server/
├── app/
│   ├── main.py                 # FastAPI 入口
│   ├── config.py               # 环境配置
│   ├── database.py             # 数据库连接
│   ├── dependencies.py         # JWT / 当前用户
│   ├── models/                 # SQLAlchemy ORM 模型
│   ├── schemas/                # Pydantic 请求/响应模型
│   ├── api/
│   │   ├── v1/router.py        # 小程序 API
│   │   └── web/router.py       # Web 端预留 API
│   └── services/
│       ├── auth_service.py     # 微信登录
│       ├── user_service.py     # 用户/研究编号绑定
│       ├── sync_service.py     # 本地缓存数据同步
│       ├── risk_service.py     # 风险评估（预留模型升级）
│       ├── feedback_service.py # 非诊断反馈/转介
│       └── analysis/           # 多模态分析预留
├── sql/
│   ├── 01_create_database.sql  # 建库与用户
│   └── 02_create_tables.sql    # 建表
├── scripts/init_db.py          # 根据 ORM 自动建表
├── requirements.txt
└── .env.example
```

---

## 快速启动

### 1. 安装依赖

```bash
cd EMA_Server
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -r requirements.txt
```

### 2. 初始化 MySQL

使用 root 执行建库脚本：
使用 ORM 自动建表（需已建库 `ema`）：

```bash
copy .env.example .env
.\.venv\Scripts\python scripts\init_db.py
```

或者：

```bash
mysql -u root -p < sql/01_create_database.sql
mysql -u dxw -p ema < sql/02_create_tables.sql
```

**数据库配置（默认）**

| 项     | 值         |
| ------ | ---------- |
| 库名   | `ema`      |
| 用户名 | `dxw`      |
| 密码   | `1qaz!QAZ` |

### 3. 启动服务

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

- 健康检查：`GET http://127.0.0.1:8000/health`
- Swagger 文档：`http://127.0.0.1:8000/docs`

### 4. 配置微信小程序

在 `EMA_WeChat/utils/constants.js` 中设置：

```javascript
API_BASE_URL: "http://127.0.0.1:8000/api/v1";
```

开发环境可在 `.env` 中设置 `MOCK_WX_LOGIN=true`，此时 `code` 会映射为 `mock_openid_{code}`。

---

## 用户与研究编号规则

- 每个微信用户以 **openid** 作为唯一 `user_id` 关联所有数据。
- **一个用户只能绑定一个研究编号**（`research_id` 全局唯一）。
- 若需更换研究编号：在小程序「我的 → 退出研究」，服务端解除绑定后可重新入组。
- 研究编号冲突时接口返回 **HTTP 409**。

---

## API 模块说明

### 小程序 API（`/api/v1`）

| 方法 | 路径               | 说明                              |
| ---- | ------------------ | --------------------------------- |
| POST | `/auth/wx-login`   | 微信 code 换 openid + JWT         |
| GET  | `/users/me`        | 当前用户信息                      |
| POST | `/consent/accept`  | 记录知情同意                      |
| POST | `/consent/revoke`  | 撤回授权                          |
| POST | `/baseline`        | 提交基线（校验 research_id 唯一） |
| POST | `/study/exit`      | 退出研究，解除 research_id        |
| POST | `/sync/push`       | **批量上传小程序本地缓存**        |
| GET  | `/sync/pull`       | 按 openid 拉取历史数据            |
| GET  | `/risk/assessment` | 当前风险 + 7 天预测 + 异常预警    |
| GET  | `/feedback`        | 非诊断性反馈 + 资源推荐           |
| GET  | `/resources`       | 校园心理资源列表                  |

认证方式：请求头 `Authorization: Bearer {token}`（登录接口返回）。

### Web 端预留 API（`/api/web/v1`）

| 方法 | 路径      | 说明                               |
| ---- | --------- | ---------------------------------- |
| GET  | `/health` | Web 端健康检查（后续扩展管理后台） |

---

## 数据同步（小程序 → MySQL）

`POST /api/v1/sync/push` 接收与本地 Storage 对应的数据：

| 字段           | 本地键名             | 数据库表                                  |
| -------------- | -------------------- | ----------------------------------------- |
| consent        | `ema_consent`        | `consent_records`                         |
| baseline       | `ema_baseline`       | `baseline_profiles`                       |
| login_count    | `ema_login_count`    | `users.login_count`                       |
| submissions    | `ema_submissions`    | `submissions`                             |
| daily_tasks    | `ema_daily_tasks`    | `daily_task_snapshots`                    |
| steps_history  | `ema_steps_history`  | `steps_records`                           |
| steps_baseline | `ema_steps_baseline` | `ema_step`                                |
| video_skips    | `ema_video_skips`    | `skip_events` (media_type=video)          |
| voice_skips    | `ema_voice_skips`    | `skip_events` (media_type=voice)          |
| checkin_day    | `ema_checkin_day`    | `checkin_day_states` / `checkin_sessions` |
| video_dates    | `ema_video_dates`    | `video_done_events`                       |
| behavior_logs  | `ema_behavior_logs`  | `behavior_logs`                           |
| behavior_meta  | `ema_behavior_meta`  | `behavior_meta`                           |

跳过记录含 **毫秒时间戳** `client_at_ms`（对应本地 `at` 字段）。

小程序端同步工具：`EMA_WeChat/utils/sync.js`，在登录成功后由 `app.js` 自动调用 `pushToServer()`。

---

## 预留功能模块

### 1. 多模态特性分析（`app/services/analysis/`）

| 模块                 | 表                  | 状态                 |
| -------------------- | ------------------- | -------------------- |
| 文本特性分析         | `text_features`     | 预留，status=pending |
| 语音特性分析         | `voice_features`    | 预留                 |
| 视频面板表情特性分析 | `video_features`    | 预留                 |
| 行为特性分析         | `behavior_features` | 预留                 |

后续可接入 NLP、声学特征、FER 模型等，通过 `enqueue_*_analysis()` 入队。

### 2. 风险评估（`app/services/risk_service.py`）

| 能力              | 说明                                       |
| ----------------- | ------------------------------------------ |
| 当前风险评估      | 基线筛查 + 最新 EMA + 行为信号             |
| 未来 7 天风险预测 | 基于当前指数的趋势推演（可替换为 ML 模型） |
| 个体异常预警      | 消极想法、缺测、跳过率等                   |

结果快照写入 `risk_snapshots` 表。

### 3. 反馈与转介（`app/services/feedback_service.py`）

| 能力             | 说明                                                       |
| ---------------- | ---------------------------------------------------------- |
| 非诊断性反馈     | 明确免责声明，不作临床诊断                                 |
| 校园心理资源推荐 | 可配置热线与校内心理中心                                   |
| 高风险人工转介   | 高风险时写入 `referral_records`，status=pending 待人工处理 |

---

## 环境变量

见 `.env.example`：

- `DB_*`：MySQL 连接
- `WECHAT_APP_ID` / `WECHAT_APP_SECRET`：生产微信登录
- `MOCK_WX_LOGIN`：开发模式 mock openid
- `JWT_SECRET`：Token 签名密钥
- `API_PREFIX` / `WEB_API_PREFIX`：路由前缀

---

## 开发说明

- ORM 模型与 `sql/02_create_tables.sql` 保持一致，修改模型后需同步 SQL 或重新执行 `init_db.py`。
- 生产环境请关闭 `MOCK_WX_LOGIN`，配置真实微信凭证与 HTTPS。
- Web 管理端、分析任务队列、对象存储（语音/视频文件）可在现有服务层扩展。

---

## 与 EMA_WeChat 的关系

```
微信小程序 (Storage)  --sync/push-->  EMA Server (MySQL)
       |                                    |
       +-------- auth/wx-login (openid) ---+
       +-------- risk/feedback (可选) ------+
```

所有业务数据通过 **openid** 关联；研究编号 **research_id** 与用户 1:1 绑定，退出研究后可重新绑定。

## EMA 问题 相关

EMA 公式：alpha = 2 / (span + 1)，默认 span=7；按有数据的日历日聚合（同日多条取均值），消除单日波动。
第 8 项（消极想法：是/否/不愿回答）单独统计：近 7 日「是」的次数、连续「是」天数、negative_ema。

上下文增强（提高精度）：
baseline_profiles：个性化低情绪阈值（PHQ-9 基线高则阈值更严）
同轮 text_features：问卷与日记文本一致性
同轮 ema_diary：是否有日记
综合信号：持续低 mood EMA、压力上升趋势、多维 distress、消极想法频次等。

配置（.env 可选）
QUESTIONS_EMA_SPAN=7 # 平滑窗口，越大越平滑
QUESTIONS_EMA_HISTORY_DAYS=30 # trend_curves 保留点数

## 文本特性提取

特性 ---------------------------------------- 实现方式
情绪词 -------------------------------------- 积极/消极词表匹配 + 情绪极性得分
自我指向 ------------------------------------ 代词与自我相关短语匹配
绝望感 -------------------------------------- 绝望词表 + 问卷/基线上下文加权
压力事件 ------------------------------------ 学业/关系等压力词表 + 基线背景
语言复杂度 ---------------------------------- 字数、句长、重复表达
语义向量 ------------------------------------ 可选 SentenceTransformer；未配置时用 768 维 lexical-proxy

上下文增强（提高准确度）：
同 user_id + task_date + session_id 的 ema_questions（如 mood 低但文本无消极词时补充信号）
baseline_profiles（学业/生活背景，辅助压力事件识别）
综合风险信号 + 文本与问卷一致性评分

可选：启用真实语义向量在 .env 中设置：
TEXT_EMBEDDING_MODEL=shibing624/text2vec-base-chinese
并安装依赖：
pip install sentence-transformers
未配置时仍可用 lexical-proxy 向量，不影响其他五类特性。

说明：
sentence-transformers 会连带安装 torch、transformers 等，体积较大；首次加载模型还会下载权重。
不配置 TEXT_EMBEDDING_MODEL 时，提取器仍可用，语义向量会走内置的 lexical-proxy-v1。
启用真实 embedding 时，在 .env 中设置例如：
可选：如 shibing624/text2vec-base-chinese；留空则使用内置 lexical-proxy 向量
如果未设置 TEXT_EMBEDDING_MODEL，提取器将使用内置的 lexical-proxy-v1 向量。
如果设置了 TEXT_EMBEDDING_MODEL，提取器将使用指定的模型。
TEXT_EMBEDDING_MODEL=shibing624/text2vec-base-chinese

## 语音特性提取

特性 ------------------------------------------------------- 实现
语速 ------------------------------------------------- onset 密度 + 转写后字/分钟（有 ASR 时）
停顿时长 --------------------------------------------- RMS 能量 VAD，统计停顿次数/总时长/占比
音高变化 --------------------------------------------- librosa pyin → std、range、variation_score
能量/响度 -------------------------------------------- RMS dB 均值、动态范围
声音单调性 ------------------------------------------- 音高平坦 + 能量平坦综合得分
语音转文本 ------------------------------------------- 可选 faster-whisper；未配置则仅声学特征

### 上下文增强（提高精度）

同轮 ema_questions / questions_features：问卷与 EMA 趋势对照
同轮 ema_diary / text_features：文本与语音一致性
baseline_profiles：基线自伤风险等
个人历史基线：对比该用户历史语速/单调性，识别相对变慢
综合信号：抑郁相关声学模式（慢语速+高停顿/单调）、情感平淡、语音与问卷不一致等。

### 轻量版 / 研究版

.env 配置：
lightweight：只存转写 + 声学特征，不在 features 中长期保留原始路径
research：知情同意后可在 features 中保留 raw_audio_path
可选提取后删除原始 AAC（轻量版）

VOICE_STORAGE_MODE=lightweight # lightweight | research
VOICE_ASR_MODEL= # 如 base 启用 faster-whisper
VOICE_ASR_LANGUAGE=zh
VOICE_DELETE_AUDIO_AFTER_EXTRACT=false
lightweight：只存转写 + 声学特征，不在 features 中长期保留原始路径
research：知情同意后可在 features 中保留 raw_audio_path
可选提取后删除原始 AAC（轻量版）
