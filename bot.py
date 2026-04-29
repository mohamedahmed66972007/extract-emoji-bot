import discord
from discord.ext import commands
from discord import app_commands
import aiohttp
import asyncio
import io
import os
import zipfile
from PIL import Image, ImageFilter
import numpy as np

# ==========================================
#   🤖 EMOJI EXTRACTOR BOT
#   بوت استخراج الإيموجي من الصور
# ==========================================

TOKEN = os.getenv("DISCORD_TOKEN", "MTQ5ODg2MDYzNTM5MDM0NTI5Ng.G5wW20.3qrY-zSvGbl9KACKJLspXju6NyP-PWUuXYTZVI")

intents = discord.Intents.default()
intents.message_content = True
intents.guilds = True

bot = commands.Bot(command_prefix="!", intents=intents, help_command=None)

# ─── ألوان الـ embed ───
COLOR_MAIN    = 0xFFD700   # ذهبي
COLOR_SUCCESS = 0x00FF88   # أخضر
COLOR_ERROR   = 0xFF4444   # أحمر


# ════════════════════════════════════════
#   دالة قص الإيموجيات
# ════════════════════════════════════════
def extract_emojis(image_bytes: bytes) -> list[bytes]:
    img = Image.open(io.BytesIO(image_bytes)).convert("RGBA")
    arr = np.array(img)

    corners = [
        arr[0, 0], arr[0, -1],
        arr[-1, 0], arr[-1, -1]
    ]
    bg_color = np.median(corners, axis=0).astype(int)

    diff = np.abs(arr[:, :, :3].astype(int) - bg_color[:3])
    mask = np.any(diff > 30, axis=2)

    from scipy import ndimage

    dilated = ndimage.binary_dilation(mask, iterations=8)
    labeled, num_features = ndimage.label(dilated)

    emojis = []
    for i in range(1, num_features + 1):
        region = labeled == i
        rows = np.any(region, axis=1)
        cols = np.any(region, axis=0)

        if not rows.any():
            continue

        r_min, r_max = np.where(rows)[0][[0, -1]]
        c_min, c_max = np.where(cols)[0][[0, -1]]

        h = r_max - r_min
        w = c_max - c_min
        if h < 20 or w < 20:
            continue

        pad = 5
        r_min = max(0, r_min - pad)
        r_max = min(arr.shape[0], r_max + pad)
        c_min = max(0, c_min - pad)
        c_max = min(arr.shape[1], c_max + pad)

        cropped = img.crop((c_min, r_min, c_max, r_max))

        cropped_arr = np.array(cropped)
        diff2 = np.abs(cropped_arr[:, :, :3].astype(int) - bg_color[:3])
        fg_mask = np.any(diff2 > 25, axis=2)

        result = cropped.copy()
        result_arr = np.array(result)
        result_arr[:, :, 3] = np.where(fg_mask, 255, 0)

        result_img = Image.fromarray(result_arr, "RGBA")
        alpha = result_img.split()[3]
        alpha_smooth = alpha.filter(ImageFilter.GaussianBlur(1))
        result_img.putalpha(alpha_smooth)

        result_img = result_img.resize((128, 128), Image.LANCZOS)

        buf = io.BytesIO()
        result_img.save(buf, format="PNG")
        buf.seek(0)
        emojis.append(buf.read())

    return emojis


# ════════════════════════════════════════
#   إنشاء صورة Preview
# ════════════════════════════════════════
def make_preview(emojis: list[bytes], cols: int = 5) -> bytes:
    size = 80
    rows = (len(emojis) + cols - 1) // cols
    pad  = 10

    canvas_w = cols * (size + pad) + pad
    canvas_h = rows * (size + pad) + pad

    canvas = Image.new("RGBA", (canvas_w, canvas_h), (30, 30, 30, 255))

    for idx, emoji_bytes in enumerate(emojis):
        emoji_img = Image.open(io.BytesIO(emoji_bytes)).resize((size, size), Image.LANCZOS)
        row = idx // cols
        col = idx % cols
        x = pad + col * (size + pad)
        y = pad + row * (size + pad)
        canvas.paste(emoji_img, (x, y), emoji_img)

    buf = io.BytesIO()
    canvas.save(buf, format="PNG")
    buf.seek(0)
    return buf.read()


