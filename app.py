import os
import io
import re
import time
import math
import traceback
from fractions import Fraction

try:
    import mss
    import mss.tools
    CO_THE_CHUP_MAN_HINH = True
except Exception:
    CO_THE_CHUP_MAN_HINH = False 
import numpy as np
import plotly.graph_objects as go
import streamlit as st
from PIL import Image
from google import genai
from google.genai import types

st.set_page_config(
    page_title="Dựng Hình Không Gian 3D - AI",
    page_icon="📐",
    layout="wide",
)


def dep(v, tol=1e-6, maxden=20):
    v = float(v)
    if abs(v) < tol:
        return "0"
    sign = "-" if v < 0 else ""
    a = abs(v)
    f = Fraction(a).limit_denominator(maxden)
    if abs(float(f) - a) < tol:
        return sign + str(f)
    q = Fraction(a * a).limit_denominator(maxden * maxden)
    if abs(math.sqrt(q) - a) < tol:
        n = q.numerator * q.denominator
        r = q.denominator
        k, m, i = 1, n, 2
        while i * i <= m:
            while m % (i * i) == 0:
                m //= i * i
                k *= i
            i += 1
        g = math.gcd(k, r)
        k, r = k // g, r // g
        num = (f"{k}*" if k != 1 else "") + f"sqrt({m})"
        return f"{sign}{num}" if r == 1 else f"{sign}{num}/{r}"

    return f"{v:.4g}"


def gan_toa_do_dep(fig):
    for tr in fig.data:
        if isinstance(tr, go.Scatter3d) and tr.x is not None:
            tr.customdata = [
                f"({dep(x)}, {dep(y)}, {dep(z)})"
                for x, y, z in zip(tr.x, tr.y, tr.z)
            ]
            if tr.text is not None:
                tr.hovertemplate = "<b>%{text}</b><br>%{customdata}<extra></extra>"
            else:
                tr.hovertemplate = "%{customdata}<extra></extra>"



def chuan_hoa_anh_png(raw_bytes: bytes) -> bytes:
    tmp = io.BytesIO()
    with Image.open(io.BytesIO(raw_bytes)) as img:
        img.save(tmp, format="PNG", optimize=True, compress_level=9)
    return tmp.getvalue()


def chup_man_hinh_streamlit(delay: int = 3, monitor_idx: int = 1) -> bytes:
    countdown_box = st.empty()
    for i in range(delay, 0, -1):
        countdown_box.warning(f"⏳ Hãy mở cửa sổ chứa đề bài... Tự động chụp sau **{i}s**")
        time.sleep(1)
    countdown_box.info("📸 Đang chụp màn hình...")

    with mss.mss() as sct:
        max_mon = len(sct.monitors) - 1
        safe_idx = min(max(1, monitor_idx), max_mon)
        monitor = sct.monitors[safe_idx]
        shot = sct.grab(monitor)
        pic = mss.tools.to_png(shot.rgb, shot.size)

    countdown_box.empty()
    return chuan_hoa_anh_png(pic)




SYSTEM_PROMPT = """Bạn là một chuyên gia về Toán Hình học Không gian và lập trình Python Data Visualization.
Trong ảnh chụp màn hình đính kèm có chứa một đề bài hình học không gian (có thể nằm lẫn với các nội dung khác trên màn hình).
Nhiệm vụ của bạn là tự động quét ảnh để tìm và đọc đề bài hình học không gian đó, tự động thiết lập hệ trục tọa độ Oxyz để tìm ra tọa độ của tất cả các đỉnh, sau đó viết mã Python sử dụng thư viện `plotly.graph_objects` để vẽ hình khối đó.

HÃY TUÂN THỦ NGHIÊM NGẶT CÁC QUY TẮC SAU:
1. Quy tắc thiết lập tọa độ:
- Luôn cố gắng đặt gốc tọa độ (0,0,0) vào một vị trí thuận lợi (ví dụ: tâm của mặt đáy, hoặc một đỉnh của mặt đáy có góc vuông).
- Dựa vào các dữ kiện về độ dài, góc, và tính vuông góc trong đề bài để tính toán tọa độ (x, y, z) chính xác hoặc dạng thập phân xấp xỉ cho các đỉnh còn lại (đặc biệt là đỉnh chóp). Coi $a = 1$ nếu đề bài cho theo $a$.

2. Quy tắc vẽ bằng Plotly:
- Sử dụng `go.Scatter3d` với `mode='lines+markers+text'`.
- Nối các đỉnh lại với nhau để tạo thành các cạnh của hình chóp (lưu ý phải nối các nét khép kín cho các mặt).
- Hiển thị tên của từng đỉnh (A, B, C, S,...) ngay cạnh điểm đó bằng thuộc tính `text`, đặt `textposition='top center'` và `textfont=dict(color='black', size=14)`.
- Luôn hiển thị đầy đủ 3 trục tọa độ Oxyz (`visible=True` cho `xaxis`, `yaxis`, `zaxis`) trên nền trắng.
- Thiết lập layout đồ thị với `aspectmode='data'` để hình không bị méo tỷ lệ thực tế.

3. Quy tắc đầu ra:
- CHỈ xuất ra ĐÚNG MỘT đoạn mã Python hoàn chỉnh, được bọc trong Markdown ```python ... ```.
- KHÔNG giải thích các bước giải toán, KHÔNG in ra bất kỳ văn bản nào nằm ngoài khối mã Python. 
- Đảm bảo mã có thể chạy trực tiếp bằng lệnh `python` và kết thúc bằng `fig.show()`.
"""


