import streamlit as st
import pandas as pd
import urllib.request
import urllib.parse
import json
import time
import io

st.set_page_config(page_title="Document Translator", page_icon="🌐", layout="centered")

def translate_text(text, target_lang='en'):
    if not isinstance(text, str) or not text.strip():
        return ""
    
    url = "https://translate.googleapis.com/translate_a/single?client=gtx&sl=auto&tl=" + target_lang + "&dt=t&q=" + urllib.parse.quote(text)
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    }
    
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req) as response:
                result = json.loads(response.read().decode('utf-8'))
                return result[0][0][0]
        except Exception:
            time.sleep(1.0 * (attempt + 1))
            continue
    return "[Translation Failed: Rate Limit]"

st.title("🌐 Universal Document Translator")
st.write("Upload any Excel (`.xlsx`) or Text (`.txt`) file to instantly translate it.")

target_lang = st.selectbox("Select Target Language", [
    ("English", "en"),
    ("Spanish", "es"),
    ("French", "fr"),
    ("German", "de"),
    ("Japanese", "ja"),
    ("Hindi", "hi")
], format_func=lambda x: x[0])[1]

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
                    translations.append(translate_text(str(val), target_lang))
                    time.sleep(0.4)
                df['Translated Text'] = translations
                
                output = io.BytesIO()
                with pd.ExcelWriter(output, engine='openpyxl') as writer:
                    df.to_excel(writer, index=False)
                processed_data = output.getvalue()
                
                st.write("### Preview")
                st.dataframe(df.head())
                
                st.download_button(
                    label="📥 Download Translated Excel",
                    data=processed_data,
                    file_name=f"translated_{file_name}",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                )
            else:
                stringio = io.StringIO(uploaded_file.getvalue().decode("utf-8"))
                lines = [line.strip() for line in stringio.readlines()]
                
                translated_lines = []
                idx = 1
                for line in lines:
                    if line:
                        translated = translate_text(line, target_lang)
                        translated_lines.append(f"{idx}. {line} -> {translated}\n")
                        idx += 1
                        time.sleep(0.4)
                    else:
                        translated_lines.append("\n")
                
                final_text = "".join(translated_lines)
                st.write("### Preview")
                st.text_area("Output Preview", final_text, height=200)
                
                st.download_button(
                    label="📥 Download Translated Text",
                    data=final_text,
                    file_name=f"translated_{file_name}",
                    mime="text/plain"
                )
