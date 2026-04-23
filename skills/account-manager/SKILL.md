---
name: account-manager
description: 当用户需要管理多平台账号配置、查询额度、切换账号或建立创作链路溯源时触发。贯穿 AI-DramaCore 全链路，为 libtv-adapter 和 wan27-adapter 提供统一的账号配置读取、额度监控和溯源链服务。支持 AES-256-GCM 加密存储。
---

# account-manager

## 何时使用

- "配置 LibTV 账号"
- "配置 Wan 2.7 账号"
- "查看额度"
- "切换账号"
- "查看创作链路溯源"
- 检测到需要读取/写入加密账号配置
- 检测到额度耗尽需要切换账号

## 快速判断

- 适用于：需要管理多平台、多账号配置
- 适用于：需要监控额度并自动切换备用账号
- 适用于：需要建立从结果到创作的完整溯源链
- 不适用于：仅需单次账号读取（libtv-adapter / wan27-adapter 内部也会调用）
- 关键约束：access_key 必须加密存储；密钥来源为环境变量 `DRAMACORE_ENCRYPTION_KEY`

## 创建流程

### 第 1 步：账号配置管理

1. 读取 `config/accounts.json`
2. 使用 `scripts/encrypt-key.py` 解密 access_key_encrypted 字段
3. 返回明文配置给调用方（libtv-adapter 或 wan27-adapter）

账号配置结构：
```json
{
  "platforms": [
    {
      "platform": "libtv",
      "access_key_encrypted": "ENC[AES256_GCM,...]",
      "priority": 1,
      "quota_limit": 1000,
      "quota_used": 450,
      "status": "active"
    },
    {
      "platform": "wan27",
      "provider": "segmind",
      "access_key_encrypted": "ENC[AES256_GCM,...]",
      "priority": 1,
      "quota_limit": 500,
      "quota_used": 200,
      "status": "active"
    }
  ]
}
```

### 第 2 步：额度监控与自动切换

1. 每次生成任务前检查当前账号额度：
   - `quota_used >= quota_limit` → 额度耗尽
2. 额度耗尽时：
   - 自动切换到同平台的次优先级账号
   - 向管理员发送预警通知
   - 记录切换日志
3. 所有平台额度耗尽时：
   - 停止任务并报告错误

### 第 3 步：溯源链建立

每个生成结果必须支持反向追溯到完整创作链路：

```
结果链接 → MediaGenerationJob → GenerationPrompt → ShotPlan → SceneScript → EpisodeOutline → CharacterProfile / WorldSetting
```

实现方式：
1. MediaGenerationJob 记录所有上游实体的 ID
2. ProjectLink 持久化保存结果链接、session ID、job ID
3. 提供查询接口，输入结果链接可返回完整链路

### 第 4 步：加密工具集成

1. 加密：使用 `scripts/encrypt-key.py` 的 `encrypt()` 函数
2. 解密：使用 `scripts/encrypt-key.py` 的 `decrypt()` 函数
3. 密钥来源：环境变量 `DRAMACORE_ENCRYPTION_KEY`
4. 密钥要求：32 字节，不足时右补 `\0`

## 输出文件

- `config/accounts.json`（加密存储）
- `data/projects/<project-id>/project-links.json`
- `assets/<project-id>/meta.json`（项目资产清单，由 asset-manager.py 维护）

## 错误码

| 错误码 | 含义 | 触发场景 | 处理建议 |
|--------|------|---------|---------|
| AM001 | 加密密钥缺失 | `DRAMACORE_ENCRYPTION_KEY` 未设置 | 提示用户配置环境变量 |
| AM002 | 解密失败 | 密文损坏或密钥错误 | 检查密钥和密文完整性 |
| AM003 | 账号配置缺失 | accounts.json 中无目标平台配置 | 提示配置账号 |
| AM004 | 额度耗尽 | 所有账号额度不足 | 向管理员发送预警，等待充值 |
| AM005 | 溯源链断裂 | 上游实体 ID 缺失 | 检查数据完整性 |

## 交付要求

完成账号管理操作后，至少汇报：

- 当前可用账号列表（平台、优先级、额度使用率）
- 最近一次额度检查时间
- 是否有额度预警
- 溯源链查询结果（如请求）

## 渐进披露指引

详细资料请按需读取：
- **统一账号配置模板**：`references/account-config-template.yaml`
- **LibTV 账号指南**：`references/libtv-account-guide.md`
- **Wan 2.7 账号指南**：`references/wan-account-guide.md`
- **资产落档规范**：`references/asset-archive-spec.md`（项目级资产目录结构、命名规则、meta.json Schema）
- **评估样例**：`evals/evals.json`
