# LLM验证器 - 部署说明

## 项目说明
这是一个基于Flask的Web应用，用于验证LLM回复的正确性。

## 部署步骤

### 1. 环境要求
- Python 3.8+
- pip3

### 2. 安装依赖
```bash
pip3 install -r requirements.txt
```

### 3. 配置API
编辑 `config.json` 文件，配置豆包API和Coze API：
```json
{
  "doubao_api_key": "your-api-key",
  "doubao_model": "your-model-id",
  "doubao_base_url": "https://ark.cn-beijing.volces.com/api/v3",
  "coze_api_url": "https://api.coze.cn/open_api/v2/chat",
  "coze_authorization": "Bearer your-pat",
  "coze_bot_id": "your-bot-id"
}
```

### 4. 启动应用

#### 开发环境
```bash
chmod +x start.sh
./start.sh
```

#### 生产环境（推荐）
```bash
chmod +x start_production.sh
./start_production.sh
```

### 5. 访问应用
打开浏览器访问：`http://服务器IP:5001`

## 部署到云服务器

### 阿里云/腾讯云/AWS等
1. 购买云服务器（推荐配置：2核4G）
2. 安装Python3和pip3
3. 上传项目文件到服务器
4. 按照上述步骤安装依赖和启动应用
5. 配置安全组开放5001端口
6. 通过公网IP访问

### 使用nginx反向代理（推荐）
```bash
# 安装nginx
sudo apt install nginx

# 配置nginx
sudo nano /etc/nginx/sites-available/llm-validator
```

添加以下配置：
```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://127.0.0.1:5001;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

启用配置：
```bash
sudo ln -s /etc/nginx/sites-available/llm-validator /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

## 使用systemd管理服务（推荐）
创建服务文件：
```bash
sudo nano /etc/systemd/system/llm-validator.service
```

添加以下内容：
```ini
[Unit]
Description=LLM Validator
After=network.target

[Service]
User=your-username
WorkingDirectory=/path/to/llm_validator
ExecStart=/usr/bin/python3 /path/to/llm_validator/app.py
Restart=always

[Install]
WantedBy=multi-user.target
```

启动服务：
```bash
sudo systemctl start llm-validator
sudo systemctl enable llm-validator
```

## 注意事项
1. 确保服务器防火墙开放5001端口
2. 生产环境建议使用nginx反向代理
3. 建议使用HTTPS（配置SSL证书）
4. 定期备份config.json和上传的文件

## 功能说明
1. **单条验证**：验证单条Query和Reply
2. **批量验证**：上传Excel文件批量验证
3. **API配置**：配置豆包API和Coze API
4. **飞书集成**：验证结果自动写入飞书表格
