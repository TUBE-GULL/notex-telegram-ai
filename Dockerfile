# Используем официальный Python образ
FROM python:3.11-slim

# Устанавливаем рабочую директорию
WORKDIR /app

# Копируем файл зависимостей
COPY requirements.txt .

# Устанавливаем зависимости
RUN pip install --no-cache-dir -r requirements.txt

# Копируем исходный код
COPY src/ ./src/

# Переменные окружения (будут переопределены через docker-compose)
ENV PYTHONUNBUFFERED=1

# Запускаем бота
CMD ["python", "src/main.py"]
