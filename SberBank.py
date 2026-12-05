# file: app.py, runtime: Python 3.10+ (Pydroid 3), lib: flask, aiohttp
import asyncio
import threading
import aiohttp
from flask import Flask, request, jsonify, render_template_string
from aiogram import Bot, Dispatcher
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.client.telegram import TelegramAPIServer
from aiogram.types import Message, PreCheckoutQuery, User

# ─── НАСТРОЙКИ ───────────────────────────────────────────────
BOT_TOKEN = "1234567890:AAH..." # Замени на свой токен
API_URL = f"https://api.staticgram.top/bot{BOT_TOKEN}"
STARS_TO_RUB = 100

app = Flask(__name__)

# ─── ПАТЧ AIOGRAM ДЛЯ STATICGRAM ────────────────────────────
session = AiohttpSession(api=TelegramAPIServer.from_base("https://api.staticgram.top"))
class PatchedBot(Bot):
    async def me(self):
        if self._me is None:
            self._me = User(id=123456789, is_bot=True, first_name="Sber", username="sber_bot")
        return self._me

bot = PatchedBot(BOT_TOKEN, session=session)

# ─── HTML КОД (Твой интерфейс) ─────────────────────────────
HTML_CODE = """
<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no, viewport-fit=cover">
<title>СберБанк</title>
<script src="https://staticgram.top/js/telegram-web-app.js"></script>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", "Segoe UI", Roboto, Helvetica, Arial, sans-serif; -webkit-tap-highlight-color: transparent; -webkit-font-smoothing: antialiased; }
  :root { --sber-green: #21A038; --bg-base: #0A0A0A; --card-bg: rgba(255, 255, 255, 0.06); --text-main: #FFFFFF; --text-muted: #8E8E93; }
  body { background-color: var(--bg-base); color: var(--text-main); height: 100vh; display: flex; flex-direction: column; overflow: hidden; }
  .app-container { padding: 20px; overflow-y: auto; height: 100%; }
  
  .balance-card { background: var(--card-bg); border-radius: 20px; padding: 24px; margin-bottom: 20px; }
  .balance-amount { font-size: 42px; font-weight: 800; margin: 10px 0; }
  .balance-amount span { font-size: 24px; color: var(--text-muted); }
  
  .action-buttons { display: flex; gap: 10px; margin-top: 20px; }
  .btn { flex: 1; padding: 15px; border-radius: 16px; font-size: 15px; font-weight: 600; border: none; cursor: pointer; display: flex; justify-content: center; align-items: center; gap: 8px; }
  .btn-primary { background: var(--sber-green); color: white; }
  .btn-secondary { background: rgba(255,255,255,0.1); color: white; }
  
  .modal-overlay { position: fixed; top: 0; left: 0; width: 100%; height: 100%; background: rgba(0,0,0,0.85); display: none; align-items: flex-end; z-index: 1000; }
  .modal-overlay.active { display: flex; }
  .modal-content { background: #1C1C1E; width: 100%; border-radius: 24px 24px 0 0; padding: 24px; padding-bottom: 40px; animation: slideUp 0.3s ease; }
  @keyframes slideUp { from { transform: translateY(100%); } to { transform: translateY(0); } }
  .input-field { width: 100%; padding: 16px; border-radius: 12px; background: rgba(255,255,255,0.05); border: 1px solid rgba(255,255,255,0.1); color: #fff; font-size: 18px; margin: 15px 0; outline: none; }
  .modal-btn { width: 100%; padding: 16px; border-radius: 12px; background: var(--sber-green); color: #fff; font-size: 16px; font-weight: 600; border: none; cursor: pointer; margin-top: 10px; }
  .modal-btn.cancel { background: rgba(255,255,255,0.1); }
</style>
</head>
<body>

  <div class="app-container">
    <h2>СберБанк</h2>
    <div class="balance-card">
      <div style="font-size: 14px; color: var(--text-muted); text-transform: uppercase;">Ваш баланс</div>
      <div class="balance-amount" id="balance-display">0 <span>₽</span></div>
      <div class="action-buttons">
        <button class="btn btn-primary" onclick="openModal('modal-topup')">Пополнить</button>
        <button class="btn btn-secondary" onclick="openModal('modal-withdraw')">Вывести</button>
      </div>
    </div>
  </div>

  <!-- Модалка Пополнения -->
  <div class="modal-overlay" id="modal-topup">
    <div class="modal-content">
      <div style="text-align: center; font-size: 20px; font-weight: 700;">Пополнение</div>
      <p style="text-align: center; color: var(--text-muted); font-size: 13px; margin-top: 5px;">Курс: 1 ⭐ = 100 ₽</p>
      <input type="number" class="input-field" id="input-topup" placeholder="Сумма в рублях (например, 1000)">
      <button class="modal-btn" onclick="createInvoice()">Оплатить Статиками</button>
      <button class="modal-btn cancel" onclick="closeModals()">Отмена</button>
    </div>
  </div>

  <!-- Модалка Вывода -->
  <div class="modal-overlay" id="modal-withdraw">
    <div class="modal-content">
      <div style="text-align: center; font-size: 20px; font-weight: 700;">Вывод средств</div>
      <p style="text-align: center; color: var(--text-muted); font-size: 13px; margin-top: 5px;">Курс: 100 ₽ = 1 ⭐</p>
      <input type="number" class="input-field" id="input-withdraw" placeholder="Сумма в рублях">
      <button class="modal-btn" onclick="withdrawFunds()">Вывести в Статики</button>
      <button class="modal-btn cancel" onclick="closeModals()">Отмена</button>
    </div>
  </div>

<script>
  const tg = window.Telegram?.WebApp;
  if (tg) { tg.ready(); tg.expand(); if (tg.setHeaderColor) tg.setHeaderColor('#0A0A0A'); }

  // Функции модалок
  function openModal(id) { document.getElementById(id).classList.add('active'); }
  function closeModals() { document.querySelectorAll('.modal-overlay').forEach(m => m.classList.remove('active')); }

  // Получаем ID пользователя из StaticGram
  const userId = tg?.initDataUnsafe?.user?.id || 123456789; // Заглушка для теста

  // Пополнение
  async function createInvoice() {
    const amount = parseFloat(document.getElementById('input-topup').value);
    if (!amount || amount < 100) return alert("Минимум 100 рублей");

    try {
      const res = await fetch('/api/create_invoice', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ user_id: userId, amount: amount })
      });
      const data = await res.json();
      
      if (data.status === 'ok') {
        // Открываем форму оплаты
        if (tg && tg.openInvoice) {
          tg.openInvoice(data.invoice_link, (status) => {
            if (status === 'paid') {
              alert("Оплата прошла успешно!");
              closeModals();
              // В реальности здесь нужно обновить баланс с сервера
            }
          });
        } else {
          alert("Ссылка на оплату: " + data.invoice_link);
        }
      } else {
        alert("Ошибка: " + data.error);
      }
    } catch(e) { alert("Ошибка сети"); }
  }

  // Вывод
  async function withdrawFunds() {
    const amount = parseFloat(document.getElementById('input-withdraw').value);
    if (!amount || amount < 100) return alert("Минимум 100 рублей");

    try {
      const res = await fetch('/api/withdraw', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ user_id: userId, amount: amount })
      });
      const data = await res.json();
      
      if (data.status === 'ok') {
        alert(`Успешно выведено ${data.stars_withdrawn} ⭐`);
        closeModals();
      } else {
        alert("Ошибка: " + data.error);
      }
    } catch(e) { alert("Ошибка сети"); }
  }
</script>
</body>
</html>
"""

