import os
import json
import re
import aiohttp
from discohook import CommandContext, bot, option
from dotenv import load_dotenv

load_dotenv()

API_BASE = "https://rbuz.tw/api"
BANNED_FILE = "banned.json"

def load_banned() -> set[int]:
    if os.path.exists(BANNED_FILE):
        try:
            with open(BANNED_FILE, "r", encoding="utf-8") as f:
                return set(json.load(f))
        except Exception:
            pass
    return set()

def save_banned(banned: set[int]):
    with open(BANNED_FILE, "w", encoding="utf-8") as f:
        json.dump(list(banned), f)

banned_users: set[int] = load_banned()

def is_admin(ctx: CommandContext) -> bool:
    member = ctx.author
    if member.guild_permissions.administrator:
        return True
    roles = [role.name for role in member.roles]
    return "管理者" in roles

@bot.command(name="ping", description="測試機器人")
async def slash_ping(ctx: CommandContext):
    await ctx.respond(f"🏓 Pong！{round(ctx.bot.latency * 1000)}ms")

@bot.command(name="查詢餘額", description="查詢你的積分")
async def check_balance(ctx: CommandContext):
    username = str(ctx.author)
    await ctx.respond("🔍 查詢中...", ephemeral=True)
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(f"{API_BASE}/money") as resp:
                if resp.status != 200:
                    await ctx.edit_original_response(content=f"⚠️ API錯誤 {resp.status}")
                    return
                data = await resp.json(content_type=None)
    except Exception as e:
        await ctx.edit_original_response(content=f"⚠️ 錯誤：{e}")
        return
    if not data.get("success"):
        await ctx.edit_original_response(content="**請先註冊帳號**")
        return
    user_list = data.get("data", [])
    record = next((item for item in user_list if item.get("dc_name") == username), None)
    money = record.get("money", "0") if record else "0"
    await ctx.edit_original_response(content=f"💰 **{username}** 積分：**{money}**")

@bot.command(name="admin", description="管理員指令")
async def admin_group(ctx: CommandContext):
    await ctx.respond("請使用 `/admin` 子指令", ephemeral=True)

@admin_group.child(name="ping", description="測試延遲")
async def admin_ping(ctx: CommandContext):
    if not is_admin(ctx):
        await ctx.respond("❌ 無權限", ephemeral=True)
        return
    await ctx.respond(f"🏓 {round(ctx.bot.latency * 1000)}ms")

@admin_group.child(name="公告", description="發送公告")
@option("content", str, description="公告內容", required=True)
async def admin_announce(ctx: CommandContext, content: str):
    if not is_admin(ctx):
        await ctx.respond("❌ 無權限", ephemeral=True)
        return
    embed = {
        "title": "📢 公告",
        "description": content,
        "color": 0xFFD700,
        "footer": {"text": f"由 {ctx.author.display_name} 發布"}
    }
    await ctx.respond(embeds=[embed])

@admin_group.child(name="ban", description="封鎖用戶")
@option("用戶", str, description="用戶ID或@提及", required=True)
async def admin_ban(ctx: CommandContext, 用戶: str):
    if not is_admin(ctx):
        await ctx.respond("❌ 無權限", ephemeral=True)
        return
    match = re.search(r'(\d+)', 用戶)
    if not match:
        await ctx.respond("❌ 請提供用戶ID", ephemeral=True)
        return
    user_id = int(match.group(1))
    banned_users.add(user_id)
    save_banned(banned_users)
    await ctx.respond(f"🔨 已封鎖 <@{user_id}>")

@admin_group.child(name="unban", description="解除封鎖")
@option("用戶", str, description="用戶ID", required=True)
async def admin_unban(ctx: CommandContext, 用戶: str):
    if not is_admin(ctx):
        await ctx.respond("❌ 無權限", ephemeral=True)
        return
    match = re.search(r'(\d+)', 用戶)
    if not match:
        await ctx.respond("❌ 請提供用戶ID", ephemeral=True)
        return
    user_id = int(match.group(1))
    if user_id in banned_users:
        banned_users.discard(user_id)
        save_banned(banned_users)
        await ctx.respond(f"✅ 已解除 <@{user_id}>")
    else:
        await ctx.respond(f"ℹ️ 不在封鎖名單中")

@admin_group.child(name="說明", description="顯示指令列表")
async def admin_help(ctx: CommandContext):
    if not is_admin(ctx):
        await ctx.respond("❌ 無權限", ephemeral=True)
        return
    help_text = """**/admin 指令列表**
- `/admin ping` - 測試延遲
- `/admin 公告 內容:` - 發送公告
- `/admin ban 用戶:` - 封鎖用戶
- `/admin unban 用戶:` - 解除封鎖
- `/admin 說明` - 顯示此列表"""
    await ctx.respond(help_text)

def handler(request, response):
    return bot.handler(request, response)