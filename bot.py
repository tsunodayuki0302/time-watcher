"""
Discord 勉強時間計測Bot
ボイスチャンネル「勉強」での滞在時間を記録し、統計を表示
"""

import discord
from discord.ext import commands
from discord import app_commands
import os
from datetime import datetime
import pytz
from dotenv import load_dotenv

import database as db

# 環境変数を読み込み
load_dotenv()

# 設定
TOKEN = os.getenv("DISCORD_TOKEN")
STUDY_VOICE_CHANNEL_NAME = os.getenv("STUDY_CHANNEL_NAME", "勉強")
RECORD_TEXT_CHANNEL_NAME = os.getenv("RECORD_CHANNEL_NAME", "勉強記録")
TIMEZONE = pytz.timezone("Asia/Tokyo")

# Bot設定
intents = discord.Intents.default()
intents.voice_states = True
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix="!", intents=intents)


def get_time_based_greeting(is_enter: bool = True) -> str:
    """
    時間帯に応じた挨拶を返す
    is_enter: True=入室時, False=退室時
    """
    now = datetime.now(TIMEZONE)
    hour = now.hour
    
    if is_enter:
        # 入室時の挨拶
        if 5 <= hour < 9:
            return "おはようございます！早朝から勉強、えらい！💪"
        elif 9 <= hour < 12:
            return "おはようございます！午前中の勉強、がんばってらっしゃい！📚"
        elif 12 <= hour < 14:
            return "こんにちは！お昼の勉強タイムですね！🍱"
        elif 14 <= hour < 17:
            return "こんにちは！午後もがんばっていきましょう！☀️"
        elif 17 <= hour < 21:
            return "こんばんは！夕方からの勉強、応援してます！🌆"
        elif 21 <= hour < 24:
            return "こんばんは！夜の勉強、無理しないでね！🌙"
        else:  # 0 <= hour < 5
            return "深夜の勉強...！睡眠も大事にしてね！🦉"
    else:
        # 退室時の挨拶
        if 5 <= hour < 9:
            return "早朝からおつかれさま！今日も良い一日を！🌅"
        elif 9 <= hour < 12:
            return "午前の部、おつかれさまでした！✨"
        elif 12 <= hour < 14:
            return "おつかれさま！しっかり休憩してね！🍵"
        elif 14 <= hour < 17:
            return "おつかれさまでした！いい調子ですね！👍"
        elif 17 <= hour < 21:
            return "おつかれさま！夕食もしっかりとってね！🍚"
        elif 21 <= hour < 24:
            return "おつかれさまでした！ゆっくり休んでね！😴"
        else:  # 0 <= hour < 5
            return "深夜までおつかれさま...早く寝てね！🛏️"


def get_study_duration_comment(seconds: int) -> str:
    """勉強時間に応じたコメントを返す"""
    hours = seconds / 3600
    
    if hours < 0.5:
        return "少しでも勉強したあなたはえらい！"
    elif hours < 1:
        return "いい感じの集中時間ですね！"
    elif hours < 2:
        return "素晴らしい集中力です！"
    elif hours < 3:
        return "すごい！めちゃくちゃがんばりましたね！"
    elif hours < 5:
        return "驚異的な集中力！尊敬します！🏆"
    else:
        return "伝説級の勉強時間！！休憩も忘れずに！🎖️"


async def get_record_channel(guild: discord.Guild) -> discord.TextChannel:
    """勉強記録チャンネルを取得"""
    for channel in guild.text_channels:
        if channel.name == RECORD_TEXT_CHANNEL_NAME:
            return channel
    return None


@bot.event
async def on_ready():
    """Bot起動時の処理"""
    print(f"✅ {bot.user} としてログインしました")
    print(f"📚 監視対象ボイスチャンネル: {STUDY_VOICE_CHANNEL_NAME}")
    print(f"📝 記録用テキストチャンネル: {RECORD_TEXT_CHANNEL_NAME}")
    
    # データベース初期化
    db.init_database()
    
    # スラッシュコマンドを同期
    try:
        synced = await bot.tree.sync()
        print(f"✅ {len(synced)}個のスラッシュコマンドを同期しました")
    except Exception as e:
        print(f"❌ コマンド同期エラー: {e}")


@bot.event
async def on_voice_state_update(
    member: discord.Member,
    before: discord.VoiceState,
    after: discord.VoiceState
):
    """ボイスチャンネルの状態変化を監視"""
    
    # Bot自身は無視
    if member.bot:
        return
    
    # 勉強チャンネルへの入室
    if after.channel and after.channel.name == STUDY_VOICE_CHANNEL_NAME:
        # 以前いたチャンネルが勉強チャンネルでない場合（新規入室）
        if not before.channel or before.channel.name != STUDY_VOICE_CHANNEL_NAME:
            await handle_study_start(member)
    
    # 勉強チャンネルからの退室
    if before.channel and before.channel.name == STUDY_VOICE_CHANNEL_NAME:
        # 移動先が勉強チャンネルでない場合（退室）
        if not after.channel or after.channel.name != STUDY_VOICE_CHANNEL_NAME:
            await handle_study_end(member)


async def handle_study_start(member: discord.Member):
    """勉強開始時の処理"""
    # セッション開始
    db.start_session(member.id, member.display_name)
    
    # 時間帯に応じた挨拶
    greeting = get_time_based_greeting(is_enter=True)
    
    # 記録チャンネルに送信
    record_channel = await get_record_channel(member.guild)
    if record_channel:
        now = datetime.now(TIMEZONE)
        embed = discord.Embed(
            title="📚 勉強開始！",
            description=f"**{member.display_name}** さん、いらっしゃい！\n\n{greeting}",
            color=discord.Color.green(),
            timestamp=now
        )
        embed.set_thumbnail(url=member.display_avatar.url)
        embed.set_footer(text=f"開始時刻: {now.strftime('%H:%M')}")
        
        await record_channel.send(embed=embed)


