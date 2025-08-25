FROM python:3.11-slim

LABEL Author="tan91"
LABEL Blog_GitHub="https://github.com/NUDTTAN91"
LABEL Blog_CSDN="https://blog.csdn.net/ZXW_NUDT"
LABEL Description="CTFTemp - 轻量级CTF临时环境平台"
LABEL Version="1.0.0"

# 设置工作目录
WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y \
    curl \
    ca-certificates \
    gnupg \
    lsb-release \
    && rm -rf /var/lib/apt/lists/*

# 安装Docker CLI
RUN curl -fsSL https://download.docker.com/linux/debian/gpg | gpg --dearmor -o /usr/share/keyrings/docker-archive-keyring.gpg \
    && echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/docker-archive-keyring.gpg] https://download.docker.com/linux/debian $(lsb_release -cs) stable" | tee /etc/apt/sources.list.d/docker.list > /dev/null \
    && apt-get update \
    && apt-get install -y docker-ce-cli \
    && rm -rf /var/lib/apt/lists/*

# 复制依赖文件
COPY requirements.txt .

# 安装Python依赖
RUN pip install --no-cache-dir -r requirements.txt

# 复制应用代码和所有必要文件
COPY app/ ./app/
COPY templates/ ./templates/
COPY static/ ./static/
COPY config/ ./config/

# 创建数据目录
RUN mkdir -p data/logs

# 设置环境变量
ENV FLASK_APP=app.main:app
ENV PYTHONPATH=/app

# 暴露端口
EXPOSE 5000

# 启动命令
CMD ["python", "-m", "app.main"]
