import logging
from datetime import datetime, timezone, timedelta


class MoscowFormatter(logging.Formatter):
    """Formatter с временем по МСК (UTC+3)"""

    def converter(self, timestamp):
        """Конвертер времени в МСК"""
        dt = datetime.fromtimestamp(timestamp, tz=timezone.utc)
        # МСК = UTC+3
        msk = dt.astimezone(timezone(timedelta(hours=3)))
        return msk.timetuple()

    def formatTime(self, record, datefmt=None):
        """Форматирование времени"""
        dt = datetime.fromtimestamp(record.created, tz=timezone.utc)
        msk = dt.astimezone(timezone(timedelta(hours=3)))
        if datefmt:
            return msk.strftime(datefmt)
        return msk.strftime('%Y-%m-%d %H:%M:%S')


# Создаём formatter с МСК временем
formatter = MoscowFormatter(
    fmt="%(asctime)s [МСК] | %(levelname)-8s | %(message)s",
    datefmt='%Y-%m-%d %H:%M:%S'
)

# Настраиваем handlers
console_handler = logging.StreamHandler()
console_handler.setFormatter(formatter)

file_handler = logging.FileHandler("app.log", encoding='utf-8')
file_handler.setFormatter(formatter)

# Настраиваем root logger
logging.basicConfig(
    level=logging.INFO,
    handlers=[console_handler, file_handler]
)






