import streamlit as st
import pandas as pd
import time
import io
from deep_translator import MyMemoryTranslator, GoogleTranslator

st.set_page_config(page_title="Document Translator", page_icon="🌐", layout="centered")

# MyMemoryTranslator works reliably with explicit language codes/names
LANG_OPTIONS = {
    "English": ("en", "english"),
    "Spanish": ("es", "spanish"),
    "French": ("fr", "french"),
    "German": ("de", "german"),
    "Japanese": ("ja", "japanese"),
    "Hindi": ("hi", "hindi"),
}


def translate_single(text, src_mm, tgt_mm, tgt_google):
    if not isinstance(text, str) or not text.strip():
        return ""

    clean_text = text.strip()

    # 1. Try MyMemoryTranslator first (works when Google free endpoint blocks cloud IPs)
    for attempt in range(2):
        try:
            res = MyMemoryTranslator(source=src_mm, target=tgt_mm).translate(clean_text)
            if res and not res.startswith("MYMEMORY WARNING"):
                return res
        except Exception as e1:
            last_err = str(e1)
            time.sleep(0.8)

    # 2. Fallback to GoogleTranslator if MyMemory fails
    try:
        res_g = GoogleTranslator(source="auto", target=tgt_google).translate(clean_text)
        if res_g:
            return res_g
    except Exception as e2:
        last_err = f"MyMemory: {last_err} | Google: {e2}"

    return f"[Translation Failed: {last_err}]"


st.title("🌐 Universal Document Translator")
st.write("Upload any Excel (`.xlsx`) or Text (`.txt`) file to instantly translate it.")

col1, col2 = st.columns(2)
with col1:
    source_label = st.selectbox("Source Language", list(LANG_OPTIONS.keys()), index=0)
with col2:
    target_label = st.selectbox("Target Language", list(LANG_OPTIONS.keys()), index=5)

src_code = LANG_OPTIONS[source_label][0]
tgt_code = LANG_OPTIONS[target_label][0]
tgt_google_name = LANG_OPTIONS[target_label][1]

uploaded_file = st.file_uploader("Choose a file", type=["txt", "xlsx", "xls"])

if uploaded_file is not None:
    file_name = uploaded_file.name
    st.success(f"Loaded: {file_name}")

    if st.button("🚀 Translate Document", use_container_width=True):
        with st.spinner("Translating... Please wait."):
            if file_name.endswith((".xlsx", ".xls")):
                df = pd.read_excel(uploaded_file)
                source_col = df.columns[0]
                translations = []
                for val in df[source_col]:
                    translations.append(translate_single(str(val) if pd.notna(val) else "", src_code, tgt_code, tgt_google_name))
                    time.sleep(0.6)
                df["Translated Text"] = translations

                output = io.BytesIO()
                with pd.ExcelWriter(output, engine="openpyxl") as writer:
                    df.to_excel(writer, index=False)
                processed_data = output.getvalue()

                st.write("### Preview")
                st.dataframe(df.head())

                st.download_button(
                    label="📥 Download Translated Excel",
                    data=processed_data,
                    file_name=f"translated_{file_name}",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                )
            else:
                stringio = io.StringIO(uploaded_file.getvalue().decode("utf-8"))
                lines = [line.strip() for line in stringio.readlines()]

                translated_lines = []
                idx = 1
                for line in lines:
                    if line:
                        translated = translate_single(line, src_code, tgt_code, tgt_google_name)
                        translated_lines.append(f"{idx}. {line} -> {translated}\n")
                        idx += 1
                        time.sleep(0.6)
                    else:
                        translated_lines.append("\n")

                final_text = "".join(translated_lines)
                st.write("### Preview")
                st.text_area("Output Preview", final_text, height=200)

                st.download_button(
                    label="📥 Download Translated Text",
                    data=final_text,
                    file_name=f"translated_{file_name}",
                    mime="text/plain",
                )