def thuc_thi_code_plotly(python_code: str):
    """Chạy code Python sinh ra Figure, ép giao diện nền trắng, bật trục Oxyz và làm rõ tên đỉnh."""
    clean_code = re.sub(r"^\s*fig\.show\(\)\s*$", "", python_code, flags=re.M)
    ns = {"go": go, "np": np, "math": math}
    exec(clean_code, ns)

    fig = ns.get("fig")
    if fig is None:
        fig = next((v for v in ns.values() if isinstance(v, go.Figure)), None)

    if fig is None:
        raise ValueError("Không tìm thấy đối tượng `go.Figure` trong đoạn mã AI tạo ra.")

    gan_toa_do_dep(fig)

    for tr in fig.data:
        if isinstance(tr, go.Scatter3d):
            if tr.text is not None:
                tr.textfont = dict(
                    color="#000000",
                    size=14,
                    family="Arial Black, Arial, sans-serif",
                )
                if not tr.textposition:
                    tr.textposition = "top center"
        
            if tr.line and getattr(tr.line, "color", None) in ("white", "#fff", "#ffffff"):
                tr.line.color = "#1E293B"
            if tr.marker and getattr(tr.marker, "color", None) in ("white", "#fff", "#ffffff"):
                tr.marker.color = "#DC2626"

    axis_style = dict(
        visible=True,
        showbackground=True,
        backgroundcolor="rgb(248, 250, 252)",
        showgrid=True,
        gridcolor="#CBD5E1",
        gridwidth=1,
        showline=True,
        linecolor="#334155",
        linewidth=2,
        zeroline=True,
        zerolinecolor="#0F172A",
        zerolinewidth=3,
        showticklabels=True,
        tickfont=dict(color="#1E293B", size=11),
        title=dict(font=dict(color="#0F172A", size=13)),
    )

    fig.update_layout(
        template="plotly_white",
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        font=dict(color="#0F172A", size=13),
        title=dict(font=dict(color="#0F172A", size=16)),
        legend=dict(
            font=dict(color="#0F172A", size=12),
            bgcolor="rgba(255, 255, 255, 0.9)",
            bordercolor="#CBD5E1",
            borderwidth=1,
        ),
        height=680,
        margin=dict(l=0, r=0, b=0, t=45),
        scene=dict(
            aspectmode="data",
            xaxis=dict(**axis_style, title_text="Trục X"),
            yaxis=dict(**axis_style, title_text="Trục Y"),
            zaxis=dict(**axis_style, title_text="Trục Z"),
        ),
    )
    return fig


def goi_gemini_va_ve(api_key: str, model_name: str, image_bytes: bytes):
    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model=model_name,
        contents=[
            types.Part.from_bytes(data=image_bytes, mime_type="image/png"),
            SYSTEM_PROMPT,
        ],
    )
    ans = response.text or ""
    match = re.search(r"```python\s*(.*?)\s*```", ans, re.DOTALL)
    if not match:
        raise ValueError(f"AI không trả về khối lệnh Python hợp lệ.\nPhản hồi thô:\n{ans}")

    python_code = match.group(1)
    fig = thuc_thi_code_plotly(python_code)
    return fig, python_code



for key, default in [
    ("image_bytes", None),
    ("fig", None),
    ("generated_code", ""),
    ("error_log", ""),
]:
    if key not in st.session_state:
        st.session_state[key] = default

