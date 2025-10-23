# 🍪 正在刷新 YouTube Cookies

## ✅ 当前状态

**浏览器已启动！** 请按照以下步骤操作：

---

## 📋 操作步骤（2-3分钟）

### 步骤 1：检查浏览器窗口
- ✅ 应该已经自动打开了一个 Chrome 浏览器窗口
- ✅ 浏览器已访问 YouTube 主页
- ⚠️ 如果没有打开，检查终端是否有错误信息

### 步骤 2：登录 YouTube（重要！）

**如果右上角显示「登录」按钮：**
1. 点击右上角的「登录」按钮
2. 输入你的 Google 账号和密码
3. 完成任何必要的验证（如两步验证）
4. **确认右上角显示你的头像**（这是关键！）

**如果已经显示头像：**
- ✅ 说明已登录，无需操作
- 继续等待即可

### 步骤 3：等待自动提取（120秒）
- ⏳ 程序会自动倒计时 120 秒
- 🔄 期间会自动提取所有 cookies
- ⚠️ **不要关闭浏览器**
- ⚠️ **不要关闭终端**

### 步骤 4：验证结果
程序会自动：
- ✅ 保存 cookies 到 `downloads/youtube_cookies.txt`
- ✅ 验证关键认证 cookies
- ✅ 显示结果报告

---

## 🔑 关键认证 Cookies（必须有）

程序会检查以下关键 cookies：
- `HSID` - 会话 ID
- `SSID` - 安全会话 ID  
- `APISID` - API 会话 ID
- `SAPISID` - 安全 API 会话 ID
- `SID` - 会话标识符

**至少需要 3 个以上才能正常下载！**

---

## ⚠️ 常见问题

### Q1: 浏览器没有打开？
**检查终端输出**，可能有错误信息。

### Q2: 提示「需要验证」？
- 完成 Google 的验证流程
- 如果是「确认不是机器人」，点击勾选框
- 如果是两步验证，输入验证码

### Q3: 倒计时结束了但我还没登录完？
**不要关闭浏览器**，重新运行脚本：
```bash
cd /Users/weixiaofeng/Desktop/youtube-agent
source venv/bin/activate
python refresh_cookies.py
```

### Q4: 提示「关键 cookies 不完整」？
说明登录未完成或失败，需要：
1. 确认右上角显示你的头像
2. 刷新页面（F5）
3. 重新运行脚本

---

## 📊 成功标志

**当你看到以下信息时，表示成功：**

```
✅ 成功保存 [数量] 个 cookies 到: ./downloads/youtube_cookies.txt

🔑 关键认证 cookies:
   ✅ HSID
   ✅ SSID
   ✅ APISID
   ✅ SAPISID
   ✅ SID

🎉 Cookies 刷新成功！可以开始下载了

✅ 下一步：运行测试
   python test_workflow_real.py
```

---

## 🚀 下一步（成功后执行）

**验证 cookies 有效性：**
```bash
cd /Users/weixiaofeng/Desktop/youtube-agent
source venv/bin/activate

# 测试单个视频下载
yt-dlp --cookies downloads/youtube_cookies.txt \
       --skip-download \
       "https://www.youtube.com/watch?v=cZsHLYAx8Zc"
```

**如果测试成功，运行完整流程：**
```bash
python test_workflow_real.py
```

---

## 💡 提示

1. **首次登录后，cookies 可以持续使用很久**（数月）
2. **不需要每次下载都重新登录**
3. **如果以后出现 bot 检测，再运行此脚本即可**
4. **建议使用专门的 YouTube 账号进行测试**

---

**当前状态：⏳ 等待用户在浏览器中登录...**

