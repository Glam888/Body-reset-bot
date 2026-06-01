import os
import json
import logging
from datetime import datetime, time
from pathlib import Path
import anthropic
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

TELEGRAM_TOKEN = "8818293599:AAHeqjSP6peZV8m7JPGGc2BClemkqQkFPHE"
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
DATA_FILE = "user_data.json"
logging.basicConfig(level=logging.INFO)
log = logging.getLogger(__name__)

MORNING_MSGS = {1:"Сайн байна уу! Би чиний Glam Coach 🌿 Өнөөдөр шинэ эхлэл. Нэрээ, жинаа, гэдсийнхээ хэмжилтийг илгээнэ үү.",2:"Өглөөний мэнд! 💚 Өнөөдөр лимфийн эргэлт. Өглөө 5 мин гэдэсний массаж, 1 аяга дулаан ус уу.",3:"3 дахь өдөр! Биеийн өөрчлөлт яг одоо эхэлж байна 🔥 Хоолны өмнө заавал 1 аяга ус уу.",4:"Дунд нь хүрлээ! ⚡ Ядрах нь хуучин горимоос гарч байгааны тэмдэг. Цаашид ява!",5:"5 дахь өдөр — 40% нь энд орхидог. Чи орхисонгүй 💎",6:"Маргааш тайлан гарна 📊 Өнөөдөр хэмжилтээ хий: жин, гэдэс, гуя.",7:"🏆 7 ХОНОГ! Хагас замыг туулсан. Орой тайлан илгээнэ.",8:"2-р долоо хоног! 🚀 Дасгалын эрч нэмэгдэнэ.",9:"9 дэх өдөр — хамгийн их өөрчлөлт гарах үе! 💪 Тогтвортой бай.",10:"10 хоног! Ихэнх хүн хэзээ ч энд хүрдэггүй 🌟",11:"Финалын гурав хоног ⏰ Эрчийг дээд түвшинд байлга.",12:"Маргааш эцсийн хэмжилт 📏 Эхний өдрийн зурагтай харьцуулах зураг ав.",13:"13 дахь өдөр 🎯 Хамгийн дуртай дасгалаа хий.",14:"🏆 СҮҮЛИЙН ӨДӨР! Орой эцсийн тайлан илгээнэ 💎"}

EVENING_MSGS = {1:"Эхний өдөр хэрхэн өнгөрлөө?\n⚡ Эрчим хүч (1-10)\n💧 Ус (литр)\n💪 Дасгал (тийм/үгүй)\n🍽 Хоол (сайн/дунд/муу)",2:"Орой боллоо 🌙\n⚡ Эрчим хүч (1-10)\n💧 Ус (литр)\n💪 Дасгал (тийм/үгүй)",3:"Өнөөдрийн хоолоо тэмдэглэ:\nӨглөө, өдөр, орой юу идсэн бэ?\nЭрчим хүч (1-10), ус, дасгал",4:"Орой трекинг:\nЭрчим хүч (1-10) — Ус — Дасгал\nӨнөөдрийн хамгийн хэцүү мөч?",5:"Биеийн ямар хэсгийг хамгийн их өөрчлөхийг хүсч байна? 🎯\nЭрчим хүч (1-10), ус, дасгал",6:"Хэмжилт хий 📏\nЖин, гэдэс, гуя\nЭрчим хүч (1-10), ус, дасгал",7:"Тайлан 10 минутад ирнэ 📊\nЭрчим хүч (1-10), ус, дасгал",8:"Өнөөдрийн хамгийн хэцүү мөч? Хэрхэн даван туулав? 💪\nЭрчим хүч (1-10), ус, дасгал",9:"Трекинг:\nДасгал — Ус — Эрчим хүч (1-10) — Хоол\nНэг өгүүлбэрээр өнөөдрийг дүгнэ",10:"Эхний өдрөөс хойш юу хамгийн их өөрчлөгдсөн бэ? 🌟\nЭрчим хүч (1-10), ус, дасгал",11:"Трекинг: эрчим хүч (1-10), ус, дасгал 💪",12:"Жин, гэдэс, гуя хэмжилт\nЭрчим хүч (1-10), ус, дасгал",13:"Эхний өдрөөс хойш юу хамгийн их өөрчлөгдсөн бэ? 💎\nЭрчим хүч (1-10), ус, дасгал",14:"ЭЦСИЙН ТРЕКИНГ 🏆\nЖин, гэдэс\nЭрчим хүч (1-10), ус, дасгал\nЭнэ 14 хоногийг нэг үгээр дүгнэвэл?"}

def load_data():
    if Path(DATA_FILE).exists():
        return json.loads(Path(DATA_FILE).read_text(encoding="utf-8"))
    return {}

def save_data(data):
    Path(DATA_FILE).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

def get_user(data, uid):
    uid = str(uid)
    if uid not in data:
        data[uid] = {"name":"","day":1,"logs":[],"measurements":{"start_weight":0,"current_weight":0,"start_waist":0,"current_waist":0},"awaiting":"name"}
    return data[uid]