# ════════════════════════════════════════
#   VIEW – أزرار التفاعل
# ════════════════════════════════════════
class EmojiView(discord.ui.View):
    def __init__(self, emojis: list[bytes], guild: discord.Guild):
        super().__init__(timeout=120)
        self.emojis  = emojis
        self.guild   = guild

    @discord.ui.button(
        label="➕ أضف الإيموجيات للسيرفر",
        style=discord.ButtonStyle.success,
        emoji="🎉"
    )
    async def add_to_server(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)

        if not interaction.user.guild_permissions.manage_emojis:
            return await interaction.followup.send(
                "❌ ما عندك صلاحية إضافة إيموجيات للسيرفر!",
                ephemeral=True
            )

        msg = await interaction.followup.send("⏳ جاري إضافة الإيموجيات...", ephemeral=True)
        added, failed = 0, 0

        for i, emoji_bytes in enumerate(self.emojis):
            try:
                name = f"emoji_{i+1:02d}"
                await self.guild.create_custom_emoji(
                    name=name,
                    image=emoji_bytes,
                    reason=f"أضافه {interaction.user} عبر Emoji Extractor Bot"
                )
                added += 1
                await asyncio.sleep(0.5)
            except discord.HTTPException:
                failed += 1

        await msg.edit(content=(
            f"✅ **تم!**\n"
            f"• أُضيف: **{added}** إيموجي\n"
            f"• فشل: **{failed}** إيموجي\n"
            f"{'⚠️ السيرفر وصل للحد الأقصى من الإيموجيات!' if failed else ''}"
        ))
        button.disabled = True
        button.label = f"✅ أُضيف {added} إيموجي"
        await interaction.message.edit(view=self)

    @discord.ui.button(
        label="📦 حمّل ZIP",
        style=discord.ButtonStyle.primary,
        emoji="⬇️"
    )
    async def download_zip(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)

        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            for i, emoji_bytes in enumerate(self.emojis):
                zf.writestr(f"emoji_{i+1:02d}.png", emoji_bytes)
        buf.seek(0)

        await interaction.followup.send(
            content=f"📦 هذا الـ ZIP يحتوي على **{len(self.emojis)}** إيموجي جاهزة:",
            file=discord.File(buf, filename="emojis.zip"),
            ephemeral=True
        )


# ════════════════════════════════════════
#   المعالجة الرئيسية (مشتركة)
# ════════════════════════════════════════
async def process_image_url(image_url: str, guild: discord.Guild, reply_target):
    """
    تحمّل الصورة، تستخرج الإيموجيات، وترد على reply_target.
    reply_target: يدعم .send() — سواء Interaction أو Message
    """

    async def send_msg(**kwargs):
        """إرسال موحد يتعامل مع Interaction و Message."""
        if isinstance(reply_target, discord.Interaction):
            # لو مستجبناش بعد → followup، لو استجبنا → followup
            try:
                await reply_target.followup.send(**kwargs)
            except Exception:
                await reply_target.channel.send(**kwargs)
        else:
            await reply_target.reply(**kwargs)

    # ─── رسالة انتظار ───
    if isinstance(reply_target, discord.Interaction):
        wait_embed = discord.Embed(
            description="🔍 جاري تحليل الصورة وقص الإيموجيات...",
            color=COLOR_MAIN
        )
        await reply_target.response.send_message(embed=wait_embed, ephemeral=False)
    else:
        status_msg = await reply_target.reply(
            embed=discord.Embed(
                description="🔍 جاري تحليل الصورة وقص الإيموجيات...",
                color=COLOR_MAIN
            )
        )

    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(image_url) as resp:
                image_bytes = await resp.read()

        emojis = await asyncio.get_event_loop().run_in_executor(
            None, extract_emojis, image_bytes
        )

        if not emojis:
            err_embed = discord.Embed(
                title="❌ ما لقيت إيموجيات!",
                description="تأكد إن الصورة فيها إيموجيات واضحة على خلفية موحدة.",
                color=COLOR_ERROR
            )
            await send_msg(embed=err_embed)
            return

        preview_bytes = await asyncio.get_event_loop().run_in_executor(
            None, make_preview, emojis
        )

        embed = discord.Embed(
            title="🎨 اكتشاف الإيموجيات",
            description=(
                f"✅ **لقيت `{len(emojis)}` إيموجي** في صورتك!\n\n"
                f"📌 الإيموجيات كلها **شُيلت خلفيتها** وأصبحت **PNG شفاف**\n"
                f"📐 الحجم: **128×128 px** (مناسب لديسكورد)\n\n"
                f"اختر من الأزرار تحت 👇"
            ),
            color=COLOR_SUCCESS
        )
        embed.set_image(url="attachment://preview.png")

        author_name = (
            reply_target.user.display_name
            if isinstance(reply_target, discord.Interaction)
            else reply_target.author.display_name
        )
        embed.set_footer(text=f"طلب من {author_name} • Emoji Extractor Bot")

        preview_file = discord.File(io.BytesIO(preview_bytes), filename="preview.png")
        view = EmojiView(emojis, guild)

        await send_msg(embed=embed, file=preview_file, view=view)

    except Exception as e:
        err_embed = discord.Embed(
            title="❌ صار خطأ",
            description=f"```{str(e)}```",
            color=COLOR_ERROR
        )
        await send_msg(embed=err_embed)
        raise e


