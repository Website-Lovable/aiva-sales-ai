# HANDOFF — aiva-sales-ai

> File này được GHI ĐÈ mỗi khi đóng luồng/chuyển luồng. Git giữ lịch sử các bản cũ.

## 1. Mục tiêu
Hệ thống Sales AI thật (AI-01 Điều phối kinh doanh, AI-02 Chuyên gia Sales AI B2B, AI-03 Chuyên gia
Sales AI B2C), kiến trúc giống `aiva-marketing-ai` (FastAPI + OpenAI Agents SDK + SQLite), theo quyết
định của anh Sơn ngày 20/12/2026 (trước đó repo chỉ có Tầng 4 quản trị, chưa có code).

## 2. Tài liệu/File liên quan
- `CLAUDE.md` — lệnh, cấu trúc, quy tắc.
- `docs/progress.md` — tiến độ theo pha, việc mở cho Pha 2.
- `agent-registry.js` trong repo `aiva-dashboard-portal` — nơi 3 agent đăng ký chính thức (giao diện
  quản trị dùng chung ở đó theo quyết định đã chốt, KHÔNG làm giao diện riêng ở repo này).

## 3. Đã hoàn thành (Pha 1 — 20/12/2026)
- Dựng kiến trúc FastAPI + OpenAI Agents SDK + SQLite, `AI_MODE=mock` mặc định.
- AI-01 phân loại B2B/B2C theo từ khóa (`classify()`), delegate đúng 1 chuyên gia — không gọi cả hai.
- Mọi kết quả ở trạng thái `awaiting_approval`; endpoint `/api/tasks/{id}/decision` để duyệt/làm lại.
- 16/16 test pass (`pytest -q tests`): SDK thật qua Model giả lập (0 network), giới hạn ngân sách/số
  lượt giao việc, phân loại B2B/B2C, vòng đời HTTP (đăng nhập, CSRF, tạo việc, duyệt).
- Smoke test: `uvicorn app.asgi:app` chạy được, `GET /health` trả 200.
- Push lên `main` (Tầng 4 + Pha 1 code).

## 4. Đang làm dở / Vấn đề đang mở
- **Giả định cần anh Sơn xác nhận**: mặc định phân loại khi brief mơ hồ (không khớp từ khóa B2B/B2C
  nào) là AI-02 (B2B). Chưa có dữ liệu thật để kiểm chứng tỷ lệ này có hợp lý không.
- Dashboard chung (`aiva-dashboard-portal`) CHƯA đọc dữ liệu thật từ `/api/tasks` của repo này — hiện
  chỉ có dòng đăng ký tĩnh trong `agent-registry.js`. Việc nối dữ liệu thật là Pha 2.
- Phạm vi Pha 2 (soạn báo giá tự động, nối CRS, nối Zalo) chưa được anh Sơn xác nhận cụ thể — Pha 1 chỉ
  làm "chat tư vấn demo, dữ liệu mock" theo đúng phạm vi đã chốt.
- Chế độ `live` thật (gọi OpenAI thật) chưa được thiết lập/kiểm thử trong môi trường demo này — cần
  `OPENAI_API_KEY` + `ADMIN_PASSWORD_HASH` khi anh Sơn muốn chạy thật.

## 5. Kế hoạch bước tiếp theo
- Chờ anh Sơn xác nhận có bắt đầu Pha 2 ngay không (nối CRS/Zalo, soạn báo giá tự động) hay dừng ở MVP
  Pha 1 để anh dùng thử trước.
- Nếu bắt đầu Pha 2: cần biết rõ mức tích hợp CRS (repo `pixel-perfect-canvas-8083`) và/hoặc Zalo AI
  (repo `zalo-personal-ai`) muốn làm trước.

## 6. Lệnh kích hoạt luồng mới
```
Đọc CLAUDE.md và HANDOFF.md trong repo aiva-sales-ai trước khi làm việc. Pha 1 (MVP mock) đã xong và
đã push. Tiếp tục từ mục "Kế hoạch bước tiếp theo" ở trên — hỏi anh Sơn trước khi bắt đầu Pha 2.
```
