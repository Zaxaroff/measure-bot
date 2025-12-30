import asyncio

from app.config import API_TOKEN

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.fsm.storage.memory import MemoryStorage

from app.handlers.start import router as start_router
from app.handlers.training_plan_start import router as training_plan

from app.database.models import create_table

async def main():
    await create_table()
    dp = Dispatcher(storage=MemoryStorage())
    bot = Bot(token=API_TOKEN, default=DefaultBotProperties(parse_mode='HTML'))
    dp.include_router(start_router)
    dp.include_router(training_plan)
    await dp.start_polling(bot)


if __name__ == '__main__':
    try:
        print('Бот активирован')
        asyncio.run(main())
    except KeyboardInterrupt:
        print('Бот выключен')
