import streamlit as st

from src import agent, prompts, config

st.set_page_config(page_title="AgroBot 🌾", page_icon="🌾", layout="centered")

if "messages" not in st.session_state:
    st.session_state.messages = []  

if "display_messages" not in st.session_state:
    st.session_state.display_messages = [] 

with st.sidebar:
    st.title("🌾 AgroBot")
    st.caption("Assistente virtual para agricultores")

    st.markdown("### ⏰ Período do dia")
    auto_time = prompts.get_time_period()
    override = st.toggle("Definir manualmente (para teste/demo)", value=False)
    if override:
        time_period = st.selectbox(
            "Período considerado nas dicas:", ["manhã", "tarde", "noite"],
            index=["manhã", "tarde", "noite"].index(auto_time),
        )
    else:
        time_period = auto_time
        st.info(f"Detectado automaticamente: **{time_period}**")

    st.markdown("---")
    st.markdown("### 📷 Analisar foto da plantação")
    uploaded_image = st.file_uploader(
        "Envie uma foto da planta, folha ou solo", type=["jpg", "jpeg", "png"]
    )
    image_note = st.text_input("Algo que você notou? (opcional)")
    analyze_clicked = st.button("Analisar imagem", use_container_width=True)

    st.markdown("---")
    if st.button("🗑️ Limpar conversa", use_container_width=True):
        st.session_state.messages = []
        st.session_state.display_messages = []
        st.rerun()

    if not config.GROQ_API_KEY:
        st.error("GROQ_API_KEY não configurada. Veja o arquivo .env.example.")

st.title("🌾 Fale com o AgroBot")
st.caption(
    "Tire dúvidas sobre plantio, pragas, doenças, solo, irrigação e manejo "
    "da lavoura. As dicas mudam de acordo com o horário do dia."
)

for msg in st.session_state.display_messages:
    with st.chat_message(msg["role"]):
        if msg.get("image") is not None:
            st.image(msg["image"], width=280)
        st.markdown(msg["content"])

if analyze_clicked:
    if uploaded_image is None:
        st.warning("Envie uma imagem antes de clicar em analisar.")
    elif not config.GROQ_API_KEY:
        st.error("Configure a GROQ_API_KEY antes de usar o AgroBot.")
    else:
        image_bytes = uploaded_image.getvalue()
        mime_type = uploaded_image.type or "image/jpeg"

        user_label = "📷 Foto enviada para análise"
        if image_note.strip():
            user_label += f"\n\n_Observação: {image_note.strip()}_"

        st.session_state.display_messages.append(
            {"role": "user", "content": user_label, "image": image_bytes}
        )
        with st.chat_message("user"):
            st.image(image_bytes, width=280)
            st.markdown(user_label)

        with st.chat_message("assistant"):
            with st.spinner("Analisando a imagem..."):
                analysis = agent.analyze_plantation_image(
                    image_bytes, image_note, mime_type
                )
            st.markdown(analysis)

        st.session_state.display_messages.append(
            {"role": "assistant", "content": analysis, "image": None}
        )
        st.session_state.messages.append(
            {"role": "user", "content": "[Enviei uma foto da minha plantação para análise.]"}
        )
        st.session_state.messages.append({"role": "assistant", "content": analysis})

user_input = st.chat_input("Pergunte algo sobre sua plantação...")

if user_input:
    if not config.GROQ_API_KEY:
        st.error("Configure a GROQ_API_KEY antes de usar o AgroBot.")
    else:
        st.session_state.display_messages.append(
            {"role": "user", "content": user_input, "image": None}
        )
        with st.chat_message("user"):
            st.markdown(user_input)

        with st.chat_message("assistant"):
            with st.spinner("Pensando..."):
                reply = agent.answer_question(
                    st.session_state.messages, user_input, time_period
                )
            st.markdown(reply)

        st.session_state.display_messages.append(
            {"role": "assistant", "content": reply, "image": None}
        )
        st.session_state.messages.append({"role": "user", "content": user_input})
        st.session_state.messages.append({"role": "assistant", "content": reply})