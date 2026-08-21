"""
Structured and colored terminal logger for the Email Service.
"""

import json
import logging
import sys
from datetime import datetime
from typing import Any, Dict, Optional


class TerminalLogger:
    LEVELS = {"DEBUG": 10, "INFO": 20, "WARN": 30, "ERROR": 40, "NONE": 100}

    # ANSI Colors
    RESET = "\033[0m"
    BLUE = "\033[34m"
    CYAN = "\033[36m"
    GREEN = "\033[32m"
    YELLOW = "\033[33m"
    RED = "\033[31m"
    BOLD = "\033[1m"

    def __init__(self, level: str = "INFO", json_mode: bool = False):
        self.min_level = self.LEVELS.get(level.upper(), 20)
        self.json_mode = json_mode

    def _should_log(self, level: str) -> bool:
        return self.LEVELS.get(level.upper(), 20) >= self.min_level

    def _format_entry(
        self, level: str, message: str, meta: Optional[Dict[str, Any]] = None, error: Optional[Exception] = None
    ) -> str:
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        if self.json_mode:
            entry = {
                "timestamp": timestamp,
                "level": level,
                "message": message,
            }
            if meta:
                entry["meta"] = meta
            if error:
                entry["error"] = str(error)
            return json.dumps(entry)

        color_map = {
            "DEBUG": self.CYAN,
            "INFO": self.GREEN,
            "WARN": self.YELLOW,
            "ERROR": self.RED,
        }
        color = color_map.get(level, self.RESET)

        meta_str = ""
        if meta:
            meta_items = [f"{k}={v}" for k, v in meta.items()]
            meta_str = f" {self.RESET}({', '.join(meta_items)})"

        err_str = ""
        if error:
            err_str = f"\n  └── {self.RED}{self.BOLD}Error Details:{self.RESET} {str(error)}"

        return f"{self.RESET}[{timestamp}] {color}{self.BOLD}[{level.upper()}]{self.RESET} {message}{meta_str}{err_str}"

    def debug(self, message: str, meta: Optional[Dict[str, Any]] = None) -> None:
        if self._should_log("DEBUG"):
            print(self._format_entry("DEBUG", message, meta))

    def info(self, message: str, meta: Optional[Dict[str, Any]] = None) -> None:
        if self._should_log("INFO"):
            print(self._format_entry("INFO", message, meta))

    def warn(self, message: str, meta: Optional[Dict[str, Any]] = None) -> None:
        if self._should_log("WARN"):
            print(self._format_entry("WARN", message, meta))

    def error(
        self, message: str, error: Optional[Exception] = None, meta: Optional[Dict[str, Any]] = None
    ) -> None:
        if self._should_log("ERROR"):
            print(self._format_entry("ERROR", message, meta, error), file=sys.stderr)


default_logger = TerminalLogger()
