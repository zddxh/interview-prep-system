# 部署指南

## 方式一：Streamlit Cloud（免费，推荐）

### 步骤1：上传代码到GitHub
1. 访问 https://github.com 并登录
2. 点击右上角 "+" → "New repository"
3. 仓库名称：`interview-prep-system`
4. 选择 Private（私有）
5. 点击 "Create repository"

### 步骤2：推送代码
```bash
cd /Users/dacheng/interview-prep-system

# 初始化git（如果还没有）
git init
git add .
git commit -m "Initial commit"

# 添加远程仓库（替换YOUR_USERNAME为你的GitHub用户名）
git remote add origin https://github.com/YOUR_USERNAME/interview-prep-system.git
git branch -M main
git push -u origin main
```

### 步骤3：在Streamlit Cloud部署
1. 访问 https://streamlit.io/cloud
2. 点击 "Sign up" → 用GitHub登录
3. 点击 "New app"
4. 选择仓库 `interview-prep-system`
5. 选择分支 `main`
6. 主文件路径：`streamlit_app.py`
7. 点击 "Deploy!"

### 注意事项
- Streamlit Cloud会从GitHub自动拉取代
- API密钥需要在Streamlit Cloud的Secrets中配置（高级功能）
- 免费版有使用限制

---

## 方式二：其他平台

如果选择其他平台，确保：
1. 安装 Python 3.8+
2. 安装依赖：`pip install -r requirements.txt`
3. 运行：`streamlit run streamlit_app.py`
