每次开一个新终端时，环境默认是 (base)，你得手动切换到 (gar310)：
micromamba activate gar310


如何退出环境？
micromamba deactivate
# 或 conda deactivate

查看内存总量和使用情况
free -h


实时监控内存（类似任务管理器）
htop

查看磁盘空间
df -h /


openai apikey环境变量设置
export OPENAI_API_KEY="your-openai-api-key-here"


检查是否设置好
echo $OPENAI_API_KEY


使用siliconflow。服务器拉取不到openai的服务，因为网络问题。
export OPENAI_API_KEY=
export OPENAI_BASE_URL=https://api.siliconflow.cn/v1
export LLM_MODEL=deepseek-chat

重新设置llm，防止读取不到openai模型
export OPENAI_BASE_URL=https://api.siliconflow.cn/v1
export OPENAI_API_KEY=your-api-key-here
export LLM_MODEL=deepseek-v3


清除环境变量：
unset OPENAI_API_KEY
unset OPENAI_BASE_URL
unset LLM_MODEL



export OPENAI_API_KEY=your-openai-api-key-here
export OPENAI_BASE_URL=https://api.openai.com/v1
export LLM_MODEL=gpt-4o-mini