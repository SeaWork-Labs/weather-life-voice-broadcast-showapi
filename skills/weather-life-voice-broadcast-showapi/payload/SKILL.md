---
name: weather-life-voice-broadcast-showapi
description: 天气生活语音播报；输入城市名称（自动地名消歧）与可选日期，自动查询精准天气，生成温馨穿衣出行播报文案、glm-tts合成语音及精美大气动画风格1:1配图；适用于视障/识字困难人群天气播报、出行穿衣建议、无障碍信息服务、生活服务内容制作场景
dependency:
  python: []
---

# 天气生活语音播报

## 任务目标
- 为视障或识字困难人群提供天气语音播报服务，输入城市名称即可获得「播报文案 + TTS语音 + 动画配图」三位一体的天气生活指南
- 具备合规校验、城市名称消歧、日期自动补全、精准天气查询、温馨播报文案生成、TTS语音合成、动画风格配图生成能力
- 触发场景：查询天气并语音播报、获取穿衣出行建议、无障碍天气信息服务、生活服务类内容制作

## 能力组成

### 能力流程描述
该技能接收两个输入：城市名称 `city`（必填，支持「潢川」「魔都」等非标准写法，系统自动消歧）与查询日期 `date`（可选，格式 YYYY-MM-DD，不填默认当天）。从输入到输出的完整链路如下：

1. **合规校验优化（step_0）**：调用系统 API `prompt_guardian` 对用户输入进行合规校验与优化，过滤违规风险内容，保障后续生成安全合规。
2. **城市名称消歧（step_1）**：调用 prompt API `city_disambiguator`，将用户输入的城市名称消歧为标准规范地名（如「潢川」→标准行政区划名称），为天气查询提供准确地域参数。
3. **获取当前时间（step_2）**：调用系统 API `time_get` 获取当前时间；若用户未指定日期，则以当天日期作为查询与播报基准，实现日期自动补全。
4. **查询天气情况（step_3，依赖 step_1、step_2）**：以消歧后的标准地名作为 `area` 参数（needIndex=1），调用天气查询 API 获取目标城市当日/指定日期的精准天气数据，包括天气现象、温度等关键信息。
5. **生成播报文案（step_4，依赖 step_3）**：调用 prompt API `broadcast_script_generator`，结合城市、日期与天气数据，生成一段温馨、口语化、面向视障/识字困难人群的穿衣出行播报文案。
6. **构建配图提示词（step_5，依赖 step_3、step_4）**：将「天气现象 + 温度」等天气信息与文案中的穿衣建议融合，调用 prompt API `weather_image_prompt_builder`，生成精美大气动画风格配图的绘图提示词。
7. **语音合成与轮询（step_6~step_7）**：将播报文案提交 `glm-tts` 语音合成模型启动异步任务，随后以 5 秒间隔轮询任务状态（超时上限 1200 秒），直至任务状态为 `SUCCEEDED`，获得播报语音文件 URL。
8. **配图生成与轮询（step_8~step_9）**：将配图提示词提交 `musesteamer-air-image` 图像生成模型（尺寸 1024x1024，1:1 比例）启动异步任务，同样以 5 秒间隔轮询（超时上限 1200 秒），直至 `SUCCEEDED`，获得天气配图 URL。

**数据流转方式**：步骤间通过上下文变量（`{{@step_x.result.data...}}`）传递中间结果——城市消歧结果与时间信息共同驱动天气查询，天气数据分别流向文案生成与配图提示词构建，文案内容同时驱动语音合成与穿衣建议注入配图；语音分支与配图分支并行执行，最终在输出节点汇聚为三大交付物：`broadcast_text`（播报文案）、`broadcast_audio_url`（播报语音）、`weather_image_url`（天气配图）。

**人机协作节点**：用户仅需提供城市与可选日期；异步提交后仅返回唯一 task_id，轮询阶段每轮即时反馈中间进度（天气查询完成、文案已生成、语音合成中、配图生成中），实现全程可视化协作。

### 技能能力组成流程图
**官方流程图快照**：

