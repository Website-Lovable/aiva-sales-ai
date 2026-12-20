#!/usr/bin/env python3
"""Sổ nhịp tim 0-token: kiểm tra SESSION_QUEUE.md có việc PENDING trước khi gọi AI.

Dùng cho repo aiva-sales-ai (nhóm Sales AI: AI-01/02/03).
Đọc tối đa vài chục dòng của SESSION_QUEUE.md, KHÔNG đọc archive/ hay lịch sử chat dài.
Thoát mã 0 nếu có ít nhất 1 dòng PENDING (nên gọi AI), mã 1 nếu không có (dừng, không gọi AI).

Usage:
    python3 scripts/pre_check.py [--agent TEN_AGENT] [--quiet]
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

QUEUE_FILE = Path(__file__).resolve().parent.parent / "SESSION_QUEUE.md"
MAX_LINES = 50


def _parse_pending_rows(text: str, agent_filter: str | None = None) -> list[str]:
    """Trả về danh sách dòng bảng markdown có trạng thái PENDING.

    Bỏ qua dòng tiêu đề/ngăn cách của bảng markdown. Nếu agent_filter được
    truyền, chỉ giữ các dòng có cột Agent khớp (so khớp không phân biệt hoa
    thường, dùng substring).
    """
    rows: list[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped.startswith("|"):
            continue
        if re.fullmatch(r"\|[\s\-:|]+\|", stripped):
            continue
        cells = [c.strip() for c in stripped.strip("|").split("|")]
        if len(cells) < 2:
            continue
        if cells[0].lower() in ("id",):
            continue
        if "PENDING" not in [c.upper() for c in cells]:
            continue
        if agent_filter and agent_filter.lower() not in " ".join(cells).lower():
            continue
        rows.append(stripped)
    return rows


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--agent", default=None, help="Chỉ lọc việc của agent này")
    parser.add_argument("--quiet", action="store_true", help="Không in gì, chỉ trả mã thoát")
    args = parser.parse_args(argv)

    if not QUEUE_FILE.exists():
        if not args.quiet:
            print(f"Không tìm thấy {QUEUE_FILE}", file=sys.stderr)
        return 1

    lines = QUEUE_FILE.read_text(encoding="utf-8").splitlines()
    text = "\n".join(lines[:MAX_LINES])

    pending = _parse_pending_rows(text, args.agent)
    if pending:
        if not args.quiet:
            print(f"Có {len(pending)} việc PENDING:")
            for row in pending:
                print(f"  {row}")
        return 0

    if not args.quiet:
        print("Không có việc PENDING. Dừng, không gọi AI.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
