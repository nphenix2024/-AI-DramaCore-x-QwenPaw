# 联网调研原始记录：提示词工程最佳实践

> 调研日期: 2026-04-19 | 调研范围: LibTV/Seedance 提示词最佳实践 + 短剧创作提示词工程

---

## 一、LibTV / Seedance 2.0 提示词最佳实践

### 来源 1：Seedance 2.0 Official Prompt Guide（volcengine.com/docs/82379/2222480）
- **URL**: https://help.apiyi.com/en/seedance-2-0-prompt-guide-video-generation-camera-style-tips-en.html
- **关键发现**:
  - 6 步提示词公式：Subject → Action → Environment → Camera → Style → Constraints（60-100 词）
  - 8 种镜头运动：push-in, pull-out, pan, tracking, orbit, aerial, handheld, fixed
  - 核心规则：只用 1 个主镜头指令，用节奏词（slow/smooth/gentle）而非技术参数
  - 时间线分段：0-3s, 3-6s, 6-10s 比模糊叙述更有效
  - 负面提示词必备："避免抖动和弯曲肢体"
  - 迭代原则：一次只改一个变量

### 来源 2：Seedance 2.0 Prompt Guide — Oimi AI（oimi.ai/en/blog/seedance-2-prompt-guide）
- **URL**: https://oimi.ai/en/blog/seedance-2-prompt-guide
- **关键发现**:
  - 支持多模态参考：@video/@image/@audio
  - 文本生成视频公式：Style + Scene + Camera + Timeline
  - 图像生成视频公式：Reference image + Action description
  - 先定风格，再写场景，最后加约束

### 来源 3：AI Video Prompt Engineering 2026 — TrueFan AI
- **URL**: https://www.truefan.ai/blogs/ai-video-prompt-engineering-2026-guide
- **关键发现**:
  - 2026 年行业转向"技术编排"（Technical Orchestration）
  - 8 层控制：Subject/Scene, Emotion Arc, Optics, Camera Motion, Lighting, Style, Audio, Continuity Anchors
  - Prompt Chaining：锚定镜头 → Token 继承 → 运动向量一致性
  - 多镜头一致性通过 Seed Locking 和 Continuity Tokens 实现

---

## 二、短剧创作提示词工程最佳实践

### 来源 4：AI短剧剧本写作训练提示词 — 淘宝好物网
- **URL**: https://mgoods.taobao.com/t/aijiaocheng_17011/da5fc4eabf1e495ac0c51f7142523ccb.html
- **关键发现**:
  - 提示词公式：场景 + 角色 + 冲突 + 情绪
  - 人机协作模式：AI 生成初稿 → 人工结构调整与语言润色
  - 常见误区：指令模糊、过度依赖 AI、忽略版权边界

### 来源 5：AI生成高质量短剧剧本 — AI创作资讯
- **URL**: http://9ku.com/djnews/cieco.html
- **关键发现**:
  - 剧本框架搭建：先定三幕式结构（开端、对抗、解决）
  - 每集结构：0:00-0:30 强开场 → 0:30-1:20 对抗升级 → 1:20-2:00 悬念收尾
  - 绘画提示词转化：剧本→分镜→图片提示词（中英文对照）

### 来源 6：如何用AI生成高质量短剧剧本 — 9ku.com
- **URL**: https://www.9ku.com/djnews/ciebg.html
- **关键发现**:
  - 实战模板包含：类型、平台、时长、核心冲突、前 3 秒钩子、人物小传、禁忌
  - 人物小传要具体到：口头禅、紧张时的习惯动作、核心执念
  - 分轮输出：第一轮关键场景 → 第二轮微表情 → 第三轮压缩对白
  - 台词压缩到每句 5 字以内（短剧节奏要求）

### 来源 7：Prompt Engineering Best Practices 2026 — TechDxon
- **URL**: https://www.techdxon.com/blog/prompt-engineering-best-practices-guide
- **关键发现**:
  - 7 大核心原则：明确具体、提供上下文、结构化格式、少样本学习、角色分配、指定输出格式
  - 常用框架：CRISPE、RISEN、Chain-of-Thought、RTF
  - 提示词检查清单：目标明确、上下文充分、角色分配、格式指定、示例包含、约束清晰

---

## 三、对本项目的影响

### 应用于 creative-hub 提示词模板的设计原则

1. **结构化优先**：每个节点的提示词必须使用结构化格式（角色→任务→输入→输出→规则），而非自由文本
2. **少样本示例**：在提示词中嵌入 1~2 个示例，提升输出一致性
3. **约束前置**：在提示词开头明确约束条件（如"台词每句不超过 15 字"），而非放在末尾
4. **平台适配**：针对抖音/快手的竖屏短剧特性，强调"前 3 秒钩子"和"快节奏对白"
5. **负面提示**：在生成类提示词中加入"避免"清单（如避免书面化台词、避免空洞形容词）
6. **迭代可控**：设计提示词时预留"变量替换"机制，便于后续调优