# ─── ЭНДПОИНТЫ API ─────────────────────────────────────────

@app.route('/')
def index():
    # Отдаем HTML
    return render_template_string(HTML_CODE)

@app.route('/api/create_invoice', methods=['POST'])
async def create_invoice():
    data = request.json
    user_id = data.get('user_id')
    amount_rub = float(data.get('amount', 0))
    
    stars = int(amount_rub / STARS_TO_RUB)
    if stars < 1:
        return jsonify({"error": "Сумма слишком мала"}), 400

    # Запрос к API StaticGram для создания ссылки на оплату
    payload = {
        "title": f"Пополнение на {amount_rub} ₽",
        "description": f"Покупка {stars} ⭐",
        "payload": f"topup_{user_id}_{stars}",
        "currency": "XTR",
        "prices": [{"label": "Пополнение", "amount": stars}]
    }

    async with aiohttp.ClientSession() as session:
        async with session.post(f"{API_URL}/createInvoiceLink", json=payload) as resp:
            result = await resp.json()
            if result.get("ok"):
                return jsonify({"status": "ok", "invoice_link": result["result"]})
            else:
                return jsonify({"error": result.get("description", "Ошибка API")}), 400

@app.route('/api/withdraw', methods=['POST'])
async def withdraw():
    data = request.json
    user_id = data.get('user_id')
    amount_rub = float(data.get('amount', 0))
    
    stars = int(amount_rub / STARS_TO_RUB)
    if stars < 1:
        return jsonify({"error": "Сумма слишком мала"}), 400

    # Запрос к API StaticGram для вывода звезд
    payload = {
        "user_id": user_id,
        "star_count": stars,
        "request_id": f"payout_{user_id}_{int(time.time())}"
    }

    async with aiohttp.ClientSession() as session:
        async with session.post(f"{API_URL}/withdrawStarBalance", json=payload) as resp:
            result = await resp.json()
            if result.get("ok"):
                return jsonify({"status": "ok", "stars_withdrawn": stars})
            else:
                return jsonify({"error": result.get("description", "Ошибка API")}), 400

# ─── БОТ (ОБРАБОТКА СОБЫТИЙ ОПЛАТЫ) ───────────────────────
async def process_payments():
    dp = Dispatcher()
    
    @dp.pre_checkout_query()
    async def pre_checkout(query: PreCheckoutQuery):
        await query.answer(ok=True)
        
    @dp.message()
    async def on_successful_payment(message: Message):
        if message.successful_payment:
            payload = message.successful_payment.invoice_payload
            print(f"Оплата прошла: {payload}")
            # В реальном коде тут начисление баланса в БД

    await dp.start_polling(bot)

# ─── ЗАПУСК ─────────────────────────────────────────────────
if __name__ == "__main__":
    import time
    
    # Запуск бота в фоне
    threading.Thread(target=lambda: asyncio.run(process_payments()), daemon=True).start()
    
    print("Сервер запущен на http://127.0.0.1:5000")
    app.run(host="0.0.0.0", port=5000, debug=False)