async def handle_study_end(member: discord.Member):
    """勉強終了時の処理"""
    # セッション終了
    result = db.end_session(member.id)
    
    if not result:
        return
    
    start_time, end_time, duration_seconds = result
    
    # 統計情報を取得
    monthly_total = db.get_monthly_study_time(member.id)
    all_time_total = db.get_total_study_time(member.id)
    
    # 時間帯に応じた挨拶
    greeting = get_time_based_greeting(is_enter=False)
    duration_comment = get_study_duration_comment(duration_seconds)
    
    # 記録チャンネルに送信
    record_channel = await get_record_channel(member.guild)
    if record_channel:
        now = datetime.now(TIMEZONE)
        
        embed = discord.Embed(
            title="✅ 勉強おつかれさま！",
            description=f"**{member.display_name}** さん、勉強時間 **{db.format_duration(duration_seconds)}** です。\n\n{greeting}\n{duration_comment}",
            color=discord.Color.blue(),
            timestamp=now
        )
        embed.set_thumbnail(url=member.display_avatar.url)
        embed.add_field(
            name="📅 今月の勉強時間",
            value=db.format_duration(monthly_total),
            inline=True
        )
        embed.add_field(
            name="📊 累計勉強時間",
            value=db.format_duration(all_time_total),
            inline=True
        )
        embed.set_footer(text=f"終了時刻: {now.strftime('%H:%M')}")
        
        await record_channel.send(embed=embed)


# ========== スラッシュコマンド ==========

@bot.tree.command(name="mystats", description="自分の勉強時間統計を表示")
async def my_stats(interaction: discord.Interaction):
    """自分の勉強統計を表示"""
    user_id = interaction.user.id
    
    monthly_total = db.get_monthly_study_time(user_id)
    all_time_total = db.get_total_study_time(user_id)
    is_studying = db.is_in_session(user_id)
    
    now = datetime.now(TIMEZONE)
    
    embed = discord.Embed(
        title=f"📊 {interaction.user.display_name} さんの勉強統計",
        color=discord.Color.gold(),
        timestamp=now
    )
    embed.set_thumbnail(url=interaction.user.display_avatar.url)
    embed.add_field(
        name="📅 今月の勉強時間",
        value=db.format_duration(monthly_total),
        inline=True
    )
    embed.add_field(
        name="📊 累計勉強時間",
        value=db.format_duration(all_time_total),
        inline=True
    )
    embed.add_field(
        name="📚 現在の状態",
        value="勉強中！" if is_studying else "休憩中",
        inline=True
    )
    
    await interaction.response.send_message(embed=embed)


@bot.tree.command(name="ranking", description="勉強時間ランキングを表示")
@app_commands.describe(period="期間を選択")
@app_commands.choices(period=[
    app_commands.Choice(name="今月", value="monthly"),
    app_commands.Choice(name="総合", value="total")
])
async def ranking(interaction: discord.Interaction, period: str = "monthly"):
    """勉強時間ランキングを表示"""
    now = datetime.now(TIMEZONE)
    
    if period == "monthly":
        rankings = db.get_ranking(limit=10, year=now.year, month=now.month)
        title = f"📊 {now.year}年{now.month}月 勉強時間ランキング"
    else:
        rankings = db.get_ranking(limit=10)
        title = "📊 総合勉強時間ランキング"
    
    if not rankings:
        embed = discord.Embed(
            title=title,
            description="まだ記録がありません。勉強チャンネルで勉強しよう！",
            color=discord.Color.grey()
        )
    else:
        description = ""
        medals = ["🥇", "🥈", "🥉"]
        
        for i, record in enumerate(rankings):
            if i < 3:
                prefix = medals[i]
            else:
                prefix = f"**{i + 1}.**"
            
            description += f"{prefix} {record['username']} - {db.format_duration(record['total'])}\n"
        
        embed = discord.Embed(
            title=title,
            description=description,
            color=discord.Color.gold(),
            timestamp=now
        )
    
    await interaction.response.send_message(embed=embed)


@bot.tree.command(name="help_study", description="Botの使い方を表示")
async def help_study(interaction: discord.Interaction):
    """ヘルプを表示"""
    embed = discord.Embed(
        title="📚 勉強時間記録Bot ヘルプ",
        description="このBotは「勉強」ボイスチャンネルでの滞在時間を自動で記録します。",
        color=discord.Color.blue()
    )
    
    embed.add_field(
        name="🎯 基本的な使い方",
        value=(
            "1. 「勉強」ボイスチャンネルに入室\n"
            "2. 勉強する\n"
            "3. 退室すると自動で時間が記録されます"
        ),
        inline=False
    )
    
    embed.add_field(
        name="📝 コマンド一覧",
        value=(
            "`/mystats` - 自分の勉強統計を表示\n"
            "`/ranking` - 勉強時間ランキングを表示\n"
            "`/help_study` - このヘルプを表示"
        ),
        inline=False
    )
    
    await interaction.response.send_message(embed=embed)


# ========== Bot起動 ==========

if __name__ == "__main__":
    if not TOKEN:
        print("❌ エラー: DISCORD_TOKEN が設定されていません")
        print("   .envファイルにDISCORD_TOKENを設定してください")
        exit(1)
    
    bot.run(TOKEN)
