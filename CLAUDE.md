# CLAUDE.md — AIVA Sales AI V1.0 (Pha 1)

Ứng dụng nội bộ tiếng Việt: FastAPI + OpenAI Agents SDK, SQLite lưu bền, một máy chủ.
3 nhân sự AI nhóm "Sales AI": **AI-01** Điều phối kinh doanh (quản lý) → giao việc cho đúng một trong
**AI-02** Chuyên gia Sales AI B2B hoặc **AI-03** Chuyên gia Sales AI B2C. Không có chức năng đăng bài,
gửi email, chạy quảng cáo, chi tiền, chốt giá hoặc sửa CRS — mọi kết quả chờ người quản lý duyệt.

Kiến trúc mô phỏng theo `aiva-marketing-ai` (repo chị em, nhóm "Marketing AI" — AI-MKT-00→04), rút gọn
cho Pha 1: chưa có kho tài liệu/CSV/web search. 3 agent này đăng ký trong `public/aiva/agent-registry.js`
của repo `aiva-dashboard-portal` dưới nhóm "Sales AI", tách biệt với nhóm "Marketing AI".

## Lệnh thường dùng

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
python -m pytest -q tests --tb=short      # kiểm thử (16 test)
python -m compileall -q app scripts tests # kiểm tra biên dịch Python
uvicorn app.asgi:app --host 127.0.0.1 --port 8000 --workers 1 --no-access-log
```

- Mặc định `AI_MODE=mock`: không gọi API, không mất phí. Chỉ đổi sang chế độ thật khi anh Sơn yêu cầu.
- `.env` không được commit. Không đưa khóa, mật khẩu hay hash vào tài liệu hoặc hội thoại.
- Cần `ADMIN_PASSWORD_HASH` để chạy (xem `.env.example`, tạo bằng `python -m scripts.setup_admin`).

## Cấu trúc

- `app/agents_team.py`: `Team`, `Ledger`, `BudgetHooks`, hàm `classify()` phân loại B2B/B2C theo từ khóa
  (dùng ở chế độ mock; ở chế độ `live` chính AI-01 tự quyết định qua tool `delegate`).
- `app/main.py`: FastAPI — đăng nhập/CSRF + `/api/tasks` (tạo/xem/duyệt).
- `tests/`: `test_sdk.py` (SDK thật qua Model giả lập, 0 network), `test_workflows.py` (HTTP + phân loại).
- `docs/progress.md`: tiến độ theo pha, việc còn mở cho Pha 2.

## Quy tắc làm việc

- Tiết kiệm token: tìm bằng `grep` trước, chỉ đọc đúng đoạn cần; không đọc nguyên file dài.
- Sửa file bằng Edit, không ghi lại cả file bằng Write.
- Không sửa dữ liệu mẫu hay kết quả kiểm thử để "cho pass". Nếu test lỗi, báo nguyên nhân.
- Trước khi báo hoàn thành: chạy lại đúng các lệnh kiểm thử ở trên và ghi kết quả thực tế.
- Không commit hoặc push khi chưa được yêu cầu.
- Mỗi task lớn kết thúc: cập nhật `docs/progress.md`.
- Giao diện quản trị dùng CHUNG `aiva-dashboard-portal` — không tự ý dựng giao diện riêng trong repo này.

## Quy tắc điều phối, Sổ nhịp tim & tối ưu Token (BẮT BUỘC)

1. **Cấm nhét việc mới vào luồng cũ đã nặng.** 1 đầu việc độc lập = 1 luồng mới sạch; không đẩy việc mới vào luồng đã vượt ~15-20 lượt trao đổi hoặc ~15-20 triệu token.
2. **Giới hạn chạy song song.** Tối đa 1-2 luồng song song khi hoàn toàn độc lập về file/dữ liệu.
3. **Sổ nhịp tim phiên làm việc (0-token).** `scripts/pre_check.py` đọc `SESSION_QUEUE.md` (tối đa 30-50 dòng) trước khi gọi AI cho tác vụ nền; không có việc PENDING → dừng ngay.
4. **Ngưỡng chủ động bàn giao & đóng luồng.** Hoàn thành 1 pha việc, đạt ngưỡng ở mục 1, hoặc sửa cùng 1 lỗi quá 2 lần chưa xong: xuất `HANDOFF.md` (ghi đè, Git giữ lịch sử), báo 3-5 dòng kết quả, đề xuất đóng luồng cũ.
5. **Model Tiering:** mặc định Sonnet 5; Opus chỉ bật thủ công, tạm thời, cho 1 luồng khi kiến trúc phức tạp hoặc Sonnet đã sửa lỗi 2 lần chưa dứt điểm.

## Ghi chú
- Ngôn ngữ giao tiếp: tiếng Việt.
- Trạng thái đang làm: xem `HANDOFF.md`. Hàng đợi nhịp tim: xem `SESSION_QUEUE.md`.
