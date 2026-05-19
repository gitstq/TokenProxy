<p align="center">
  <img src="https://img.shields.io/badge/version-v1.0.0-blue.svg" alt="Version" />
  <img src="https://img.shields.io/badge/python-3.8%2B-green.svg" alt="Python" />
  <img src="https://img.shields.io/badge/license-MIT-orange.svg" alt="License" />
  <img src="https://img.shields.io/badge/status-beta-yellow.svg" alt="Status" />
</p>

<h1 align="center">TokenProxy</h1>

<p align="center">
  <strong>轻量级 LLM Token 消耗智能优化代理引擎</strong><br/>
  <strong>Lightweight LLM Token Consumption Intelligent Optimization Proxy Engine</strong>
</p>

<p align="center">
  <a href="#简体中文">简体中文</a> &nbsp;|&nbsp;
  <a href="#繁體中文">繁體中文</a> &nbsp;|&nbsp;
  <a href="#english">English</a>
</p>

---

<a id="简体中文"></a>

## 目录

- [1. 项目介绍](#1-项目介绍)
- [2. 核心特性](#2-核心特性)
- [3. 快速开始](#3-快速开始)
- [4. 详细使用指南](#4-详细使用指南)
- [5. 设计思路与迭代规划](#5-设计思路与迭代规划)
- [6. 打包与部署指南](#6-打包与部署指南)
- [7. 贡献指南](#7-贡献指南)
- [8. 开源协议说明](#8-开源协议说明)

---

## 1. 🎉 项目介绍

**TokenProxy** 是一款专为 LLM（大语言模型）开发者设计的**轻量级代理引擎**，能够在不修改任何客户端代码的前提下，透明地拦截并优化 LLM API 请求，从而显著降低 Token 消耗和 API 调用成本。

### 为什么需要 TokenProxy？

在使用 OpenAI、Claude 等 LLM API 时，开发者常常面临以下痛点：

- **Token 费用高昂**：重复的 Prompt 导致大量冗余 Token 消耗
- **历史消息膨胀**：多轮对话中历史消息不断累积，Token 开销线性增长
- **缺乏成本可见性**：难以实时监控 Token 使用情况和优化效果
- **多后端切换繁琐**：不同 LLM 服务商的 API 格式各异，切换成本高

TokenProxy 通过**透明代理 + 语义缓存 + Prompt 压缩 + 实时统计**的组合方案，一站式解决以上问题。

### 工作原理

```
客户端 (Client) → TokenProxy (本地代理) → LLM API (OpenAI / Claude / ...)
                      │
                      ├── 🔍 语义缓存：命中则直接返回，跳过 API 调用
                      ├── 🗜️ Prompt 压缩：去重、截断、规范化
                      └── 📊 实时统计：记录 Token 消耗与节省情况
```

---

## 2. ✨ 核心特性

### 🔌 透明代理

- **零侵入**：拦截 OpenAI、Claude 等 LLM API 请求，**无需修改客户端代码**
- **全协议支持**：完整代理 `GET`、`POST`、`PUT`、`DELETE`、`PATCH` 等 HTTP 方法
- **流式响应兼容**：支持 SSE 流式输出透传
- **健康检查**：内置 `/__tokenproxy_health` 健康检查端点

### 🧠 语义缓存

- **LRU 淘汰策略**：基于 `OrderedDict` 的高性能 LRU 缓存，当缓存条目达到上限时自动淘汰最久未使用的条目
- **TTL 过期机制**：每个缓存条目支持独立的 TTL（默认 300 秒），过期自动清理
- **SHA-256 精确匹配**：基于请求的 `model`、`messages`、`temperature`、`tools`、`stream` 字段生成缓存键
- **线程安全**：内置 `threading.Lock` 保证并发安全

### 🗜️ Prompt 压缩

五重优化策略，层层递进：

| 策略 | 说明 |
|------|------|
| **系统消息去重** | 移除重复的 system 指令，仅保留最后一条 |
| **历史截断** | 保留 system 消息 + 最近 N 条对话（默认 20 条） |
| **空白规范化** | 合并多余换行和空格，精简内容 |
| **冗余上下文移除** | 检测并移除相邻的完全重复消息 |
| **代码块去重** | 在同一条消息内，移除重复的代码块 |

### 📊 实时统计

通过内置的 `/__tokenproxy_stats` 端点或 CLI 命令实时查看：

- **Token 节省率**：缓存命中 + 压缩节省的 Token 占比
- **缓存命中率**：缓存命中次数 / 总查询次数
- **请求频率**：每分钟请求数（RPM）
- **响应时间**：平均响应延迟（毫秒）
- **按模型统计**：各模型独立统计请求数和 Token 消耗
- **错误率**：请求失败比例监控

### 🌐 多后端支持

- **OpenAI**：`https://api.openai.com`
- **Claude (Anthropic)**：`https://api.anthropic.com`
- **本地模型**：任意兼容 OpenAI API 格式的本地服务（如 Ollama、vLLM）
- **自定义端点**：通过 `--target` 参数指向任意 LLM API 地址

### ⚙️ 灵活配置

支持三种配置方式，优先级从高到低：

1. **命令行参数**：`tokenproxy --port 9090 --no-cache`
2. **环境变量**：`TOKENPROXY_PORT=9090 TOKENPROXY_CACHE_ENABLED=false`
3. **配置文件**：JSON 格式配置文件，通过 `--config` 指定

---

## 3. 🚀 快速开始

### 环境要求

- **Python 3.8+**（已测试 3.8 ~ 3.12）
- **pip** 包管理器
- **网络访问**：可访问目标 LLM API

### 安装

```bash
# 克隆项目
git clone https://github.com/gitstq/TokenProxy.git
cd TokenProxy

# 以开发模式安装（推荐）
pip install -e .

# 安装可选依赖（httpx 高性能 HTTP 客户端）
pip install -e ".[httpx]"

# 安装开发依赖（测试与覆盖率）
pip install -e ".[dev]"
```

### 四步启动

```bash
# 第 1 步：启动代理（默认指向 OpenAI API，监听 8080 端口）
tokenproxy --target https://api.openai.com --port 8080

# 第 2 步：将你的 API 请求地址改为代理地址
# 原始：https://api.openai.com/v1/chat/completions
# 修改：http://127.0.0.1:8080/v1/chat/completions

# 第 3 步：正常使用你的 LLM 应用，TokenProxy 自动优化

# 第 4 步：查看实时统计
tokenproxy --stats http://127.0.0.1:8080
```

### 启动效果

```
╔══════════════════════════════════════════════════════╗
║           TokenProxy v1.0.0                          ║
║   Lightweight LLM Token Optimization Proxy Engine    ║
╠══════════════════════════════════════════════════════╣
║  Target:    https://api.openai.com                   ║
║  Listen:    http://127.0.0.1:8080                    ║
║  Cache:     ON (max=1000, ttl=300s)                  ║
║  Compress:  ON (max_history=20)                      ║
║  Stats:     http://127.0.0.1:8080/__tokenproxy_stats ║
╚══════════════════════════════════════════════════════╝
```

---

## 4. 📖 详细使用指南

### 命令行参数完整列表

#### 🖥️ 服务器设置

```bash
# 指定监听地址和端口
tokenproxy --host 0.0.0.0 --port 9090

# 指定目标 LLM API
tokenproxy --target https://api.anthropic.com

# 设置请求超时时间（秒）
tokenproxy --timeout 60
```

#### 🎛️ 优化设置

```bash
# 禁用所有优化（纯透传模式）
tokenproxy --no-optimization

# 仅禁用缓存
tokenproxy --no-cache

# 仅禁用 Prompt 压缩
tokenproxy --no-compression

# 自定义缓存大小和 TTL
tokenproxy --cache-size 2000 --cache-ttl 600

# 设置最大历史消息条数
tokenproxy --max-history 50
```

#### 🔧 工具命令

```bash
# 查看版本
tokenproxy --version

# 查看帮助信息
tokenproxy --help

# 查看运行中代理的统计信息
tokenproxy --stats http://127.0.0.1:8080

# 导出当前配置到文件
tokenproxy --save-config my_config.json

# 从配置文件加载
tokenproxy --config my_config.json

# 设置日志级别
tokenproxy --log-level DEBUG
```

### 环境变量配置

所有环境变量均以 `TOKENPROXY_` 为前缀：

| 环境变量 | 对应配置项 | 默认值 | 说明 |
|----------|-----------|--------|------|
| `TOKENPROXY_TARGET_URL` | `target_base_url` | `https://api.openai.com` | 目标 API 地址 |
| `TOKENPROXY_HOST` | `listen_host` | `127.0.0.1` | 监听地址 |
| `TOKENPROXY_PORT` | `listen_port` | `8080` | 监听端口 |
| `TOKENPROXY_OPTIMIZATION` | `optimization_enabled` | `true` | 是否启用优化 |
| `TOKENPROXY_CACHE_ENABLED` | `cache_enabled` | `true` | 是否启用缓存 |
| `TOKENPROXY_CACHE_MAX_SIZE` | `cache_max_size` | `1000` | 缓存最大条目数 |
| `TOKENPROXY_CACHE_TTL` | `cache_ttl` | `300` | 缓存过期时间（秒） |
| `TOKENPROXY_COMPRESSION` | `compression_enabled` | `true` | 是否启用压缩 |
| `TOKENPROXY_MAX_HISTORY` | `max_history_messages` | `20` | 最大历史消息数 |
| `TOKENPROXY_TIMEOUT` | `request_timeout` | `120` | 请求超时时间（秒） |
| `TOKENPROXY_LOG_LEVEL` | `log_level` | `INFO` | 日志级别 |

**使用示例：**

```bash
# 通过环境变量配置
export TOKENPROXY_TARGET_URL=https://api.anthropic.com
export TOKENPROXY_PORT=9090
export TOKENPROXY_CACHE_TTL=600
export TOKENPROXY_LOG_LEVEL=DEBUG
tokenproxy
```

### 配置文件

创建 JSON 格式的配置文件：

```json
{
  "target_base_url": "https://api.openai.com",
  "listen_host": "127.0.0.1",
  "listen_port": 8080,
  "optimization_enabled": true,
  "cache_enabled": true,
  "cache_max_size": 1000,
  "cache_ttl": 300,
  "compression_enabled": true,
  "max_history_messages": 20,
  "request_timeout": 120,
  "log_level": "INFO"
}
```

```bash
# 使用配置文件启动
tokenproxy --config config.json
```

### 统计仪表板

**通过 CLI 查看：**

```bash
tokenproxy --stats http://127.0.0.1:8080
```

**输出示例：**

```
============================================================
  TokenProxy Statistics Dashboard
============================================================

  Uptime: 2h 15m 30s

  Requests:
    Total:        1,234
    Per Minute:   9
    Errors:       3
    Error Rate:   0.2%

  Cache:
    Hits:         456
    Misses:       778
    Hit Rate:     37.0%

  Compression:
    Compressed:   612
    Rate:         49.6%

  Tokens:
    Input:        2,345,678
    Output:       567,890
    Saved:        890,123
    Savings:      31.5%

  Performance:
    Avg Response: 342.5ms

  Models:
    gpt-4: 800 requests
    gpt-3.5-turbo: 434 requests

============================================================
```

**通过 API 查看：**

```bash
curl http://127.0.0.1:8080/__tokenproxy_stats | python -m json.tool
```

### 内置端点

| 端点 | 方法 | 说明 |
|------|------|------|
| `/__tokenproxy_stats` | GET | 获取实时统计数据（JSON） |
| `/__tokenproxy_health` | GET | 健康检查，返回服务状态 |

### Python SDK 用法

除了命令行，你也可以在 Python 代码中直接使用：

```python
from tokenproxy.proxy import TokenProxy
from tokenproxy.config import Config

# 创建自定义配置
config = Config(
    target_base_url="https://api.openai.com",
    listen_port=8080,
    cache_max_size=2000,
    cache_ttl=600,
)

# 创建并启动代理
proxy = TokenProxy(config)
proxy.start(host="127.0.0.1", port=8080, blocking=False)

# 查看统计
stats = proxy.get_stats()
print(f"Token 节省率: {stats['tokens']['savings_percentage']:.1%}")

# 清空缓存
proxy.clear_cache()

# 停止代理
proxy.stop()
```

### 典型使用场景

#### 场景一：开发调试

```bash
# 启用 DEBUG 日志，方便调试
tokenproxy --target https://api.openai.com --log-level DEBUG
```

#### 场景二：生产部署

```bash
# 监听所有网卡，关闭调试日志
tokenproxy --host 0.0.0.0 --port 8080 --log-level WARNING
```

#### 场景三：多实例隔离

```bash
# 实例 1：OpenAI（端口 8080）
tokenproxy --target https://api.openai.com --port 8080 &

# 实例 2：Claude（端口 8081）
tokenproxy --target https://api.anthropic.com --port 8081 &
```

#### 场景四：纯透传模式

```bash
# 禁用所有优化，仅作为代理转发
tokenproxy --no-optimization --target https://api.openai.com
```

---

## 5. 💡 设计思路与迭代规划

### 架构设计

TokenProxy 采用**模块化分层架构**，各组件职责清晰、松耦合：

```
┌─────────────────────────────────────────────────┐
│                   CLI Layer                      │
│              (argparse 命令行接口)                 │
├─────────────────────────────────────────────────┤
│                 Config Layer                     │
│        (环境变量 / 配置文件 / 命令行参数)           │
├─────────────────────────────────────────────────┤
│                 Proxy Layer                      │
│         (HTTP 代理服务器 + 请求路由)               │
├──────────┬──────────────┬───────────────────────┤
│  Cache   │ Compressor   │  Stats Tracker        │
│ 语义缓存  │ Prompt 压缩   │  实时统计追踪器        │
└──────────┴──────────────┴───────────────────────┘
```

### 核心设计原则

1. **透明性优先**：代理层对客户端完全透明，无需任何代码修改
2. **渐进式优化**：缓存 -> 压缩 -> 转发，流水线式处理，每一步都可独立开关
3. **零外部依赖**：核心功能仅依赖 Python 标准库（`http.server`、`threading`、`hashlib` 等）
4. **线程安全**：所有共享状态均通过锁保护，支持并发请求
5. **可观测性**：内置统计端点，随时掌握优化效果

### 优化流水线

每个 Chat Completion 请求经过以下处理流程：

```
请求进入 → 解析 Chat 数据 → 生成缓存键 → 查询缓存
                                        ├── 命中 → 直接返回（记录统计）
                                        └── 未命中 → Prompt 压缩 → 转发到 API
                                                              ├── 成功 → 缓存响应 → 返回
                                                              └── 失败 → 返回错误（记录统计）
```

### Token 估算策略

TokenProxy 采用轻量级估算方法，无需加载分词器：

- **英文文本**：`字符数 / 4`
- **中文文本**：`字符数 / 1.5`
- **混合文本**：分别计算后求和

### 迭代规划

#### v1.0.0（当前版本）

- ✅ 透明 HTTP 代理
- ✅ LRU + TTL 语义缓存
- ✅ 五重 Prompt 压缩策略
- ✅ 实时统计仪表板
- ✅ 多配置方式（CLI / 环境变量 / 配置文件）
- ✅ 健康检查端点

#### v1.1.0（规划中）

- 🔲 语义相似度缓存（基于向量相似度，而非精确匹配）
- 🔲 流式响应缓存支持
- 🔲 Prometheus 指标导出
- 🔲 Web UI 统计仪表板

#### v1.2.0（远期规划）

- 🔲 分布式缓存支持（Redis 后端）
- 🔲 自适应压缩策略（基于模型和 Prompt 类型动态调整）
- 🔲 Token 用量告警与预算控制
- 🔲 插件系统（支持自定义压缩和缓存策略）

---

## 6. 📦 打包与部署指南

### 本地开发安装

```bash
# 克隆项目
git clone https://github.com/gitstq/TokenProxy.git
cd TokenProxy

# 创建虚拟环境（推荐）
python -m venv venv
source venv/bin/activate  # Linux / macOS
# venv\Scripts\activate   # Windows

# 开发模式安装
pip install -e ".[dev]"

# 运行测试
pytest

# 运行测试并生成覆盖率报告
pytest --cov=tokenproxy --cov-report=html
```

### 构建 Distribution 包

```bash
# 安装构建工具
pip install build

# 构建 sdist 和 wheel
python -m build

# 构建产物位于 dist/ 目录
ls dist/
# tokenproxy-1.0.0-py3-none-any.whl
# tokenproxy-1.0.0.tar.gz
```

### Docker 部署

```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY . .

RUN pip install --no-cache-dir -e .

EXPOSE 8080

CMD ["tokenproxy", "--host", "0.0.0.0", "--port", "8080"]
```

```bash
# 构建镜像
docker build -t tokenproxy:1.0.0 .

# 运行容器
docker run -d \
  --name tokenproxy \
  -p 8080:8080 \
  -e TOKENPROXY_TARGET_URL=https://api.openai.com \
  tokenproxy:1.0.0
```

### Systemd 服务（Linux）

创建服务文件 `/etc/systemd/system/tokenproxy.service`：

```ini
[Unit]
Description=TokenProxy - LLM Token Optimization Proxy
After=network.target

[Service]
Type=simple
User=tokenproxy
Group=tokenproxy
WorkingDirectory=/opt/tokenproxy
Environment="TOKENPROXY_TARGET_URL=https://api.openai.com"
Environment="TOKENPROXY_PORT=8080"
Environment="TOKENPROXY_LOG_LEVEL=INFO"
ExecStart=/opt/tokenproxy/venv/bin/tokenproxy
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

```bash
# 启用并启动服务
sudo systemctl daemon-reload
sudo systemctl enable tokenproxy
sudo systemctl start tokenproxy

# 查看状态
sudo systemctl status tokenproxy

# 查看日志
sudo journalctl -u tokenproxy -f
```

### Nginx 反向代理

```nginx
server {
    listen 443 ssl;
    server_name llm-proxy.yourdomain.com;

    ssl_certificate     /path/to/cert.pem;
    ssl_certificate_key /path/to/key.pem;

    location / {
        proxy_pass http://127.0.0.1:8080;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        # SSE 流式响应支持
        proxy_buffering off;
        proxy_cache off;
        proxy_read_timeout 300s;
    }
}
```

---

## 7. 🤝 贡献指南

我们欢迎并感谢所有形式的贡献！无论是提交 Bug 报告、功能建议，还是直接提交代码。

### 贡献流程

1. **Fork** 本仓库到你的 GitHub 账号
2. **Clone** 你 Fork 的仓库到本地
3. **创建分支**：`git checkout -b feature/your-feature-name`
4. **开发与测试**：编写代码并确保所有测试通过
5. **提交代码**：`git commit -m "feat: 描述你的改动"`
6. **推送分支**：`git push origin feature/your-feature-name`
7. **提交 PR**：在 GitHub 上创建 Pull Request

### 开发环境搭建

```bash
# 克隆并进入项目
git clone https://github.com/gitstq/TokenProxy.git
cd TokenProxy

# 创建并激活虚拟环境
python -m venv venv
source venv/bin/activate

# 安装开发依赖
pip install -e ".[dev]"

# 运行测试
pytest -v
```

### 代码规范

- 遵循 **PEP 8** 编码规范
- 所有公共方法必须包含 **docstring**
- 提交信息遵循 **Conventional Commits** 格式：
  - `feat:` 新功能
  - `fix:` Bug 修复
  - `docs:` 文档更新
  - `refactor:` 代码重构
  - `test:` 测试相关
  - `chore:` 构建/工具变更

### 项目结构

```
TokenProxy/
├── src/
│   └── tokenproxy/
│       ├── __init__.py      # 包初始化，版本号定义
│       ├── cli.py           # 命令行接口
│       ├── config.py        # 配置管理
│       ├── proxy.py         # 核心代理服务器
│       ├── cache.py         # 语义缓存（LRU + TTL）
│       ├── compressor.py    # Prompt 压缩引擎
│       └── stats.py         # 实时统计追踪器
├── tests/
│   ├── test_cache.py        # 缓存模块测试
│   ├── test_compressor.py   # 压缩模块测试
│   ├── test_config.py       # 配置模块测试
│   └── test_stats.py        # 统计模块测试
├── setup.py                 # 安装脚本
├── pyproject.toml           # 项目元数据
├── LICENSE                  # MIT 许可证
└── README.md                # 项目文档
```

### 报告 Bug

请在 GitHub Issues 中提交 Bug 报告，并尽量包含以下信息：

- **问题描述**：清晰描述遇到的问题
- **复现步骤**：最小可复现示例
- **环境信息**：Python 版本、操作系统、TokenProxy 版本
- **日志输出**：相关的错误日志或堆栈信息

---

## 8. 📄 开源协议说明

本项目基于 **MIT License** 开源。

> MIT License
>
> Copyright (c) 2024 TokenProxy Team
>
> Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:
>
> The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.
>
> THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.

**简而言之：**

- ✅ **允许**：商业使用、个人使用、修改、分发、再授权
- ❌ **不要求**：开源衍生作品、包含原始许可证即可
- ⚠️ **免责**：软件按"原样"提供，不提供任何担保

完整协议文本请查看项目根目录下的 [LICENSE](LICENSE) 文件。

---

<p align="center">
  <strong>TokenProxy</strong> &mdash; 让每一次 LLM 调用都更经济、更高效
</p>

<p align="center">
  Made with ❤️ by <a href="https://github.com/gitstq/TokenProxy">TokenProxy Team</a>
</p>

---
---

<a id="繁體中文"></a>

## 目錄

- [1. 專案介紹](#1-專案介紹-1)
- [2. 核心特性](#2-核心特性-1)
- [3. 快速開始](#3-快速開始-1)
- [4. 詳細使用指南](#4-詳細使用指南-1)
- [5. 設計思路與迭代規劃](#5-設計思路與迭代規劃-1)
- [6. 打包與部署指南](#6-打包與部署指南-1)
- [7. 貢獻指南](#7-貢獻指南-1)
- [8. 開源協議說明](#8-開源協議說明-1)

---

## 1. 🎉 專案介紹

**TokenProxy** 是一款專為 LLM（大型語言模型）開發者設計的**輕量級代理引擎**，能夠在不修改任何客戶端代碼的前提下，透明地攔截並優化 LLM API 請求，從而顯著降低 Token 消耗和 API 調用成本。

### 為什麼需要 TokenProxy？

在使用 OpenAI、Claude 等 LLM API 時，開發者常常面臨以下痛點：

- **Token 費用高昂**：重複的 Prompt 導致大量冗餘 Token 消耗
- **歷史訊息膨脹**：多輪對話中歷史訊息不斷累積，Token 開銷線性增長
- **缺乏成本可見性**：難以即時監控 Token 使用情況和優化效果
- **多後端切換繁瑣**：不同 LLM 服務商的 API 格式各異，切換成本高

TokenProxy 透過**透明代理 + 語義快取 + Prompt 壓縮 + 即時統計**的組合方案，一站式解決以上問題。

### 運作原理

```
客戶端 (Client) → TokenProxy (本地代理) → LLM API (OpenAI / Claude / ...)
                      │
                      ├── 🔍 語義快取：命中則直接返回，跳過 API 調用
                      ├── 🗜️ Prompt 壓縮：去重、截斷、規範化
                      └── 📊 即時統計：記錄 Token 消耗與節省情況
```

---

## 2. ✨ 核心特性

### 🔌 透明代理

- **零侵入**：攔截 OpenAI、Claude 等 LLM API 請求，**無需修改客戶端代碼**
- **全協議支援**：完整代理 `GET`、`POST`、`PUT`、`DELETE`、`PATCH` 等 HTTP 方法
- **串流回應相容**：支援 SSE 串流輸出透傳
- **健康檢查**：內建 `/__tokenproxy_health` 健康檢查端點

### 🧠 語義快取

- **LRU 淘汰策略**：基於 `OrderedDict` 的高效能 LRU 快取，當快取條目達到上限時自動淘汰最久未使用的條目
- **TTL 過期機制**：每個快取條目支援獨立的 TTL（預設 300 秒），過期自動清理
- **SHA-256 精確匹配**：基於請求的 `model`、`messages`、`temperature`、`tools`、`stream` 欄位產生快取鍵
- **執行緒安全**：內建 `threading.Lock` 保證並發安全

### 🗜️ Prompt 壓縮

五重優化策略，層層遞進：

| 策略 | 說明 |
|------|------|
| **系統訊息去重** | 移除重複的 system 指令，僅保留最後一條 |
| **歷史截斷** | 保留 system 訊息 + 最近 N 條對話（預設 20 條） |
| **空白規範化** | 合併多餘換行和空格，精簡內容 |
| **冗餘上下文移除** | 偵測並移除相鄰的完全重複訊息 |
| **程式碼區塊去重** | 在同一條訊息內，移除重複的程式碼區塊 |

### 📊 即時統計

透過內建的 `/__tokenproxy_stats` 端點或 CLI 命令即時查看：

- **Token 節省率**：快取命中 + 壓縮節省的 Token 佔比
- **快取命中率**：快取命中次數 / 總查詢次數
- **請求頻率**：每分鐘請求數（RPM）
- **回應時間**：平均回應延遲（毫秒）
- **按模型統計**：各模型獨立統計請求數和 Token 消耗
- **錯誤率**：請求失敗比例監控

### 🌐 多後端支援

- **OpenAI**：`https://api.openai.com`
- **Claude (Anthropic)**：`https://api.anthropic.com`
- **本地模型**：任意相容 OpenAI API 格式的本地服務（如 Ollama、vLLM）
- **自訂端點**：透過 `--target` 參數指向任意 LLM API 位址

### ⚙️ 靈活配置

支援三種配置方式，優先權從高到低：

1. **命令列參數**：`tokenproxy --port 9090 --no-cache`
2. **環境變數**：`TOKENPROXY_PORT=9090 TOKENPROXY_CACHE_ENABLED=false`
3. **設定檔**：JSON 格式設定檔，透過 `--config` 指定

---

## 3. 🚀 快速開始

### 環境需求

- **Python 3.8+**（已測試 3.8 ~ 3.12）
- **pip** 套件管理器
- **網路存取**：可存取目標 LLM API

### 安裝

```bash
# 克隆專案
git clone https://github.com/gitstq/TokenProxy.git
cd TokenProxy

# 以開發模式安裝（推薦）
pip install -e .

# 安裝可選依賴（httpx 高效能 HTTP 客戶端）
pip install -e ".[httpx]"

# 安裝開發依賴（測試與覆蓋率）
pip install -e ".[dev]"
```

### 四步啟動

```bash
# 第 1 步：啟動代理（預設指向 OpenAI API，監聽 8080 連接埠）
tokenproxy --target https://api.openai.com --port 8080

# 第 2 步：將你的 API 請求位址改為代理位址
# 原始：https://api.openai.com/v1/chat/completions
# 修改：http://127.0.0.1:8080/v1/chat/completions

# 第 3 步：正常使用你的 LLM 應用，TokenProxy 自動優化

# 第 4 步：查看即時統計
tokenproxy --stats http://127.0.0.1:8080
```

### 啟動效果

```
╔══════════════════════════════════════════════════════╗
║           TokenProxy v1.0.0                          ║
║   Lightweight LLM Token Optimization Proxy Engine    ║
╠══════════════════════════════════════════════════════╣
║  Target:    https://api.openai.com                   ║
║  Listen:    http://127.0.0.1:8080                    ║
║  Cache:     ON (max=1000, ttl=300s)                  ║
║  Compress:  ON (max_history=20)                      ║
║  Stats:     http://127.0.0.1:8080/__tokenproxy_stats ║
╚══════════════════════════════════════════════════════╝
```

---

## 4. 📖 詳細使用指南

### 命令列參數完整列表

#### 🖥️ 伺服器設定

```bash
# 指定監聽位址和連接埠
tokenproxy --host 0.0.0.0 --port 9090

# 指定目標 LLM API
tokenproxy --target https://api.anthropic.com

# 設定請求逾時時間（秒）
tokenproxy --timeout 60
```

#### 🎛️ 優化設定

```bash
# 停用所有優化（純透傳模式）
tokenproxy --no-optimization

# 僅停用快取
tokenproxy --no-cache

# 僅停用 Prompt 壓縮
tokenproxy --no-compression

# 自訂快取大小和 TTL
tokenproxy --cache-size 2000 --cache-ttl 600

# 設定最大歷史訊息條數
tokenproxy --max-history 50
```

#### 🔧 工具命令

```bash
# 查看版本
tokenproxy --version

# 查看說明資訊
tokenproxy --help

# 查看執行中代理的統計資訊
tokenproxy --stats http://127.0.0.1:8080

# 匯出目前配置到檔案
tokenproxy --save-config my_config.json

# 從設定檔載入
tokenproxy --config my_config.json

# 設定日誌層級
tokenproxy --log-level DEBUG
```

### 環境變數配置

所有環境變數均以 `TOKENPROXY_` 為前綴：

| 環境變數 | 對應配置項 | 預設值 | 說明 |
|----------|-----------|--------|------|
| `TOKENPROXY_TARGET_URL` | `target_base_url` | `https://api.openai.com` | 目標 API 位址 |
| `TOKENPROXY_HOST` | `listen_host` | `127.0.0.1` | 監聽位址 |
| `TOKENPROXY_PORT` | `listen_port` | `8080` | 監聽連接埠 |
| `TOKENPROXY_OPTIMIZATION` | `optimization_enabled` | `true` | 是否啟用優化 |
| `TOKENPROXY_CACHE_ENABLED` | `cache_enabled` | `true` | 是否啟用快取 |
| `TOKENPROXY_CACHE_MAX_SIZE` | `cache_max_size` | `1000` | 快取最大條目數 |
| `TOKENPROXY_CACHE_TTL` | `cache_ttl` | `300` | 快取過期時間（秒） |
| `TOKENPROXY_COMPRESSION` | `compression_enabled` | `true` | 是否啟用壓縮 |
| `TOKENPROXY_MAX_HISTORY` | `max_history_messages` | `20` | 最大歷史訊息數 |
| `TOKENPROXY_TIMEOUT` | `request_timeout` | `120` | 請求逾時時間（秒） |
| `TOKENPROXY_LOG_LEVEL` | `log_level` | `INFO` | 日誌層級 |

**使用範例：**

```bash
# 透過環境變數配置
export TOKENPROXY_TARGET_URL=https://api.anthropic.com
export TOKENPROXY_PORT=9090
export TOKENPROXY_CACHE_TTL=600
export TOKENPROXY_LOG_LEVEL=DEBUG
tokenproxy
```

### 設定檔

建立 JSON 格式的設定檔：

```json
{
  "target_base_url": "https://api.openai.com",
  "listen_host": "127.0.0.1",
  "listen_port": 8080,
  "optimization_enabled": true,
  "cache_enabled": true,
  "cache_max_size": 1000,
  "cache_ttl": 300,
  "compression_enabled": true,
  "max_history_messages": 20,
  "request_timeout": 120,
  "log_level": "INFO"
}
```

```bash
# 使用設定檔啟動
tokenproxy --config config.json
```

### 統計儀表板

**透過 CLI 查看：**

```bash
tokenproxy --stats http://127.0.0.1:8080
```

**輸出範例：**

```
============================================================
  TokenProxy Statistics Dashboard
============================================================

  Uptime: 2h 15m 30s

  Requests:
    Total:        1,234
    Per Minute:   9
    Errors:       3
    Error Rate:   0.2%

  Cache:
    Hits:         456
    Misses:       778
    Hit Rate:     37.0%

  Compression:
    Compressed:   612
    Rate:         49.6%

  Tokens:
    Input:        2,345,678
    Output:       567,890
    Saved:        890,123
    Savings:      31.5%

  Performance:
    Avg Response: 342.5ms

  Models:
    gpt-4: 800 requests
    gpt-3.5-turbo: 434 requests

============================================================
```

**透過 API 查看：**

```bash
curl http://127.0.0.1:8080/__tokenproxy_stats | python -m json.tool
```

### 內建端點

| 端點 | 方法 | 說明 |
|------|------|------|
| `/__tokenproxy_stats` | GET | 取得即時統計資料（JSON） |
| `/__tokenproxy_health` | GET | 健康檢查，回傳服務狀態 |

### Python SDK 用法

除了命令列，你也可以在 Python 程式碼中直接使用：

```python
from tokenproxy.proxy import TokenProxy
from tokenproxy.config import Config

# 建立自訂配置
config = Config(
    target_base_url="https://api.openai.com",
    listen_port=8080,
    cache_max_size=2000,
    cache_ttl=600,
)

# 建立並啟動代理
proxy = TokenProxy(config)
proxy.start(host="127.0.0.1", port=8080, blocking=False)

# 查看統計
stats = proxy.get_stats()
print(f"Token 節省率: {stats['tokens']['savings_percentage']:.1%}")

# 清空快取
proxy.clear_cache()

# 停止代理
proxy.stop()
```

### 典型使用場景

#### 場景一：開發除錯

```bash
# 啟用 DEBUG 日誌，方便除錯
tokenproxy --target https://api.openai.com --log-level DEBUG
```

#### 場景二：正式環境部署

```bash
# 監聽所有網卡，關閉除錯日誌
tokenproxy --host 0.0.0.0 --port 8080 --log-level WARNING
```

#### 場景三：多實例隔離

```bash
# 實例 1：OpenAI（連接埠 8080）
tokenproxy --target https://api.openai.com --port 8080 &

# 實例 2：Claude（連接埠 8081）
tokenproxy --target https://api.anthropic.com --port 8081 &
```

#### 場景四：純透傳模式

```bash
# 停用所有優化，僅作為代理轉發
tokenproxy --no-optimization --target https://api.openai.com
```

---

## 5. 💡 設計思路與迭代規劃

### 架構設計

TokenProxy 採用**模組化分層架構**，各元件職責清晰、鬆耦合：

```
┌─────────────────────────────────────────────────┐
│                   CLI Layer                      │
│              (argparse 命令列介面)                 │
├─────────────────────────────────────────────────┤
│                 Config Layer                     │
│        (環境變數 / 設定檔 / 命令列參數)            │
├─────────────────────────────────────────────────┤
│                 Proxy Layer                      │
│         (HTTP 代理伺服器 + 請求路由)               │
├──────────┬──────────────┬───────────────────────┤
│  Cache   │ Compressor   │  Stats Tracker        │
│ 語義快取  │ Prompt 壓縮   │  即時統計追蹤器        │
└──────────┴──────────────┴───────────────────────┘
```

### 核心設計原則

1. **透明性優先**：代理層對客戶端完全透明，無需任何代碼修改
2. **漸進式優化**：快取 -> 壓縮 -> 轉發，流水線式處理，每一步都可獨立開關
3. **零外部依賴**：核心功能僅依賴 Python 標準庫（`http.server`、`threading`、`hashlib` 等）
4. **執行緒安全**：所有共享狀態均透過鎖保護，支援並發請求
5. **可觀測性**：內建統計端點，隨時掌握優化效果

### 優化流水線

每個 Chat Completion 請求經過以下處理流程：

```
請求進入 → 解析 Chat 資料 → 產生快取鍵 → 查詢快取
                                        ├── 命中 → 直接返回（記錄統計）
                                        └── 未命中 → Prompt 壓縮 → 轉發到 API
                                                              ├── 成功 → 快取回應 → 返回
                                                              └── 失敗 → 返回錯誤（記錄統計）
```

### Token 估算策略

TokenProxy 採用輕量級估算方法，無需載入分詞器：

- **英文文本**：`字元數 / 4`
- **中文文本**：`字元數 / 1.5`
- **混合文本**：分別計算後求和

### 迭代規劃

#### v1.0.0（目前版本）

- ✅ 透明 HTTP 代理
- ✅ LRU + TTL 語義快取
- ✅ 五重 Prompt 壓縮策略
- ✅ 即時統計儀表板
- ✅ 多配置方式（CLI / 環境變數 / 設定檔）
- ✅ 健康檢查端點

#### v1.1.0（規劃中）

- 🔲 語義相似度快取（基於向量相似度，而非精確匹配）
- 🔲 串流回應快取支援
- 🔲 Prometheus 指標匯出
- 🔲 Web UI 統計儀表板

#### v1.2.0（遠期規劃）

- 🔲 分散式快取支援（Redis 後端）
- 🔲 自適應壓縮策略（基於模型和 Prompt 類型動態調整）
- 🔲 Token 用量告警與預算控制
- 🔲 外掛系統（支援自訂壓縮和快取策略）

---

## 6. 📦 打包與部署指南

### 本地開發安裝

```bash
# 克隆專案
git clone https://github.com/gitstq/TokenProxy.git
cd TokenProxy

# 建立虛擬環境（推薦）
python -m venv venv
source venv/bin/activate  # Linux / macOS
# venv\Scripts\activate   # Windows

# 開發模式安裝
pip install -e ".[dev]"

# 執行測試
pytest

# 執行測試並產生覆蓋率報告
pytest --cov=tokenproxy --cov-report=html
```

### 建構 Distribution 套件

```bash
# 安裝建構工具
pip install build

# 建構 sdist 和 wheel
python -m build

# 建構產物位於 dist/ 目錄
ls dist/
# tokenproxy-1.0.0-py3-none-any.whl
# tokenproxy-1.0.0.tar.gz
```

### Docker 部署

```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY . .

RUN pip install --no-cache-dir -e .

EXPOSE 8080

CMD ["tokenproxy", "--host", "0.0.0.0", "--port", "8080"]
```

```bash
# 建構映像檔
docker build -t tokenproxy:1.0.0 .

# 執行容器
docker run -d \
  --name tokenproxy \
  -p 8080:8080 \
  -e TOKENPROXY_TARGET_URL=https://api.openai.com \
  tokenproxy:1.0.0
```

### Systemd 服務（Linux）

建立服務檔案 `/etc/systemd/system/tokenproxy.service`：

```ini
[Unit]
Description=TokenProxy - LLM Token Optimization Proxy
After=network.target

[Service]
Type=simple
User=tokenproxy
Group=tokenproxy
WorkingDirectory=/opt/tokenproxy
Environment="TOKENPROXY_TARGET_URL=https://api.openai.com"
Environment="TOKENPROXY_PORT=8080"
Environment="TOKENPROXY_LOG_LEVEL=INFO"
ExecStart=/opt/tokenproxy/venv/bin/tokenproxy
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

```bash
# 啟用並啟動服務
sudo systemctl daemon-reload
sudo systemctl enable tokenproxy
sudo systemctl start tokenproxy

# 查看狀態
sudo systemctl status tokenproxy

# 查看日誌
sudo journalctl -u tokenproxy -f
```

### Nginx 反向代理

```nginx
server {
    listen 443 ssl;
    server_name llm-proxy.yourdomain.com;

    ssl_certificate     /path/to/cert.pem;
    ssl_certificate_key /path/to/key.pem;

    location / {
        proxy_pass http://127.0.0.1:8080;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        # SSE 串流回應支援
        proxy_buffering off;
        proxy_cache off;
        proxy_read_timeout 300s;
    }
}
```

---

## 7. 🤝 貢獻指南

我們歡迎並感謝所有形式的貢獻！無論是提交 Bug 報告、功能建議，還是直接提交程式碼。

### 貢獻流程

1. **Fork** 本倉庫到你的 GitHub 帳號
2. **Clone** 你 Fork 的倉庫到本地
3. **建立分支**：`git checkout -b feature/your-feature-name`
4. **開發與測試**：撰寫程式碼並確保所有測試通過
5. **提交程式碼**：`git commit -m "feat: 描述你的變更"`
6. **推送分支**：`git push origin feature/your-feature-name`
7. **提交 PR**：在 GitHub 上建立 Pull Request

### 開發環境搭建

```bash
# 克隆並進入專案
git clone https://github.com/gitstq/TokenProxy.git
cd TokenProxy

# 建立並啟用虛擬環境
python -m venv venv
source venv/bin/activate

# 安裝開發依賴
pip install -e ".[dev]"

# 執行測試
pytest -v
```

### 程式碼規範

- 遵循 **PEP 8** 編碼規範
- 所有公共方法必須包含 **docstring**
- 提交資訊遵循 **Conventional Commits** 格式：
  - `feat:` 新功能
  - `fix:` Bug 修復
  - `docs:` 文件更新
  - `refactor:` 程式碼重構
  - `test:` 測試相關
  - `chore:` 建構/工具變更

### 專案結構

```
TokenProxy/
├── src/
│   └── tokenproxy/
│       ├── __init__.py      # 套件初始化，版本號定義
│       ├── cli.py           # 命令列介面
│       ├── config.py        # 配置管理
│       ├── proxy.py         # 核心代理伺服器
│       ├── cache.py         # 語義快取（LRU + TTL）
│       ├── compressor.py    # Prompt 壓縮引擎
│       └── stats.py         # 即時統計追蹤器
├── tests/
│   ├── test_cache.py        # 快取模組測試
│   ├── test_compressor.py   # 壓縮模組測試
│   ├── test_config.py       # 配置模組測試
│   └── test_stats.py        # 統計模組測試
├── setup.py                 # 安裝腳本
├── pyproject.toml           # 專案元資料
├── LICENSE                  # MIT 許可證
└── README.md                # 專案文件
```

### 回報 Bug

請在 GitHub Issues 中提交 Bug 報告，並盡量包含以下資訊：

- **問題描述**：清晰描述遇到的問題
- **重現步驟**：最小可重現範例
- **環境資訊**：Python 版本、作業系統、TokenProxy 版本
- **日誌輸出**：相關的錯誤日誌或堆疊資訊

---

## 8. 📄 開源協議說明

本專案基於 **MIT License** 開源。

> MIT License
>
> Copyright (c) 2024 TokenProxy Team
>
> Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:
>
> The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.
>
> THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.

**簡而言之：**

- ✅ **允許**：商業使用、個人使用、修改、分發、再授權
- ❌ **不要求**：開源衍生作品、包含原始許可證即可
- ⚠️ **免責**：軟體按「原樣」提供，不提供任何擔保

完整協議文字請查看專案根目錄下的 [LICENSE](LICENSE) 檔案。

---

<p align="center">
  <strong>TokenProxy</strong> &mdash; 讓每一次 LLM 調用都更經濟、更高效
</p>

<p align="center">
  Made with ❤️ by <a href="https://github.com/gitstq/TokenProxy">TokenProxy Team</a>
</p>

---
---

<a id="english"></a>

## Table of Contents

- [1. Introduction](#1-introduction)
- [2. Core Features](#2-core-features)
- [3. Quick Start](#3-quick-start)
- [4. Detailed Usage Guide](#4-detailed-usage-guide)
- [5. Design Philosophy & Roadmap](#5-design-philosophy--roadmap)
- [6. Packaging & Deployment Guide](#6-packaging--deployment-guide)
- [7. Contributing Guide](#7-contributing-guide)
- [8. License](#8-license)

---

## 1. 🎉 Introduction

**TokenProxy** is a **lightweight proxy engine** designed for LLM (Large Language Model) developers. It transparently intercepts and optimizes LLM API requests without modifying any client code, significantly reducing Token consumption and API call costs.

### Why TokenProxy?

When using LLM APIs like OpenAI and Claude, developers often face these pain points:

- **High Token costs**: Repeated Prompts lead to massive redundant Token consumption
- **History message bloat**: Multi-turn conversations accumulate history messages, causing linear Token growth
- **Lack of cost visibility**: Difficult to monitor Token usage and optimization effects in real-time
- **Cumbersome backend switching**: Different LLM providers have varying API formats with high switching costs

TokenProxy provides an all-in-one solution through **transparent proxy + semantic cache + Prompt compression + real-time statistics**.

### How It Works

```
Client → TokenProxy (Local Proxy) → LLM API (OpenAI / Claude / ...)
                    │
                    ├── 🔍 Semantic Cache: Return directly on hit, skip API call
                    ├── 🗜️ Prompt Compression: Dedup, truncate, normalize
                    └── 📊 Real-time Stats: Track Token consumption and savings
```

---

## 2. ✨ Core Features

### 🔌 Transparent Proxy

- **Zero intrusion**: Intercepts OpenAI, Claude and other LLM API requests, **no client code changes needed**
- **Full protocol support**: Complete proxying of `GET`, `POST`, `PUT`, `DELETE`, `PATCH` and other HTTP methods
- **Streaming compatible**: Supports SSE streaming output passthrough
- **Health check**: Built-in `/__tokenproxy_health` health check endpoint

### 🧠 Semantic Cache

- **LRU eviction policy**: High-performance LRU cache based on `OrderedDict`, automatically evicting least-recently-used entries when capacity is reached
- **TTL expiration**: Each cache entry supports independent TTL (default: 300 seconds) with automatic cleanup
- **SHA-256 exact matching**: Generates cache keys based on `model`, `messages`, `temperature`, `tools`, and `stream` fields
- **Thread-safe**: Built-in `threading.Lock` ensures concurrency safety

### 🗜️ Prompt Compression

Five optimization strategies, applied progressively:

| Strategy | Description |
|----------|-------------|
| **System message deduplication** | Removes duplicate system instructions, keeping only the last occurrence |
| **History truncation** | Retains system messages + most recent N messages (default: 20) |
| **Whitespace normalization** | Merges excessive newlines and spaces |
| **Redundant context removal** | Detects and removes adjacent duplicate messages |
| **Code block deduplication** | Removes duplicate code blocks within the same message |

### 📊 Real-time Statistics

View in real-time via the built-in `/__tokenproxy_stats` endpoint or CLI commands:

- **Token savings rate**: Ratio of Tokens saved through cache hits + compression
- **Cache hit rate**: Cache hits / total queries
- **Request frequency**: Requests per minute (RPM)
- **Response time**: Average response latency (milliseconds)
- **Per-model statistics**: Independent request counts and Token consumption per model
- **Error rate**: Request failure ratio monitoring

### 🌐 Multi-Backend Support

- **OpenAI**: `https://api.openai.com`
- **Claude (Anthropic)**: `https://api.anthropic.com`
- **Local models**: Any service compatible with the OpenAI API format (e.g., Ollama, vLLM)
- **Custom endpoints**: Point to any LLM API address via the `--target` parameter

### ⚙️ Flexible Configuration

Supports three configuration methods, in order of priority (highest to lowest):

1. **Command-line arguments**: `tokenproxy --port 9090 --no-cache`
2. **Environment variables**: `TOKENPROXY_PORT=9090 TOKENPROXY_CACHE_ENABLED=false`
3. **Configuration file**: JSON format config file, specified via `--config`

---

## 3. 🚀 Quick Start

### Prerequisites

- **Python 3.8+** (tested on 3.8 ~ 3.12)
- **pip** package manager
- **Network access**: Ability to reach target LLM APIs

### Installation

```bash
# Clone the project
git clone https://github.com/gitstq/TokenProxy.git
cd TokenProxy

# Install in development mode (recommended)
pip install -e .

# Install optional dependencies (httpx high-performance HTTP client)
pip install -e ".[httpx]"

# Install development dependencies (testing and coverage)
pip install -e ".[dev]"
```

### Four Steps to Get Started

```bash
# Step 1: Start the proxy (defaults to OpenAI API, listening on port 8080)
tokenproxy --target https://api.openai.com --port 8080

# Step 2: Point your API requests to the proxy address
# Original: https://api.openai.com/v1/chat/completions
# Changed:  http://127.0.0.1:8080/v1/chat/completions

# Step 3: Use your LLM application normally, TokenProxy optimizes automatically

# Step 4: View real-time statistics
tokenproxy --stats http://127.0.0.1:8080
```

### Startup Output

```
╔══════════════════════════════════════════════════════╗
║           TokenProxy v1.0.0                          ║
║   Lightweight LLM Token Optimization Proxy Engine    ║
╠══════════════════════════════════════════════════════╣
║  Target:    https://api.openai.com                   ║
║  Listen:    http://127.0.0.1:8080                    ║
║  Cache:     ON (max=1000, ttl=300s)                  ║
║  Compress:  ON (max_history=20)                      ║
║  Stats:     http://127.0.0.1:8080/__tokenproxy_stats ║
╚══════════════════════════════════════════════════════╝
```

---

## 4. 📖 Detailed Usage Guide

### Complete Command-Line Arguments

#### 🖥️ Server Settings

```bash
# Specify listen address and port
tokenproxy --host 0.0.0.0 --port 9090

# Specify target LLM API
tokenproxy --target https://api.anthropic.com

# Set request timeout (seconds)
tokenproxy --timeout 60
```

#### 🎛️ Optimization Settings

```bash
# Disable all optimizations (passthrough mode)
tokenproxy --no-optimization

# Disable cache only
tokenproxy --no-cache

# Disable Prompt compression only
tokenproxy --no-compression

# Customize cache size and TTL
tokenproxy --cache-size 2000 --cache-ttl 600

# Set maximum history messages
tokenproxy --max-history 50
```

#### 🔧 Utility Commands

```bash
# View version
tokenproxy --version

# View help
tokenproxy --help

# View statistics from a running proxy
tokenproxy --stats http://127.0.0.1:8080

# Export current configuration to a file
tokenproxy --save-config my_config.json

# Load from configuration file
tokenproxy --config my_config.json

# Set log level
tokenproxy --log-level DEBUG
```

### Environment Variable Configuration

All environment variables use the `TOKENPROXY_` prefix:

| Environment Variable | Config Key | Default | Description |
|---------------------|------------|---------|-------------|
| `TOKENPROXY_TARGET_URL` | `target_base_url` | `https://api.openai.com` | Target API URL |
| `TOKENPROXY_HOST` | `listen_host` | `127.0.0.1` | Listen address |
| `TOKENPROXY_PORT` | `listen_port` | `8080` | Listen port |
| `TOKENPROXY_OPTIMIZATION` | `optimization_enabled` | `true` | Enable optimization |
| `TOKENPROXY_CACHE_ENABLED` | `cache_enabled` | `true` | Enable cache |
| `TOKENPROXY_CACHE_MAX_SIZE` | `cache_max_size` | `1000` | Maximum cache entries |
| `TOKENPROXY_CACHE_TTL` | `cache_ttl` | `300` | Cache TTL (seconds) |
| `TOKENPROXY_COMPRESSION` | `compression_enabled` | `true` | Enable compression |
| `TOKENPROXY_MAX_HISTORY` | `max_history_messages` | `20` | Maximum history messages |
| `TOKENPROXY_TIMEOUT` | `request_timeout` | `120` | Request timeout (seconds) |
| `TOKENPROXY_LOG_LEVEL` | `log_level` | `INFO` | Log level |

**Example:**

```bash
# Configure via environment variables
export TOKENPROXY_TARGET_URL=https://api.anthropic.com
export TOKENPROXY_PORT=9090
export TOKENPROXY_CACHE_TTL=600
export TOKENPROXY_LOG_LEVEL=DEBUG
tokenproxy
```

### Configuration File

Create a JSON configuration file:

```json
{
  "target_base_url": "https://api.openai.com",
  "listen_host": "127.0.0.1",
  "listen_port": 8080,
  "optimization_enabled": true,
  "cache_enabled": true,
  "cache_max_size": 1000,
  "cache_ttl": 300,
  "compression_enabled": true,
  "max_history_messages": 20,
  "request_timeout": 120,
  "log_level": "INFO"
}
```

```bash
# Start with configuration file
tokenproxy --config config.json
```

### Statistics Dashboard

**Via CLI:**

```bash
tokenproxy --stats http://127.0.0.1:8080
```

**Example Output:**

```
============================================================
  TokenProxy Statistics Dashboard
============================================================

  Uptime: 2h 15m 30s

  Requests:
    Total:        1,234
    Per Minute:   9
    Errors:       3
    Error Rate:   0.2%

  Cache:
    Hits:         456
    Misses:       778
    Hit Rate:     37.0%

  Compression:
    Compressed:   612
    Rate:         49.6%

  Tokens:
    Input:        2,345,678
    Output:       567,890
    Saved:        890,123
    Savings:      31.5%

  Performance:
    Avg Response: 342.5ms

  Models:
    gpt-4: 800 requests
    gpt-3.5-turbo: 434 requests

============================================================
```

**Via API:**

```bash
curl http://127.0.0.1:8080/__tokenproxy_stats | python -m json.tool
```

### Built-in Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/__tokenproxy_stats` | GET | Get real-time statistics (JSON) |
| `/__tokenproxy_health` | GET | Health check, returns service status |

### Python SDK Usage

Beyond the command line, you can use TokenProxy directly in Python code:

```python
from tokenproxy.proxy import TokenProxy
from tokenproxy.config import Config

# Create custom configuration
config = Config(
    target_base_url="https://api.openai.com",
    listen_port=8080,
    cache_max_size=2000,
    cache_ttl=600,
)

# Create and start the proxy
proxy = TokenProxy(config)
proxy.start(host="127.0.0.1", port=8080, blocking=False)

# View statistics
stats = proxy.get_stats()
print(f"Token savings: {stats['tokens']['savings_percentage']:.1%}")

# Clear cache
proxy.clear_cache()

# Stop proxy
proxy.stop()
```

### Common Use Cases

#### Use Case 1: Development & Debugging

```bash
# Enable DEBUG logging for easier debugging
tokenproxy --target https://api.openai.com --log-level DEBUG
```

#### Use Case 2: Production Deployment

```bash
# Listen on all interfaces, disable debug logging
tokenproxy --host 0.0.0.0 --port 8080 --log-level WARNING
```

#### Use Case 3: Multi-Instance Isolation

```bash
# Instance 1: OpenAI (port 8080)
tokenproxy --target https://api.openai.com --port 8080 &

# Instance 2: Claude (port 8081)
tokenproxy --target https://api.anthropic.com --port 8081 &
```

#### Use Case 4: Passthrough Mode

```bash
# Disable all optimizations, act as a pure proxy
tokenproxy --no-optimization --target https://api.openai.com
```

---

## 5. 💡 Design Philosophy & Roadmap

### Architecture Design

TokenProxy adopts a **modular layered architecture** with clear separation of concerns:

```
┌─────────────────────────────────────────────────┐
│                   CLI Layer                      │
│              (argparse CLI interface)             │
├─────────────────────────────────────────────────┤
│                 Config Layer                     │
│        (Env vars / Config file / CLI args)       │
├─────────────────────────────────────────────────┤
│                 Proxy Layer                      │
│         (HTTP proxy server + request routing)    │
├──────────┬──────────────┬───────────────────────┤
│  Cache   │ Compressor   │  Stats Tracker        │
│ Semantic │ Prompt       │  Real-time            │
│ Cache    │ Compression  │  Statistics           │
└──────────┴──────────────┴───────────────────────┘
```

### Core Design Principles

1. **Transparency first**: The proxy layer is completely transparent to clients, requiring zero code changes
2. **Progressive optimization**: Cache -> Compress -> Forward, pipeline processing with each step independently toggleable
3. **Zero external dependencies**: Core functionality relies only on Python standard library (`http.server`, `threading`, `hashlib`, etc.)
4. **Thread safety**: All shared state is protected by locks, supporting concurrent requests
5. **Observability**: Built-in statistics endpoint for real-time optimization monitoring

### Optimization Pipeline

Each Chat Completion request goes through the following processing flow:

```
Request In → Parse Chat Data → Generate Cache Key → Query Cache
                                                        ├── Hit → Return directly (record stats)
                                                        └── Miss → Prompt Compression → Forward to API
                                                                              ├── Success → Cache response → Return
                                                                              └── Failure → Return error (record stats)
```

### Token Estimation Strategy

TokenProxy uses a lightweight estimation method without loading a tokenizer:

- **English text**: `character count / 4`
- **CJK text**: `character count / 1.5`
- **Mixed text**: Calculate separately and sum

### Roadmap

#### v1.0.0 (Current Release)

- ✅ Transparent HTTP proxy
- ✅ LRU + TTL semantic cache
- ✅ Five-layer Prompt compression strategies
- ✅ Real-time statistics dashboard
- ✅ Multiple configuration methods (CLI / Env vars / Config file)
- ✅ Health check endpoint

#### v1.1.0 (Planned)

- 🔲 Semantic similarity cache (vector-based, not exact match)
- 🔲 Streaming response cache support
- 🔲 Prometheus metrics export
- 🔲 Web UI statistics dashboard

#### v1.2.0 (Long-term)

- 🔲 Distributed cache support (Redis backend)
- 🔲 Adaptive compression strategies (dynamic adjustment based on model and Prompt type)
- 🔲 Token usage alerts and budget control
- 🔲 Plugin system (custom compression and cache strategies)

---

## 6. 📦 Packaging & Deployment Guide

### Local Development Setup

```bash
# Clone the project
git clone https://github.com/gitstq/TokenProxy.git
cd TokenProxy

# Create a virtual environment (recommended)
python -m venv venv
source venv/bin/activate  # Linux / macOS
# venv\Scripts\activate   # Windows

# Install in development mode
pip install -e ".[dev]"

# Run tests
pytest

# Run tests with coverage report
pytest --cov=tokenproxy --cov-report=html
```

### Building Distribution Packages

```bash
# Install build tools
pip install build

# Build sdist and wheel
python -m build

# Build artifacts are in the dist/ directory
ls dist/
# tokenproxy-1.0.0-py3-none-any.whl
# tokenproxy-1.0.0.tar.gz
```

### Docker Deployment

```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY . .

RUN pip install --no-cache-dir -e .

EXPOSE 8080

CMD ["tokenproxy", "--host", "0.0.0.0", "--port", "8080"]
```

```bash
# Build image
docker build -t tokenproxy:1.0.0 .

# Run container
docker run -d \
  --name tokenproxy \
  -p 8080:8080 \
  -e TOKENPROXY_TARGET_URL=https://api.openai.com \
  tokenproxy:1.0.0
```

### Systemd Service (Linux)

Create a service file at `/etc/systemd/system/tokenproxy.service`:

```ini
[Unit]
Description=TokenProxy - LLM Token Optimization Proxy
After=network.target

[Service]
Type=simple
User=tokenproxy
Group=tokenproxy
WorkingDirectory=/opt/tokenproxy
Environment="TOKENPROXY_TARGET_URL=https://api.openai.com"
Environment="TOKENPROXY_PORT=8080"
Environment="TOKENPROXY_LOG_LEVEL=INFO"
ExecStart=/opt/tokenproxy/venv/bin/tokenproxy
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

```bash
# Enable and start the service
sudo systemctl daemon-reload
sudo systemctl enable tokenproxy
sudo systemctl start tokenproxy

# Check status
sudo systemctl status tokenproxy

# View logs
sudo journalctl -u tokenproxy -f
```

### Nginx Reverse Proxy

```nginx
server {
    listen 443 ssl;
    server_name llm-proxy.yourdomain.com;

    ssl_certificate     /path/to/cert.pem;
    ssl_certificate_key /path/to/key.pem;

    location / {
        proxy_pass http://127.0.0.1:8080;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        # SSE streaming response support
        proxy_buffering off;
        proxy_cache off;
        proxy_read_timeout 300s;
    }
}
```

---

## 7. 🤝 Contributing Guide

We welcome and appreciate all forms of contribution! Whether it's submitting Bug reports, feature suggestions, or direct code submissions.

### Contribution Workflow

1. **Fork** this repository to your GitHub account
2. **Clone** your forked repository locally
3. **Create a branch**: `git checkout -b feature/your-feature-name`
4. **Develop and test**: Write code and ensure all tests pass
5. **Commit**: `git commit -m "feat: describe your changes"`
6. **Push**: `git push origin feature/your-feature-name`
7. **Submit PR**: Create a Pull Request on GitHub

### Development Environment Setup

```bash
# Clone and enter the project
git clone https://github.com/gitstq/TokenProxy.git
cd TokenProxy

# Create and activate virtual environment
python -m venv venv
source venv/bin/activate

# Install development dependencies
pip install -e ".[dev]"

# Run tests
pytest -v
```

### Code Standards

- Follow **PEP 8** coding standards
- All public methods must include **docstrings**
- Commit messages follow the **Conventional Commits** format:
  - `feat:` New feature
  - `fix:` Bug fix
  - `docs:` Documentation update
  - `refactor:` Code refactoring
  - `test:` Testing related
  - `chore:` Build/tooling changes

### Project Structure

```
TokenProxy/
├── src/
│   └── tokenproxy/
│       ├── __init__.py      # Package init, version definition
│       ├── cli.py           # Command-line interface
│       ├── config.py        # Configuration management
│       ├── proxy.py         # Core proxy server
│       ├── cache.py         # Semantic cache (LRU + TTL)
│       ├── compressor.py    # Prompt compression engine
│       └── stats.py         # Real-time statistics tracker
├── tests/
│   ├── test_cache.py        # Cache module tests
│   ├── test_compressor.py   # Compression module tests
│   ├── test_config.py       # Configuration module tests
│   └── test_stats.py        # Statistics module tests
├── setup.py                 # Installation script
├── pyproject.toml           # Project metadata
├── LICENSE                  # MIT License
└── README.md                # Project documentation
```

### Reporting Bugs

Please submit Bug reports in GitHub Issues and include the following information when possible:

- **Problem description**: Clear description of the issue
- **Reproduction steps**: Minimal reproducible example
- **Environment info**: Python version, OS, TokenProxy version
- **Log output**: Relevant error logs or stack traces

---

## 8. 📄 License

This project is licensed under the **MIT License**.

> MIT License
>
> Copyright (c) 2024 TokenProxy Team
>
> Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:
>
> The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.
>
> THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.

**In short:**

- ✅ **Allowed**: Commercial use, personal use, modification, distribution, sublicensing
- ❌ **Not required**: Open-source derivative works, just include the original license
- ⚠️ **Disclaimer**: Software is provided "as is" without any warranty

For the full license text, please see the [LICENSE](LICENSE) file in the project root.

---

<p align="center">
  <strong>TokenProxy</strong> &mdash; Making every LLM call more economical and efficient
</p>

<p align="center">
  Made with ❤️ by <a href="https://github.com/gitstq/TokenProxy">TokenProxy Team</a>
</p>