# ════════════════════════════════════════
#   Slash Command — /استخراج_ايموجي
# ════════════════════════════════════════
@bot.tree.command(
    name="استخراج_ايموجي",
    description="ارفع صورة وسأستخرج منها الإيموجيات تلقائياً 🎨"
)
@app_commands.describe(صورة="ارفع الصورة اللي تبي تستخرج منها الإيموجيات")
async def extract_emoji_cmd(interaction: discord.Interaction, صورة: discord.Attachment):
    # تحقق إن المرفق صورة
    if not صورة.content_type or "image" not in صورة.content_type:
        await interaction.response.send_message(
            embed=discord.Embed(
                description="❌ الملف المرفق ليس صورة! أرسل صورة PNG أو JPG.",
                color=COLOR_ERROR
            ),
            ephemeral=True
        )
        return

    await process_image_url(صورة.url, interaction.guild, interaction)


# ════════════════════════════════════════
#   البوت Events
# ════════════════════════════════════════
@bot.event
async def on_ready():
    # مزامنة الـ Slash Commands مع ديسكورد
    await bot.tree.sync()
    print(f"✅ البوت شغّال: {bot.user} (ID: {bot.user.id})")
    print("✅ تم مزامنة الـ Slash Commands!")
    await bot.change_presence(
        activity=discord.Activity(
            type=discord.ActivityType.watching,
            name="الإيموجيات 👀"
        )
    )


# ════════════════════════════════════════
#   أوامر إضافية
# ════════════════════════════════════════
@bot.command(name="guide", aliases=["مساعدة", "help2"])
async def help_cmd(ctx):
    embed = discord.Embed(
        title="🤖 Emoji Extractor Bot",
        description="بوت يقص الإيموجيات من الصور ويشيل خلفيتها تلقائياً!",
        color=COLOR_MAIN
    )
    embed.add_field(
        name="📸 كيف تستخدمه؟",
        value="اكتب `/استخراج_ايموجي` وارفق الصورة معاه!",
        inline=False
    )
    embed.add_field(
        name="🎯 يدعم",
        value="• صور الإيموجي على خلفية داكنة أو فاتحة\n• إيموجيات متعددة في صورة واحدة\n• تحميل ZIP أو إضافة مباشرة للسيرفر",
        inline=False
    )
    embed.set_footer(text="استخدم /استخراج_ايموجي وارفع صورتك! 😄")
    await ctx.reply(embed=embed)


# ════════════════════════════════════════
#   التشغيل
# ════════════════════════════════════════
if __name__ == "__main__":
    bot.run(TOKEN)
