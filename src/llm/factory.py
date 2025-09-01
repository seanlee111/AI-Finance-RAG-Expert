# src/llm/factory.py
import os
import requests
import json
from typing import List, Dict, Any

class BaseLLM:
    def generate(self, messages: List[Dict[str, str]], system_prompt: str = "", temperature: float = 0.7, max_tokens: int = 512) -> str:
        raise NotImplementedError


class OpenAICompatibleLLM(BaseLLM):
    """
    OpenAI API 兼容模式的 Provider（OpenAI, DashScope, Moonshot, Ark, DeepSeek 都支持这种模式）
    """
    def __init__(self, api_key: str, base_url: str, model: str):
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.model = model

    def generate(self, messages: List[Dict[str, str]], system_prompt: str = "", temperature: float = 0.7, max_tokens: int = 512) -> str:
        if system_prompt:
            messages = [{"role": "system", "content": system_prompt}] + messages

        url = f"{self.base_url}/chat/completions"
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }

        resp = requests.post(url, headers=headers, data=json.dumps(payload), timeout=60)
        if resp.status_code != 200:
            return f"[LLM ERROR] {resp.status_code}: {resp.text}"
        data = resp.json()
        return data["choices"][0]["message"]["content"]


class OllamaLLM(BaseLLM):
    """
    本地 Ollama 推理
    """
    def __init__(self, base_url: str, model: str):
        self.base_url = base_url.rstrip("/")
        self.model = model

    def generate(self, messages: List[Dict[str, str]], system_prompt: str = "", temperature: float = 0.7, max_tokens: int = 512) -> str:
        # 将 messages 拼接成 prompt
        prompt_parts = []
        if system_prompt:
            prompt_parts.append(f"[System]\n{system_prompt}")
        for m in messages:
            prompt_parts.append(f"[{m['role'].capitalize()}]\n{m['content']}")
        prompt = "\n\n".join(prompt_parts)

        url = f"{self.base_url}/api/generate"
        payload = {"model": self.model, "prompt": prompt, "options": {"temperature": temperature}}
        resp = requests.post(url, data=json.dumps(payload), timeout=60)
        if resp.status_code != 200:
            return f"[Ollama ERROR] {resp.status_code}: {resp.text}"
        text = ""
        for line in resp.text.strip().split("\n"):
            try:
                obj = json.loads(line)
                if "response" in obj:
                    text += obj["response"]
            except:
                continue
        return text.strip()


class DummyLLM(BaseLLM):
    """
    无 LLM 模式：仅返回检索结果
    """
    def generate(self, messages: List[Dict[str, str]], system_prompt: str = "", temperature: float = 0.7, max_tokens: int = 512) -> str:
        return "[LLM DISABLED]"


def create_from_env() -> BaseLLM:
    provider = os.getenv("LLM_PROVIDER", "none").lower()
    model = os.getenv("LLM_MODEL", "gpt-4o-mini")
    temperature = float(os.getenv("LLM_TEMPERATURE", "0.7"))
    max_tokens = int(os.getenv("LLM_MAX_TOKENS", "512"))

    if provider in ["openai", "deepseek", "dashscope", "zhipu", "moonshot", "ark"]:
        api_key = (
            os.getenv("OPENAI_API_KEY")
            or os.getenv("DEEPSEEK_API_KEY")
            or os.getenv("DASHSCOPE_API_KEY")
            or os.getenv("ZHIPU_API_KEY")
            or os.getenv("MOONSHOT_API_KEY")
            or os.getenv("ARK_API_KEY")
        )
        base_url = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
        if not api_key:
            print("[factory] No API key found, fallback to DummyLLM")
            return DummyLLM()
        return OpenAICompatibleLLM(api_key, base_url, model)

    elif provider == "ollama":
        base_url = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434")
        return OllamaLLM(base_url, model)

    else:
        print("[factory] LLM disabled, only retrieval results will be shown.")
        return DummyLLM()