with st.sidebar:
    st.header("⚙️ Cấu hình hệ thống")
    api_key = st.text_input(
        "Gemini API Key",
        value=os.environ.get("GEMINI_API_KEY", ""),
        type="password",
        help="Nhập API Key từ Google AI Studio hoặc thiết lập biến môi trường GEMINI_API_KEY.",
    )
    model_name = st.selectbox(
        "Mô hình xử lý",
        options=["gemini-3.6-flash", "gemini-3.7-flash", "gemini-3.8-flash"],
        index=0,
    )

    st.divider()
    st.subheader("🖥️ Tùy chọn chụp màn hình")
    delay_sec = st.slider("Thời gian đếm ngược (giây)", min_value=1, max_value=10, value=3)
    monitor_idx = st.number_input("Chỉ số màn hình (Monitor)", min_value=1, max_value=4, value=1)

    st.divider()
    st.caption("💡 Di chuột vào các đỉnh trên hình 3D để xem tọa độ dạng phân số & căn thức chuẩn.")

st.title("📐 Trợ Lý Dựng Hình Không Gian 3D")

col_input, col_output = st.columns([1, 1.6], gap="large")

with col_input:
    st.subheader("1. Đề bài đầu vào")
    tab_upload, tab_capture = st.tabs(["📁 Tải ảnh lên", "📸 Chụp màn hình"])

    with tab_upload:
        uploaded_file = st.file_uploader(
            "Chọn ảnh chụp đề bài (PNG, JPG, WEBP)",
            type=["png", "jpg", "jpeg", "webp"],
        )
        if uploaded_file is not None:
            st.session_state["image_bytes"] = chuan_hoa_anh_png(uploaded_file.getvalue())

    with tab_capture:
        st.write("Bấm nút bên dưới, sau đó chuyển nhanh sang cửa sổ chứa đề toán.")
        if st.button("📸 Bắt đầu chụp màn hình", use_container_width=True):
            try:
                img_data = chup_man_hinh_streamlit(delay=delay_sec, monitor_idx=int(monitor_idx))
                st.session_state["image_bytes"] = img_data
                st.toast("Đã chụp màn hình thành công!", icon="✅")
            except Exception as e:
                st.error(f"Lỗi khi chụp màn hình: {e}")

    if st.session_state["image_bytes"] is not None:
        st.image(
            st.session_state["image_bytes"],
            caption="Ảnh đề bài sẽ gửi cho AI",
            use_container_width=True,
        )

        if st.button("🚀 Giải tọa độ & Dựng hình 3D", type="primary", use_container_width=True):
            if not api_key.strip():
                st.error("⚠️ Vui lòng nhập Gemini API Key ở thanh bên trái trước khi chạy.")
            else:
                st.session_state["error_log"] = ""
                with st.spinner("AI đang đọc đề, gắn hệ trục Oxyz và tính tọa độ..."):
                    try:
                        fig, code = goi_gemini_va_ve(
                            api_key=api_key.strip(),
                            model_name=model_name,
                            image_bytes=st.session_state["image_bytes"],
                        )
                        st.session_state["fig"] = fig
                        st.session_state["generated_code"] = code
                    except Exception:
                        st.session_state["error_log"] = traceback.format_exc()
    else:
        st.info("Hãy tải ảnh đề bài lên hoặc chụp màn hình để bắt đầu.")

with col_output:
    st.subheader("2. Mô hình 3D tương tác")

    if st.session_state["error_log"]:
        st.error("❌ Đã xảy ra lỗi trong quá trình dựng hình:")
        st.code(st.session_state["error_log"], language="text")

    if st.session_state["fig"] is not None:
        st.plotly_chart(st.session_state["fig"], use_container_width=True, theme=None)

        html_bytes = st.session_state["fig"].to_html(include_plotlyjs="cdn").encode("utf-8")
        st.download_button(
            label="💾 Tải mô hình 3D (.html)",
            data=html_bytes,
            file_name="hinh_khong_gian_3d.html",
            mime="text/html",
        )

        with st.expander("🛠️ Xem & Chỉnh sửa code Python của AI"):
            edited_code = st.text_area(
                "Bạn có thể sửa trực tiếp tọa độ đỉnh hoặc màu sắc nét vẽ bên dưới rồi bấm cập nhật:",
                value=st.session_state["generated_code"],
                height=320,
            )
            if st.button("🔄 Cập nhật lại hình 3D từ code đã sửa"):
                try:
                    updated_fig = thuc_thi_code_plotly(edited_code)
                    st.session_state["fig"] = updated_fig
                    st.session_state["generated_code"] = edited_code
                    st.session_state["error_log"] = ""
                    st.rerun()
                except Exception:
                    st.session_state["error_log"] = traceback.format_exc()
                    st.rerun()
    else:
        st.markdown(
            """
            <div style="border: 1px dashed #666; border-radius: 10px; padding: 80px 20px; text-align: center; color: #888;">
                Mô hình 3D sẽ hiển thị tại đây.<br>
                Bạn có thể xoay 360°, phóng to/thu nhỏ và rê chuột vào từng đỉnh để xem tọa độ căn thức.
            </div>
            """,
            unsafe_allow_html=True,
        )