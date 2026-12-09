import streamlit as st
import pandas as pd
import time
import io
from deep_translator import GoogleTranslator, MyMemoryTranslator

st.set_page_config(page_title="Document Translator", page_icon="🌐", layout="centered")

# deep-translator supports full language names like 'english', 'hindi', etc.
LANG_MAP = {
    "English": "english",
    "Spanish": "spanish",
    "French": "french",
    "German": "german",
    "Japanese": "japanese",
    "Hindi": "hindi",
}

MYMEMORY_FALLBACK_MAP = {
    "english": "en-GB",
    "spanish": "es-ES",
    "french": "fr-FR",
    "german": "de-DE",
    "japanese": "ja-JP",
    "hindi": "hi-IN",
}


def translate_lines(lines_list, target_lang_name):
    if not lines_list:
        return []

    results = [""] * len(lines_list)
    non_empty_indices = [i for i, val in enumerate(lines_list) if isinstance(val, str) and val.strip()]
    non_empty_texts = [lines_list[i].strip() for i in non_empty_indices]

    if not non_empty_texts:
        return results

    # 1. Try batch translation via GoogleTranslator
    batch_translated = None
    for attempt in range(3):
        try:
            translator = GoogleTranslator(source="auto", target=target_lang_name)
            batch_translated = translator.translate_batch(non_empty_texts)
            if batch_translated and len(batch_translated) == len(non_empty_texts):
                for idx, translated_val in zip(non_empty_indices, batch_translated):
                    results[idx] = translated_val if translated_val else ""
                return results
        except Exception as e:
            last_error = str(e)
            time.sleep(1.5 * (attempt + 1))

    # 2. Fallback to MyMemoryTranslator with proper locale code & gentle delay
    mm_target = MYMEMORY_FALLBACK_MAP.get(target_lang_name, target_lang_name)
    for idx, txt in zip(non_empty_indices, non_empty_texts):
        try:
            mm_trans = MyMemoryTranslator(source="autodetect", target=mm_target).translate(txt)
            results[idx] = mm_trans if mm_trans else f"[Translation Failed: Empty response]"
        except Exception as e2:
            results[idx] = f"[Translation Failed: {last_error} | MyMemory: {e2}]"
        time.sleep(1.0)

    return results


st.title("🌐 Universal Document Translator")
st.write("Upload any Excel (`.xlsx`) or Text (`.txt`) file to instantly translate it.")

selected_label = st.selectbox("Select Target Language", list(LANG_MAP.keys()))
target_lang = LANG_MAP[selected_label]

uploaded_file = st.file_uploader("Choose a file", type=["txt", "xlsx", "xls"])

if uploaded_file is not None:
    file_name = uploaded_file.name
    st.success(f"Loaded: {file_name}")

    if st.button("🚀 Translate Document", use_container_width=True):
        with st.spinner("Translating... Please wait."):
            if file_name.endswith((".xlsx", ".xls")):
                df = pd.read_excel(uploaded_file)
                source_col = df.columns[0]
                source_values = [str(val) if pd.notna(val) else "" for val in df[source_col]]
                df["Translated Text"] = translate_lines(source_values, target_lang)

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
                raw_lines = [line.strip() for line in stringio.readlines()]
                translated_items = translate_lines(raw_lines, target_lang)

                translated_lines = []
                idx = 1
                for orig_line, trans_line in zip(raw_lines, translated_items):
                    if orig_line:
                        translated_lines.append(f"{idx}. {orig_line} -> {trans_line}\n")
                        idx += 1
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
