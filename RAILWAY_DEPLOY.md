# LLM验证器 - Railway部署指南

## 🚀 部署到Railway

Railway是一个现代化的云平台，支持Python应用部署，提供免费额度。

### 前置条件
- GitHub账号
- Railway账号（使用GitHub登录）

## 📝 部署步骤

### 1. 准备GitHub仓库

首先，将项目推送到GitHub：

```bash
# 进入项目目录
cd /Users/bytedance/Desktop/trae/llm_validator

# 初始化Git仓库
git init
git add .
git commit -m "Add LLM Validator"

# 创建GitHub仓库（在线创建）
# 访问 https://github.com/new
# 创建名为 llm-validator 的仓库

# 添加远程仓库并推送
git remote add origin https://github.com/yourusername/llm-validator.git
git branch -M main
git push -u origin main
```

### 2. 部署到Railway

#### 步骤1：登录Railway

1. 访问 https://railway.app
2. 点击 "Login" → "Login with GitHub"
3. 授权GitHub访问

#### 步骤2：创建新项目

1. 点击 "New Project"
2. 选择 "Deploy from GitHub repo"
3. 选择您的 `llm-validator` 仓库
4. Railway会自动检测为Python应用

#### 步骤3：配置环境变量（重要！）

Railway会自动使用 `Procfile` 中的命令启动应用，但需要配置：

1. 在项目页面，点击 "Variables" 标签
2. 添加以下环境变量：

```
PORT=8080
FLASK_DEBUG=false
```

3. Railway会自动分配端口，但您需要在 `app.py` 中使用这个端口（已修改）

#### 步骤4：部署

Railway会自动开始部署，显示构建日志。

部署完成后，您会获得一个URL，例如：
```
https://llm-validator.railway.app
```

### 3. 配置自定义域名（可选）

1. 在Railway项目中，点击 "Settings"
2. 找到 "Networking" → "Custom Domains"
3. 添加您的域名
4. 按照提示配置DNS记录

## 🔧 重要配置说明

### 文件说明

- **Procfile** - Railway启动命令
- **app.py** - 已修改支持 `PORT` 环境变量
- **requirements.txt** - Python依赖列表

### Railway环境变量

Railway会自动提供以下环境变量：
- `PORT` - 分配的端口（必须使用）
- `RAILWAY_STATIC_URL` - 静态文件URL
- `RAILWAY_GIT_COMMIT_SHA` - Git提交SHA

### 注意事项

1. **文件路径** - Railway上无法访问本地路径，需要修改：
   - 上传文件目录
   - 输出文件目录

   已修改为相对路径：
   ```python
   UPLOAD_FOLDER = './uploads'
   OUTPUT_FOLDER = './output'
   ```

2. **API密钥** - 建议在Railway的Variables中配置API密钥，而不是放在代码中

3. **飞书集成** - 飞书API需要网络访问，确保Railway可以访问外网

## 📊 监控和日志

### 查看日志

1. 在Railway项目页面，点击 "Deployments"
2. 选择最新的部署
3. 查看实时日志

### 扩展/缩减实例

1. 点击 "Settings" → "Scaling"
2. 调整实例数量和区域

## 🔒 安全建议

### 1. 保护API密钥

在Railway的Variables中配置：

```python
# app.py中使用
import os
api_key = os.environ.get('DOUBAO_API_KEY', '')
```

### 2. 启用HTTPS

Railway自动提供HTTPS，无需额外配置。

### 3. 限制访问（可选）

可以通过环境变量设置访问密码：

```python
ACCESS_PASSWORD = os.environ.get('ACCESS_PASSWORD', '')
```

## 💰 费用说明

Railway免费额度：
- **500小时/月** - 足够个人使用
- **$5 credit/月** - 用于付费功能
- 超出后按使用量计费

## 🆘 故障排查

### 部署失败

1. 检查GitHub仓库是否包含所有必要文件
2. 查看Railway构建日志
3. 确保 `requirements.txt` 格式正确

### 应用无法启动

1. 检查日志中的错误信息
2. 确保 `PORT` 环境变量已设置
3. 验证Python版本兼容性

### 无法访问

1. 检查Railway分配的URL
2. 确认没有地域限制
3. 查看是否有访问日志

## 📞 获取帮助

- Railway文档：https://docs.railway.app
- GitHub Issues：项目仓库的Issues页面
