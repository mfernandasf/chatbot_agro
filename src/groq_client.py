import base64
from groq import Groq
from src import config


def get_client() -> Groq:
    if not config.GROQ_API_KEY:
        raise RuntimeError(
            "GROQ_API_KEY não encontrada. Defina-a no arquivo .env "
            "(veja .env.example)."
        )
    return Groq(api_key=config.GROQ_API_KEY)


def chat_completion(messages: list[dict], model: str = config.TEXT_MODEL,
                     temperature: float = config.TEMPERATURE,
                     max_tokens: int = config.MAX_TOKENS) -> str:
    """Chamada padrão de texto -> texto."""
    client = get_client()
    response = client.chat.completions.create(
        model=model,
        messages=messages,
        temperature=temperature,
        max_tokens=max_tokens,
    )
    return response.choices[0].message.content


def image_to_data_url(image_bytes: bytes, mime_type: str = "image/jpeg") -> str:
    encoded = base64.b64encode(image_bytes).decode("utf-8")
    return f"data:{mime_type};base64,{encoded}"


def analyze_image(image_bytes: bytes, prompt: str, mime_type: str = "image/jpeg") -> str:
    """
    Envia uma imagem + instrução de texto para o modelo multimodal da Groq.
    O modelo de visão processa a imagem (encoder visual) e gera uma resposta
    em linguagem natural (decoder), em uma única chamada de API.
    """
    client = get_client()
    data_url = image_to_data_url(image_bytes, mime_type)

    response = client.chat.completions.create(
        model=config.VISION_MODEL,
        messages=[
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": data_url}},
                ],
            }
        ],
        temperature=0.3,
        max_tokens=config.MAX_TOKENS,
    )
    return response.choices[0].message.content