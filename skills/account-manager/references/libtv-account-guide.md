# LibTV 账号管理指南

> 版本: v1.0.0 | 日期: 2026-04-19

---

## 一、AccessKey 获取

1. 访问 https://www.liblib.tv
2. 注册/登录账号
3. 进入「开发者中心」→「API 密钥」
4. 创建新的 AccessKey
5. 复制密钥并保存（仅显示一次）

---

## 二、项目切换

LibTV 使用 projectUuid 区分不同项目：

```bash
# 切换项目
python3 scripts/change_project.py
```

- 切换后，后续 `create_session` 将使用新的 projectUuid
- 项目画布地址：`https://www.liblib.tv/canvas?projectId={projectUuid}`

---

## 三、额度限制

LibTV 的额度系统：
- 按生成任务消耗 credits
- 不同模型消耗不同 credits
- 额度耗尽后无法继续生成

监控方式：
- 通过 account-manager 定期查询额度
- 额度低于 20% 时发送预警

---

## 四、多账号策略

| 场景 | 策略 |
|------|------|
| 单项目高频生成 | 主账号 + 备用账号，额度耗尽自动切换 |
| 多项目并行 | 每个项目独立 projectUuid，共用 accessKey |
| 成本优化 | 优先使用额度充足的账号 |

---

## 五、常见问题

| 问题 | 原因 | 解决 |
|------|------|------|
| 401 Unauthorized | AccessKey 无效或过期 | 重新生成 AccessKey |
| 403 Forbidden | 额度耗尽 | 切换备用账号或充值 |
| 项目无法切换 | projectUuid 无效 | 检查 projectUuid 格式 |
