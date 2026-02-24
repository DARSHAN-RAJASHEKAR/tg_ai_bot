import asyncio
import logging
from bot import get_application, set_scheduler
from scheduler import TaskScheduler
from config import TELEGRAM_BOT_TOKEN, OPENROUTER_API_KEY

# Configure logging to both file and console
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('bot.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

async def main():
    """Main function to run the bot"""
    
    # Validate configuration
    if not TELEGRAM_BOT_TOKEN:
        logger.error("TELEGRAM_BOT_TOKEN not found in environment variables")
        return
    
    if not OPENROUTER_API_KEY:
        logger.error("OPENROUTER_API_KEY not found in environment variables")
        return
    
    # Initialize bot
    application = get_application()
    
    # Initialize scheduler with shared task_manager
    from bot import task_manager
    scheduler = TaskScheduler(application, task_manager)
    set_scheduler(scheduler)  # Make scheduler available to bot handlers
    
    # Start bot
    logger.info("Starting bot...")
    await application.initialize()
    await application.start()
    await application.updater.start_polling()
    
    # Start scheduler in background
    logger.info("Starting scheduler...")
    try:
        scheduler_task = asyncio.create_task(scheduler.run())
        logger.info("Scheduler task created successfully")
    except Exception as e:
        logger.error(f"Failed to start scheduler: {e}")
        raise
    
    # Keep running
    try:
        await asyncio.Event().wait()
    except KeyboardInterrupt:
        logger.info("Shutting down...")
    finally:
        scheduler_task.cancel()
        await application.stop()
        await application.shutdown()

if __name__ == '__main__':
    asyncio.run(main())
