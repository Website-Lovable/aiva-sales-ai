# CLAUDE.md — aiva-sales-ai

Repo này được tạo mới ngày 20/12/2026 cho nhóm "Sales AI" trong hệ thống AIVA: 3 dự án Claude Code **AI-01 Điều phối kinh doanh**, **AI-02 Chuyên gia Sales AI B2B**, **AI-03 Chuyên gia Sales AI B2C** (3 agent này được liệt kê trong `agent-registry.js` của `aiva-dashboard-portal` dưới nhóm "Sales AI", tách biệt với nhóm "Marketing AI" — AI-MKT-00→04).

Trước khi tạo repo này, cả 3 dự án đều là Cowork thuần, không có mã nguồn/repo riêng. Repo này hiện tại dùng để:
- Lưu quy tắc điều phối, HANDOFF, sổ nhịp tim phiên làm việc cho cả 3 agent.
- Là nơi chứa mã nguồn nếu/khi 3 agent này được lập trình hóa thành hệ thống thật (hiện chưa có code).

## Quy tắc điều phối, Sổ nhịp tim & tối ưu Token (BẮT BUỘC)

1. **Cấm nhét việc mới vào luồng cũ đã nặng.** 1 đầu việc độc lập = 1 luồng mới sạch; không đẩy việc mới vào luồng đã vượt ~15-20 lượt trao đổi hoặc ~15-20 triệu token.
2. **Giới hạn chạy song song.** Tối đa 1-2 luồng song song khi hoàn toàn độc lập về file/dữ liệu.
3. **Sổ nhịp tim phiên làm việc (0-token).** `scripts/pre_check.py` đọc `SESSION_QUEUE.md` (tối đa 30-50 dòng) trước khi gọi AI cho tác vụ nền; không có việc PENDING → dừng ngay.
4. **Ngưỡng chủ động bàn giao & đóng luồng.** Hoàn thành 1 pha việc, đạt ngưỡng ở mục 1, hoặc sửa cùng 1 lỗi quá 2 lần chưa xong: xuất `HANDOFF.md` (ghi đè, Git giữ lịch sử), báo 3-5 dòng kết quả, đề xuất đóng luồng cũ.
5. **Model Tiering:** mặc định Sonnet 5; Opus chỉ bật thủ công, tạm thời, cho 1 luồng khi kiến trúc phức tạp hoặc Sonnet đã sửa lỗi 2 lần chưa dứt điểm.

## Ghi chú
- Ngôn ngữ giao tiếp: tiếng Việt.
- Trạng thái đang làm: xem `HANDOFF.md`. Hàng đợi nhịp tim: xem `SESSION_QUEUE.md`.
