"""AI 服务配置。

所有敏感信息（API Key）都从环境变量读取，绝不写进代码。
本地开发可在 PowerShell 里临时设置：
    $env:AI_API_KEY = "sk-xxxx"
部署时在平台的 Environment Variables 里配置。
"""

import os

# 大模型服务的密钥（必填，缺失时接口会返回明确错误而不是崩溃）
AI_API_KEY = os.getenv("AI_API_KEY", "")

# 接口地址：任何兼容 OpenAI 接口的服务都可以
# 阿里云百炼(DashScope): https://dashscope.aliyuncs.com/compatible-mode/v1
# DeepSeek:              https://api.deepseek.com/v1
# 本地 Ollama:           http://localhost:11434/v1
AI_BASE_URL = os.getenv("AI_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1")

# 模型名称
AI_MODEL = os.getenv("AI_MODEL", "qwen-plus")

# 单次回复的最大 token 数
AI_MAX_TOKENS = int(os.getenv("AI_MAX_TOKENS", "1024"))

# 是否把对话记录写入 ai_chat 表（仅对已登录用户生效）
AI_SAVE_HISTORY = os.getenv("AI_SAVE_HISTORY", "true").lower() in ("1", "true", "yes")
