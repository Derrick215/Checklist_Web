# 部署方案一：单机 Nginx + Uvicorn 部署

> 适用：阿里云 ECS / 腾讯云轻量应用服务器 / 华为云 ECS
> 系统：Ubuntu 22.04 LTS（推荐）或 CentOS 7
> 费用：~30-100 元/月

---

## 架构图

```
用户浏览器 (公网)
       │
       ▼
┌─────────────────────────────────────┐
│  Nginx (:80 / :443)                  │
│                                      │
│  /api/*    → http://127.0.0.1:8000  │  (API 请求反代到后端)
│  /*        → /opt/checklist/dist/    │  (前端静态文件)
│  /api/images/* → /opt/checklist/static/images/  │
│                                      │
│  HTTPS (443) — Let's Encrypt 免费证书 │
└─────────────────────────────────────┘
       │
       ▼
┌─────────────────────────────────────┐
│  Uvicorn (后台服务 :8000)             │
│  systemd 守护，崩溃自动重启           │
│                                      │
│  /opt/checklist/backend/             │
│    main.py                           │
│    checklist.db                      │
│  /opt/checklist/.env                 │
└─────────────────────────────────────┘
```

---

## 第一步：购买云服务器

### 推荐配置

| 项目 | 最低 | 推荐 |
|------|------|------|
| CPU | 1 核 | 2 核 |
| 内存 | 1 GB | 2 GB |
| 系统盘 | 20 GB | 40 GB |
| 系统 | Ubuntu 22.04 LTS | ← |
| 带宽 | 1 Mbps | 3-5 Mbps |

### 购买渠道

| 厂商 | 入口 | 新用户参考价 |
|------|------|-------------|
| 阿里云 ECS | https://ecs.console.aliyun.com | 轻量应用服务器 ~68元/月 (2核2G) |
| 腾讯云轻量 | https://cloud.tencent.com/product/lighthouse | ~50元/月 (2核2G) |
| 华为云 ECS | https://www.huaweicloud.com | ~40元/月 起 |

### 购买时注意

1. **地域选离用户最近的**（国内用户体验：上海/北京/广州）
2. **操作系统选 Ubuntu 22.04 LTS**
3. **记住 root 密码**（或创建密钥对）
4. **安全组开放端口**：22 (SSH)、80 (HTTP)、443 (HTTPS)

---

## 第二步：登录服务器 & 基础配置

### 2.1 SSH 登录

在你本地电脑打开终端（PowerShell / CMD）：

```bash
ssh root@你的服务器公网IP
```

### 2.2 创建应用目录

```bash
mkdir -p /opt/checklist
```

### 2.3 更新系统 & 安装基础工具

```bash
apt update && apt upgrade -y
apt install -y python3 python3-pip python3-venv nginx curl git
```

### 2.4 安装 Node.js（用于前端构建）

```bash
# 方法一：用 NodeSource 官方源（推荐）
curl -fsSL https://deb.nodesource.com/setup_20.x | bash -
apt install -y nodejs

# 验证
node -v   # 应显示 v20.x.x
npm -v
```

> 注意：Node.js 仅用于 `npm run build` 构建前端，构建完后不需要再运行 Node 进程。

---

## 第三步：上传代码到服务器

### 方法一：Git 拉取（推荐）

```bash
# 如果你有私有 Git 仓库
cd /opt/checklist
git clone https://你的仓库地址.git .
```

### 方法二：scp 上传（从本地传）

在你**本地电脑**执行：

```bash
# 把整个项目上传到服务器（排除 node_modules 和 __pycache__）
cd c:/Users/ytmicro/Desktop/demo/Project/Checklist_Web
scp -r backend frontend-vue static checklist_excel start_backend.bat root@服务器IP:/opt/checklist/
```

### 方法三：rsync 增量同步

```bash
rsync -avz --exclude 'node_modules' --exclude '__pycache__' --exclude '*.db' \
  ./ root@服务器IP:/opt/checklist/
```

