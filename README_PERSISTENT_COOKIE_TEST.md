# 持久化Cookie测试指南

## 🎯 测试目标

验证：
1. ✅ 用户只需登录**一次**YouTube
2. ✅ 后续运行**永久有效**，无需再登录
3. ✅ Playwright持久化上下文功能正常工作

## 🚀 测试步骤

### 步骤1：打开终端

**重要**：必须在**交互式终端**中运行，不能在非交互环境中运行。

```bash
# macOS/Linux
打开"终端"应用

# Windows
打开PowerShell或CMD
```

### 步骤2：激活Python虚拟环境

```bash
cd /Users/weixiaofeng/Desktop/youtube-agent
source venv/bin/activate
```

### 步骤3：首次运行（需要登录）

```bash
python test_persistent_cookies.py
```

**预期行为**：

1. 看到提示：
   ```
   🔥 首次运行:
     - 将打开浏览器
     - 需要您登录YouTube
     - 登录后cookies将永久保存
   ```

2. 浏览器自动打开，显示YouTube首页

3. **您的操作**：
   - 点击右上角的「登录」按钮
   - 使用Google账号登录YouTube
   - 登录成功后，**回到终端**

4. 终端显示：
   ```
   ✅ 已登录完成？按Enter继续...
   ```

5. **按Enter键**

6. 程序提取cookies并保存

7. 看到成功提示：
   ```
   ✅ 成功!
     Cookies文件: ./downloads/youtube_cookies.txt
     文件大小: XXX 字节
     Cookie数量: XX
   
   💡 提示:
     ✅ 首次登录完成
     ✅ 以后运行此脚本将不需要再登录
     ✅ 浏览器会话已永久保存
   ```

### 步骤4：第二次运行（验证持久化）

**立即再运行一次**：

```bash
python test_persistent_cookies.py
```

**预期行为**：

1. 看到提示：
   ```
   ✅ 非首次运行:
     - 将使用已保存的登录状态
     - 不需要重新登录
   ```

2. 浏览器打开并自动加载YouTube

3. **关键验证**：浏览器应该**自动显示已登录状态**（右上角有您的头像）

4. 终端立即显示（无需手动输入）：
   ```
   ✅ 已登录，直接使用
   ```

5. 程序快速完成：
   ```
   ✅ 成功!
   
   💡 提示:
     ✅ 使用了之前保存的登录状态
     ✅ 无需重新登录
   ```

### 步骤5：验证文件

```bash
# 检查用户数据目录
ls -la chrome_user_data/

# 应该看到Chrome的数据文件：
# drwxr-xr-x  Default/
# -rw-r--r--  SingletonLock
# 等

# 检查cookies文件
cat downloads/youtube_cookies.txt

# 应该看到YouTube的cookies：
# .youtube.com    TRUE    /    TRUE    1766000000    VISITOR_INFO1_LIVE    xxx
# .youtube.com    TRUE    /    TRUE    1766000000    YSC    xxx
```

## ✅ 成功标准

### 第一次运行
- ✅ 浏览器打开
- ✅ 能够登录YouTube
- ✅ cookies文件生成
- ✅ `chrome_user_data/`目录创建

### 第二次运行
- ✅ 浏览器打开时**已经是登录状态**
- ✅ **不需要**再次手动登录
- ✅ 程序自动识别登录状态
- ✅ 快速完成（~5秒）

## ❌ 常见问题

### 问题1：EOF when reading a line

**原因**：在非交互式环境中运行（如Cursor的终端）

**解决方案**：
```bash
# 打开系统的终端应用
# macOS: 打开"终端"
# Windows: 打开PowerShell

# 在系统终端中运行
cd /Users/weixiaofeng/Desktop/youtube-agent
source venv/bin/activate
python test_persistent_cookies.py
```

### 问题2：浏览器无法启动

**解决方案**：
```bash
# 安装playwright浏览器
python -m playwright install chromium
```

### 问题3：第二次运行还要求登录

**可能原因**：
1. 用户数据目录被删除
2. cookies文件损坏

**解决方案**：
```bash
# 检查文件是否存在
ls -la chrome_user_data/
ls -la downloads/youtube_cookies.txt

# 如果不存在，重新运行第一次
python test_persistent_cookies.py
```

### 问题4：Cookies过期

**说明**：YouTube的session cookie可能在几个月后过期

**解决方案**：
```bash
# 删除旧的cookies和用户数据
rm -rf chrome_user_data/
rm downloads/youtube_cookies.txt

# 重新运行
python test_persistent_cookies.py
```

## 📊 测试结果记录

请记录您的测试结果：

| 测试项 | 结果 | 备注 |
|--------|------|------|
| 第一次运行：打开浏览器 | ⬜ Pass / ⬜ Fail | |
| 第一次运行：能够登录 | ⬜ Pass / ⬜ Fail | |
| 第一次运行：cookies保存 | ⬜ Pass / ⬜ Fail | |
| 第二次运行：自动登录 | ⬜ Pass / ⬜ Fail | |
| 第二次运行：无需手动输入 | ⬜ Pass / ⬜ Fail | |
| `chrome_user_data/`目录存在 | ⬜ Pass / ⬜ Fail | |
| cookies文件有效 | ⬜ Pass / ⬜ Fail | |

## 🎥 视频演示（建议）

如果可能，建议录制屏幕视频展示：
1. 第一次运行：登录过程
2. 第二次运行：自动使用登录状态

这样可以更直观地验证功能。

## 📝 反馈

测试完成后，请反馈：
1. 所有测试项是否通过？
2. 遇到哪些问题？
3. 用户体验如何？
4. 是否满足"只登录一次"的需求？

---

**重要提醒**：
- ✅ 必须在**交互式终端**中运行
- ✅ 第二次运行应该**不需要再登录**
- ✅ 如果第二次还要登录，说明持久化功能有问题

**测试完成标志**：
当第二次运行时，浏览器打开后**自动显示已登录状态**，无需任何手动操作。

