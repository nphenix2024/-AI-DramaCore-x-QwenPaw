# Wan 2.7 账号管理指南

> 版本: v1.0.0 | 日期: 2026-04-19

---

## 一、各提供商注册

### Segmind
1. 访问 https://www.segmind.com
2. 注册账号并绑定支付方式
3. 获取 API Key

### fal.ai
1. 访问 https://fal.ai
2. 注册账号
3. 获取 API Key（Settings → API Keys）

### Together AI
1. 访问 https://www.together.ai
2. 注册账号并充值
3. 获取 API Key

### OpenRouter
1. 访问 https://openrouter.ai
2. 注册账号
3. 获取 API Key

### DashScope（阿里云）
1. 访问 https://dashscope.aliyun.com
2. 开通 DashScope 服务
3. 获取 API Key

---

## 二、计费对比

| 提供商 | 计费方式 | t2v 价格 | i2v 价格 | 特点 |
|--------|---------|---------|---------|------|
| Segmind | 按次 | $0.625-$0.938 | $0.625-$0.938 | 同步返回，响应快 |
| fal.ai | 按次/按秒 | 约 $0.03/秒 | 约 $0.03/秒 | 异步稳定，质量高 |
| Together AI | 按 token | 约 $0.015/秒 | 约 $0.015/秒 | API 标准，文档完善 |
| OpenRouter | 按 token | 浮动 | 浮动 | 多模型路由 |
| DashScope | 按次 | 国内定价 | 国内定价 | 中文优化，国内部署 |

---

## 三、额度监控

account-manager 自动监控：
- 每个提供商的剩余额度
- 每次生成后的额度扣减
- 额度低于阈值时发送预警

---

## 四、成本优化建议

1. **预览用 Segmind**：快速、便宜，适合单镜头预览
2. **最终用 fal.ai**：质量高，适合最终交付
3. **国内用 DashScope**：网络稳定，中文优化
4. **备用 Together/OpenRouter**：主提供商故障时切换
