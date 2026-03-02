"""
main.py — RFP Watch + Auto-Summary entry point.
Starts the folder watcher and displays a rich live terminal UI.

Usage:
    cd ~/Downloads/RFP_Watch_Demo
    python main.py

Prerequisites:
    pip install -r requirements.txt
    cp .env.example .env   (fill in API keys if NOT using Ollama)
    ollama serve            (in a separate terminal, for Ollama)
    ollama pull llama3      (download the model once)
"""

import os
import sys
import time
import signal
import yaml
from pathlib import Path
from dotenv import load_dotenv
from watchdog.observers import Observer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich import box

import registry as rfp_registry
from watcher import RFPHandler

console = Console()

BANNER = """
[bold cyan]
  ██████╗ ███████╗██████╗     ██╗    ██╗ █████╗ ████████╗ ██████╗██╗  ██╗
  ██╔══██╗██╔════╝██╔══██╗    ██║    ██║██╔══██╗╚══██╔══╝██╔════╝██║  ██║
  ██████╔╝█████╗  ██████╔╝    ██║ █╗ ██║███████║   ██║   ██║     ███████║
  ██╔══██╗██╔══╝  ██╔═══╝     ██║███╗██║██╔══██║   ██║   ██║     ██╔══██║
  ██║  ██║███████╗██║         ╚███╔███╔╝██║  ██║   ██║   ╚██████╗██║  ██║
  ╚═╝  ╚═╝╚══════╝╚═╝          ╚══╝╚══╝ ╚═╝  ╚═╝   ╚═╝    ╚═════╝╚═╝  ╚═╝
[/bold cyan]
[dim]  RFP Watch + Auto-Summary  •  Powered by Zvec + sentence-transformers[/dim]
"""


def load_config(config_path: str = "config.yaml") -> dict:
    if not os.path.exists(config_path):
        console.print(f"[red]✗ config.yaml not found at {config_path}[/red]")
        sys.exit(1)
    with open(config_path, "r") as f:
        return yaml.safe_load(f)


def print_startup_info(cfg: dict, watch_dir: str):
    console.print(BANNER)

    table = Table(box=box.ROUNDED, show_header=False, border_style="cyan")
    table.add_column("Setting", style="bold dim")
    table.add_column("Value", style="bold white")

    table.add_row("📁 Watching", watch_dir)
    table.add_row("📄 Summaries → ", os.path.abspath(cfg.get("output_dir", "./summaries")))
    table.add_row("🤖 LLM Provider", cfg.get("llm_provider", "ollama").upper())
    if cfg.get("llm_provider", "ollama") == "ollama":
        table.add_row("🦙 Ollama Model", cfg.get("ollama_model", "llama3"))
    elif cfg.get("llm_provider") == "openai":
        table.add_row("🔑 OpenAI Model", cfg.get("openai_model", "gpt-4o-mini"))
    elif cfg.get("llm_provider") == "gemini":
        table.add_row("🔑 Gemini Model", cfg.get("gemini_model", "gemini-1.5-flash"))
    table.add_row("🧮 Embeddings", "all-MiniLM-L6-v2 (local)")
    table.add_row("🗄️  Vector Store", "Zvec (in-process)")
    table.add_row("🔔 Desktop Notify", "✅ On" if cfg.get("desktop_notify", True) else "❌ Off")

    console.print(table)
    console.print()

    # Ollama tip
    if cfg.get("llm_provider", "ollama") == "ollama":
        console.print(Panel(
            "[yellow]💡 Reminder:[/yellow] Make sure Ollama is running before dropping PDFs.\n"
            "   [dim]Terminal 1:[/dim] [bold]ollama serve[/bold]\n"
            "   [dim]Terminal 2:[/dim] [bold]ollama pull llama3[/bold]  [dim](once, to download model)[/dim]",
            border_style="yellow",
            expand=False,
        ))
        console.print()

    # Show already-processed files
    reg_path = os.path.abspath(cfg.get("registry_db", "./rfp_registry.db"))
    reg = rfp_registry.Registry(reg_path)
    processed = reg.list_processed()
    if processed:
        console.print(f"[dim]📊 {len(processed)} RFP(s) already in registry (will be skipped)[/dim]")

    console.print("[bold green]✅ Watcher active — drop PDF files into the rfps/ folder![/bold green]")
    console.print("[dim]Press Ctrl+C to stop.[/dim]\n")


def main():
    # Load environment variables (.env file)
    load_dotenv()

    cfg = load_config("config.yaml")

    # Resolve watch directory relative to script location
    script_dir = os.path.dirname(os.path.abspath(__file__))
    watch_dir = os.path.join(script_dir, cfg.get("watch_dir", "./rfps"))
    os.makedirs(watch_dir, exist_ok=True)

    # Also ensure output and zvec dirs exist
    os.makedirs(os.path.join(script_dir, cfg.get("output_dir", "./summaries")), exist_ok=True)
    os.makedirs(os.path.join(script_dir, cfg.get("zvec_store_path", "./zvec_store")), exist_ok=True)

    # Patch cfg paths to be absolute
    cfg["output_dir"]      = os.path.join(script_dir, cfg.get("output_dir", "./summaries"))
    cfg["zvec_store_path"] = os.path.join(script_dir, cfg.get("zvec_store_path", "./zvec_store"))
    cfg["registry_db"]     = os.path.join(script_dir, cfg.get("registry_db", "./rfp_registry.db"))

    print_startup_info(cfg, watch_dir)

    # Initialize registry and watchdog
    reg = rfp_registry.Registry(cfg["registry_db"])
    event_handler = RFPHandler(cfg=cfg, reg=reg)
    observer = Observer()
    observer.schedule(event_handler, path=watch_dir, recursive=False)
    observer.start()

    # Graceful Ctrl+C shutdown
    def handle_exit(sig, frame):
        console.print("\n[bold yellow]⏹  Stopping RFP Watch...[/bold yellow]")
        observer.stop()
        sys.exit(0)

    signal.signal(signal.SIGINT, handle_exit)

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()

    observer.join()
    console.print("[bold green]👋 RFP Watch stopped. Goodbye![/bold green]")


if __name__ == "__main__":
    main()