---

## 第四步：配置后端

### 4.1 创建 Python 虚拟环境

```bash
cd /opt/checklist/backend
python3 -m venv venv
source venv/bin/activate
```

### 4.2 安装依赖

```bash
pip install -r requirements.txt
```

### 4.3 配置环境变量

```bash
cd /opt/checklist

# 生成随机密钥
python3 -c "import secrets; print(secrets.token_hex(32))"

# 创建 .env
cat > .env << 'EOF'
JWT_SECRET=把上面生成的随机密钥填在这里
ADMIN_DEFAULT_PASSWORD=你的强密码
CORS_ORIGINS=http://你的域名,http://你的服务器IP
EOF
```

> ⚠️ 把 `你的强密码` 换成真的强密码！不要用 `admin123`

### 4.4 测试后端启动

```bash
cd /opt/checklist/backend
source venv/bin/activate
python -c "import main; print('OK')"
```

如果打印 `OK` 且日志显示索引创建成功，说明没问题。

### 4.5 创建 systemd 服务（后台运行 + 崩溃自启）

```bash
cat > /etc/systemd/system/checklist.service << 'EOF'
[Unit]
Description=Checklist API Server
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/opt/checklist/backend
Environment=PATH=/opt/checklist/backend/venv/bin:/usr/local/bin:/usr/bin:/bin
ExecStart=/opt/checklist/backend/venv/bin/python -m uvicorn main:app --host 127.0.0.1 --port 8000
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF

# 启动服务
systemctl daemon-reload
systemctl enable checklist
systemctl start checklist

# 检查状态
systemctl status checklist
```

**常用管理命令：**

```bash
systemctl status checklist    # 查看状态
systemctl restart checklist   # 重启
systemctl stop checklist      # 停止
journalctl -u checklist -f    # 实时查看日志
```

---

## 第五步：构建前端 & 配置 Nginx

### 5.1 构建前端

```bash
cd /opt/checklist/frontend-vue

# 安装依赖
npm install

# 生产构建
npm run build

# 构建产物在 dist/ 目录
ls dist/
# 应看到: index.html  assets/  ...
```

### 5.2 创建 Nginx 配置

```bash
cat > /etc/nginx/sites-available/checklist << 'NGINX'
server {
    listen 80;
    server_name 你的域名或IP;   # 如 checklist.your-domain.com 或 47.100.1.1

    # 日志
    access_log /var/log/nginx/checklist-access.log;
    error_log  /var/log/nginx/checklist-error.log;

    # ========== 前端静态文件 ==========
    root /opt/checklist/frontend-vue/dist;
    index index.html;

    # SPA 路由：所有非 API 请求都返回 index.html
    location / {
        try_files $uri $uri/ /index.html;
    }

    # ========== API 反向代理 ==========
    location /api/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        # 上传文件大小限制（匹配后端的 10MB）
        client_max_body_size 10m;
    }

    # ========== 静态文件直接由 Nginx 返回（不经过 Uvicorn）==========
    location /api/images/ {
        alias /opt/checklist/static/images/;
        expires 30d;              # 浏览器缓存 30 天
        add_header Cache-Control "public, immutable";
    }

    location /api/fonts/ {
        alias /opt/checklist/static/fonts/;
        expires 30d;
        add_header Cache-Control "public, immutable";
    }

    # ========== 安全头 ==========
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-XSS-Protection "1; mode=block" always;
}
NGINX

# 启用站点
ln -sf /etc/nginx/sites-available/checklist /etc/nginx/sites-enabled/
rm -f /etc/nginx/sites-enabled/default   # 删除默认站点

# 测试配置
nginx -t

# 重新加载 Nginx
systemctl reload nginx
```

### 5.3 验证

在浏览器访问 `http://你的服务器IP`，应该能看到登录页面。

---

