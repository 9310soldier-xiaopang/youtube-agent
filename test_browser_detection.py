#!/usr/bin/env python3
"""
浏览器自动化检测对比测试
对比不同方式打开的浏览器在YouTube上的表现
"""

import asyncio
from playwright.async_api import async_playwright

async def test_youtube_detection():
    """测试YouTube对自动化浏览器的检测"""
    
    print("\n" + "="*80)
    print("🧪 YouTube自动化检测测试")
    print("="*80)
    
    print("\n📌 测试目的：")
    print("  1. 检查navigator.webdriver的值")
    print("  2. 检查YouTube页面是否正常显示")
    print("  3. 检查是否能看到'登录'按钮")
    print("  4. 检查开发者工具Console的警告")
    
    async with async_playwright() as p:
        print("\n" + "="*80)
        print("方法1: Playwright Persistent Context (当前使用的方法)")
        print("="*80)
        
        browser = await p.chromium.launch_persistent_context(
            user_data_dir="./chrome_user_data_test",
            headless=False,
            args=[
                '--disable-blink-features=AutomationControlled',
            ],
        )
        
        page = browser.pages[0] if browser.pages else await browser.new_page()
        
        print("\n1️⃣  访问YouTube...")
        await page.goto('https://www.youtube.com', wait_until='domcontentloaded')
        await asyncio.sleep(3)
        
        print("\n2️⃣  检查浏览器自动化标记...")
        webdriver_value = await page.evaluate('navigator.webdriver')
        print(f"   navigator.webdriver = {webdriver_value}")
        
        if webdriver_value:
            print("   ⚠️  检测到自动化标记（但这不一定阻止登录）")
        else:
            print("   ✅ 未检测到自动化标记")
        
        print("\n3️⃣  检查页面标题...")
        title = await page.title()
        print(f"   页面标题: {title}")
        
        print("\n4️⃣  检查登录按钮...")
        try:
            # 查找登录按钮
            login_selectors = [
                'a[aria-label*="登录"]',
                'a[href*="accounts.google.com"]',
                'button:has-text("登录")',
                'a:has-text("登录")'
            ]
            
            login_button = None
            for selector in login_selectors:
                try:
                    login_button = await page.wait_for_selector(selector, timeout=3000)
                    if login_button:
                        break
                except:
                    continue
            
            if login_button:
                is_visible = await login_button.is_visible()
                print(f"   ✅ 找到登录按钮，可见性: {is_visible}")
                
                # 获取登录按钮的文本
                try:
                    button_text = await login_button.text_content()
                    print(f"   按钮文本: {button_text}")
                except:
                    pass
                
                # 获取href（如果是链接）
                try:
                    href = await login_button.get_attribute('href')
                    if href:
                        print(f"   登录链接: {href[:50]}...")
                except:
                    pass
                
            else:
                print("   ⚠️  未找到登录按钮（可能已登录或页面异常）")
                
                # 检查是否已登录
                avatar = await page.query_selector('button#avatar-btn, img#avatar')
                if avatar:
                    print("   ✅ 检测到用户头像，可能已登录")
        
        except Exception as e:
            print(f"   ❌ 检查登录按钮失败: {e}")
        
        print("\n5️⃣  检查页面是否显示异常信息...")
        try:
            # 检查页面上是否有"Self-XSS"或其他警告文字
            page_text = await page.evaluate('document.body.innerText')
            
            warning_keywords = ['Self-XSS', 'XSS', '自动化', '安全警告', 'Security Warning']
            found_warnings = [kw for kw in warning_keywords if kw.lower() in page_text.lower()]
            
            if found_warnings:
                print(f"   ⚠️  页面内容中发现警告关键词: {found_warnings}")
                # 只显示警告相关的部分
                for kw in found_warnings:
                    idx = page_text.lower().find(kw.lower())
                    if idx != -1:
                        context = page_text[max(0, idx-50):min(len(page_text), idx+100)]
                        print(f"   上下文: ...{context}...")
            else:
                print("   ✅ 页面内容正常，未发现警告文字")
        
        except Exception as e:
            print(f"   ⚠️  检查页面内容失败: {e}")
        
        print("\n6️⃣  检查开发者工具Console消息...")
        console_messages = []
        
        def handle_console(msg):
            console_messages.append({
                'type': msg.type,
                'text': msg.text
            })
        
        page.on('console', handle_console)
        
        # 刷新页面以捕获Console消息
        await page.reload(wait_until='domcontentloaded')
        await asyncio.sleep(2)
        
        if console_messages:
            print(f"   📝 捕获到 {len(console_messages)} 条Console消息")
            
            # 显示错误和警告
            errors = [m for m in console_messages if m['type'] in ['error', 'warning']]
            if errors:
                print(f"   ⚠️  其中错误/警告: {len(errors)} 条")
                for msg in errors[:3]:  # 只显示前3条
                    print(f"      [{msg['type']}] {msg['text'][:100]}...")
            else:
                print("   ✅ 无错误或警告消息")
        else:
            print("   ℹ️  未捕获到Console消息")
        
        print("\n" + "="*80)
        print("📊 测试总结")
        print("="*80)
        
        print("\n✅ 关键发现：")
        print(f"  1. navigator.webdriver = {webdriver_value}")
        print(f"  2. 页面标题: {title}")
        print(f"  3. 登录按钮: {'可见' if login_button else '未找到'}")
        
        print("\n💡 结论：")
        if webdriver_value:
            print("  ⚠️  虽然有自动化标记(navigator.webdriver=true)")
            if login_button:
                print("  ✅ 但YouTube页面功能正常，可以看到登录按钮")
                print("  ✅ 这说明YouTube的页面级检测没有阻止基本功能")
            else:
                print("  ⚠️  未找到登录按钮，可能页面功能受限")
        else:
            print("  ✅ 无自动化标记，浏览器表现完全正常")
        
        print("\n📸 你可以在浏览器中：")
        print("  1. 查看顶部是否有'Chrome正在被自动化软件控制'黄条")
        print("  2. 按F12打开开发者工具，查看Console标签")
        print("  3. 尝试点击登录按钮，看是否能正常进入登录页面")
        
        print("\n⏸️  按Enter关闭浏览器...")
        input()
        
        await browser.close()


if __name__ == "__main__":
    asyncio.run(test_youtube_detection())

