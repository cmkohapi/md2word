import os
import random
import shutil
import subprocess
import tempfile

import streamlit as st
import sympy as sp

# ============================================================
# 基本設定
# ============================================================
st.set_page_config(page_title="數學教材工具箱", page_icon="📐", layout="wide")

x = sp.symbols("x")
DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"

# 欄寬比例：先存成變數（tuple），避免複製時被誤判格式
EDITOR_RATIO = (2, 1)

DEFAULT_MD = r"""# 一元二次方程式練習

## 一、基本觀念
解一元二次方程式 $ax^2 + bx + c = 0$（其中 $a \neq 0$）時，常用方法包含：
1. 因式分解法
2. 配方法
3. 公式解：$x = \frac{-b \pm \sqrt{b^2 - 4ac}}{2a}$

## 二、範例題目
1. 解方程式 $x^2 - 5x + 6 = 0$
2. 解方程式 $2x^2 + 3x - 2 = 0$
"""


def safe_filename(name: str, default: str = "document") -> str:
    """移除檔名中不合法的字元，並補上 .docx 副檔名。"""
    name = (name or "").strip() or default
    for ch in '\\/:*?"<>|':
        name = name.replace(ch, "_")
    if name.lower().endswith(".docx"):
        return name
    return name + ".docx"


def md_to_docx(md_text: str) -> bytes:
    """呼叫系統安裝的 pandoc 將 Markdown（含 LaTeX 數學公式）轉為 Word (.docx) 位元組資料。"""
    if not shutil.which("pandoc"):
        raise RuntimeError("找不到 pandoc，請確認 packages.txt 已包含 pandoc。")

    with tempfile.TemporaryDirectory() as tmpdir:
        md_path = os.path.join(tmpdir, "input.md")
        docx_path = os.path.join(tmpdir, "output.docx")

        with open(md_path, "w", encoding="utf-8") as f:
            f.write(md_text)

        cmd = ["pandoc", md_path, "-f", "markdown", "-t", "docx", "-o", docx_path]
        result = subprocess.run(cmd, capture_output=True, text=True)

        if result.returncode != 0:
            raise RuntimeError(result.stderr.strip() or "Pandoc 轉檔過程發生未知錯誤。")

        with open(docx_path, "rb") as f:
            return f.read()


# ============================================================
# 題庫出題邏輯
# ============================================================
def generate_factoring_items(n: int = 5):
    """先隨機選兩個根，再展開成題目，答案在出題時就已知。"""
    items = []
    for _ in range(n):
        r1 = random.randint(-9, 9)
        r2 = random.randint(-9, 9)
        expr = sp.expand((x - r1) * (x - r2))
        items.append((sp.latex(expr), sp.latex(sp.factor(expr))))
    return items


def build_markdown(items):
    q_lines = []
    a_lines = []
    for i, (e, fct) in enumerate(items, start=1):
        q_lines.append(f"{i}. 因式分解 ${e}$")
        a_lines.append(f"{i}. ${fct}$")
    q = "\n".join(q_lines)
    a = "\n".join(a_lines)
    return f"# 因式分解練習\n\n{q}\n\n# 參考答案\n\n{a}\n"


def send_quiz_to_editor():
    if "quiz_md" in st.session_state:
        st.session_state.editor_md = st.session_state.quiz_md


# ============================================================
# 主畫面介面
# ============================================================
st.title("📐 數學教材工具箱")

if "editor_md" not in st.session_state:
    st.session_state.editor_md = DEFAULT_MD

tab_quiz, tab_editor = st.tabs(["🎲 自動出題機", "📝 Markdown 轉 Word"])

# --- 分頁 1：自動出題機 ---
with tab_quiz:
    num_q = st.slider("題目數量", min_value=1, max_value=20, value=5)
    if st.button("✨ 產生新試卷", type="primary"):
        items = generate_factoring_items(num_q)
        st.session_state.quiz_md = build_markdown(items)

    if "quiz_md" in st.session_state:
        quiz_md = st.session_state.quiz_md

        col1, col2 = st.columns(2)
        with col1:
            st.markdown("**Markdown 原始碼**")
            st.code(quiz_md, language="markdown")
        with col2:
            st.markdown("**數學公式預覽**")
            st.markdown(quiz_md)

        b1, b2 = st.columns(2)
        with b1:
            try:
                docx_bytes = md_to_docx(quiz_md)
                st.download_button(
                    "📥 直接下載 Word 試卷",
                    data=docx_bytes,
                    file_name="exam.docx",
                    mime=DOCX_MIME,
                    key="dl_quiz",
                    use_container_width=True,
                )
            except RuntimeError as e:
                st.error(f"轉檔失敗：{e}")
        with b2:
            st.button(
                "✏️ 送到 Markdown 編輯器修改",
                on_click=send_quiz_to_editor,
                use_container_width=True,
            )
        st.caption("按下「送到編輯器」後，請點上方「📝 Markdown 轉 Word」分頁繼續編輯。")

# --- 分頁 2：Markdown 轉 Word ---
with tab_editor:
    col_in, col_out = st.columns(2)
    with col_in:
        st.markdown("**Markdown 編輯區**")
        st.text_area(
            "Markdown 內容",
            key="editor_md",
            height=500,
            label_visibility="collapsed",
        )
        st.caption("輸入後按 Ctrl + Enter（Mac：⌘ + Enter）或點擊輸入框外，預覽即更新。")

    with col_out:
        st.markdown("**預覽區**")
        st.markdown(st.session_state.editor_md)

    st.divider()

    md_text = st.session_state.editor_md
    c1, c2 = st.columns(EDITOR_RATIO, vertical_alignment="bottom")
    with c1:
        fname = st.text_input("Word 檔名", value="document")
    with c2:
        if md_text.strip():
            try:
                with st.spinner("轉換中…"):
                    docx_bytes = md_to_docx(md_text)
                st.download_button(
                    "📥 下載 Word 檔 (.docx)",
                    data=docx_bytes,
                    file_name=safe_filename(fname),
                    mime=DOCX_MIME,
                    key="dl_editor",
                    type="primary",
                    use_container_width=True,
                )
            except RuntimeError as e:
                st.error(f"轉檔失敗：{e}")
        else:
            st.info("請先在左側輸入內容")

    with st.expander("💡 數學公式語法提示"):
        st.markdown(
            r"""
- 行內公式：`$x^2 + 1$`，開頭的 `$` 後面與結尾的 `$` 前面**不能有空格**
- 區塊公式：`$$` 單獨一行，公式寫在中間
- 分數 `\frac{a}{b}`、根號 `\sqrt{x}`、上下標 `x^{2}`、`a_{n}`
- 不等號 `\neq`、`\leq`、`\geq`，正負號 `\pm`
"""
        )
