"""Streamlit interface for single sources, comparisons and follow-up questions."""
import os
from pathlib import Path

import streamlit as st
from prompts import COMPARISON_PROMPT, localized
from agent import follow_up
from main_graph import payload, render, top_level_graph
from setting import generate, failure
from summarizer import MODES, LANGUAGES


def pdf_bytes(text):
    from fpdf import FPDF
    doc = FPDF()
    doc.add_page()
    font = os.getenv("PDF_FONT", "C:/Windows/Fonts/arial.ttf")
    if not Path(font).is_file():
        raise ValueError("Set PDF_FONT in .env to a Unicode TTF file")
    doc.add_font("Body", fname=font)
    doc.set_font("Body", size=11)
    doc.set_text_shaping(True)
    doc.multi_cell(0, 6, text)
    return bytes(doc.output())


def run(queries, mode, language, visual):
    inputs = [payload(q, mode, language, visual) for q in queries.splitlines() if q.strip()]
    if not 1 <= len(inputs) <= 5:
        raise ValueError("Enter one to five sources.")
    results = []
    for index, data in enumerate(inputs, 1):
        with st.spinner(f"Reading source {index} of {len(inputs)}…"):
            results.append(top_level_graph.invoke(data))
    return results


def main():
    st.set_page_config(page_title="Source notebook", page_icon="📚")
    st.title("Source notebook")
    st.caption("Summarize a video, research a topic, or compare up to five sources.")
    with st.form("sources"):
        queries = st.text_area("One YouTube URL or search topic per line",
                               placeholder="https://youtu.be/…\nRecent research on the same topic")
        a, b = st.columns(2)
        mode = a.selectbox("Format", list(MODES))
        language = b.selectbox("Language", LANGUAGES)
        visual = st.checkbox("Analyze slides and visuals with Gemini first")
        submit = st.form_submit_button("Summarize", type="primary")
    if submit:
        st.session_state.clear()
        try:
            results = run(queries, mode, language, visual)
            st.session_state.update(results=results, history=[], language=language)
        except ValueError as exc:
            st.error(str(exc))
        except Exception as exc:
            st.error(failure({}, "Processing", exc)["errors"][0])

    if not st.session_state.get("results"):
        return
    results = st.session_state.results
    good = [r for r in results if r.get("final_bullets")]
    language = st.session_state.language
    sections = []
    for i, r in enumerate(results, 1):
        title = f"## Document {i} · " + (r.get("topic") or r.get("transcript_source", "Video"))
        sections.append(title + "\n\n" + render(r))
        st.markdown(sections[-1])
        if r.get("errors") and r.get("final_bullets"):
            st.warning(" | ".join(r["errors"]))
    if not good:
        return
    if len(good) > 1 and st.button("Compare successful sources"):
        try:
            st.session_state.comparison = generate(
                "\n".join(section for section, result in zip(sections, results)
                          if result.get("final_bullets")),
                system_prompt=localized(COMPARISON_PROMPT, language))
        except Exception as exc:
            st.error(failure({}, "Comparison", exc)["errors"][0])
    if st.session_state.get("comparison"):
        sections.append("## Comparison\n\n" + st.session_state.comparison)
        st.markdown(sections[-1])

    output = "\n\n".join(sections)
    a, b = st.columns(2)
    a.download_button("Download Markdown", output, "summary.md", "text/markdown")
    try:
        b.download_button("Download PDF", pdf_bytes(output), "summary.pdf", "application/pdf")
    except Exception as exc:
        b.warning(failure({}, "PDF export", exc)["errors"][0])

    history = st.session_state.history
    for message in history:
        st.chat_message(message["role"]).write(message["content"])
    if question := st.chat_input("Ask about the sources"):
        try:
            answer = follow_up(question, results, history, language)
            history.extend([{"role": "user", "content": question},
                            {"role": "assistant", "content": answer}])
            st.rerun()
        except Exception as exc:
            st.error(failure({}, "Follow-up", exc)["errors"][0])


if __name__ == "__main__":
    main()