import shutil
import logging
from abc import ABC, abstractmethod
from pathlib import Path
from typing import List, Optional
from engine.evaluator import EvaluatedFinding

logger = logging.getLogger(__name__)


class BaseToolAdapter(ABC):
    """Abstract base class for external security tools (Semgrep, Gitleaks, OSV-Scanner)."""

    def __init__(self, tool_binary: str):
        self.tool_binary = tool_binary
        self.available: bool = self._check_availability()
        self.status: str = "available" if self.available else "not available"
        if not self.available:
            logger.info(f"Tool '{self.tool_binary}' is not available in system PATH. Subprocess checks for this tool will be marked 'not available'.")

    def _check_availability(self) -> bool:
        return shutil.which(self.tool_binary) is not None

    def is_available(self) -> bool:
        return self.available

    @abstractmethod
    def run(self, repo_path: Path) -> List[EvaluatedFinding]:
        """Execute tool analysis on repo_path and return findings."""
        pass
