"""CSV and PDF statement generation for virtual DEMO accounts."""

import csv
import io
from datetime import datetime

from app.schemas.wallet import StatementPreviewOut


def _pdf_escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _build_pdf_document(lines: list[str]) -> bytes:
    """Build a valid multi-line PDF 1.4 document with standard Helvetica font."""
    lines_per_page = 46
    pages_lines = [
        lines[i : i + lines_per_page]
        for i in range(0, max(1, len(lines)), lines_per_page)
    ]

    objects: list[bytes] = []
    # 1: Catalog, 2: Pages, 3: Font (Helvetica)
    objects.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    page_obj_nums: list[int] = []
    content_obj_nums: list[int] = []

    next_id = 4
    for _ in pages_lines:
        page_obj_nums.append(next_id)
        content_obj_nums.append(next_id + 1)
        next_id += 2

    kids_str = " ".join(f"{num} 0 R" for num in page_obj_nums)
    objects.append(
        f"<< /Type /Pages /Kids [{kids_str}] /Count {len(page_obj_nums)} >>".encode("ascii")
    )
    objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")

    for idx, page_chunk in enumerate(pages_lines):
        page_id = page_obj_nums[idx]
        content_id = content_obj_nums[idx]
        objects.append(
            (
                f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
                f"/Resources << /Font << /F1 3 0 R >> >> /Contents {content_id} 0 R >>"
            ).encode("ascii")
        )

        stream_cmds = ["BT", "/F1 10 Tf", "40 752 Td", "14 TL"]
        for line_idx, raw_line in enumerate(page_chunk):
            safe_line = _pdf_escape(raw_line[:105])
            if line_idx == 0:
                stream_cmds.append(f"({safe_line}) Tj")
            else:
                stream_cmds.append(f"T* ({safe_line}) Tj")
        stream_cmds.append("ET")
        stream_bytes = "\n".join(stream_cmds).encode("latin-1", errors="replace")
        content_obj = (
            f"<< /Length {len(stream_bytes)} >>\nstream\n".encode("ascii")
            + stream_bytes
            + b"\nendstream"
        )
        objects.append(content_obj)

    buf = io.BytesIO()
    buf.write(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets: list[int] = [0]
    for obj_index, obj_body in enumerate(objects, start=1):
        offsets.append(buf.tell())
        buf.write(f"{obj_index} 0 obj\n".encode("ascii"))
        buf.write(obj_body)
        buf.write(b"\nendobj\n")

    xref_pos = buf.tell()
    buf.write(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    buf.write(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        buf.write(f"{offset:010d} 00000 n \n".encode("ascii"))

    buf.write(
        (
            f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
            f"startxref\n{xref_pos}\n%%EOF\n"
        ).encode("ascii")
    )
    return buf.getvalue()


class WalletStatementService:
    """Generates CSV and PDF virtual DEMO account statements from backend ledger."""

    @staticmethod
    def render_csv(statement: StatementPreviewOut) -> bytes:
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["Brand", statement.brand])
        writer.writerow(["Notice", statement.notice])
        writer.writerow(["Account Reference", statement.account_reference])
        writer.writerow(["Account Type", statement.account_type])
        writer.writerow(["Currency", statement.currency])
        writer.writerow(["Generated At (UTC)", statement.generated_at.isoformat()])
        writer.writerow(["Opening Virtual Balance", str(statement.opening_balance)])
        writer.writerow(["Closing Virtual Balance", str(statement.closing_balance)])
        writer.writerow(["Total Demo Profit", str(statement.total_profit)])
        writer.writerow(["Total Demo Loss", str(statement.total_loss)])
        writer.writerow(["Net Demo P&L", str(statement.net_pnl)])
        writer.writerow([])
        writer.writerow(
            [
                "Transaction ID",
                "Timestamp (UTC)",
                "Type",
                "Description",
                "Amount",
                "Previous Balance",
                "Balance After",
                "Status",
                "Related Trade ID",
            ]
        )
        for tx in statement.transactions:
            writer.writerow(
                [
                    tx.transaction_reference,
                    tx.created_at.isoformat(),
                    tx.transaction_type,
                    tx.description,
                    str(tx.amount),
                    str(tx.previous_balance),
                    str(tx.new_balance),
                    tx.status,
                    str(tx.related_trade_id or ""),
                ]
            )
        return output.getvalue().encode("utf-8")

    @staticmethod
    def render_pdf(statement: StatementPreviewOut) -> bytes:
        generated_str = (
            statement.generated_at.strftime("%Y-%m-%d %H:%M:%S UTC")
            if isinstance(statement.generated_at, datetime)
            else str(statement.generated_at)
        )
        lines: list[str] = [
            f"{statement.brand} - DEMO ACCOUNT STATEMENT",
            statement.notice,
            "=" * 78,
            f"Account Reference : {statement.account_reference} ({statement.account_type} / {statement.currency})",
            f"Generated Date    : {generated_str}",
            f"Opening Balance   : {statement.opening_balance:.2f} {statement.currency}",
            f"Closing Balance   : {statement.closing_balance:.2f} {statement.currency}",
            f"Total Demo Profit : +{statement.total_profit:.2f} {statement.currency}",
            f"Total Demo Loss   : -{statement.total_loss:.2f} {statement.currency}",
            f"Net Demo P&L      : {statement.net_pnl:.2f} {statement.currency}",
            "-" * 78,
            "Reference        | Date (UTC)          | Type                    | Amount      | Balance",
            "-" * 78,
        ]
        for tx in statement.transactions:
            ts = tx.created_at.strftime("%Y-%m-%d %H:%M")
            amt_str = f"{tx.amount:+.2f}"
            bal_str = f"{tx.new_balance:.2f}"
            lines.append(
                f"{tx.transaction_reference[:16]:16} | {ts:19} | {tx.transaction_type[:23]:23} | {amt_str:>11} | {bal_str:>10}"
            )
        if not statement.transactions:
            lines.append("No transactions recorded in the selected statement window.")
        lines.append("-" * 78)
        lines.append(statement.notice)
        return _build_pdf_document(lines)
