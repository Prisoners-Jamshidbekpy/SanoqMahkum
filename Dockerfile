# FROM python:3.12-slim

# WORKDIR /code

# # Agar production.txt ichida base.txt bor bo'lsa, uni ham nusxalash
# COPY requirements/ /code/requirements/

# RUN apt-get update && apt-get install -y \
#     build-essential \
#     gettext \
#     libgl1 \
#     libglib2.0-0 \
#     libgomp1 \
#     && rm -rf /var/lib/apt/lists/*

# RUN pip install --no-cache-dir --upgrade pip \
#     && pip install --no-cache-dir -r requirements/production.txt

# COPY . .

# CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]

FROM python:3.12-slim

WORKDIR /code

COPY requirements/ /code/requirements/

RUN apt-get update && apt-get install -y \
    build-essential \
    gettext \
    libgl1 \
    libglib2.0-0 \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements/production.txt

COPY . .

# Production default; docker-compose can override worker/thread counts.
CMD ["gunicorn", "core.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "2", "--threads", "2", "--worker-tmp-dir", "/dev/shm"]