def ai_reply(user_message, context_info=""):
    try:
        client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
        msg = client.messages.create(model="claude-sonnet-4-20250514",max_tokens=300,system="Чи бол GLAM RESET™ програмын AI wellness coach. Монгол хэлээр ярина. Тодорхой, дэмжигч, мэргэжлийн байна. 3-5 өгүүлбэр л хангалттай.",messages=[{"role":"user","content":f"{context_info}\nХэрэглэгчийн мессеж: {user_message}"}])
        return msg.content[0].text
    except:
        return "Баярлалаа! Мэдээллийг хадгаллаа. Маргааш үргэлжлүүлье 💪"
async def cmd_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    data = load_data()
    user = get_user(data, update.effective_user.id)
    user["awaiting"] = "name"
    user["day"] = 1
    save_data(data)
    await update.message.reply_text("🌿 GLAM RESET™ програмд тавтай морил!\n\nБи чиний AI Wellness Coach.\n\nЭхлэхийн өмнө нэрээ бичнэ үү 👇")

async def cmd_report(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    data = load_data()
    user = get_user(data, update.effective_user.id)
    logs = user.get("logs", [])
    days = len(logs) or 1
    avg_e = sum(l.get("energy",5) for l in logs)/days
    avg_w = sum(l.get("water",1.5) for l in logs)/days
    wo = sum(1 for l in logs if l.get("workout"))
    await update.message.reply_text(f"📊 ТАЙЛАН\n\n💪 Дасгал: {wo}/{days} өдөр\n⚡ Дундаж эрчим хүч: {avg_e:.1f}/10\n💧 Дундаж ус: {avg_w:.1f} литр\n\nЦаашид ява! 🌿")

async def handle_message(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    data = load_data()
    uid = update.effective_user.id
    user = get_user(data, uid)
    text = update.message.text.strip()
    if user.get("awaiting") == "name":
        user["name"] = text
        user["awaiting"] = "measurements"
        save_data(data)
        await update.message.reply_text(f"Сайн байна уу, {text}! 💚\n\nЖин, гэдсийн хэмжилтийг бичнэ үү:\nЖишээ: 65кг, 80см")
        return
    if user.get("awaiting") == "measurements":
        import re
        nums = re.findall(r'\d+\.?\d*', text)
        if len(nums) >= 2:
            user["measurements"]["start_weight"] = float(nums[0])
            user["measurements"]["current_weight"] = float(nums[0])
            user["measurements"]["start_waist"] = float(nums[1])
            user["measurements"]["current_waist"] = float(nums[1])
        user["awaiting"] = None
        save_data(data)
        await update.message.reply_text("✅ Бэлэн боллоо!\n\nӨглөө 07:00 цагт эхний мессеж ирнэ.\nОрой 21:00 цагт трекинг мессеж ирнэ.\n\n14 хоногт хамт байна! 🌿")
        return
    import re
    log_entry = {"day":user.get("day",1),"energy":5,"water":1.5,"workout":False}
    e = re.search(r'\b([1-9]|10)\b', text)
    if e: log_entry["energy"] = int(e.group(1))
    w = re.search(r'(\d+\.?\d*)\s*л', text)
    if w: log_entry["water"] = float(w.group(1))
    if any(x in text.lower() for x in ["тийм","хийсэн","хийлаа"]):
        log_entry["workout"] = True
    user["logs"].append(log_entry)
    day = user.get("day", 1)
    context_info = f"Хэрэглэгч: {user.get('name')}\nӨдөр: {day}/14\nЭрчим хүч: {log_entry['energy']}/10\nУс: {log_entry['water']}л\nДасгал: {'тийм' if log_entry['workout'] else 'үгүй'}"
    reply = ai_reply(text, context_info)
    await update.message.reply_text(reply)
    if day < 14:
        user["day"] = day + 1
    save_data(data)

async def send_morning(ctx: ContextTypes.DEFAULT_TYPE):
    data = load_data()
    for uid, user in data.items():
        day = user.get("day", 1)
        if 1 <= day <= 14:
            msg = MORNING_MSGS.get(day, "Өглөөний мэнд! 💚")
            try:
                await ctx.bot.send_message(chat_id=int(uid), text=msg)
            except: pass

async def send_evening(ctx: ContextTypes.DEFAULT_TYPE):
    data = load_data()
    for uid, user in data.items():
        day = user.get("day", 1)
        if 1 <= day <= 14:
            msg = EVENING_MSGS.get(day, "Орой трекинг 🌙")
            try:
                await ctx.bot.send_message(chat_id=int(uid), text=msg)
            except: pass

def main():
    app = Application.builder().token(TELEGRAM_TOKEN).build()
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("report", cmd_report))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    job_queue = app.job_queue
    job_queue.run_daily(send_morning, time=time(23, 0))
    job_queue.run_daily(send_evening, time=time(13, 0))
    print("🌿 GLAM RESET Bot эхэллээ!")
    app.run_polling()

if __name__ == "__main__":
    main()

