#!/bin/bash
# LLM验证器 - 云服务器一键部署脚本

echo "==================================="
echo "LLM验证器 - 云服务器部署"
echo "==================================="

# 检查root权限
if [ "$(id -u)" != "0" ]; then
    echo "需要root权限，请使用sudo运行"
    exit 1
fi

# 更新系统
echo "1. 更新系统..."
apt update && apt upgrade -y

# 安装依赖
echo "2. 安装依赖..."
apt install -y python3 python3-pip nginx git

# 创建项目目录
echo "3. 创建项目目录..."
mkdir -p /opt/llm_validator
cd /opt/llm_validator

# 克隆项目（替换为您的仓库地址）
echo "4. 克隆项目..."
git clone <your-git-repo-url> .

# 安装Python依赖
echo "5. 安装Python依赖..."
pip3 install -r requirements.txt

# 配置nginx
echo "6. 配置nginx..."
cat > /etc/nginx/sites-available/llm-validator << 'EOF'
server {
    listen 80;
    server_name _;
    
    location / {
        proxy_pass http://127.0.0.1:5001;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_connect_timeout 300s;
        proxy_send_timeout 300s;
        proxy_read_timeout 300s;
    }
}
EOF

# 启用配置
ln -sf /etc/nginx/sites-available/llm-validator /etc/nginx/sites-enabled/
rm -f /etc/nginx/sites-enabled/default

# 测试并重启nginx
nginx -t && systemctl restart nginx

# 创建systemd服务
echo "7. 创建systemd服务..."
cat > /etc/systemd/system/llm-validator.service << 'EOF'
[Unit]
Description=LLM Validator
After=network.target

[Service]
User=www-data
WorkingDirectory=/opt/llm_validator
ExecStart=/usr/bin/python3 /opt/llm_validator/app.py
Restart=always

[Install]
WantedBy=multi-user.target
EOF

# 启动服务
systemctl daemon-reload
systemctl start llm-validator
systemctl enable llm-validator

# 开放端口
echo "8. 开放端口..."
ufw allow 80/tcp
ufw allow 5001/tcp
ufw reload

echo ""
echo "✅ 部署完成！"
echo ""
echo "访问地址: http://$(curl -s ifconfig.me)"
echo ""
echo "管理命令:"
echo "  systemctl start llm-validator   # 启动服务"
echo "  systemctl stop llm-validator    # 停止服务"
echo "  systemctl status llm-validator  # 查看状态"
echo "  systemctl restart llm-validator # 重启服务"
