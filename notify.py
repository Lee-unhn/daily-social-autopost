#!/usr/bin/env python3
"""排程收尾寄結果信。用法：python notify.py "<主旨>" "<html 內容>" """
import sys
import emailer

if __name__ == "__main__":
    subject = sys.argv[1] if len(sys.argv) > 1 else "daily-personal 結果"
    html = sys.argv[2] if len(sys.argv) > 2 else "(無內容)"
    print("notify:", emailer.send(subject, html))
