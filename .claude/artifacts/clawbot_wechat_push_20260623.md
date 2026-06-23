# ClawBot 微信推送 - 任务总结

## 目标
为 AI 资讯爬虫项目增加通过 OpenClaw 向微信 ClawBot 推送消息的能力。

## 核心发现

### wechat-access 通道的架构限制

通过深度分析 OpenClaw Gateway 源码和日志，发现：

1. **`wechat-access` 插件依赖 Windows QQ/腾讯通客户端**  
   插件 WebSocket URL：`wss://mmgrcalltoken.3g.qq.com/agentwss`  
   需要腾讯生态客户端在线才能建立连接，纯 Python 无法模拟。

2. **正确的 Python → Gateway 调用方式**  
   不能直接 WebSocket 连接（协议不兼容）。正确方式是 `subprocess` 调用 `openclaw message send`。  
   **Windows 关键**：必须用 `["cmd", "/c", "openclaw", ...]`，直接用 `["openclaw"]` 会报 `FileNotFoundError`（.cmd 扩展名需要 cmd.exe 处理）。

3. **`openclaw message send --channel wechat-access` 可行**  
   虽然官方帮助文档的 channel 列表不含 wechat-access，但运行时确实支持。

## 实现方案

### 推送器架构
```
main.py
  └─ ClawBotPusher.push_text(text)
       ├─ 优先: subprocess → openclaw message send → wechat-access
       └─ 降级: 企业微信 Webhook（当 wechat-access 无连接时）
```

### 文件变更
| 文件 | 变更 |
|------|------|
| `clawbot_pusher.py` | 重写，完整推送器类，自动降级逻辑 |
| `clawbot_bridge.py` | 重写，subprocess 调用 openclaw 的核心函数 |
| `config.py` | 已完善（无需修改） |
| `main.py` | `--clawbot` 和 `--clawbot-only` 参数已就绪 |

### 使用方式
```bash
# 只推微信（无连接时降级到企业微信）
python main.py --clawbot-only

# 同时推企业微信 + 微信
python main.py --clawbot

# 单独测试 ClawBot 推送器
python clawbot_bridge.py --test

# 启动 HTTP 中转服务器
python clawbot_bridge.py --serve
# POST http://127.0.0.1:7042/send {"text": "..."}
```

## 测试结果
✅ 端到端测试通过：收集 9 篇 AI 资讯（RadarAI 3、量子位 4、Analytics Insight 2）  
✅ 推送器降级逻辑验证：wechat-access 无连接 → 自动降级企业微信 → 推送成功  
✅ `python main.py --clawbot-only --date 2026-06-22` 全流程正常运行

## 待解事项
- wechat-access 通道需 Windows QQ/腾讯通在线才能直推微信
- 若需真正直推微信（非降级），需要确保系统上运行了兼容的腾讯客户端
