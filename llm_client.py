"""
LLM客户端 - 支持多Provider（Claude/DeepSeek/OpenAI）
"""
import os
from typing import Optional, Dict, Any
from abc import ABC, abstractmethod


class LLMProvider(ABC):
    """LLM Provider基类"""

    @abstractmethod
    def generate(self, prompt: str, **kwargs) -> str:
        """生成回复"""
        pass


class DeepSeekProvider(LLMProvider):
    """DeepSeek API Provider"""

    def __init__(self, api_key: str, base_url: str = "https://api.deepseek.com"):
        self.api_key = api_key
        self.base_url = base_url

    def generate(self, prompt: str, **kwargs) -> str:
        """调用DeepSeek API"""
        import requests

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        data = {
            "model": kwargs.get("model", "deepseek-chat"),
            "messages": [{"role": "user", "content": prompt}],
            "temperature": kwargs.get("temperature", 0.7),
            "max_tokens": kwargs.get("max_tokens", 4096)
        }

        response = requests.post(
            f"{self.base_url}/chat/completions",
            headers=headers,
            json=data,
            timeout=120
        )

        if response.status_code != 200:
            raise Exception(f"API Error: {response.status_code} - {response.text}")

        return response.json()["choices"][0]["message"]["content"]


class OpenAIProvider(LLMProvider):
    """OpenAI API Provider"""

    def __init__(self, api_key: str, base_url: str = "https://api.openai.com/v1"):
        self.api_key = api_key
        self.base_url = base_url

    def generate(self, prompt: str, **kwargs) -> str:
        """调用OpenAI API"""
        import requests

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        data = {
            "model": kwargs.get("model", "gpt-4"),
            "messages": [{"role": "user", "content": prompt}],
            "temperature": kwargs.get("temperature", 0.7),
            "max_tokens": kwargs.get("max_tokens", 4096)
        }

        response = requests.post(
            f"{self.base_url}/chat/completions",
            headers=headers,
            json=data,
            timeout=120
        )

        if response.status_code != 200:
            raise Exception(f"API Error: {response.status_code} - {response.text}")

        return response.json()["choices"][0]["message"]["content"]


class ClaudeProvider(LLMProvider):
    """Claude API Provider"""

    def __init__(self, api_key: str):
        self.api_key = api_key

    def generate(self, prompt: str, **kwargs) -> str:
        """调用Claude API"""
        import anthropic

        client = anthropic.Anthropic(api_key=self.api_key)

        message = client.messages.create(
            model=kwargs.get("model", "claude-opus-4-6"),
            max_tokens=kwargs.get("max_tokens", 4096),
            temperature=kwargs.get("temperature", 0.7),
            messages=[{"role": "user", "content": prompt}]
        )

        return message.content[0].text


class LLMClient:
    """LLM客户端 - 统一接口"""

    PROVIDERS = {
        "deepseek": DeepSeekProvider,
        "openai": OpenAIProvider,
        "claude": ClaudeProvider
    }

    def __init__(self, provider: str = "deepseek", api_key: str = "", **kwargs):
        """
        初始化LLM客户端

        Args:
            provider: 提供商 - deepseek/openai/claude
            api_key: API密钥
        """
        if provider not in self.PROVIDERS:
            raise ValueError(f"不支持的Provider: {provider}")

        provider_class = self.PROVIDERS[provider]
        self.provider = provider_class(api_key, **kwargs)

    def generate(self, prompt: str, **kwargs) -> str:
        """生成回复"""
        return self.provider.generate(prompt, **kwargs)

    def generate_structured(self, prompt: str, schema: dict, **kwargs) -> dict:
        """
        生成结构化输出（通过prompt约束）

        Args:
            prompt: 提示词
            schema: 期望的输出结构描述
            **kwargs: 其他参数

        Returns:
            解析后的字典
        """
        # 在prompt中嵌入JSON输出要求
        structured_prompt = prompt + f"\n\n请严格按照以下JSON格式输出，不要包含其他内容：\n{schema}"

        response = self.generate(structured_prompt, **kwargs)

        # 尝试解析JSON
        import json
        try:
            # 尝试提取JSON块
            if "```json" in response:
                json_str = response.split("```json")[1].split("```")[0]
            elif "```" in response:
                json_str = response.split("```")[1].split("```")[0]
            else:
                # 尝试直接解析
                json_str = response.strip()

            return json.loads(json_str)
        except:
            return {"raw": response}


# 全局默认客户端（需配置）
_default_client: Optional[LLMClient] = None


def configure_llm(provider: str, api_key: str, **kwargs):
    """配置全局LLM客户端"""
    global _default_client
    _default_client = LLMClient(provider=provider, api_key=api_key, **kwargs)
    print(f"[✓] LLM客户端已配置: {provider}")


def get_llm_client() -> Optional[LLMClient]:
    """获取全局LLM客户端"""
    return _default_client


def isConfigured() -> bool:
    """检查是否已配置"""
    return _default_client is not None
