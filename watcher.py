"""
watcher.py — watchdog FileSystemEventHandler for RFP PDFs.
Monitors a directory and triggers the pipeline on new .pdf files.
"""

import os
import time
import threading
from pathlib import Path
from watchdog.events import FileSystemEventHandler, FileCreatedEvent, FileMovedEvent
from rich.console import Console

import pipeline
import registry as rfp_registry

console = Console()


class RFPHandler(FileSystemEventHandler):
    def __init__(self, cfg: dict, reg: rfp_registry.Registry):
        super().__init__()
        self.cfg = cfg
        self.reg = reg
        self.debounce = cfg.get("debounce_seconds", 2)

    def _process(self, filepath: str):
        """Wait for file write to complete, then run the pipeline."""
        time.sleep(self.debounce)

        # Only process PDF files
        if not filepath.lower().endswith(".pdf"):
            return

        # Wait until file size stabilizes (file fully written)
        prev_size = -1
        for _ in range(10):
            try:
                curr_size = os.path.getsize(filepath)
            except OSError:
                time.sleep(1)
                continue
            if curr_size == prev_size and curr_size > 0:
                break
            prev_size = curr_size
            time.sleep(0.5)

        console.print(f"\n[bold cyan]📄 New RFP detected:[/bold cyan] {Path(filepath).name}")
        try:
            pipeline.run(filepath, self.cfg, self.reg)
        except Exception as e:
            console.print(f"[red]✗ Pipeline error for {filepath}: {e}[/red]")

    def on_created(self, event: FileCreatedEvent):
        if not event.is_directory:
            thread = threading.Thread(
                target=self._process, args=(event.src_path,), daemon=True
            )
            thread.start()

    def on_moved(self, event: FileMovedEvent):
        """Handle files moved/copied into the watch folder."""
        if not event.is_directory and event.dest_path.lower().endswith(".pdf"):
            thread = threading.Thread(
                target=self._process, args=(event.dest_path,), daemon=True
            )
            thread.start()