![技能能力组成流程图](https://oss.showapi.com/workflow/6a13a91c9e64f2c7637a7564/6a855d423c51f2e31100cf3b/snapshot/flow_chart/4befc46be0.jpg?t=1787125741)

**文本可渲染流程图（Mermaid）**：

```mermaid
flowchart TD
    A["用户输入<br/>city（必填）/ date（可选）"] --> B["step_0 合规校验优化<br/>prompt_guardian"]
    B --> C["step_1 城市名称消歧<br/>city_disambiguator"]
    B --> D["step_2 获取当前时间<br/>time_get · 日期补全"]
    C --> E["step_3 查询天气情况<br/>天气查询API · needIndex=1"]
    D --> E
    E --> F["step_4 生成播报文案<br/>broadcast_script_generator"]
    E --> G["step_5 构建配图提示词<br/>weather_image_prompt_builder"]
    F --> G
    F --> L["输出① broadcast_text<br/>穿衣出行播报文案"]
    F --> H["step_6 启动语音合成任务<br/>glm-tts"]
    H --> I["step_7 轮询语音生成状态<br/>间隔5s · 超时1200s · 至SUCCEEDED"]
    G --> J["step_8 启动配图生成任务<br/>musesteamer-air-image · 1024x1024"]
    J --> K["step_9 轮询配图生成状态<br/>间隔5s · 超时1200s · 至SUCCEEDED"]
    I --> M["输出② broadcast_audio_url<br/>播报语音URL"]
    K --> N["输出③ weather_image_url<br/>动画风格天气配图URL"]
```

## 前置准备
- 凭证：配置 ShowAPI AppKey，凭证名称：showapi_appkey
- **鉴权配置**：
  本 Skill 调用需要 AppKey 鉴权。所有 API 请求的 URL 查询参数中需携带 `appKey={你的AppKey}`。

  ### 如何获取 AppKey
  如果你还没有 AppKey，请按以下步骤通过手机验证获取：
  1. 请用户提供手机号（中国大陆手机号）
  2. 调用发送验证码接口：
     ```
     POST https://www.showapi.com/auth/agent_sendCode
     Content-Type: application/x-www-form-urlencoded

     phone={手机号}
     ```
     成功响应：`{"flag":true,"remark":"发送成功"}`
  3. 请用户查看手机收到的6位验证码并告诉你
  4. 调用验证接口获取 AppKey：
     ```
     POST https://www.showapi.com/auth/agent_verify
     Content-Type: application/x-www-form-urlencoded

     phone={手机号}&code={验证码}
     ```
     成功响应：`{"flag":true,"app_key":"你的AppKey"}`
  5. 将获取到的 app_key 保存，后续所有 API 调用 URL 中携带 `appKey={app_key}` 参数

  ### 注意事项
  - 验证码5分钟有效，每分钟只能发送1次
  - 如果手机号已注册过易源数据平台账户，会直接返回该账户的 AppKey，不会重复注册
  - AppKey 获取后请妥善保存，避免重复验证
  - 代码中优先通过环境变量 `SHOWAPI_APP_KEY` 读取，未设置时则交互式输入
- 模拟体验：无 appKey 时，系统自动触发模拟调用，直接返回完整结果，快速预览生成效果
- 依赖：仅使用 Python 标准库，无需安装第三方包

## 操作步骤
### 模拟体验流程（无 appKey）
1. **自动触发模拟调用**
   系统检测到未配置 appKey 时，自动向 `https://www.showapi.com/_nuxt3/api/2405-105` 发送 POST 请求（body: `{"flow_id":"6a855d423c51f2e31100cf3b"}`），直接获取完整模拟生成结果。**此过程为一次性返回，不执行 execute_task.py 和 query_task.py。**

2. **可视化预览**
   将返回的 JSON 结果以 HTML 形式可视化展示，重点呈现天气配图（图片）与播报语音（提供可播放链接）。

3. **引导真实调用**
   提示用户当前为无 appKey 的模拟运行结果。如需真实调用，请通过手机验证获取 AppKey（步骤见「前置准备-鉴权配置」），并在后续所有 API 调用 URL 中携带 `appKey={app_key}` 参数。

### 标准流程（有 appKey，强制异步执行）
1. **收集用户需求**
   确认要查询天气的城市名称（必填，支持非标准地名，如「潢川」），以及查询日期（选填，格式 YYYY-MM-DD，不填默认当天）。

2. **异步提交生成任务**
   调用脚本异步执行天气查询、文案生成、语音合成、配图生成任务，**仅返回唯一 task_id**，不阻塞等待。
   调用示例：
   ```bash
   python scripts/execute_task.py --city "潢川" --date "2026-09-23" --async
   ```

3. **轮询查询任务结果（必选）**
   使用 task_id 循环查询任务状态，**每一轮轮询后，即时将当前返回的核心资料同步反馈给用户**（如：天气查询完成、文案已生成、语音合成中、配图生成中），直至获取完整结果。
   调用示例：
   ```bash
   python scripts/query_task.py --task-id "返回的task_id值"
   ```

4. **等待结果完成**
   必须轮询直到完成（任务状态为 SUCCEEDED）。

5. **结果解析与落地应用**
   提取播报文案（可直接朗读给用户）、播报语音 URL（可直接播放）、天气配图 URL（可直接展示），用于无障碍播报、出行建议展示或生活服务应用集成。

6. **生成 html 页面**
   生成一个简单的 html 页面来融合返回的主要信息，特别是图片（天气配图）与音频（播报语音）。

## 入参与出参
### 入参
| 参数 | 类型 | 必填 | 说明 | 示例 |
| --- | --- | --- | --- | --- |
| city | string | 是 | 要查询天气的城市名称，系统会自动进行地名消歧以确保准确性 | 潢川 |
| date | string | 否 | 要查询天气的日期（格式：YYYY-MM-DD），不填默认获取当天日期 | 2026-09-23 |

### 出参
| 参数 | 类型 | 说明 |
| --- | --- | --- |
| broadcast_text | string | 包含天气和穿衣出行的完整播报文案 |
| broadcast_audio_url | string(url) | 生成的天气播报TTS语音文件访问地址 |
| weather_image_url | string(url) | 生成的精美大气动画风格天气配图访问地址 |

## 使用示例
### 示例1：为视障人群播报今日天气
- 输入：city="潢川"，不填 date（默认当天）
- 流程：异步提交任务 → 获取task_id → 轮询查询（每轮反馈进度/数据）
- 产出：当日穿衣出行播报文案 + TTS语音 + 动画风格天气配图
- 配置要点：只需提供城市名，系统自动消歧与日期补全

### 示例2：指定日期出行规划
- 输入：city="杭州"，date="2026-10-01"
- 流程：异步提交任务 → 获取task_id → 轮询查询（每轮反馈进度/数据）
- 产出：指定日期的天气播报文案、语音与配图，用于出行前准备
- 配置要点：date 需为 YYYY-MM-DD 格式

### 示例3：生活服务应用集成（视听结合天气指南）
- 输入：city 支持口语化地名（如「魔都」），由系统自动消歧为标准城市
- 流程：异步提交任务 → 获取task_id → 轮询查询（每轮反馈进度/数据）
- 产出：可直接嵌入应用的播报文案、可播放语音 URL 与 1:1 展示配图
- 配置要点：适合 APP/小程序/公众号等生活服务场景集成，语音+配图实现视听结合

## 生成效果示例
### 描述
技能运行成功后，输出三大核心成果：
1. **broadcast_text（播报文案）**：一段温馨、口语化的天气播报文字，涵盖当天/指定日期的天气现象、温度情况及穿衣出行建议，可直接朗读或展示给用户；
2. **broadcast_audio_url（播报语音）**：由 glm-tts 模型合成的播报语音文件访问地址，点击即可播放，方便视障或识字困难人群收听；
3. **weather_image_url（天气配图）**：精美大气动画风格的 1:1（1024x1024）天气配图访问地址，画面融合天气现象与穿衣建议元素，适合在应用界面或内容平台中展示。

### 输出案例
> 说明：若输出结果包含图片，**优先插入对应图片资源**，之后再输出 JSON / Markdown 格式的文本内容。

**精美大气动画风格天气配图效果（1024x1024）：**

![天气配图示例1](https://oss.showapi.com/workflow/6a13a91c9e64f2c7637a7564/6a855d423c51f2e31100cf3b/snapshot/caseImgs/6457d3dee2.jpg?t=1787125662)

![天气配图示例2](https://oss.showapi.com/workflow/6a13a91c9e64f2c7637a7564/6a855d423c51f2e31100cf3b/snapshot/caseImgs/b3f913ceef.jpg?t=1787125662)

![天气配图示例3](https://oss.showapi.com/workflow/6a13a91c9e64f2c7637a7564/6a855d423c51f2e31100cf3b/snapshot/caseImgs/b8b7a135c5.jpg?t=1787125663)

**播报语音**：可通过 `broadcast_audio_url` 链接直接播放（glm-tts 合成的天气播报语音）。

**接口返回 JSON 示例（任务完成后）：**
```json
{
  "broadcast_text": "今天潢川白天晴，最高气温32度，夜间多云，最低气温24度，昼夜温差较大，早晚出门建议加一件薄外套；午后阳光较强，外出请注意防晒补水，穿衣建议以轻薄透气的夏装为主，出行平安哦～",
  "broadcast_audio_url": "https://oss.showapi.com/workflow/6a13a91c9e64f2c7637a7564/6a855d423c51f2e31100cf3b/tts/broadcast_demo.mp3",
  "weather_image_url": "https://oss.showapi.com/workflow/6a13a91c9e64f2c7637a7564/6a855d423c51f2e31100cf3b/image/weather_demo.png"
}
```

## 资源索引
- [scripts/execute_task.py](scripts/execute_task.py)：异步提交天气语音播报生成任务（真实调用时使用）
- [scripts/query_task.py](scripts/query_task.py)：轮询查询异步任务结果（真实调用时使用）

## 响应数据结构
### 1. 异步任务提交响应
```json
{
  "showapi_res_body": {
    "task_id": "唯一任务ID",
    "status": "pending",
    "msg": "任务已提交，正在异步处理中"
  },
  "showapi_res_code": 0,
  "showapi_fee_num": 1
}
```

### 2. 任务查询响应（单轮轮询返回数据，需实时同步给用户）
```json
{
  "showapi_res_body": {
    "task_status": "SUCCEEDED",
    "broadcast_text": "包含天气和穿衣出行的完整播报文案",
    "broadcast_audio_url": "生成的天气播报TTS语音文件访问地址",
    "weather_image_url": "生成的精美大气动画风格天气配图访问地址"
  },
  "showapi_res_code": 0,
  "showapi_fee_num": 1
}
```

**字段说明：**
- `task_status`：任务状态。PENDING/RUNNING 表示进行中（结果字段可能为空，需继续轮询）；SUCCEEDED 表示成功（返回完整结果）；FAILED 表示失败。
- `broadcast_text`：包含天气和穿衣出行的完整播报文案（string）。
- `broadcast_audio_url`：生成的天气播报 TTS 语音文件访问地址（string, url）。
- `weather_image_url`：生成的精美大气动画风格天气配图访问地址（string, url）。

## 异常说明
| 异常场景 | 表现/错误信息 | 处理建议 |
| --- | --- | --- |
| 未配置 AppKey | 脚本提示输入 AppKey 或鉴权失败 | 通过手机验证获取 AppKey，或设置环境变量 SHOWAPI_APP_KEY |
| AppKey 无效 | API错误：鉴权失败 | 检查 AppKey 是否正确、是否有效 |
| city 为空 | ValueError: city 不能为空 | 提供要查询天气的城市名称 |
| date 格式错误 | ValueError: date 格式错误，应为 YYYY-MM-DD | 按 YYYY-MM-DD 格式传入，如 2026-09-23 |
| task_id 为空/错误 | ValueError: task_id 不能为空 / API错误：任务不存在 | 传入 execute_task.py 提交任务时返回的唯一任务ID |
| 任务执行失败 | task_status=FAILED | 检查输入参数后重新提交任务 |
| 网络异常/超时 | 请求失败/请求异常 | 检查网络后重试；轮询脚本可多次调用直至任务完成 |

## 注意事项
1. city 为必填项，支持非标准地名写法，系统会自动进行地名消歧以确保准确性。
2. date 为选填项，格式为 YYYY-MM-DD；不填默认获取当天日期。
3. 所有任务**强制异步执行**，不支持同步模式。
4. 轮询查询过程中，**每次获取接口返回数据后，立即将主要内容反馈给用户**。
5. 语音合成与配图生成阶段内部各含最长 1200 秒、间隔 5 秒的轮询，整体任务耗时可能在数十秒至数分钟，请耐心轮询直至 SUCCEEDED。
6. 该技能单次调用预估价格 0.08（含模型推理价格），实际费用以平台计费为准。
7. **模拟运行说明**：无 appKey 时系统自动触发模拟调用，一次性返回完整 JSON 结果，不经过 execute_task.py 和 query_task.py，结果仅作效果预览，非真实生成内容。如需真实调用，请通过手机验证获取 AppKey 并配置。