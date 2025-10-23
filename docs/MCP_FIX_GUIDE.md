# MCP方案修复指南

## 🔍 问题根源

MCP打开的浏览器被YouTube检测为自动化，原因：
- `navigator.webdriver = true`
- 缺少 `--disable-blink-features=AutomationControlled` 参数

## ✅ 解决方案

### 方案1：修改MCP Server启动参数（如果可配置）

在MCP配置中添加Chrome启动参数：

```json
{
  "chrome-devtools": {
    "command": "npx",
    "args": [
      "-y",
      "chrome-devtools-mcp@latest",
      "--chrome-flags=--disable-blink-features=AutomationControlled"
    ]
  }
}
```

### 方案2：在MCP客户端注入JavaScript

连接到MCP后，立即执行：

```javascript
// 尝试隐藏自动化特征
Object.defineProperty(navigator, 'webdriver', {
  get: () => false
});
```

**问题**：这个方法可能不work，因为页面加载时已经检测过了

### 方案3：使用Playwright直接调用（推荐）

不通过MCP，直接使用Playwright Python库：

```python
from playwright.async_api import async_playwright

browser = await p.chromium.launch_persistent_context(
    user_data_dir="./chrome_user_data",
    headless=False,
    args=[
        '--disable-blink-features=AutomationControlled',  # 关键！
    ],
)
```

## 🎯 为什么推荐方案3？

| 特性 | MCP方案 | Playwright直接调用 |
|------|---------|------------------|
| 配置复杂度 | 高 | 低 |
| 参数控制 | 受限 | 完全控制 |
| navigator.webdriver | 难以隐藏 | ✅ 可以隐藏 |
| 持久化支持 | 需配置 | ✅ 原生支持 |
| 调试难度 | 高 | 低 |

## 📝 最终建议

**放弃MCP方案，使用Playwright直接调用**

原因：
1. ✅ 代码更简单
2. ✅ 完全控制启动参数
3. ✅ 可以隐藏自动化标记
4. ✅ 持久化支持更好
5. ✅ 不依赖外部MCP Server

---

**结论**：MCP不是必需的，Playwright Python库已经足够强大！