## 第六步：配置 HTTPS（Let's Encrypt 免费证书）

> 前提：你需要有一个**域名**，并把域名解析到服务器 IP。

### 6.1 安装 certbot

```bash
apt install -y certbot python3-certbot-nginx
```

### 6.2 申请证书

```bash
certbot --nginx -d 你的域名
```

按提示操作：
1. 输入邮箱（用于证书到期提醒）
2. 同意服务条款
3. certbot 会自动修改 Nginx 配置，添加 SSL 配置

### 6.3 配置自动续期

```bash
# certbot 已经自动添加了续期任务，验证一下
certbot renew --dry-run
```

证书有效期 90 天，certbot 会自动续期，不用手动管。

---

## 第七步：防火墙 & 安全加固

### 7.1 云安全组（在云厂商控制台操作）

| 端口 | 协议 | 来源 | 说明 |
|------|------|------|------|
| 22 | TCP | 你的办公 IP | SSH 远程管理 |
| 80 | TCP | 0.0.0.0/0 | HTTP（可重定向到 HTTPS） |
| 443 | TCP | 0.0.0.0/0 | HTTPS |

> ⚠️ 8000 端口**不要**开放！API 只通过 Nginx 内部访问。

### 7.2 系统防火墙

```bash
# 如果启用了 ufw
ufw allow 22/tcp
ufw allow 80/tcp
ufw allow 443/tcp
ufw enable
```

### 7.3 更新策略

```bash
# 定期更新系统
apt update && apt upgrade -y

# 可设置自动安全更新
apt install unattended-upgrades
dpkg-reconfigure --priority=low unattended-upgrades
```

---

## 完整目录结构（服务器上）

```
/opt/checklist/
├── .env                        # 环境变量（JWT_SECRET 等）
├── backend/
│   ├── venv/                   # Python 虚拟环境
│   ├── main.py                 # FastAPI 入口
│   ├── models.py
│   ├── auth.py
│   ├── routes/
│   ├── services/
│   ├── requirements.txt
│   └── checklist.db            # SQLite 数据库文件
├── frontend-vue/
│   └── dist/                   # npm run build 产物
├── static/
│   ├── images/                 # 芯片图片（由 Nginx 直接返回）
│   └── fonts/                  # 字体文件
└── checklist_excel/            # Excel 导入文件
```

---

## 更新代码流程

后续修改代码后更新服务器：

```bash
# 1. 本地推送代码到 git（或 rsync）
# 2. SSH 到服务器

cd /opt/checklist
git pull   # 或 rsync

# 3. 更新后端
cd /opt/checklist/backend
source venv/bin/activate
pip install -r requirements.txt   # 如果依赖有变化
systemctl restart checklist

# 4. 更新前端
cd /opt/checklist/frontend-vue
npm install
npm run build

# 5. 重载 Nginx（通常不需要，除非改了 nginx 配置）
systemctl reload nginx
```

---

## 常见问题排查

### 502 Bad Gateway

```bash
# 后端没启动或崩溃了
systemctl status checklist
journalctl -u checklist -n 50
```

### 静态文件 404

```bash
# 检查 dist 目录
ls /opt/checklist/frontend-vue/dist/

# 检查 Nginx 配置
nginx -t
cat /etc/nginx/sites-enabled/checklist
```

### 数据库 locked 错误

```bash
# 检查是否有残留进程
ps aux | grep uvicorn

# 重启服务即可
systemctl restart checklist
```

### API 返回 CORS 错误

```bash
# 检查 .env 中的 CORS_ORIGINS 是否包含你的域名
cat /opt/checklist/.env | grep CORS
```

---

## 成本汇总

| 项目 | 费用 |
|------|------|
| 云服务器（2核2G） | ~50-100 元/月 |
| 域名（可选） | ~30-60 元/年 |
| SSL 证书 | 免费（Let's Encrypt） |
| **合计** | **~50-100 元/月** |
