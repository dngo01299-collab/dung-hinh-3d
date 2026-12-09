PHẦN MỀM HỖ TRỢ VẼ HÌNH HỌC KHÔNG GIAN
Dự án nhóm Python - Tin học 11
Thành viên: Ngô Đức Anh, Nguyễn Doãn Hoàng, Đỗ Bảo Nam

1. GIỚI THIỆU
Phần mềm giúp học sinh vẽ hình học không gian (hình chóp, hình lăng trụ...) từ đề bài.
Người dùng mở đề bài trên màn hình, bấm 1 nút; phần mềm chụp màn hình, nhờ AI Gemini
đọc đề, tính tọa độ các đỉnh và vẽ hình 3D có thể xoay được trên trình duyệt.

2. CẤU TRÚC CODE
- main.py        : file khởi chạy
- ve_hinh.py     : lõi chương trình (chụp màn hình, gọi Gemini, tự đổi model khi quá tải, vẽ hình Plotly)

3. CÀI ĐẶT
- Cần Python 3.10 trở lên và có kết nối Internet.
- Mở Command Prompt / Terminal trong thư mục này và gõ:
      pip install -r requirements.txt

4. CÁCH CHẠY
      python main.py
- Mở đề bài hình học không gian trên màn hình.
- Bấm "Chụp màn hình và vẽ hình". Cửa sổ sẽ ẩn đi, sau 3 giây phần mềm chụp màn hình.
- Chờ vài giây, hình 3D sẽ mở trên trình duyệt. Cửa sổ phần mềm hiện lại và ghi lịch sử.

5. API KEY
Phần mềm dùng khóa API của Google Gemini. Có thể đặt trong biến môi trường GEMINI_API_KEY.
Nếu không đặt, chương trình dùng khóa có sẵn trong ve_hinh.py.
