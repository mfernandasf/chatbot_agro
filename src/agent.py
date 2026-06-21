from src import config, prompts, groq_client
from src.rag import KnowledgeBase, format_context

_kb = KnowledgeBase() 


def is_on_topic(question: str) -> bool:
    """
    Agente guardião: usa um modelo pequeno e rápido para classificar se a
    pergunta tem relação com agricultura. Funciona como uma segunda camada
    de segurança além da instrução no prompt do modelo principal.
    """
    guard_messages = [
        {
            "role": "system",
            "content": (
                "Você classifica perguntas. Responda APENAS com 'SIM' se a "
                "pergunta tiver qualquer relação com agricultura, plantio, "
                "lavoura, solo, pragas, doenças de plantas, irrigação, "
                "pecuária ou clima para a lavoura. Responda APENAS com 'NAO' "
                "caso contrário. Considere também saudações curtas (oi, "
                "bom dia, obrigado) como 'SIM', pois fazem parte da "
                "conversa normal com o assistente agrícola."
            ),
        },
        {"role": "user", "content": question},
    ]
    try:
        result = groq_client.chat_completion(
            guard_messages, model=config.GUARD_MODEL, temperature=0.0, max_tokens=5
        )
        return "sim" in result.strip().lower()
    except Exception:
        # Em caso de falha do guard, não bloqueia o usuário — deixa o
        # modelo principal decidir, já que o prompt dele também tem a regra.
        return True


def build_messages(history: list[dict], user_question: str,
                    time_period: str | None = None) -> list[dict]:
    """Monta a lista de mensagens (system + memória + pergunta atual + RAG)."""
    system_prompt = prompts.build_system_prompt(time_period)

    retrieved = _kb.retrieve(user_question)
    rag_context = format_context(retrieved)

    messages = [{"role": "system", "content": system_prompt}]

    # Memória de curto prazo: histórico recente da conversa
    trimmed_history = history[-config.MAX_HISTORY_MESSAGES:]
    messages.extend(trimmed_history)

    # Pergunta atual, com o contexto de RAG anexado (quando existir)
    if rag_context:
        content = f"{user_question}\n\n---\n{rag_context}"
    else:
        content = user_question

    messages.append({"role": "user", "content": content})
    return messages


def answer_question(history: list[dict], user_question: str,
                     time_period: str | None = None) -> str:
    """Ponto de entrada principal usado pela interface Streamlit."""
    if not is_on_topic(user_question):
        return (
            "Eu sou especializado apenas em agricultura 🌱 — posso ajudar "
            "com dúvidas sobre plantio, solo, pragas, doenças, irrigação, "
            "adubação e manejo da lavoura. Pode reformular sua pergunta "
            "dentro desse tema?"
        )

    messages = build_messages(history, user_question, time_period)
    return groq_client.chat_completion(messages)


def analyze_plantation_image(image_bytes: bytes, user_note: str = "",
                              mime_type: str = "image/jpeg") -> str:
    """Agente de visão: analisa foto de plantação/solo em busca de
    doenças, pragas ou condições do solo."""
    prompt = prompts.IMAGE_ANALYSIS_PROMPT
    if user_note.strip():
        prompt += f"\n\nObservação adicional do agricultor: {user_note.strip()}"
    return groq_client.analyze_image(image_bytes, prompt, mime_type)