"""ข้อผิดพลาดที่อธิบายเป็นภาษาคนได้ (ใช้ร่วมกันทั้ง CLI และ GUI)."""

from __future__ import annotations


class ClineError(Exception):
    """ข้อความของ exception นี้แสดงให้ผู้ใช้เห็นตรงๆ ได้เลย."""
