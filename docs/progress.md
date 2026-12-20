# Tiến độ — AIVA Sales AI

## Pha 1 — MVP tư vấn demo (mock) — HOÀN THÀNH 20/12/2026

- Kiến trúc: FastAPI + OpenAI Agents SDK + SQLite, `AI_MODE=mock` mặc định — giống hệt `aiva-marketing-ai`
  theo quyết định của anh Sơn, rút gọn (không có kho tài liệu/CSV/web search).
- 3 agent: AI-01 (Điều phối kinh doanh, manager) → delegate đúng 1 trong AI-02 (B2B) / AI-03 (B2C).
- Phân loại B2B/B2C theo từ khóa trong `app/agents_team.py::classify()` (Pha 1 dùng từ khóa đơn giản ở
  cả chế độ mock lẫn làm fixture test; ở chế độ `live`, việc phân loại do chính LLM AI-01 quyết định qua
  tool `delegate`, không bắt buộc theo `classify()`).
- Toàn bộ kết quả luôn ở trạng thái `awaiting_approval`, không có đường nào tự động "gửi khách" —
  đúng quy tắc AIVA: AI chỉ đề xuất, người quản lý duyệt.
- Test: 16/16 pass (`pytest -q tests`) — bao phủ SDK thật qua Model giả lập (0 network), giới hạn ngân
  sách/số lượt giao việc, phân loại B2B/B2C, vòng đời HTTP (đăng nhập, CSRF, tạo việc, duyệt).
- Giao diện quản trị: KHÔNG làm riêng (theo quyết định của anh Sơn) — dùng chung `aiva-dashboard-portal`.
  Việc tích hợp dashboard đọc `/api/tasks` của repo này là việc mở, chưa làm trong Pha 1.

## Việc còn mở (Pha 2, chưa làm)

- Nối dashboard chung (`aiva-dashboard-portal`) đọc dữ liệu thật từ `/api/tasks` repo này thay vì chỉ có
  dòng đăng ký tĩnh trong `agent-registry.js`.
- Khi anh Sơn xác nhận phạm vi Pha 2 (soạn báo giá tự động / nối CRS / nối Zalo), bổ sung tool tương ứng
  theo đúng mẫu `build_agent()` hiện có.
- Chạy chế độ `live` thật cần `OPENAI_API_KEY` + `ADMIN_PASSWORD_HASH` (xem `.env.example`,
  `python -m scripts.setup_admin`) — chưa thiết lập trong môi trường demo này.
