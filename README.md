# 🎬 AI-VidIQ Shorts Producer Bot

Telegram-бот для генерации SEO-оптимизированных сценариев для Shorts / Reels / TikTok с оценкой виральности (VidIQ Score), озвучкой закадрового голоса через Yandex SpeechKit и загрузчиком исходников с YouTube.

## 🚀 Быстрый запуск через Docker

1. **Клонируйте репозиторий:**
   ```bash
   git clone [https://github.com/ваш_логин/vidiq-shorts-bot.git](https://github.com/ваш_логин/vidiq-shorts-bot.git)
   cd vidiq-shorts-bot
   ```

2. **Создайте файл конфигурации `.env`:**
   Скопируйте пример:
   ```bash
   cp .env.example .env
   ```
   Заполните ваши ключи (`BOT_TOKEN`, `AITUNNEL_API_KEY`, `YANDEX_API_KEY`).

3. **Запустите проект одной командой:**
   ```bash
   docker compose up -d --build
   ```

4. **Просмотр логов:**
   ```bash
   docker compose logs -f
   ```