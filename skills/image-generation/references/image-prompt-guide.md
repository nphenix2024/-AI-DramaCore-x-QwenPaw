# 图片生成提示词指南

> 版本: v1.0.1 | 日期: 2026-04-22

---

## 一、文生图提示词结构

### 标准五段式

```
[主体] + [场景] + [构图/景别] + [光线/氛围] + [风格/质感]
```

| 段落 | 内容 | 示例 |
|------|------|------|
| 主体 | 角色外貌、服装、动作 | "A young Chinese woman, long black hair, white dress" |
| 场景 | 地点、环境、背景 | "modern luxury living room, crystal chandelier" |
| 构图 | 景别、角度、位置 | "wide shot, center-left composition" |
| 光线 | 光源、时间、色温 | "evening lighting, warm 3200K, soft shadows" |
| 风格 | 艺术风格、质感 | "cinematic realism, film grain, Kodak Portra 400" |

---

## 二、角色一致性技巧

### 1. 角色锁定卡（Character Lock Card）

为每个主要角色创建固定描述模板，所有镜头共用：

```
Name: Lin Wan'er
Age: 26, Female, Chinese
Hair: Long black hair to waist, straight
Face: Almond eyes, fair skin, delicate features
Body: Slim, 165cm
Clothing: White dress, silver bracelet
Style: Photorealistic, cinematic lighting
```

### 2. Seed 锁定

使用相同的 Seed ID 生成同一角色的不同镜头，确保面部特征一致。

### 3. 图生图模式

先生成一张标准角色参考图，后续使用该图作为参考输入（img2img），保持角色一致性。

---

## 三、构图与分镜匹配

| ShotPlan 景别 | 提示词关键词 | 画面范围 |
|--------------|------------|---------|
| 全景 | wide shot, full body, environment visible | 人物全身 + 环境 |
| 中景 | medium shot, waist up | 腰部以上 |
| 近景 | medium close-up, chest up | 胸部以上 |
| 特写 | close-up, face only | 面部 |
| 大特写 | extreme close-up, eyes/lips | 眼睛/嘴唇 |

---

## 四、LibTV 和 Wan 2.7 的参考图要求

### LibTV
- 支持上传参考图作为第一帧
- 建议分辨率：720x1280（9:16 竖屏）
- 图片格式：PNG 或 JPG
- 角色一致性通过参考图 + 提示词共同控制

### Wan 2.7 / Seedance 2.0
- DashScope 文生图使用 `wan2.7-image-pro`，推荐 `size=2K`；纯文生图可用 `4K`，带参考图/编辑/组图通常使用 `1K` 或 `2K`
- 支持 @image 标记引用参考图
- 支持多图参考（角色 + 场景 + 风格分别上传）
- 提示词中需明确说明参考图的作用（如"use @image1 as character reference"）

---

## 五、负面提示词清单

```
Negative: deformed anatomy, extra limbs, blurry, low quality, inconsistent lighting, wrong proportions, mutated hands, watermark, text overlay
```

---

## 六、风格控制关键词

| 风格 | 关键词 |
|------|--------|
| 历史质感 | historical realism, period costume, authentic details |
| 电影感 | cinematic, film grain, anamorphic lens, color grading |
| 科普插画 | scientific illustration, clean lines, educational diagram |
| 竖屏优化 | 9:16 aspect ratio, mobile-friendly composition, vertical framing |
